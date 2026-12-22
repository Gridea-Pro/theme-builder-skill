# SEO 与 Meta 标签

> 结论先说：**Gridea Pro 在渲染后会自动往每个页面的 `</head>` 前注入 SEO 标签**，主题只需要负责
> charset、viewport、`<title>`、favicon、样式和 RSS 链接。主题自己再写 description / Open Graph / JSON-LD，
> 页面里就会出现**两份**，搜索引擎和社交平台可能取到错的那份。
>
> 依据：`backend/internal/engine/html_postprocessor.go`（`injectSeo`、`buildOpenGraph`、`buildJsonLD`、`injectPwa`）。

## 目录

1. [引擎自动注入了什么](#1-引擎自动注入了什么)
2. [主题要写的 head](#2-主题要写的-head)
3. [页面标题](#3-页面标题)
4. [RSS / Atom 链接](#4-rss--atom-链接)
5. [独立页面的描述](#5-独立页面的描述)
6. [主题不要再写的标签](#6-主题不要再写的标签)
7. [性能相关标签](#7-性能相关标签)
8. [GEO 与 Agent 搜索](#8-geo-与-agent-搜索)

---

## 1. 引擎自动注入了什么

除 description 外，全部按用户在 Gridea Pro「SEO 设置」里的开关注入，主题不需要也不应该提供同类配置项。description 没有开关，只要算出来的内容不为空就注入。

所有注入都插在 `</head>` 前；页面没有 `</head>` 时什么都不注入。

| 内容 | 说明 |
|------|------|
| `<meta name="description">` | 文章页：文章描述 → 摘要 → 正文前 160 字；列表页（标签、分类、归档等）按内容生成；首页和 404 用 SEO 站点描述 → 站点描述 |
| `<meta name="keywords">` | SEO 设置里填了才有 |
| `<link rel="canonical">` | 开关打开时注入，地址 = 域名 + 页面路径 |
| Open Graph | `og:title`、`og:description`、`og:url`、`og:type`（文章页 `article`，其余 `website`）、`og:site_name`、`og:image`（文章封面 → SEO 默认图 → 站点头像） |
| Twitter Card | `twitter:card`（summary_large_image）、`twitter:url`、`twitter:title`、`twitter:description`、`twitter:image`、`twitter:site`、`twitter:creator` |
| JSON-LD | 文章页：`BlogPosting` + `BreadcrumbList`；首页：`WebSite`（带 SearchAction） |
| 统计代码 | Google Analytics、百度统计、Plausible、Umami、Cloudflare Web Analytics |
| 站长验证 | Google、Bing、百度、360、Yandex 的验证 meta |
| 自定义代码 | SEO 设置里的自定义 head 代码；body 开头 / 结尾的自定义代码 |
| PWA | 开启 PWA 时注入 `manifest`、`theme-color`、`apple-touch-icon`、各尺寸 icon 等 |
| `<meta name="generator">` | 标识 Gridea Pro |
| KaTeX 样式 | 页面含公式且开关打开时注入 katex.min.css；主题自带的旧版本链接会被换成内置版本 |

同时引擎还会生成这些文件（不是模板）：`/feed.xml`、`/atom.xml`（RSS 开启时）、`/sitemap.xml`、`/robots.txt`（SEO 设置开启时）、`/api/search.json`、`/manifest.json`、`/llms.txt`。

---

## 2. 主题要写的 head

### Jinja2

```jinja2
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico">
{% if theme_config.feedEnabled %}<link rel="alternate" type="application/rss+xml" title="{{ config.siteName }}" href="/feed.xml">{% endif %}
<link rel="stylesheet" href="/styles/main.css">
{% if theme_config.customCSS %}<style>{{ theme_config.customCSS|safe }}</style>{% endif %}
<title>{% block title %}{{ config.siteName }}{% endblock %}</title>
```

### Go Templates

```go-template
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico">
{{ if .ThemeConfig.FeedEnabled }}<link rel="alternate" type="application/rss+xml" title="{{ .ThemeConfig.SiteName }}" href="/feed.xml">{{ end }}
<link rel="stylesheet" href="/styles/main.css">
{{ with .Site.CustomConfig.customCSS }}<style>{{ safeCSS . }}</style>{{ end }}
<title>{{ if .SiteTitle }}{{ .SiteTitle }}{{ else }}{{ .ThemeConfig.SiteName }}{{ end }}</title>
```

### EJS

```ejs
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico">
<% if (themeConfig.feedEnabled) { %><link rel="alternate" type="application/rss+xml" title="<%= themeConfig.siteName %>" href="/feed.xml"><% } %>
<link rel="stylesheet" href="/styles/main.css">
<% if (site.customConfig.customCSS) { %><style><%- site.customConfig.customCSS %></style><% } %>
<title><%= siteTitle || themeConfig.siteName %></title>
```

- favicon：用户在 Gridea Pro 里设置的 favicon 会复制到站点根目录，固定写 `/favicon.ico`
- `<meta charset>` 放在 `<title>` 前面，浏览器才能正确解码中文标题
- 脚手架生成的 `head` 组件就是上面的写法（RSS 链接也在里面），只是 `<title>` 放在了每个页面里，按页面拼好

---

## 3. 页面标题

| 引擎 | 写法 |
|------|------|
| Jinja2 | 没有现成变量，在各页面的 `{% block title %}` 里拼：`{{ post.title }} \| {{ config.siteName }}` |
| Go | `.SiteTitle`：引擎拼好的标题，**只在文章页、标签页、分类页有值**（「标题 \| 站点名」），其余页面是空字符串，要写兜底 |
| EJS | `siteTitle`：同上 |

脚手架没有用 `.SiteTitle` / `siteTitle`，而是每个页面自己拼标题，三种引擎写法一致。

如果用户在 SEO 设置里填了「首页标题」，引擎会替换首页**第一页**的第一个 `<title>`；首页分页（`/page/2/`）和其他页面保留主题自己的标题。

Open Graph 的标题由引擎单独生成，不读 `<title>`。

---

## 4. RSS / Atom 链接

引擎会在 RSS 开启（`feedEnabled`）时生成 `/feed.xml` 和 `/atom.xml`，但**不会**往 head 里加 `<link rel="alternate">`，这一行要主题写（见上面的 head 示例）。

---

## 5. 独立页面的描述

`templates/pages/<slug>` 渲染的独立页面是唯一可以自己写 description 的地方：

```html
<meta name="description" content="关于我和这个博客">
```

引擎会把它的内容当作本页描述统一注入，并删掉原标签，所以页面里最终仍然只有一份。`validate_syntax.py` 对 `pages/` 下的 description 不报警告。

引擎只认这一种写法：`name` 在前、`content` 在后、都用双引号。写成 `content="…" name="description"` 或单引号时不会被识别，页面里就会有两份 description。

---

## 6. 主题不要再写的标签

`validate_syntax.py` 发现下面这些会给出警告：

| 不要写 | 原因 |
|--------|------|
| `<meta name="description">`（`pages/` 以外） | 引擎按页面类型生成 |
| `<meta property="og:*">` | 引擎生成，且图片有兜底逻辑 |
| `<meta name="twitter:*">` | 同上 |
| `<script type="application/ld+json">` | 引擎生成 BlogPosting / WebSite / BreadcrumbList |
| `<link rel="canonical">` | 引擎按域名 + 路径生成 |
| 统计代码配置项（GA ID 等） | 用户在 SEO 设置里填，引擎注入 |

旧主题里常见的 `site.url`、`current_url`、`post.url`、`tag.url` 这些变量**都不存在**，照抄会输出空字符串。文章和标签的地址用 `post.link`、`tag.link`；需要完整地址时拼 `config.domain` + `post.link`。

---

## 7. 性能相关标签

这些引擎不会注入，主题可以按需添加：

```html
<!-- 预连接第三方字体 / CDN -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>

<!-- 首屏关键样式可以预加载 -->
<link rel="preload" href="/styles/main.css" as="style">

<!-- 非首屏图片懒加载 -->
<img src="{{ post.feature }}" alt="{{ post.title }}" loading="lazy" decoding="async">

<!-- 脚本延迟执行 -->
<script src="/scripts/app.js" defer></script>
```

## 8. GEO 与 Agent 搜索

适用于包含 [Gridea Pro #183](https://github.com/Gridea-Pro/gridea-pro/pull/183) 的版本。站点地图和 robots.txt 在 SEO 中管理。GEO 使用与 SEO 一致的左侧导航。

- **配置 → GEO → AI 内容导航** 管理 llms.txt、补充说明和可跳过的分类。
- **配置 → GEO → Agent 搜索** 管理搜索开关和自定义搜索地址。

切换板块保留草稿。「保存」会提交两个板块的改动，MCP 仍通过同一个 `geo` 分区访问。

### 地址与模板

- 搜索开启后，引擎生成公开索引和检索函数。自定义地址留空时，入口为站点域名下的 `/.well-known/search`。使用多平台分流或静态托管时，可填写已部署的独立服务，如 `https://agent.example.org/find`。必须包含 HTTPS 和路径，不带凭据、查询参数或片段。填写地址不会创建服务、绑定域名或迁移函数。
- `agentSearchUrl` 是保存的地址。渲染时引擎添加 `?q={query}` 得到 `agentSearchEndpoint`，用于页面声明、自动生成的 llms.txt、默认 robots.txt、search-index.json 与函数说明。引用原文时仍使用文档的 `url`。关闭 Agent 搜索后模板变量为空。
- 常规主题交给引擎注入元数据。旧主题已有 `agent:endpoint` 时，未设置自定义地址会保留原标签。显式配置会替换 head 中的同名地址。主题若自行提供检索提示，必须按开关判断并补全所需元数据。不要写死域名。
- 手写 robots.txt、static/llms.txt、补充说明、自定义代码和 OpenAPI 等独立文件按原文保留，需另行核对。主题渲染测试不执行引擎的 HTML 后处理，应检查完整站点输出和实际线上响应。

### MCP 读写

先查看工具声明。支持 `geo` 时，调用 `get_settings_section` 并传入 `{"section":"geo"}`，核对 `llmsTxtEnabled`、`llmsTxtExtra`、`llmsTxtOptionalCategories`、`agentSearchEnabled` 和 `agentSearchUrl`。旧客户端只提供 `seo` 时先检查返回字段，勿假设支持自定义地址。新客户端保留原 `seo` 接口。

以下为 `update_settings_section` 的参数示例，只提交需要更新的字段。实际使用时将示例地址换为已验证的服务。

```json
{
  "section": "geo",
  "configJson": "{\"agentSearchEnabled\":true,\"agentSearchUrl\":\"https://agent.example.org/find\"}"
}
```

用空字符串清除自定义地址，恢复默认路径。单独关闭搜索时可保留地址。写入后重新读取并本地渲染，按实际授权决定是否发布。将 `{query}` 替换为 URL 编码后的关键词，验证 Markdown、检索结果和原文链接。断言每个入口只有一个 `q` 参数。
