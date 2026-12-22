---
name: gridea-theme-builder
description: >
  Gridea Pro 博客主题开发专家。支持 Jinja2 (Pongo2)、Go Templates、EJS 三种模板引擎。提供主题脚手架生成、语法验证、渲染测试、避坑指南和完整的模板变量参考。当用户要求创建 Gridea 主题、修改 Gridea 主题、修复主题渲染问题、学习 Gridea 主题开发、从 EJS/Hugo 迁移主题时触发。触发关键词：Gridea 主题、博客主题、theme 开发、模板语法、主题配置、theme config。
---

# Gridea Pro 主题开发专家

## 概述

本 Skill 将 AI Agent 变为 Gridea Pro 主题开发专家。Gridea Pro 是基于 Go + Wails + Vue 3 的桌面静态博客客户端，支持 Jinja2 (Pongo2)、Go Templates、EJS 三种模板引擎。本 Skill 覆盖主题脚手架生成、模板编写、语法验证、渲染测试的全流程，并内置三大引擎的避坑指南和完整变量参考，确保生成的主题能一次通过渲染。

## 工作流程

按以下 6 步执行主题开发任务：

### 第 1 步：确定模板引擎

阅读下方引擎选择表，根据用户场景选定引擎。若用户未明确指定，默认使用 Jinja2。

### 第 2 步：生成脚手架

运行 `scripts/scaffold_theme.py` 生成主题骨架目录和起始模板文件。

### 第 3 步：开发模板

在脚手架基础上修改模板文件。**必须先阅读 `references/template-variables.md`**，再阅读所选引擎的专属指南，然后开始编写模板代码。

修改主题配置时，先读 `references/theme-config-schema.md`。区分主题声明、用户已保存的值和模板实际读取的值。通过 MCP 更新列表前先读取当前主题的声明和完整列表，修改目标行后整组写回，回读核对其他行和字段。

### 第 4 步：语法验证

运行 `scripts/validate_syntax.py` 检查所有模板文件的语法错误、标签配对、变量名正确性和引擎特有陷阱。

### 第 5 步：渲染测试

运行 `scripts/render_test.py` 使用 mock 数据渲染全部页面，检查渲染错误和残留模板标签。

- 默认模式：Jinja2 用 Python Jinja2 模拟 Pongo2；Go / EJS 只做结构检查
- **`--gridea-pro <Gridea Pro 源码目录>`**：调用真实的模板渲染器，三种引擎都完整渲染（需要本机装有 Go）。Go 和 EJS 主题**必须**用这个模式验证；再加 `--mock-data assets/mock-data-empty.json` 跑一遍空站点

### 第 6 步：真实应用验证（强烈推荐）

mock 测试**不检查输出内容**（渲染成功 ≠ 内容正确：`not x == y` 恒 false、`group.year` 小写取空这类错误都是静默的）。若本机装有 Gridea Pro（数据目录 `~/Documents/Gridea Pro/`）：

1. 把主题复制到 `~/Documents/Gridea Pro/themes/<name>/`，切换站点主题并渲染（可用 gridea-pro MCP 的 `render_site`）
2. 检查 `output/` 内**无** `fallback-banner`（黄色降级视图 = `index` / `post` 模板渲染抛错），并确认归档、标签、分类等页面的输出文件都在（这些页面出错时引擎直接跳过、只给警告）
3. 抽查关键页面输出：列表非空、循环体有内容、条件块按预期出现

注意：Gridea Pro 对主题 config.json 有**进程级缓存**——安装后再修改 customConfig 声明，必须重启应用才生效（开发期绕法：把主题目录复制成新名字）。

## 引擎选择表

| 场景 | 推荐引擎 | 原因 |
|------|----------|------|
| 新主题开发（默认推荐） | Jinja2 | 语法直觉、跨语言通用、模板继承优雅 |
| 从 Hugo 迁移 | Go Templates | 语法相似，迁移成本低 |
| 从旧版 Gridea 迁移 | EJS → Jinja2 转换 | 旧版用 EJS，推荐趁机迁移到 Jinja2 |
| 开发者熟悉 Go | Go Templates | 与 Gridea Pro 后端语言一致 |

## 参考文件导航

### 必读（开发任何主题前）

| 文件 | 说明 |
|------|------|
| `references/template-variables.md` | 所有模板变量完整参考。**最重要的文件**——渲染出错 80% 因为变量名写错 |
| `references/theme-architecture.md` | 主题目录结构、引擎声明、页面模板与输出路径、`pages/` 独立页面、组件目录、渲染生命周期、静态资源路径 |
| `references/theme-config-schema.md` | config.json 配置声明规范，定义 GUI 设置面板的字段类型和格式，以及三种引擎读取配置的写法 |

### 引擎专属（选定引擎后阅读对应文件）

| 文件 | 说明 |
|------|------|
| `references/jinja2-guide.md` | Jinja2 (Pongo2) 完整指南，含 14 个 Pongo2 与标准 Jinja2 的致命差异 |
| `references/go-templates-guide.md` | Go Templates 完整指南，含作用域陷阱、nil panic 防护、`.ThemeConfig` 与 `.Site.CustomConfig` 的区别、真实可用的函数表、safeHTML/safeCSS 安全输出、从 Jinja2 迁移速查表 |
| `references/ejs-guide.md` | EJS 兼容指南（JSON 化的变量名、`.ejs` 扩展名、null 数组）+ EJS → Jinja2 逐行迁移对照表 |

### 按需阅读

| 文件 | 说明 |
|------|------|
| `references/css-patterns.md` | 博客 CSS 设计模式：中文排版、暗色模式、响应式布局、代码高亮 |
| `references/seo-and-meta.md` | SEO 与 GEO 的边界、Agent 搜索网址和 MCP 配置、主题 head |
| `references/quality-checklist.md` | 发布前质量检查清单 |

## 脚本使用说明

### scaffold_theme.py — 生成主题脚手架

```bash
python scripts/scaffold_theme.py <theme-name> --engine jinja2|go|ejs [--output-dir ./themes]
```

生成完整的主题目录：config.json（`engine` 字段）、引擎会调用的全部页面模板（index、blog、post、archives、tags、tag、categories、category、links、memos、404）、`pages/about` 独立页面、公共组件（Jinja2 在 `partials/`，Go / EJS 在 `includes/`）和示例 CSS。EJS 主题的模板扩展名是 `.ejs`。三种引擎的输出都用 Gridea Pro 真实渲染器测过。`assets/starters/` 是同一份输出的快照，可以直接参考。

示例：

```bash
python scripts/scaffold_theme.py my-blog --engine jinja2
python scripts/scaffold_theme.py hugo-migrated --engine go --output-dir ./custom-themes
```

### validate_syntax.py — 语法验证

```bash
python scripts/validate_syntax.py <theme-dir>
```

扫描主题目录下所有模板文件，执行以下检查：
- 模板标签配对（未闭合的 block/for/if 等）
- 变量名和引擎专属陷阱：Jinja2 的过滤器括号、`config.logo`、`commentSetting.platform`；Go 的 `.Config` / `.Now` / `.Links`、`.ThemeConfig.小写字段`、`formatDate now`、不存在的组件名；EJS 的 `config.` / `theme_config.` / 全局 `links` / `now`、include 路径
- config.json：`engine` 字段、customConfig 类型、arrayItems 子项类型、与内置字段同名的配置项
- 文件结构：必需页面、推荐页面、EJS 主题里的 `.html`、Go 主题的 `partials/`、`pages/` slug 与保留名、旧的 `friends.html` / 根目录 `about.html`
- 和引擎自动注入重复的 SEO 标签（description、Open Graph、Twitter Card、JSON-LD、canonical）

示例：

```bash
python scripts/validate_syntax.py ./themes/my-blog
```

### render_test.py — 渲染测试

```bash
python scripts/render_test.py <theme-dir> [--mock-data assets/mock-data.json] [--output-dir ./test-output] [--gridea-pro <源码目录>]
```

使用内置的 mock 数据（结构和 Gridea Pro 的 TemplateData 一致）渲染所有页面模板，检查：
- 渲染是否报错
- 输出中是否有残留的模板标签（`{{`、`{%`、`<%` 等）
- 完整页面是否有 `<!DOCTYPE>`、`<html>`、`<head>`、`<body>`

加 `--gridea-pro` 时，脚本把 `scripts/engine_harness.go.tmpl` 临时放进 Gridea Pro 源码的 `backend/cmd/` 下，用 `go run` 调用真实渲染器，跑完自动删除。

示例：

```bash
python scripts/render_test.py ./themes/my-blog
python scripts/render_test.py ./themes/my-blog --gridea-pro ~/src/gridea-pro
python scripts/render_test.py ./themes/my-blog --gridea-pro ~/src/gridea-pro --mock-data assets/mock-data-empty.json
```

## 关键规则

以下规则**必须严格遵守**，违反任一条都可能导致主题渲染失败：

### 通用规则

1. **开发前必读变量参考**——在编写任何模板代码之前，必须先阅读 `references/template-variables.md`
2. **开发前必读引擎指南**——在编写模板之前，必须先阅读所选引擎的专属指南
3. **禁止猜测变量名**——必须使用变量参考中的精确名称，不可凭记忆或推测。**三种引擎的变量路径不一样**：站点名在 Jinja2 是 `config.siteName`，Go 是 `.ThemeConfig.SiteName`，EJS 是 `themeConfig.siteName`
4. **区分内置设置和自定义配置**——Jinja2 里 `config` / `theme_config` 都能读到两者，推荐站点信息写 `config.xxx`、主题配置写 `theme_config.xxx`；Go 的自定义配置在 `.Site.CustomConfig`，EJS 在 `site.customConfig`
5. **config.json 用 `engine` 字段声明引擎**——值为 `jinja2` / `go` / `ejs`；旧写法 `templateEngine` 只是兼容，不写引擎时 Gridea Pro 靠文件猜测，容易猜错
6. **GEO 由站点管理**。先确认目标版本是否包含 [Gridea Pro #183](https://github.com/Gridea-Pro/gridea-pro/pull/183)。在「配置 → GEO」设置 llms.txt 和 Agent 搜索。不要用站点域名拼接搜索端点，优先使用引擎注入的声明。跨域入口、MCP 和验收见 [SEO 与 GEO](references/seo-and-meta.md#8-geo-与-agent-搜索)。

   **SEO 标签交给引擎**——description、canonical、Open Graph、Twitter Card、JSON-LD、统计代码由 Gridea Pro 按 SEO 设置自动注入，主题**不要**再写（`pages/` 独立页面的 description 例外，会被引擎接管）。head 里只放 charset、viewport、title、`/favicon.ico`、样式、RSS 链接

### Jinja2 (Pongo2) 专属规则

7. **过滤器参数用冒号不用括号**——正确：`{{ value|default:"fallback" }}`，错误：`{{ value|default("fallback") }}`
8. **post.date 是 RFC3339 字符串，禁用 `|date:` 过滤器**——Jinja2 上下文经 JSON 序列化，`post.date` / `updatedAt` / `createdAt` 都是字符串，接 `|date:` 会报错**整页降级**。展示用 `post.dateFormat`，相对时间用 `|relative`，`datetime` 属性直接输出；只有 `now` 是真 time.Time 可用 `|date:`
9. **include 路径始终相对于 templates/ 根目录**——正确：`{% include "partials/header.html" %}`，不是相对于当前文件路径
10. **输出 HTML 内容必须用 safe 过滤器**——`{{ post.content|safe }}`，否则 HTML 会被转义
11. **`not` 只绑定紧跟的一个值**——不等判断用 `!=`：`{% if not x == y %}` 会被解析为 `{% if (not x) == y %}`；否定包含加括号：`{% if not ("about" in post.link) %}`，不加括号的 `not "about" in post.link` 同样恒 false。两者都**不报错**（症状：整个 if 块凭空消失）；`x not in y` 则直接解析失败
12. **archives 分组键是大写**——`{{ group.Year }}` / `{% for post in group.Posts %}`，小写静默取空（三种引擎都一样）
13. **theme_config 数字比较先 `|to_int`**——GUI 保存的数字可能是字符串，`{% if loop.index <= theme_config.count|default:8|to_int %}`
14. **customConfig 不要和内置字段同名**——`theme_config` 合并时内置字段优先，`siteName`、`showFeatureImage`、`postPageSize` 这类同名项永远读不到用户填的值

### Go Templates 专属规则

15. **访问嵌套字段前必须判空**——`{{ with .Post.PrevPost }}{{ .Title }}{{ end }}`，指针为 nil 时直接访问会报错
16. **只能用真实存在的字段和函数**——模板拿到的是 `TemplateData` 结构体：`.ThemeConfig.SiteName`（不是 `.Config.SiteName`），没有 `.Now`、`.Links`；函数只有 safeHTML、safeCSS、safeJS、safeURL、formatDate、default、truncate、join、empty、notEmpty、or、now、urlJoin，没有 date、readingTime、excerpt。`now` 返回 int64，`formatDate now` 会报错
17. **自定义配置在 `.Site.CustomConfig`**——它是 map，点号（`.Site.CustomConfig.showSearch`）和 `index` 都能用；`.ThemeConfig.showSearch` 会报 `can't evaluate field`
18. **CustomConfig 中的 HTML/CSS/JS 内容必须用 safeHTML/safeCSS/safeJS**——否则被自动转义为纯文本（JS 不用 safeJS 会被转成一个带引号的字符串，脚本不会执行）
19. **组件放 `templates/includes/`，按文件名调用**——`includes/header.html` 用 `{{ template "header" . }}`，末尾必须带 `.`；`partials/` 目录不会被加载，`{{ template "partials/header.html" . }}` 也找不到
20. **没有模板继承**——不支持 extends/block，每个页面写完整骨架 + template 组件组装

### EJS 专属规则

21. **模板文件必须是 `.ejs`**——渲染器只找 `name.ejs`，存成 `.html` 整站都读不到模板；include 路径相对当前文件
22. **变量是 JSON 键名**——`themeConfig.siteName`、`site.customConfig.xxx`、`site.utils.now`（Unix 秒）；`config`、`theme_config`、`links`、`now` 都不存在
23. **数组先兜底再循环**——Go 的空切片会变成 `null`，写 `(archives || []).forEach(...)`，否则空站点直接报错
24. **禁止使用 require()**——EJS 运行时不支持 Node.js 的 `require()`，JS 能力有限

### 页面、静态资源与配置规则

25. **页面模板名固定**——index、blog、post、archives、tags、tag、categories、category、links、memos、404；缺 `categories` / `category` 时会用 `tags` / `tag` 顶替。友链页叫 `links`，不是 `friends`
26. **独立页面放 `templates/pages/<slug>`**——渲染到 `/<slug>/`，slug 只能用小写字母、数字和连字符，不能和 post、tag、archives、api、styles 等保留路径或主题 `assets/` 子目录同名。根目录的 `about.html` 只是文件名为 about 的文章的专属模板，没有这篇文章就不会生成页面
27. **assets/ 前缀会被去除**——`assets/styles/main.css` 在输出中变为 `/styles/main.css`，模板中引用时不加 `assets/` 前缀；favicon 固定写 `/favicon.ico`
28. **按设置面板支持的类型声明字段**。列表子项支持 `input`、`input` + `card: post`、`textarea`、`select`、`radio`、`switch` / `toggle` 和三种图片字段。仅顶层支持 `input` + `card: color`、`markdown` 和 `array`。文章选择器显示匹配的标题，存储网址字符串。字段表、版本要求和更新示例见 `references/theme-config-schema.md`。
29. **主题 config.json 有进程级缓存**——修改 customConfig 声明后必须重启 Gridea Pro 应用才生效；用户保存的配置值在站点的 `config/theme_setting.json`
30. **新功能直接用引擎数据**——全部分类 `categories`（带 cover、description），推荐阅读 `post.relatedPosts`，阅读时长 `post.stats.text`（「N 分钟阅读」），独立页面列表 `theme_pages`，菜单的 `openType`（External 加 `target="_blank"`）和 `children`
