#!/usr/bin/env python3
"""
Gridea Pro 主题语法验证器

用法:
  python validate_syntax.py <theme-dir>

示例:
  python validate_syntax.py ./themes/my-blog

输出:
  ✅ PASS: templates/index.html
  ⚠️ WARN: templates/post.html:15 — 建议对 post.feature 做空值判断
  ❌ FAIL: templates/tag.html:8 — Filter 参数使用了括号语法: default("x")，应改为 default:"x"
"""

import argparse
import json
import os
import re
import sys
import textwrap
from pathlib import Path
from collections import defaultdict
from urllib.parse import urlsplit

# ---------------------------------------------------------------------------
# Severity levels
# ---------------------------------------------------------------------------

ERROR = "ERROR"
WARN = "WARN"
PASS = "PASS"

# ---------------------------------------------------------------------------
# Colour / symbol helpers (graceful fallback for non-TTY)
# ---------------------------------------------------------------------------

_IS_TTY = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

_COLOURS = {
    ERROR: "\033[91m" if _IS_TTY else "",
    WARN: "\033[93m" if _IS_TTY else "",
    PASS: "\033[92m" if _IS_TTY else "",
    "RESET": "\033[0m" if _IS_TTY else "",
    "BOLD": "\033[1m" if _IS_TTY else "",
    "DIM": "\033[2m" if _IS_TTY else "",
}

_SYMBOLS = {
    ERROR: "❌",
    WARN: "⚠️ ",
    PASS: "✅",
}


class Issue:
    """Represents a single validation issue."""

    def __init__(self, severity, filepath, line_no, message):
        self.severity = severity
        self.filepath = filepath
        self.line_no = line_no
        self.message = message

    def __str__(self):
        sym = _SYMBOLS[self.severity]
        colour = _COLOURS[self.severity]
        reset = _COLOURS["RESET"]
        loc = self.filepath
        if self.line_no is not None:
            loc += f":{self.line_no}"
        severity_label = {"ERROR": "FAIL", "WARN": "WARN", "PASS": "PASS"}[self.severity]
        return f"  {sym} {colour}{severity_label}{reset}: {loc} — {self.message}"


# ---------------------------------------------------------------------------
# Utility: extract template tag contents
# ---------------------------------------------------------------------------

def _mask_strings(text):
    """把标签内的字符串字面量换成 "S"，只用于检查运算符写法。"""
    return re.sub(r'"[^"]*"|\'[^\']*\'', '"S"', text)


# `not X in Y`：X 可以是字符串、变量、带过滤器的变量（link|lower）或括号包住的单个值（(link)）。
# `not (x in y)` 不会命中，因为右括号后面不是 in。
_NOT_X_IN_RE = re.compile(
    r"""\bnot\s+(?:\([^()]*\)|(?:"[^"]*"|'[^']*'|[\w.]+)(?:\|\w+(?::(?:"[^"]*"|'[^']*'|[\w.]+))?)*)\s+in\b"""
)


def _extract_jinja2_tags(content):
    """Yield (line_no, tag_type, inner_text) for {{ }}, {% %}, {# #} tags."""
    patterns = [
        (r"\{\{(.*?)\}\}", "var"),
        (r"\{%(.*?)%\}", "block"),
        (r"\{#(.*?)#\}", "comment"),
    ]
    for pattern, tag_type in patterns:
        for m in re.finditer(pattern, content, re.DOTALL):
            start = m.start()
            line_no = content[:start].count("\n") + 1
            yield (line_no, tag_type, m.group(1), m.group(0))


def _extract_go_tags(content):
    """Yield (line_no, inner_text, full_match) for Go template tags {{ }}."""
    for m in re.finditer(r"\{\{(.*?)\}\}", content, re.DOTALL):
        start = m.start()
        line_no = content[:start].count("\n") + 1
        yield (line_no, m.group(1).strip(), m.group(0))


def _extract_ejs_tags(content):
    """Yield (line_no, tag_type, inner_text, full_match) for EJS tags."""
    # <%- %> raw, <%= %> escaped, <% %> scriptlet, <%# %> comment
    pattern = r"<%([-=#]?)(.*?)(-?)%>"
    for m in re.finditer(pattern, content, re.DOTALL):
        start = m.start()
        line_no = content[:start].count("\n") + 1
        prefix = m.group(1)
        tag_type = {"-": "raw", "=": "escaped", "#": "comment", "": "scriptlet"}.get(prefix, "scriptlet")
        yield (line_no, tag_type, m.group(2), m.group(0))


# ---------------------------------------------------------------------------
# Comment stripping helpers (used before tag-pairing analysis)
# ---------------------------------------------------------------------------

def _strip_jinja2_comments(content):
    """Remove Jinja2 comments {# ... #} (can span multiple lines)."""
    return re.sub(r"\{#.*?#\}", "", content, flags=re.DOTALL)


def _strip_go_comments(content):
    """Remove Go template comments {{/* ... */}} (can span multiple lines)."""
    return re.sub(r"\{\{/\*.*?\*/\}\}", "", content, flags=re.DOTALL)


def _strip_ejs_comments(content):
    """Remove EJS comments <%/* ... */%> and <%# ... %> (can span multiple lines)."""
    content = re.sub(r"<%/\*.*?\*/%>", "", content, flags=re.DOTALL)
    content = re.sub(r"<%#.*?%>", "", content, flags=re.DOTALL)
    return content


# ---------------------------------------------------------------------------
# Per-engine validators
# ---------------------------------------------------------------------------

def _validate_jinja2(filepath, content, theme_dir):
    """Validate a Jinja2 (Pongo2) template file."""
    issues = []
    rel = os.path.relpath(filepath, theme_dir)

    # Check for filter params using parentheses inside template tags: |filter(arg)
    for line_no, tag_type, inner, full in _extract_jinja2_tags(content):
        if tag_type == "comment":
            continue

        # ERROR: filter params with parentheses  e.g. |default("foo")
        paren_filter = re.findall(r"\|\s*(\w+)\(([^)]*)\)", inner)
        for fname, fargs in paren_filter:
            # skip 'safe' which has no args in parens — but if it does, flag it
            issues.append(Issue(
                ERROR, rel, line_no,
                f"Filter 参数使用了括号语法: {fname}(\"{fargs}\")，应改为 {fname}:\"{fargs}\""
            ))

        # ERROR: macro/call usage (not supported by Pongo2)
        if re.search(r"\b(macro|call)\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持 macro/call 语句"
            ))

        # ERROR: ~ string concatenation
        if "~" in inner and tag_type in ("var", "block"):
            # Avoid matching ~ inside strings
            stripped = re.sub(r"(['\"])(.*?)\1", "", inner)
            if "~" in stripped:
                issues.append(Issue(
                    ERROR, rel, line_no,
                    "Pongo2 不支持 ~ 字符串连接操作符"
                ))

        # ERROR: 'is defined' test
        if re.search(r"\bis\s+defined\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持 'is defined' 测试"
            ))

        # 字符串字面量先换成占位，免得 "do not show in list" 这类文字被当成运算符
        code = _mask_strings(inner)

        # ERROR: 'not in' operator — Pongo2 uses 'not x in y'
        if re.search(r"\bnot\s+in\b", code):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持 'not in'，请写成 not (x in y)，括号不能省"
            ))

        # ERROR: inline ternary  'x if cond else y'
        if re.search(r"\bif\b.*\belse\b", inner) and tag_type == "var":
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持行内三元表达式 'x if cond else y'"
            ))

        # ERROR: 'not x == y' precedence trap — parsed as (not x) == y, always false, silent
        if re.search(r"\bnot\s+[\w.\[\]'\"]+\s*==", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 中 'not x == y' 会解析为 '(not x) == y'，恒为 false 且不报错（if 块静默消失）；不等判断请用 'x != y'"
            ))

        # ERROR: date filter on JSON-string date fields (post.date/updatedAt/createdAt)
        if re.search(r"\.(date|createdAt|updatedAt)\s*\|\s*date\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "post.date / updatedAt / createdAt 在 Jinja2 上下文中是 RFC3339 字符串，接 |date: 会报错整页降级；展示用 post.dateFormat 或 |relative，datetime 属性直接输出"
            ))

        # ERROR: && or || operators
        if re.search(r"&&|\|\|", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持 && 和 || 操作符，请使用 and/or"
            ))

        # WARN: .length property access — should use |length filter
        if re.search(r"\.\s*length\b", inner):
            issues.append(Issue(
                WARN, rel, line_no,
                "建议使用 |length 过滤器代替 .length 属性访问"
            ))

        # ERROR: typeof usage
        if re.search(r"\btypeof\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Pongo2 不支持 typeof 操作符"
            ))

        # WARN: strftime date format patterns
        if re.search(r"%[YymdHMSBbAaIpjUWwGgVuzZ]", inner):
            issues.append(Issue(
                WARN, rel, line_no,
                "检测到 strftime 格式字符，Pongo2 使用 Go 风格日期格式 (如 2006-01-02)"
            ))

        # ERROR: `not X in Y` — Pongo2 先算 not X，再拿布尔值去 in，结果几乎恒为假
        if tag_type in ("block", "var"):
            if _NOT_X_IN_RE.search(code):
                issues.append(Issue(
                    ERROR, rel, line_no,
                    "Pongo2 里 not 的优先级比 in 高，`not \"x\" in y` 会先算 not \"x\"，结果几乎恒为假；请写成 not (\"x\" in y)"
                ))

    # --- 引擎里不存在或改了名的变量 ---
    # 模板自己 {% set siteTitle = ... %} / {% with siteTitle=... %} 时不算误用
    defines_site_title = re.search(r"\{%[-\s]*(?:set|with)\s+siteTitle\b", content) is not None
    for line_no, tag_type, inner, full in _extract_jinja2_tags(content):
        if tag_type == "comment":
            continue
        if re.search(r"(?<![\w.])config\.logo\b", inner):
            issues.append(Issue(
                WARN, rel, line_no,
                "config.logo 在引擎里不存在；Logo 请在 customConfig 里自定义一项（如 siteLogo），头像用 config.avatar"
            ))
        if re.search(r"commentSetting\.platform\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "评论平台字段是 commentSetting.commentPlatform，不是 commentSetting.platform"
            ))
        if re.search(r"(?<![\w.])siteTitle\b", inner) and not defines_site_title:
            issues.append(Issue(
                WARN, rel, line_no,
                "Jinja2 上下文里没有 siteTitle（只有 Go / EJS 有），页面标题请用 {% block title %} 自己拼"
            ))

    # --- Block pairing checks (strip comments first to avoid false positives) ---
    stripped = _strip_jinja2_comments(content)
    lines = stripped.split("\n")

    block_pairs = [
        ("for", "endfor"),
        ("if", "endif"),
        ("block", "endblock"),
    ]
    for open_kw, close_kw in block_pairs:
        open_pattern = re.compile(r"\{%[-\s]*" + open_kw + r"\b")
        close_pattern = re.compile(r"\{%[-\s]*" + close_kw + r"\b")
        opens = len(open_pattern.findall(stripped))
        closes = len(close_pattern.findall(stripped))
        if opens != closes:
            issues.append(Issue(
                ERROR, rel, None,
                f"未配对的 {{% {open_kw} %}} / {{% {close_kw} %}}：打开 {opens} 次，关闭 {closes} 次"
            ))

    # --- Include / extends file existence ---
    include_pattern = re.compile(r'\{%[-\s]*include\s+["\']([^"\']+)["\']')
    extends_pattern = re.compile(r'\{%[-\s]*extends\s+["\']([^"\']+)["\']')

    templates_dir = os.path.join(theme_dir, "templates")

    for m in include_pattern.finditer(content):
        inc_file = m.group(1)
        inc_path = os.path.join(templates_dir, inc_file)
        line_no = content[:m.start()].count("\n") + 1
        if not os.path.isfile(inc_path):
            issues.append(Issue(
                ERROR, rel, line_no,
                f"include 文件不存在: {inc_file}"
            ))

    for m in extends_pattern.finditer(content):
        ext_file = m.group(1)
        ext_path = os.path.join(templates_dir, ext_file)
        line_no = content[:m.start()].count("\n") + 1
        if not os.path.isfile(ext_path):
            issues.append(Issue(
                ERROR, rel, line_no,
                f"extends 文件不存在: {ext_file}"
            ))

    # WARN: missing |safe on .content output
    for line_no, tag_type, inner, full in _extract_jinja2_tags(content):
        if tag_type == "var":
            plain_text = re.search(r"\|\s*(?:striptags|truncate\w*|length|wordcount|escape|e)\b", inner)
            if re.search(r"\.content\b", inner) and "safe" not in inner and not plain_text:
                issues.append(Issue(
                    WARN, rel, line_no,
                    "输出 .content 时建议使用 |safe 过滤器以渲染 HTML"
                ))

    return issues


def _validate_go(filepath, content, theme_dir):
    """Validate a Go Templates file."""
    issues = []
    rel = os.path.relpath(filepath, theme_dir)

    # --- Strip comments before pairing analysis ---
    stripped = _strip_go_comments(content)

    # --- Bracket pairing ---
    open_count = len(re.findall(r"\{\{", stripped))
    close_count = len(re.findall(r"\}\}", stripped))
    if open_count != close_count:
        issues.append(Issue(
            ERROR, rel, None,
            f"{{ }} 括号不配对：{{ 出现 {open_count} 次，}} 出现 {close_count} 次"
        ))

    # --- Block pairing: range/end, if/end, with/end, define/end ---
    # In Go templates, all blocks close with {{end}}
    block_openers = ["range", "if", "with", "define", "block"]
    total_opens = 0
    for kw in block_openers:
        pattern = re.compile(r"\{\{[-\s]*" + kw + r"\b")
        total_opens += len(pattern.findall(stripped))

    end_pattern = re.compile(r"\{\{[-\s]*end\b")
    total_ends = len(end_pattern.findall(stripped))

    if total_opens != total_ends:
        issues.append(Issue(
            ERROR, rel, None,
            f"块语句不配对：打开 ({'/'.join(block_openers)}) {total_opens} 次，"
            f"{{{{ end }}}} {total_ends} 次"
        ))

    # --- WARN: == instead of eq ---
    for line_no, inner, full in _extract_go_tags(content):
        if "==" in inner:
            issues.append(Issue(
                WARN, rel, line_no,
                "Go 模板建议使用 eq 函数进行比较而非 =="
            ))

    # --- 变量名：引擎直接把 TemplateData 传给模板，没有 .Config / .Now / .Links ---
    for line_no, inner, full in _extract_go_tags(content):
        if re.search(r"(?<![\w])\.Config\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Go 模板里没有 .Config：站点字段用 .ThemeConfig.SiteName / .ThemeConfig.SiteDescription 等，"
                "自定义配置和头像用 .Site.CustomConfig.xxx"
            ))
        if re.search(r"(?<![\w])\.(Now|Links)\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "Go 模板里没有 .Now / .Links：时间戳用 .Site.Utils.Now（int64），友链用 .Site.CustomConfig.links"
            ))
        if re.search(r"\bformatDate\s+now\b", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "now 返回 int64 时间戳，formatDate 只接受 time.Time，运行时会报错整页降级"
            ))
        if re.search(r"\.ThemeConfig\.[a-z]", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                ".ThemeConfig 是 struct，字段名要大写开头（.ThemeConfig.SiteName）；自定义配置在 .Site.CustomConfig 里"
            ))

    # --- 组件：只从 templates/includes/ 加载，名字是去掉扩展名的文件名 ---
    templates_dir = os.path.join(theme_dir, "templates")
    includes_dir = os.path.join(templates_dir, "includes")
    known = set()
    if os.path.isdir(includes_dir):
        for fname in os.listdir(includes_dir):
            if fname.endswith((".html", ".gohtml")):
                known.add(os.path.splitext(fname)[0])
                try:
                    with open(os.path.join(includes_dir, fname), "r", encoding="utf-8") as f:
                        for dm in re.finditer(r'\{\{[-\s]*(?:define|block)\s+"([^"]+)"', f.read()):
                            known.add(dm.group(1))
                except Exception:
                    pass
    for dm in re.finditer(r'\{\{[-\s]*(?:define|block)\s+"([^"]+)"', content):
        known.add(dm.group(1))

    for m in re.finditer(r'\{\{[-\s]*template\s+"([^"]+)"', content):
        ref_name = m.group(1)
        line_no = content[:m.start()].count("\n") + 1
        if "/" in ref_name or ref_name.endswith((".html", ".gohtml")):
            issues.append(Issue(
                ERROR, rel, line_no,
                f"{{{{ template \"{ref_name}\" }}}} 找不到：组件必须放在 templates/includes/，"
                f"按去掉扩展名的文件名调用，如 {{{{ template \"head\" . }}}}"
            ))
        elif ref_name not in known:
            issues.append(Issue(
                ERROR, rel, line_no,
                f"引用的模板 \"{ref_name}\" 不存在：应有 templates/includes/{ref_name}.html，"
                f"或在 includes 里 {{{{ define \"{ref_name}\" }}}}"
            ))

    # --- WARN: missing nil checks on optional fields ---
    # Heuristic: accessing .Feature, .Tags, .Logo etc. without prior {{ if }}
    optional_fields = [".Feature", ".Tags", ".Logo", ".Avatar", ".FooterInfo", ".Prev", ".Next"]
    for line_no, inner, full in _extract_go_tags(content):
        for field in optional_fields:
            if field in inner and "if" not in inner and "range" not in inner:
                # Check if the previous tag on same or prior line is an if check
                # This is a heuristic — just warn
                pass  # Too many false positives; skip for now

    return issues


def _validate_ejs(filepath, content, theme_dir):
    """Validate an EJS template file."""
    issues = []
    rel = os.path.relpath(filepath, theme_dir)

    # --- Tag pairing (strip comments first to avoid false positives) ---
    stripped = _strip_ejs_comments(content)
    open_count = len(re.findall(r"<%", stripped))
    close_count = len(re.findall(r"%>", stripped))
    if open_count != close_count:
        issues.append(Issue(
            ERROR, rel, None,
            f"<% %> 标签不配对：<% 出现 {open_count} 次，%> 出现 {close_count} 次"
        ))

    # --- ERROR: require() usage ---
    for line_no, tag_type, inner, full in _extract_ejs_tags(content):
        if tag_type == "comment":
            continue

        if re.search(r"\brequire\s*\(", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "EJS 模板中不应使用 require()，这在浏览器端不可用"
            ))

        if re.search(r"\bimport\s+", inner):
            issues.append(Issue(
                ERROR, rel, line_no,
                "EJS 模板中不应使用 import 语句"
            ))

    # --- WARN: forEach / if / for bracket pairing ---
    # Count opening and closing braces within scriptlet tags
    brace_opens = 0
    brace_closes = 0
    for _line_no, tag_type, inner, full in _extract_ejs_tags(content):
        if tag_type in ("scriptlet",):
            brace_opens += inner.count("{")
            brace_closes += inner.count("}")

    if brace_opens != brace_closes:
        issues.append(Issue(
            WARN, rel, None,
            f"EJS 脚本块中花括号不配对：{{ 出现 {brace_opens} 次，}} 出现 {brace_closes} 次"
        ))

    # --- WARN: using <%= for .content (should use <%- for raw HTML) ---
    for line_no, tag_type, inner, full in _extract_ejs_tags(content):
        if tag_type == "escaped":
            if re.search(r"\.content\b", inner):
                issues.append(Issue(
                    WARN, rel, line_no,
                    "输出 .content 时建议使用 <%- %> (raw) 而非 <%= %> (escaped) 以渲染 HTML"
                ))

    # --- 变量名：数据是 TemplateData 的 JSON，没有 config / theme_config / links / now ---
    for line_no, tag_type, inner, full in _extract_ejs_tags(content):
        if tag_type == "comment":
            continue
        code = re.sub(r"(['\"`])(?:\\.|(?!\1).)*\1", "''", inner)
        if re.search(r"(?<![\w.$])(config|theme_config)\s*[.\[]", code):
            issues.append(Issue(
                ERROR, rel, line_no,
                "EJS 里没有 config / theme_config：站点字段用 themeConfig.siteName 等，自定义配置用 site.customConfig.xxx"
            ))
        if re.search(r"(?<![\w.$])links\s*(\.|\[|\))", code) and not re.search(r"\b(var|let|const)\s+links\b", content):
            issues.append(Issue(
                WARN, rel, line_no,
                "EJS 里没有全局 links，友链在 site.customConfig.links（可先 var links = site.customConfig.links || []）"
            ))
        if re.search(r"(?<![\w.$])now\s*[.(]", code):
            issues.append(Issue(
                ERROR, rel, line_no,
                "EJS 里没有 now，当前时间戳是 site.utils.now（秒）"
            ))

    # --- Include existence check（EJS 按当前文件所在目录解析相对路径，默认补 .ejs）---
    include_pattern = re.compile(r"include\s*\(\s*['\"]([^'\"]+)['\"]")
    templates_dir = os.path.join(theme_dir, "templates")
    for m in include_pattern.finditer(content):
        inc_file = m.group(1)
        base = os.path.dirname(filepath) if inc_file.startswith(".") else templates_dir
        target = os.path.normpath(os.path.join(base, inc_file))
        candidates = [target if target.endswith(".ejs") else target + ".ejs"]
        line_no = content[:m.start()].count("\n") + 1
        if not any(os.path.isfile(c) for c in candidates):
            hint = ""
            if os.path.isfile(target + ".html") or os.path.isfile(target):
                hint = "（找到了同名 .html，但 EJS 只认 .ejs）"
            issues.append(Issue(
                ERROR, rel, line_no,
                f"include 文件不存在: {inc_file}{hint}"
            ))

    return issues


# ---------------------------------------------------------------------------
# Cross-engine validators
# ---------------------------------------------------------------------------

# 引擎查找页面模板时认的扩展名（见 backend/internal/render/*_renderer.go）
PAGE_EXTS = {
    "jinja2": (".html", ".jinja2", ".j2"),
    "go": (".html", ".gohtml"),
    "ejs": (".ejs",),
}
REQUIRED_PAGES = ["index", "post"]
# 引擎会调用、缺失时会降级或报警告的页面
RECOMMENDED_PAGES = ["archives", "tags", "tag", "categories", "category", "links", "memos", "404"]
# Jinja2 的 theme_config 里由引擎提供的内置字段；customConfig 同名项会被它们遮住
BUILTIN_THEME_CONFIG_KEYS = {
    "agentSearchEndpoint",
    "themeName", "siteName", "siteDescription", "footerInfo", "domain", "postPageSize",
    "archivesPageSize", "postUrlFormat", "tagUrlFormat", "dateFormat", "language",
    "feedEnabled", "feedFullText", "feedCount", "postPath", "tagPath", "tagsPath",
    "categoryPath", "categoriesPath", "linkPath", "memosPath", "showFeatureImage",
}
# templates/pages/<slug> 不能占用的路径（见 backend/internal/engine/theme_pages.go）
RESERVED_PAGE_SLUGS = {
    "post", "tag", "tags", "category", "categories", "links", "memos", "archives", "page",
    "api", "images", "media", "post-images", "styles", "static", "assets",
}
ENGINE_ALIASES = {
    "go": "go", "gotemplate": "go", "gotemplates": "go",
    "ejs": "ejs", "jinja2": "jinja2", "jinja": "jinja2", "j2": "jinja2",
}


def _guess_engine_from_files(theme_dir):
    """按 Gridea Pro render/factory.go 的规则，从 templates/ 根目录的文件推断引擎。

    与 render_test.py 的 guess_engine_from_files 一致：.ejs → ejs；.jinja2/.j2 → jinja2；
    .gohtml → go；只有 .html 时看每个文件前 8KB 有没有 {% 语句，有就是 jinja2，否则 go。
    """
    templates_dir = os.path.join(theme_dir, "templates")
    try:
        names = [n for n in os.listdir(templates_dir) if os.path.isfile(os.path.join(templates_dir, n))]
    except OSError:
        return "ejs"
    exts = {os.path.splitext(n)[1].lower() for n in names}
    if ".ejs" in exts:
        return "ejs"
    if ".jinja2" in exts or ".j2" in exts:
        return "jinja2"
    if ".gohtml" in exts:
        return "go"
    htmls = [n for n in names if n.lower().endswith(".html")]
    if htmls:
        for n in htmls:
            try:
                with open(os.path.join(templates_dir, n), "rb") as f:
                    head = f.read(8 * 1024)
                if re.search(rb"\{%[-\s]*[A-Za-z_]", head):
                    return "jinja2"
            except OSError:
                pass
        return "go"
    return "ejs"


def _find_page(templates_dir, name, engine):
    for ext in PAGE_EXTS.get(engine, (".html", ".ejs")):
        if os.path.isfile(os.path.join(templates_dir, name + ext)):
            return name + ext
    return None



# 与 CustomSetting.vue 和 ThemeArrayField.vue 的控件对应。
ROW_TYPES = {"input", "textarea", "select", "radio", "switch", "toggle",
             "picture-upload", "picture", "image"}
TOP_TYPES = ROW_TYPES | {"markdown", "array"}
TYPE_SUGGESTIONS = {
    "boolean": "toggle", "color": 'input 并加 "card": "color"',
    "code": "textarea", "number": "select 或 input（模板中转换为数字）",
}


def _valid_article_url(text):
    if not text:
        return True
    if "\\" in text or re.search(r"[\s\x00-\x1f\x7f]|%(?![0-9A-Fa-f]{2})", text):
        return False
    if text.startswith("/"):
        return not text.startswith("//")
    try:
        url = urlsplit(text)
        return (url.scheme in ("http", "https") and bool(url.hostname)
                and url.username is None and url.port != 0)
    except ValueError:
        return False


def _option_matches(option, value):
    # JSON 数字不区分整数和浮点数，但布尔值 false 不能与 0 混用。
    if type(option) is type(value):
        return option == value
    if type(option) in (int, float) and type(value) in (int, float):
        return option == value
    if isinstance(option, float) and option.is_integer():
        option = int(option)
    return isinstance(option, (bool, int, float)) and value == json.dumps(option)


def _validate_fields(fields, engine, path="customConfig", *, nested=False):
    """先检查字段声明，再用同一规则校验字段默认值和列表中的预置行。"""
    issues = []

    def error(message):
        issues.append(Issue(ERROR, "config.json", None, message))

    def check_value(field, value, location):
        kind = field.get("type")
        if kind in ("switch", "toggle"):
            if not isinstance(value, bool):
                error(f"{location} 应为 true 或 false")
        elif kind in ("select", "radio"):
            options = field.get("options")
            if isinstance(options, list) and options:
                # 旧版选择框会把数值和布尔值保存为字符串。
                values = [o["value"] for o in options if isinstance(o, dict) and "value" in o]
                if not any(_option_matches(v, value) for v in values):
                    error(f"{location} 不是 options 中的可选值")
        elif kind in ("input", "textarea", "markdown", "picture-upload", "picture", "image"):
            if not isinstance(value, str):
                error(f"{location} 应为字符串")
            elif field.get("card") == "post" and not _valid_article_url(value):
                error(f"{location} 应为文章网址、以 / 开头的站内路径或空字符串")

    if not isinstance(fields, list) or (nested and not fields):
        error(f"{path} 应为{'非空' if nested else ''}数组")
        return issues
    names = set()
    allowed = ROW_TYPES if nested else TOP_TYPES
    for i, field in enumerate(fields):
        if not isinstance(field, dict):
            error(f"{path}[{i}] 应为字段对象")
            continue
        name = field.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            error(f"{path}[{i}] 的 name 缺失或重复")
            continue
        names.add(name)
        loc = f"{path}.{name}"
        if not nested and ENGINE_ALIASES.get(str(engine).lower()) == "jinja2" and name in BUILTIN_THEME_CONFIG_KEYS:
            issues.append(Issue(WARN, "config.json", None,
                                f"{loc} 和站点内置字段同名，theme_config.{name} 会读到内置值，请换个名字"))
        kind = field.get("type")
        if not isinstance(kind, str) or kind not in allowed:
            hint = TYPE_SUGGESTIONS.get(str(kind), "/".join(sorted(allowed)) + " 之一")
            if nested and kind == "color":
                hint = "input，取色器只能放在顶层"
            error(f"{loc} 不支持 type '{kind}'，请使用 {hint}")
            continue
        cards = ("post",) if nested else ("post", "color")
        if "card" in field and (kind != "input" or field["card"] not in cards):
            error(f"{loc} 的 card 只能用于 input，支持 {'/'.join(cards)}")
        if kind in ("select", "radio"):
            opts = field.get("options")
            if not isinstance(opts, list) or not opts or any(
                not isinstance(o, dict) or not isinstance(o.get("value"), (str, bool, int, float))
                for o in opts
            ):
                error(f"{loc} 的 options 应为非空数组，每项需提供字符串、数字或布尔值 value")
        if kind != "array":
            if "arrayItems" in field:
                error(f"{loc} 只有 array 才能声明 arrayItems")
            if "value" in field:
                check_value(field, field["value"], loc + ".value")
            continue

        children = field.get("arrayItems")
        child_issues = _validate_fields(children, engine, loc + ".arrayItems", nested=True)
        issues.extend(child_issues)
        if child_issues:
            continue
        by_name = {child["name"]: child for child in children}
        rows = field.get("value", [])
        if not isinstance(rows, list):
            error(f"{loc}.value 应为对象数组")
            continue
        for j, row in enumerate(rows):
            row_path = f"{loc}.value[{j}]"
            if not isinstance(row, dict):
                error(f"{row_path} 应为对象")
                continue
            for key, value in row.items():
                if key not in by_name:
                    error(f"{row_path}.{key} 未在 arrayItems 中声明")
                else:
                    check_value(by_name[key], value, f"{row_path}.{key}")
    return issues


def _validate_cross_engine(theme_dir, engine):
    """Run engine-agnostic checks."""
    issues = []

    # --- config.json validity ---
    config_path = os.path.join(theme_dir, "config.json")
    if not os.path.isfile(config_path):
        issues.append(Issue(ERROR, "config.json", None, "config.json 文件不存在"))
        return issues  # Can't continue without config

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        issues.append(Issue(ERROR, "config.json", None, f"config.json 不是有效的 JSON: {e}"))
        return issues

    raw_engine = config.get("engine") or config.get("templateEngine")
    if isinstance(raw_engine, str):
        raw_engine = raw_engine.strip()
    if "engine" not in config and "templateEngine" in config:
        issues.append(Issue(
            WARN, "config.json", None,
            "引擎字段的正式名字是 'engine'；'templateEngine' 只是兼容写法，建议改名"
        ))
    if not raw_engine:
        issues.append(Issue(
            WARN, "config.json", None,
            "config.json 缺少 'engine' 字段；引擎会按模板扩展名猜（只有 .html 时还要看内容），新主题请显式声明"
        ))
    elif str(raw_engine).lower() not in ENGINE_ALIASES:
        issues.append(Issue(
            ERROR, "config.json", None,
            f"config.json 中 engine 值无效: '{raw_engine}'，应为 jinja2/go/ejs"
        ))

    issues.extend(_validate_fields(config.get("customConfig", []), engine))

    # --- Required templates ---
    templates_dir = os.path.join(theme_dir, "templates")
    if not os.path.isdir(templates_dir):
        issues.append(Issue(ERROR, "templates/", None, "templates/ 目录不存在"))
        return issues

    eng = ENGINE_ALIASES.get(str(engine or "").lower())
    for req in REQUIRED_PAGES:
        if not _find_page(templates_dir, req, eng):
            exts = "/".join(PAGE_EXTS.get(eng, (".html",)))
            issues.append(Issue(ERROR, f"templates/{req}", None, f"必需的模板文件不存在: {req}（扩展名 {exts}）"))
    for rec in RECOMMENDED_PAGES:
        if not _find_page(templates_dir, rec, eng):
            fallback = {"categories": "（缺失时引擎退回 tags 模板并警告）", "category": "（缺失时引擎退回 tag 模板并警告）",
                        "links": "（菜单指向友链页时引擎会警告）", "memos": "（菜单指向闪念页时引擎会警告）"}.get(rec, "")
            issues.append(Issue(WARN, f"templates/{rec}", None, f"建议提供 {rec} 模板{fallback}"))

    # EJS 只认 .ejs：页面写成 .html 会被直接忽略
    if eng == "ejs":
        for root, _dirs, files in os.walk(templates_dir):
            for fname in files:
                if fname.endswith(".html"):
                    rel = os.path.relpath(os.path.join(root, fname), theme_dir)
                    issues.append(Issue(ERROR, rel, None, "EJS 主题的模板必须用 .ejs 扩展名，引擎不会读 .html"))

    # Go 组件只从 includes/ 加载
    if eng == "go" and os.path.isdir(os.path.join(templates_dir, "partials")):
        issues.append(Issue(
            ERROR, "templates/partials/", None,
            "Go 引擎只从 templates/includes/ 加载公共组件，partials/ 不会被加载，请改名为 includes/"
        ))

    # 旧页面名和独立页面
    if os.path.isfile(os.path.join(templates_dir, "friends.html")) and not _find_page(templates_dir, "links", eng):
        issues.append(Issue(WARN, "templates/friends.html", None, "友链页模板名是 links，引擎不会调用 friends"))
    if _find_page(templates_dir, "about", eng):
        issues.append(Issue(
            WARN, "templates/about", None,
            "根目录的 about 模板只在存在 fileName 为 about 的文章时生效，输出在文章路径下；"
            "想要 /about/ 独立页面请改放 templates/pages/about"
        ))
    pages_dir = os.path.join(templates_dir, "pages")
    if os.path.isdir(pages_dir):
        theme_asset_dirs = set()
        assets_dir = os.path.join(theme_dir, "assets")
        if os.path.isdir(assets_dir):
            theme_asset_dirs = {d for d in os.listdir(assets_dir) if os.path.isdir(os.path.join(assets_dir, d))}
        for fname in sorted(os.listdir(pages_dir)):
            slug, ext = os.path.splitext(fname)
            if ext not in PAGE_EXTS.get(eng, (".html", ".ejs", ".gohtml", ".jinja2", ".j2")):
                continue
            rel = f"templates/pages/{fname}"
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
                issues.append(Issue(ERROR, rel, None, "独立页面文件名只能用小写字母、数字和短横线，且不能以短横线开头"))
            elif slug in RESERVED_PAGE_SLUGS or slug in theme_asset_dirs:
                issues.append(Issue(ERROR, rel, None, f"独立页面 /{slug}/ 和引擎保留路径或主题资源目录冲突，会被跳过"))

    return issues


SEO_PATTERNS = [
    (re.compile(r'<meta\s+name=["\']description["\']', re.I), "meta description"),
    (re.compile(r'<meta\s+property=["\']og:', re.I), "Open Graph"),
    (re.compile(r'<meta\s+name=["\']twitter:', re.I), "Twitter Card"),
    (re.compile(r'application/ld\+json', re.I), "JSON-LD"),
    (re.compile(r'<link\s+rel=["\']canonical["\']', re.I), "canonical"),
]


def _validate_seo_duplicates(filepath, content, theme_dir):
    """Gridea Pro 渲染后会统一注入这些标签，主题再写一份就会重复。"""
    issues = []
    rel = os.path.relpath(filepath, theme_dir)
    # 主题可自定义提示语，但固定地址会绕过站点开关或与自动生成的索引不同。
    for meta in re.finditer(r"<meta\b[^>]*>", content, re.I):
        tag = meta.group()
        if (re.search(r"""\sname\s*=\s*["']agent:endpoint["']""", tag, re.I)
                and re.search(r"""\scontent\s*=\s*["'](?:https?://|/)""", tag, re.I)):
            issues.append(Issue(
                WARN, rel, content.count("\n", 0, meta.start()) + 1,
                "agent:endpoint 写死了网址，建议由 GEO 设置注入或读取 agentSearchEndpoint"
            ))
    for pattern, label in SEO_PATTERNS:
        m = pattern.search(content)
        if m:
            line_no = content[:m.start()].count("\n") + 1
            issues.append(Issue(
                WARN, rel, line_no,
                f"{label} 由 Gridea Pro 按「SEO 设置」自动注入，主题里再写会重复，建议删掉"
                "（独立页面里的 meta description 例外：引擎会把它取出来当该页描述）"
                if label == "meta description" else
                f"{label} 由 Gridea Pro 按「SEO 设置」自动注入，主题里再写会重复，建议删掉"
            ))
    return issues


# ---------------------------------------------------------------------------
# Main validation orchestrator
# ---------------------------------------------------------------------------

def validate_theme(theme_dir):
    """Validate an entire theme directory. Returns (engine, issues_list)."""
    theme_dir = os.path.abspath(theme_dir)

    if not os.path.isdir(theme_dir):
        print(f"❌ 错误: 目录 '{theme_dir}' 不存在。")
        sys.exit(1)

    # Detect engine
    config_path = os.path.join(theme_dir, "config.json")
    engine = None
    if os.path.isfile(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            engine = config.get("engine") or config.get("templateEngine")
            if isinstance(engine, str):
                engine = engine.strip()  # 与 render/factory.go 一致，先去掉首尾空格
        except Exception:
            engine = None

    # Cross-engine checks
    all_issues = _validate_cross_engine(theme_dir, engine)

    # Engine-specific checks on each template
    templates_dir = os.path.join(theme_dir, "templates")
    template_files = []
    if os.path.isdir(templates_dir):
        for root, _dirs, files in os.walk(templates_dir):
            for fname in sorted(files):
                if fname.endswith((".html", ".ejs", ".gohtml", ".jinja2", ".j2")):
                    template_files.append(os.path.join(root, fname))

    engine_validators = {
        "jinja2": _validate_jinja2,
        "go": _validate_go,
        "ejs": _validate_ejs,
    }

    engine_key = ENGINE_ALIASES.get(str(engine or "").lower())
    if engine_key is None and os.path.isdir(templates_dir):
        # 没写 engine（或写错）时按 Gridea Pro 的规则推断，逐文件检查照常进行
        engine_key = _guess_engine_from_files(theme_dir)
        engine = engine_key
    validator = engine_validators.get(engine_key)

    files_with_issues = set()

    for fpath in template_files:
        if validator:
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    content = f.read()
                file_issues = validator(fpath, content, theme_dir)
                file_issues += _validate_seo_duplicates(fpath, content, theme_dir)
                all_issues.extend(file_issues)
                if file_issues:
                    files_with_issues.add(fpath)
            except Exception as e:
                rel = os.path.relpath(fpath, theme_dir)
                all_issues.append(Issue(ERROR, rel, None, f"读取文件失败: {e}"))
                files_with_issues.add(fpath)

    return engine, template_files, all_issues, files_with_issues


def print_report(theme_dir, engine, template_files, all_issues, files_with_issues):
    """Print the validation report."""
    theme_name = os.path.basename(os.path.abspath(theme_dir))
    engine_labels = {
        "jinja2": "Jinja2 (Pongo2)",
        "go": "Go Templates",
        "ejs": "EJS",
        None: "未检测到",
    }
    engine_label = engine_labels.get(engine, str(engine))

    error_count = sum(1 for i in all_issues if i.severity == ERROR)
    warn_count = sum(1 for i in all_issues if i.severity == WARN)
    pass_count = len(template_files) - len(files_with_issues)

    bold = _COLOURS["BOLD"]
    reset = _COLOURS["RESET"]
    dim = _COLOURS["DIM"]

    # Header
    print(f"""
{bold}{'=' * 55}{reset}
{bold}  Gridea Theme Validator — 验证报告{reset}
{bold}{'=' * 55}{reset}
  引擎: {engine_label}
  主题: {theme_name}
  文件: {len(template_files)} 个模板
{bold}{'=' * 55}{reset}""")

    # Group issues by file
    if all_issues:
        issues_by_file = defaultdict(list)
        for issue in all_issues:
            issues_by_file[issue.filepath].append(issue)

        for filepath in sorted(issues_by_file.keys()):
            file_issues = issues_by_file[filepath]
            print(f"\n  {dim}── {filepath} ──{reset}")
            for issue in file_issues:
                print(str(issue))

    # Print passed files
    if pass_count > 0:
        passed_files = [
            os.path.relpath(f, os.path.abspath(theme_dir))
            for f in template_files
            if f not in files_with_issues
        ]
        if passed_files:
            print(f"\n  {dim}── 通过的文件 ──{reset}")
            for pf in sorted(passed_files):
                print(f"  {_SYMBOLS[PASS]} {_COLOURS[PASS]}PASS{reset}: {pf}")

    # Summary
    err_colour = _COLOURS[ERROR] if error_count > 0 else _COLOURS[PASS]
    warn_colour = _COLOURS[WARN] if warn_count > 0 else _COLOURS[PASS]
    pass_colour = _COLOURS[PASS]

    print(f"""
{bold}{'=' * 55}{reset}
  {err_colour}{_SYMBOLS[ERROR]} 错误: {error_count}{reset}
  {warn_colour}{_SYMBOLS[WARN]}警告: {warn_count}{reset}
  {pass_colour}{_SYMBOLS[PASS]} 通过: {pass_count}{reset}
{bold}{'=' * 55}{reset}""")

    if error_count == 0 and warn_count == 0:
        print(f"\n  {_COLOURS[PASS]}🎉 主题验证全部通过！{reset}\n")
    elif error_count == 0:
        print(f"\n  {_COLOURS[WARN]}⚠️  主题有 {warn_count} 个警告，建议修复后再发布。{reset}\n")
    else:
        print(f"\n  {_COLOURS[ERROR]}❌ 主题有 {error_count} 个错误，请修复后重新验证。{reset}\n")

    return error_count


def main():
    parser = argparse.ArgumentParser(
        description="Gridea Pro 主题语法验证器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            验证规则包括:
              - config.json 格式与必要字段
              - 模板文件是否完整
              - 引擎专属语法检查 (Jinja2/Go/EJS)
              - Include/Extends 文件存在性
              - 块语句配对检查

            示例:
              python validate_syntax.py ./themes/my-blog
        """),
    )
    parser.add_argument(
        "theme_dir",
        help="主题目录路径",
    )

    args = parser.parse_args()

    engine, template_files, all_issues, files_with_issues = validate_theme(args.theme_dir)
    error_count = print_report(args.theme_dir, engine, template_files, all_issues, files_with_issues)

    sys.exit(1 if error_count > 0 else 0)


if __name__ == "__main__":
    main()
