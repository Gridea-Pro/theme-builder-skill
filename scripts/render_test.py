#!/usr/bin/env python3
"""
Gridea Pro 主题渲染测试

用法:
  python render_test.py <theme-dir> [--mock-data ./mock-data.json] [--output-dir ./test-output]
                                    [--gridea-pro /path/to/gridea-pro]

示例:
  python render_test.py ./themes/my-blog
  python render_test.py ./themes/my-blog --output-dir ./test-output
  python render_test.py ./themes/my-blog --gridea-pro ~/src/gridea-pro   # 用真实引擎渲染（推荐）

两种模式:
  - 默认：Jinja2 主题用 Python Jinja2 模拟渲染；Go / EJS 主题只做结构检查。
  - --gridea-pro：调用 Gridea Pro 源码里的真实模板渲染器（需要本机装有 Go），
    三种引擎都完整渲染模板。只测模板渲染，不走引擎的 HTML 后处理，
    所以 SEO 注入、pages/ 的 description 接管不在测试范围内。
    运行时会在 <源码>/backend/cmd/ 下临时建一个目录，结束后删除。
    这个模式还会检查文章页的上一篇 / 下一篇链接有没有输出。

依赖:
  pip install jinja2（默认模式）；Go 1.26+ 和 Gridea Pro 源码（--gridea-pro 模式）
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Colour / symbol helpers
# ---------------------------------------------------------------------------

_IS_TTY = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

_C = {
    "R": "\033[91m" if _IS_TTY else "",  # red
    "G": "\033[92m" if _IS_TTY else "",  # green
    "Y": "\033[93m" if _IS_TTY else "",  # yellow
    "B": "\033[94m" if _IS_TTY else "",  # blue
    "M": "\033[95m" if _IS_TTY else "",  # magenta
    "BOLD": "\033[1m" if _IS_TTY else "",
    "DIM": "\033[2m" if _IS_TTY else "",
    "0": "\033[0m" if _IS_TTY else "",  # reset
}


# ---------------------------------------------------------------------------
# Mock data loading
# ---------------------------------------------------------------------------

DEFAULT_MOCK_PATHS = [
    "assets/mock-data.json",
    "../assets/mock-data.json",
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLED_MOCK_PATH = os.path.join(os.path.dirname(SCRIPT_DIR), "assets", "mock-data.json")


def load_mock_data(mock_data_path, theme_dir):
    """Load mock data from file. Try several fallback locations."""
    candidates = []
    if mock_data_path:
        candidates.append(os.path.abspath(mock_data_path))
    for rel in DEFAULT_MOCK_PATHS:
        candidates.append(os.path.join(theme_dir, rel))
    candidates.append(BUNDLED_MOCK_PATH)

    for path in candidates:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                print(f"  {_C['G']}✅{_C['0']} 加载 mock 数据: {path}")
                return data, path
            except json.JSONDecodeError as e:
                print(f"  {_C['R']}❌{_C['0']} mock 数据 JSON 解析失败 ({path}): {e}")
                sys.exit(1)

    print(f"  {_C['R']}❌{_C['0']} 未找到 mock 数据文件。请使用 --mock-data 参数指定路径。")
    print(f"     已搜索路径: {', '.join(candidates)}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Engine detection
# ---------------------------------------------------------------------------

def guess_engine_from_files(theme_dir):
    """按 render/factory.go 的规则，从 templates/ 根目录的文件猜引擎。

    .html 的嗅探和引擎一样：只看每个文件前 8KB，匹配 {%[-\\s]*[A-Za-z_]。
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


def detect_engine(theme_dir):
    """Read config.json and return engine type."""
    config_path = os.path.join(theme_dir, "config.json")
    if not os.path.isfile(config_path):
        print(f"  {_C['R']}❌{_C['0']} config.json 不存在: {config_path}")
        sys.exit(1)
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"  {_C['R']}❌{_C['0']} config.json 解析失败: {e}")
        sys.exit(1)

    raw = str(config.get("engine") or config.get("templateEngine") or "").strip().lower()
    aliases = {"go": "go", "gotemplate": "go", "gotemplates": "go", "ejs": "ejs",
               "jinja2": "jinja2", "jinja": "jinja2", "j2": "jinja2"}
    if not raw:
        engine = guess_engine_from_files(theme_dir)
        print(f"  {_C['Y']}⚠️{_C['0']}  config.json 没有写 engine，按模板文件推断为 {engine}（和 Gridea Pro 的规则一致）。建议显式写上 engine")
        return engine
    engine = aliases.get(raw)
    if engine is None:
        engine = guess_engine_from_files(theme_dir)
        print(f"  {_C['Y']}⚠️{_C['0']}  config.json 中 engine 值无效: '{raw}'（应为 jinja2 / go / ejs）。"
              f"Gridea Pro 会忽略它、按模板文件推断，这里同样推断为 {engine}；validate_syntax.py 会把它报为错误")
    return engine


# ---------------------------------------------------------------------------
# Utility: collect template files
# ---------------------------------------------------------------------------

def collect_templates(theme_dir):
    """Return a dict of {relative_name: absolute_path} for all template files."""
    templates_dir = os.path.join(theme_dir, "templates")
    result = {}
    if not os.path.isdir(templates_dir):
        return result
    for root, _dirs, files in os.walk(templates_dir):
        for fname in sorted(files):
            if fname.endswith((".html", ".ejs", ".gohtml", ".jinja2", ".j2")):
                fpath = os.path.join(root, fname)
                rel = os.path.relpath(fpath, templates_dir)
                result[rel] = fpath
    return result


# ---------------------------------------------------------------------------
# Pongo2-to-Jinja2 syntax converter
# ---------------------------------------------------------------------------

def pongo2_to_jinja2(content):
    """
    Convert Pongo2-specific syntax to Python Jinja2 syntax.

    Key differences:
    - Pongo2: |filter:"arg"  →  Jinja2: |filter("arg")
    - Pongo2: |date:"2006-01-02"  →  Jinja2: |date("2006-01-02")
    """
    # Convert filter:arg to filter(arg) inside {{ }} and {% %} tags
    def convert_filters(match):
        inner = match.group(1)
        tag_open = match.group(0)[:2]
        tag_close = match.group(0)[-2:]

        # Pattern: |filtername:"value" or |filtername:'value'
        def replace_filter(m):
            filter_name = m.group(1)
            quote_char = m.group(2)
            arg_value = m.group(3)
            return f"|{filter_name}({quote_char}{arg_value}{quote_char})"

        converted = re.sub(
            r'\|\s*(\w+)\s*:\s*(["\'])([^"\']*)\2',
            replace_filter,
            inner,
        )

        # 处理未加引号的数字参数： |filter:123 → |filter(123)
        def replace_numeric_filter(m):
            return f"|{m.group(1)}({m.group(2)})"

        converted = re.sub(
            r'\|\s*(\w+)\s*:\s*(-?\d+(?:\.\d+)?)(?=\s|\||$|\})',
            replace_numeric_filter,
            converted,
        )
        return f"{tag_open}{converted}{tag_close}"

    # Process {{ }} tags
    content = re.sub(r"\{\{(.*?)\}\}", convert_filters, content, flags=re.DOTALL)
    # Process {% %} tags
    content = re.sub(r"\{%(.*?)%\}", convert_filters, content, flags=re.DOTALL)

    # Pongo2 的 {% ifchanged %} / {% endifchanged %} 是 Django 标签，Python Jinja2 不支持。
    # 替换为 {% if true %} / {% endif %}，让测试能渲染通过（视觉上每次迭代都会输出，但渲染不报错）
    content = re.sub(r"\{%\s*ifchanged\b.*?%\}", "{% if true %}", content)
    content = re.sub(r"\{%\s*endifchanged\s*%\}", "{% endif %}", content)

    # Pongo2（Django 风格）的 {% for %}…{% empty %} 对应 Jinja2 的 {% for %}…{% else %}
    content = re.sub(r"\{%(-?)\s*empty\s*(-?)%\}", r"{%\1 else \2%}", content)

    return content


# ---------------------------------------------------------------------------
# Build Jinja2 context from mock data
# ---------------------------------------------------------------------------

def _parse_now(raw):
    """now 在真实引擎中是 time.Time；mock 中把 ISO 字符串转成 datetime 以保持同构。"""
    import datetime as _dt
    if isinstance(raw, str):
        try:
            return _dt.datetime.fromisoformat(raw)
        except ValueError:
            return _dt.datetime(2026, 2, 28, 15, 30)
    return raw


def _visible(posts):
    return [p for p in posts if not p.get("hideInList")]


def _archives(posts):
    """按年份分组，键为大写 Year / Posts（ArchiveYearView 没有 json tag，JSON 化后保留 Go 字段名）。"""
    groups, order = {}, []
    for p in posts:
        y = str(p.get("date", ""))[:4] or "0000"
        if y not in groups:
            groups[y] = []
            order.append(y)
        groups[y].append(p)
    return [{"Year": int(y) if y.isdigit() else y, "Posts": groups[y]} for y in sorted(order, reverse=True)]


def build_context(mock_data, template_name):
    """
    复刻 Gridea Pro jinja2_renderer.buildContext（backend/internal/render/jinja2_renderer.go）。

    mock 数据是 TemplateData 的 JSON（themeConfig / site / posts / ...），这里按引擎的规则组装：
    - theme_config = 内置站点字段 + site.customConfig（同名时内置字段优先）
    - site / config = {customConfig, utils} + theme_config 的键（同名不覆盖）+ posts/tags/categories/menus 别名
    - links = site.customConfig.links；now 是 time.Time（这里是 datetime）
    - Jinja2 上下文里没有 siteTitle
    """
    theme_config = dict(mock_data.get("themeConfig", {}))
    site_src = mock_data.get("site", {}) or {}
    custom = dict(site_src.get("customConfig", {}) or {})
    for k, v in custom.items():
        theme_config.setdefault(k, v)

    site = {"customConfig": custom, "utils": dict(site_src.get("utils", {}) or {})}
    for k, v in theme_config.items():
        site.setdefault(k, v)

    posts = list(mock_data.get("posts", []))
    tag = mock_data.get("tag", {}) or {}
    category = mock_data.get("category", {}) or {}

    ctx = {
        "site": site,
        "config": site,
        "theme_config": theme_config,
        "post": {},
        "posts": posts,
        "tags": mock_data.get("tags", []),
        "categories": mock_data.get("categories", []),
        "menus": mock_data.get("menus", []),
        "memos": mock_data.get("memos", []),
        "archives": [],
        "theme_pages": mock_data.get("themePages", []),
        "links": custom.get("links", []),
        "pagination": mock_data.get("pagination", {}),
        "commentSetting": mock_data.get("commentSetting", {}),
        "current_tag": tag, "tag": tag, "currentTag": tag,
        "category": category, "current_category": category, "currentCategory": category,
        "now": _parse_now(mock_data.get("now", "2026-02-28T15:30:00+08:00")),
    }
    site["posts"] = ctx["posts"]
    site["tags"] = ctx["tags"]
    site["categories"] = ctx["categories"]
    site["menus"] = ctx["menus"]

    basename = os.path.splitext(template_name.replace(os.sep, "/"))[0]

    if basename == "post":
        ctx["post"] = posts[0] if posts else {
            "title": "测试文章", "content": "<p>测试内容</p>", "date": "2026-01-01T00:00:00+08:00",
            "dateFormat": "2026年01月01日", "link": "/post/test/", "tags": [], "categories": [],
            "feature": "", "isTop": False, "hideInList": False, "fileName": "test",
            "stats": {"words": 0, "minutes": 1, "text": "1 分钟阅读"}, "relatedPosts": [],
        }
    elif basename in ("index", "blog"):
        ctx["posts"] = _visible(posts)
    elif basename == "archives":
        ctx["posts"] = _visible(posts)
        ctx["archives"] = _archives(ctx["posts"])
    elif basename == "tag":
        ctx["posts"] = [p for p in _visible(posts)
                        if any(t.get("slug") == tag.get("slug") or t.get("name") == tag.get("name")
                               for t in p.get("tags", []))]
    elif basename == "category":
        ctx["posts"] = [p for p in _visible(posts)
                        if any(c.get("slug") == category.get("slug") for c in p.get("categories", []))]

    return ctx


# ---------------------------------------------------------------------------
# Jinja2 renderer
# ---------------------------------------------------------------------------

def render_jinja2(theme_dir, templates, mock_data, output_dir):
    """Render Jinja2 (Pongo2) templates using Python Jinja2."""
    try:
        import jinja2
    except ImportError:
        print(f"\n  {_C['Y']}⚠️{_C['0']}  jinja2 未安装，正在安装...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "jinja2", "--break-system-packages", "-q"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        import jinja2

    templates_dir = os.path.join(theme_dir, "templates")

    # Pre-process all templates: convert Pongo2 syntax to Jinja2
    converted_dir = os.path.join(output_dir, "_converted_templates")
    os.makedirs(converted_dir, exist_ok=True)

    for rel_name, abs_path in templates.items():
        with open(abs_path, "r", encoding="utf-8") as f:
            content = f.read()

        converted = pongo2_to_jinja2(content)

        dest = os.path.join(converted_dir, rel_name)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(converted)

    # Set up Jinja2 environment
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(converted_dir),
        autoescape=False,
        undefined=jinja2.Undefined,
    )

    # Add custom filters that Pongo2 supports
    try:
        from markupsafe import Markup
    except ImportError:
        try:
            Markup = jinja2.Markup
        except AttributeError:
            Markup = str  # Fallback: treat as plain string

    def _strict_date(value, fmt=""):
        # 模拟 Pongo2 行为：date filter 只接受 time.Time。
        # Jinja2 渲染上下文中 post.date / updatedAt / createdAt 均为 RFC3339 字符串，
        # 对它们用 |date: 在真实引擎中会报错并使整页降级 —— mock 同样在此报错以提前暴露。
        import datetime as _dt
        if isinstance(value, (_dt.datetime, _dt.date)):
            # Go layout → strftime 的最小映射（覆盖常用场景）
            f = fmt or "2006-01-02"
            for go, py in (("2006", "%Y"), ("01", "%m"), ("02", "%d"),
                           ("15", "%H"), ("04", "%M"), ("05", "%S")):
                f = f.replace(go, py)
            return value.strftime(f)
        raise jinja2.exceptions.TemplateRuntimeError(
            "date filter 只接受 time.Time（如全局变量 now）。post.date / updatedAt / createdAt "
            "在 Jinja2 上下文中是 RFC3339 字符串 —— 展示请用 post.dateFormat 或 |relative，"
            "datetime 属性直接输出 {{ post.date }}"
        )
    env.filters["date"] = _strict_date
    env.filters["default"] = lambda value, default_val="": value if value else default_val
    env.filters["safe"] = lambda value: Markup(value) if value else ""
    env.filters["length"] = lambda value: len(value) if value else 0
    env.filters["truncate"] = lambda value, length=255: str(value)[:length] if value else ""

    # Gridea Pro 自定义 filter —— 测试桩，仅保证模板渲染通过
    def _stub_excerpt(value, length="140"):
        s = re.sub(r"<[^>]+>", "", str(value or ""))
        n = int(str(length) or "140")
        return s[:n]

    def _stub_word_count(value):
        s = re.sub(r"<[^>]+>", "", str(value or ""))
        return len(s)

    def _stub_reading_time(value):
        return max(1, _stub_word_count(value) // 400)

    def _stub_strip_html(value):
        return re.sub(r"<[^>]+>", "", str(value or ""))

    def _stub_relative(value):
        return str(value or "")

    def _stub_to_json(value):
        return json.dumps(value, ensure_ascii=False)

    def _stub_group_by(value, key="year"):
        from types import SimpleNamespace
        groups = {}
        order = []
        for item in (value or []):
            if key == "year":
                date = str(item.get("date", ""))
                k = date[:4] if len(date) >= 4 else ""
            else:
                k = str(item.get(key, ""))
            if k not in groups:
                groups[k] = []
                order.append(k)
            groups[k].append(item)
        return [SimpleNamespace(key=k, items=groups[k]) for k in order]

    env.filters["excerpt"] = _stub_excerpt
    env.filters["word_count"] = _stub_word_count
    env.filters["reading_time"] = _stub_reading_time
    env.filters["strip_html"] = _stub_strip_html
    env.filters["relative"] = _stub_relative
    env.filters["timeago"] = _stub_relative
    env.filters["to_json"] = _stub_to_json
    env.filters["group_by"] = _stub_group_by
    def _stub_to_int(value):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return 0
    env.filters["to_int"] = _stub_to_int
    env.filters["striptags"] = _stub_strip_html
    env.filters["urlencode"] = lambda v: str(v or "")
    env.filters["truncatechars"] = lambda v, n="140": str(v or "")[:int(str(n) or "140")]
    env.filters["split"] = lambda v, sep=",": str(v or "").split(sep)
    env.filters["join"] = lambda v, sep=",": sep.join(str(x) for x in (v or []))
    env.filters["first"] = lambda v: (v[0] if v else "")
    env.filters["last"] = lambda v: (v[-1] if v else "")
    env.filters["upper"] = lambda v: str(v or "").upper()
    env.filters["lower"] = lambda v: str(v or "").lower()

    results = {}
    # 只渲染引擎会调用的页面模板（组件和布局文件由页面引用）
    renderable = {k: v for k, v in templates.items() if _is_page_template(k)}

    for rel_name in sorted(renderable.keys()):
        result = {"status": None, "error": None, "output_file": None, "warnings": []}
        try:
            template = env.get_template(rel_name)
            ctx = build_context(mock_data, rel_name)
            html = template.render(**ctx)

            # Save output
            out_file = os.path.join(output_dir, rel_name)
            os.makedirs(os.path.dirname(out_file), exist_ok=True)
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(html)
            result["output_file"] = out_file

            # Validate output
            warnings = check_rendered_html(html, rel_name)
            result["warnings"] = warnings
            result["status"] = "PASS" if not warnings else "WARN"

        except jinja2.TemplateSyntaxError as e:
            result["status"] = "FAIL"
            result["error"] = f"模板语法错误 (行 {e.lineno}): {e.message}"
        except jinja2.UndefinedError as e:
            result["status"] = "FAIL"
            result["error"] = f"未定义变量: {e.message}"
        except Exception as e:
            result["status"] = "FAIL"
            result["error"] = f"渲染异常: {type(e).__name__}: {e}"

        results[rel_name] = result

    # Clean up converted templates
    shutil.rmtree(converted_dir, ignore_errors=True)

    return results


# ---------------------------------------------------------------------------
# Go Templates renderer (best-effort)
# ---------------------------------------------------------------------------

def render_go(theme_dir, templates, mock_data, output_dir):
    """Attempt to render Go templates. Falls back to structural checks."""
    results = {}
    renderable = {k: v for k, v in templates.items() if _is_page_template(k)}
    print(f"  {_C['Y']}⚠️{_C['0']}  Go 主题只做结构检查；要完整渲染请加 --gridea-pro <Gridea Pro 源码目录>")

    # Check if Go is available
    go_available = False
    try:
        subprocess.run(["go", "version"], capture_output=True, timeout=5)
        go_available = True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        go_available = False

    if not go_available:
        print(f"  {_C['Y']}⚠️{_C['0']}  Go 未安装，将执行结构性检查 (非完整渲染)")

    for rel_name, abs_path in sorted(renderable.items()):
        result = {"status": None, "error": None, "output_file": None, "warnings": []}
        try:
            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()

            warnings = []

            # Structural checks
            open_count = len(re.findall(r"\{\{", content))
            close_count = len(re.findall(r"\}\}", content))
            if open_count != close_count:
                result["status"] = "FAIL"
                result["error"] = f"{{ }} 括号不配对: {{ {open_count} 次, }} {close_count} 次"
                results[rel_name] = result
                continue

            # Block pairing
            openers = sum(
                len(re.findall(r"\{\{[-\s]*" + kw + r"\b", content))
                for kw in ["range", "if", "with", "define", "block"]
            )
            ends = len(re.findall(r"\{\{[-\s]*end\b", content))
            if openers != ends:
                warnings.append(f"块语句可能不配对: 打开 {openers} 次, end {ends} 次")

            # Save the original as "output" (not truly rendered)
            out_file = os.path.join(output_dir, rel_name)
            os.makedirs(os.path.dirname(out_file), exist_ok=True)
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(f"<!-- Go 模板结构检查通过 (未执行完整渲染) -->\n{content}")
            result["output_file"] = out_file

            result["warnings"] = warnings
            result["status"] = "WARN" if warnings else "PASS"

        except Exception as e:
            result["status"] = "FAIL"
            result["error"] = f"检查异常: {type(e).__name__}: {e}"

        results[rel_name] = result

    return results


# ---------------------------------------------------------------------------
# EJS renderer (best-effort)
# ---------------------------------------------------------------------------

def render_ejs(theme_dir, templates, mock_data, output_dir):
    """Attempt to render EJS templates via Node.js. Falls back to structural checks."""
    results = {}
    renderable = {k: v for k, v in templates.items() if _is_page_template(k)}
    print(f"  {_C['Y']}⚠️{_C['0']}  EJS 主题只做结构检查；要完整渲染请加 --gridea-pro <Gridea Pro 源码目录>")

    # Check if Node.js and ejs are available
    node_available = False
    ejs_available = False
    try:
        subprocess.run(["node", "--version"], capture_output=True, timeout=5)
        node_available = True
        # Check if ejs module is available
        check = subprocess.run(
            ["node", "-e", "require('ejs')"],
            capture_output=True, timeout=5,
        )
        ejs_available = check.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    if not node_available:
        print(f"  {_C['Y']}⚠️{_C['0']}  Node.js 未安装，将执行结构性检查 (非完整渲染)")
    elif not ejs_available:
        print(f"  {_C['Y']}⚠️{_C['0']}  EJS npm 包未安装，将执行结构性检查")
        print(f"     安装命令: npm install -g ejs")

    for rel_name, abs_path in sorted(renderable.items()):
        result = {"status": None, "error": None, "output_file": None, "warnings": []}
        try:
            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()

            warnings = []

            # Structural checks
            open_count = len(re.findall(r"<%", content))
            close_count = len(re.findall(r"%>", content))
            if open_count != close_count:
                result["status"] = "FAIL"
                result["error"] = f"<% %> 标签不配对: <% {open_count} 次, %> {close_count} 次"
                results[rel_name] = result
                continue

            # Brace pairing in scriptlets
            brace_opens = 0
            brace_closes = 0
            for m in re.finditer(r"<%([-=#]?)(.*?)(-?)%>", content, re.DOTALL):
                prefix = m.group(1)
                if prefix == "" or prefix == "-":
                    inner = m.group(2)
                    brace_opens += inner.count("{")
                    brace_closes += inner.count("}")
            if brace_opens != brace_closes:
                warnings.append(f"脚本块花括号可能不配对: {{ {brace_opens} 次, }} {brace_closes} 次")

            # Save original as output
            out_file = os.path.join(output_dir, rel_name)
            os.makedirs(os.path.dirname(out_file), exist_ok=True)
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(f"<!-- EJS 模板结构检查通过 (未执行完整渲染) -->\n{content}")
            result["output_file"] = out_file

            result["warnings"] = warnings
            result["status"] = "WARN" if warnings else "PASS"

        except Exception as e:
            result["status"] = "FAIL"
            result["error"] = f"检查异常: {type(e).__name__}: {e}"

        results[rel_name] = result

    return results


# 引擎会调用的页面模板名（backend/internal/engine/page_renderer.go 和 theme_pages.go）
ENGINE_PAGES = {"index", "blog", "post", "archives", "tags", "tag", "categories",
                "category", "links", "memos", "404"}


def _is_page_template(rel_name):
    name = os.path.splitext(rel_name.replace(os.sep, "/"))[0]
    return name in ENGINE_PAGES or name.startswith("pages/")


# ---------------------------------------------------------------------------
# Real engine renderer (--gridea-pro)
# ---------------------------------------------------------------------------

HARNESS_TEMPLATE = os.path.join(SCRIPT_DIR, "engine_harness.go.tmpl")


def check_post_nav(results, mock_data):
    """文章页用的是第一篇文章：它的上一篇 / 下一篇链接应该出现在输出里。

    只看报错拦不住“导航整块消失”这类静默错误（比如 Go 里用 or 判断 nil 指针）。
    局限：只查链接有没有出现在页面里。同一个链接在页面别处也出现时（侧栏的最新文章、
    推荐阅读等），导航没输出也查不出来；Gridea Pro 自带的 amore-jinja2 就是上一篇链接
    在别处出现、只报出了下一篇。看到一条警告时，另一条也要人工确认。
    """
    item = results.get("post")
    posts = (mock_data or {}).get("posts") or []
    if not item or item["status"] == "FAIL" or not posts or not item.get("output_file"):
        return
    with open(item["output_file"], "r", encoding="utf-8") as f:
        html = f.read()
    for key, label in (("prevPost", "上一篇"), ("nextPost", "下一篇")):
        link = (posts[0].get(key) or {}).get("link")
        # 内置 mock 里第一篇的推荐阅读不含它的上一篇 / 下一篇，链接没出现就是导航没输出
        if link and link not in html:
            item["warnings"].append(f"文章页没有输出{label}链接 {link}（检查上下篇导航的判断条件）")
            item["status"] = "WARN"


def render_with_engine(theme_dir, mock_path, output_dir, gridea_pro_dir):
    """把 engine_harness.go.tmpl 临时放进 Gridea Pro 源码，用真实渲染器渲染全部页面。"""
    gridea_pro_dir = os.path.abspath(os.path.expanduser(gridea_pro_dir))
    if not os.path.isfile(os.path.join(gridea_pro_dir, "go.mod")) or \
            not os.path.isdir(os.path.join(gridea_pro_dir, "backend", "internal", "render")):
        print(f"  {_C['R']}❌{_C['0']} {gridea_pro_dir} 不是 Gridea Pro 源码目录（找不到 go.mod 或 backend/internal/render）")
        sys.exit(1)
    if shutil.which("go") is None:
        print(f"  {_C['R']}❌{_C['0']} 没有找到 go 命令，--gridea-pro 模式需要安装 Go")
        sys.exit(1)

    harness_dir = os.path.join(gridea_pro_dir, "backend", "cmd", f"themetest{os.getpid()}")
    os.makedirs(harness_dir, exist_ok=False)
    try:
        shutil.copyfile(HARNESS_TEMPLATE, os.path.join(harness_dir, "main.go"))
        rel_pkg = "./" + os.path.relpath(harness_dir, gridea_pro_dir).replace(os.sep, "/")
        proc = subprocess.run(
            ["go", "run", rel_pkg, theme_dir, os.path.abspath(mock_path), os.path.abspath(output_dir)],
            cwd=gridea_pro_dir, capture_output=True, text=True, timeout=900,
        )
    except subprocess.TimeoutExpired:
        print(f"  {_C['R']}❌{_C['0']} 真实引擎渲染超过 15 分钟没有结束，已停止。第一次运行要编译 Gridea Pro，可以先在源码目录跑一次 go build ./... 再试")
        sys.exit(1)
    finally:
        shutil.rmtree(harness_dir, ignore_errors=True)

    if proc.returncode != 0:
        print(f"  {_C['R']}❌{_C['0']} 真实引擎渲染程序运行失败:\n{proc.stderr.strip()}")
        sys.exit(1)
    for line in proc.stderr.splitlines():
        if line.startswith("engine:"):
            print(f"  {_C['G']}✅{_C['0']} Gridea Pro 识别的引擎: {line.split(':', 1)[1].strip()}")

    results = {}
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        item = json.loads(line)
        result = {"status": None, "error": None, "output_file": item.get("output"), "warnings": []}
        if not item.get("ok"):
            result["status"] = "FAIL"
            result["error"] = item.get("error", "未知错误")
        else:
            with open(item["output"], "r", encoding="utf-8") as f:
                html = f.read()
            result["warnings"] = check_rendered_html(html, item["page"] + ".html")
            if "EJS Error" in html:
                result["warnings"].append("输出中包含 EJS Error")
            result["status"] = "WARN" if result["warnings"] else "PASS"
        results[item["page"]] = result
    if not results:
        print(f"  {_C['R']}❌{_C['0']} 引擎没有渲染出任何页面：请确认页面模板的文件名和扩展名（EJS 必须是 .ejs）")
        sys.exit(1)
    return results


# ---------------------------------------------------------------------------
# Output HTML checker
# ---------------------------------------------------------------------------

def check_rendered_html(html, template_name):
    """Check rendered HTML for common issues. Returns list of warning strings."""
    warnings = []

    # Skip checks for partials and non-full-page templates
    if _is_page_template(template_name):
        # Check for basic HTML structure
        if "<html" not in html.lower():
            warnings.append("输出缺少 <html> 标签")
        if "<head" not in html.lower():
            warnings.append("输出缺少 <head> 标签")
        if "<body" not in html.lower():
            warnings.append("输出缺少 <body> 标签")

    # Check for residual template tags
    residual_jinja = re.findall(r"\{[{%].*?[%}]\}", html)
    if residual_jinja:
        # Filter out false positives from JavaScript objects in the output
        real_residuals = [r for r in residual_jinja if not r.startswith("{{") or "|" in r or "%" in r]
        if real_residuals:
            warnings.append(f"输出中可能存在未渲染的模板标签 ({len(real_residuals)} 处)")

    # Check for common error strings
    error_patterns = [
        r"TemplateSyntaxError",
        r"UndefinedError",
        r"Traceback \(most recent",
        r"<no value>",
    ]
    for pattern in error_patterns:
        if re.search(pattern, html):
            warnings.append(f"输出中包含错误信息: 匹配 '{pattern}'")

    return warnings


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def print_report(engine, results, output_dir):
    """Print the rendering test report."""
    engine_labels = {"jinja2": "Jinja2 (Pongo2)", "go": "Go Templates", "ejs": "EJS"}
    label = engine_labels.get(engine, engine)

    fail_count = sum(1 for r in results.values() if r["status"] == "FAIL")
    warn_count = sum(1 for r in results.values() if r["status"] == "WARN")
    pass_count = sum(1 for r in results.values() if r["status"] == "PASS")

    bold = _C["BOLD"]
    reset = _C["0"]
    dim = _C["DIM"]

    print(f"""
{bold}{'=' * 55}{reset}
{bold}  Gridea Theme Render Test — 渲染测试报告{reset}
{bold}{'=' * 55}{reset}
  引擎: {label}
  模板: {len(results)} 个
  输出: {os.path.abspath(output_dir)}
{bold}{'=' * 55}{reset}
""")

    for rel_name in sorted(results.keys()):
        r = results[rel_name]
        if r["status"] == "FAIL":
            sym = f"{_C['R']}❌ FAIL{reset}"
            print(f"  {sym}: {rel_name}")
            print(f"         {_C['R']}{r['error']}{reset}")
        elif r["status"] == "WARN":
            sym = f"{_C['Y']}⚠️  WARN{reset}"
            print(f"  {sym}: {rel_name}")
            for w in r["warnings"]:
                print(f"         {_C['Y']}{w}{reset}")
        else:
            sym = f"{_C['G']}✅ PASS{reset}"
            print(f"  {sym}: {rel_name}")

    err_c = _C["R"] if fail_count > 0 else _C["G"]
    warn_c = _C["Y"] if warn_count > 0 else _C["G"]

    print(f"""
{bold}{'=' * 55}{reset}
  {err_c}❌ 失败: {fail_count}{reset}
  {warn_c}⚠️  警告: {warn_count}{reset}
  {_C['G']}✅ 通过: {pass_count}{reset}
{bold}{'=' * 55}{reset}""")

    if fail_count == 0:
        print(f"\n  {_C['G']}🎉 所有模板渲染测试通过！{reset}")
    else:
        print(f"\n  {_C['R']}❌ {fail_count} 个模板渲染失败，请检查错误信息。{reset}")

    if any(r["output_file"] for r in results.values()):
        print(f"\n  渲染输出已保存至: {os.path.abspath(output_dir)}/")

    print()
    return fail_count


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Gridea Pro 主题渲染测试",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            渲染测试流程:
              1. 加载 mock 数据 (JSON)
              2. 检测模板引擎类型
              3. 对每个模板执行渲染 (或结构性检查)
              4. 检查输出 HTML 的完整性
              5. 保存渲染结果到输出目录

            --gridea-pro 模式:
              把 scripts/engine_harness.go.tmpl 临时放进 Gridea Pro 源码的 backend/cmd/，
              用 go run 调用真实渲染器，跑完即删除。三种引擎都完整渲染。

            Jinja2 引擎说明:
              使用 Python Jinja2 库渲染，自动将 Pongo2 语法 (冒号参数)
              转换为 Jinja2 语法 (括号参数)。部分 Pongo2 专属特性可能
              不完全兼容，请结合 validate_syntax.py 使用。

            示例:
              python render_test.py ./themes/my-blog
              python render_test.py ./themes/my-blog --mock-data ./custom-data.json
              python render_test.py ./themes/my-blog --output-dir ./test-output
              python render_test.py ./themes/my-blog --gridea-pro ~/src/gridea-pro
        """),
    )
    parser.add_argument(
        "theme_dir",
        help="主题目录路径",
    )
    parser.add_argument(
        "--mock-data",
        default=None,
        help="mock 数据 JSON 文件路径 (默认: 在主题目录和脚本目录中自动查找)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="渲染输出目录 (默认: <theme-dir>/test-output)",
    )
    parser.add_argument(
        "--gridea-pro",
        default=None,
        help="Gridea Pro 源码目录；指定后用真实模板渲染器渲染（需要 Go）。"
             "运行时会在 <源码>/backend/cmd/ 下临时建一个 themetest<进程号> 目录，结束后删除；"
             "进程被强行终止时可能残留，手动删掉即可",
    )

    args = parser.parse_args()

    theme_dir = os.path.abspath(args.theme_dir)
    if not os.path.isdir(theme_dir):
        print(f"❌ 错误: 目录 '{theme_dir}' 不存在。")
        sys.exit(1)

    output_dir = args.output_dir or os.path.join(theme_dir, "test-output")
    os.makedirs(output_dir, exist_ok=True)

    bold = _C["BOLD"]
    reset = _C["0"]

    print(f"\n{bold}Gridea Pro 主题渲染测试{reset}")
    print(f"{'─' * 40}")

    # Load mock data
    mock_data, mock_path = load_mock_data(args.mock_data, theme_dir)

    # Detect engine
    engine = detect_engine(theme_dir)
    engine_labels = {"jinja2": "Jinja2 (Pongo2)", "go": "Go Templates", "ejs": "EJS"}
    print(f"  {_C['G']}✅{_C['0']} 检测到引擎: {engine_labels[engine]}")

    # Collect templates
    templates = collect_templates(theme_dir)
    if not templates:
        print(f"  {_C['R']}❌{_C['0']} 未找到模板文件 ({os.path.join(theme_dir, 'templates')})")
        sys.exit(1)
    print(f"  {_C['G']}✅{_C['0']} 发现 {len(templates)} 个模板文件")
    print(f"{'─' * 40}\n")

    # Render
    renderers = {
        "jinja2": render_jinja2,
        "go": render_go,
        "ejs": render_ejs,
    }

    if args.gridea_pro:
        results = render_with_engine(theme_dir, mock_path, output_dir, args.gridea_pro)
        check_post_nav(results, mock_data)
    else:
        renderer = renderers[engine]
        results = renderer(theme_dir, templates, mock_data, output_dir)

    # Report
    fail_count = print_report(engine, results, output_dir)
    sys.exit(1 if fail_count > 0 else 0)


if __name__ == "__main__":
    main()
