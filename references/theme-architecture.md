# Gridea Pro 主题目录结构与架构

> 本文件描述 Gridea Pro 主题的文件组织规范、渲染生命周期和静态资源路径规则。创建或修改主题前必须阅读。
> 依据：`backend/internal/engine/page_renderer.go`、`theme_pages.go`、`backend/internal/render/*`。

## 目录

1. [主题目录结构](#主题目录结构)
2. [模板引擎声明](#模板引擎声明)
3. [页面模板与输出路径](#页面模板与输出路径)
4. [独立页面 templates/pages/](#独立页面-templatespages)
5. [公共组件目录](#公共组件目录)
6. [渲染生命周期](#渲染生命周期)
7. [静态资源路径规则](#静态资源路径规则)
8. [本机调试与配置缓存](#本机调试与配置缓存)

---

## 主题目录结构

以 Jinja2 为例（Go / EJS 的差异见下文「公共组件目录」和「模板文件扩展名」）：

```
themes/my-theme/
├── config.json                    # 主题配置声明文件（必需）
├── screenshot.png                 # 主题预览截图（推荐，1200×900）
├── assets/                        # 静态资源，内容会复制到站点根目录
│   ├── styles/main.css            # 或 main.less（自动编译）
│   ├── scripts/app.js
│   └── media/images/default-cover.jpg
└── templates/
    ├── base.html                  # Jinja2 的继承骨架（Go / EJS 没有继承）
    ├── index.html                 # 首页（必需）
    ├── post.html                  # 文章页（必需）
    ├── blog.html                  # 博客列表页
    ├── archives.html              # 归档
    ├── tags.html                  # 全部标签
    ├── tag.html                   # 单个标签
    ├── categories.html            # 全部分类
    ├── category.html              # 单个分类
    ├── links.html                 # 友链
    ├── memos.html                 # 闪念
    ├── 404.html
    ├── partials/                  # Jinja2 组件（Go / EJS 用 includes/）
    │   ├── head.html  header.html  footer.html  pagination.html  post-card.html
    └── pages/                     # 独立页面，每个文件生成一个 /<slug>/
        └── about.html
```

### 模板文件扩展名

| 引擎 | 页面扩展名 | 说明 |
|------|-----------|------|
| Jinja2 | `.html`（也认 `.jinja2` / `.j2`） | include / extends 路径相对 `templates/` |
| Go Templates | `.html`，找不到再找 `.gohtml` | 组件只从 `includes/` 加载 |
| EJS | **`.ejs`** | 渲染器只找 `name.ejs`（再试不带扩展名的 `name`），**不认 `.html`** |

---

## 模板引擎声明

在 config.json 里用 **`engine`** 字段声明：

```json
{
  "name": "my-theme",
  "engine": "jinja2"
}
```

| 值 | 引擎 |
|----|------|
| `"jinja2"` | Jinja2（Pongo2 v6）。新主题默认推荐 |
| `"go"` | Go `html/template` |
| `"ejs"` | EJS（在 goja 里运行 ejs.min.js），主要用于兼容旧主题 |

- 也接受别名：`gotemplate` / `gotemplates`（= go）、`jinja` / `j2`（= jinja2），大小写不敏感
- 旧写法 `templateEngine` 仍然能被识别，但 `engine` 优先；新主题只写 `engine`
- **没写引擎（或值无效）时**，按 `templates/` 根目录的文件猜：有 `.ejs` → EJS；有 `.jinja2` / `.j2` → Jinja2；有 `.gohtml` → Go；只有 `.html` 时看文件开头有没有 `{% ... %}`，有就是 Jinja2，没有就按 Go 处理。猜错了整站都会渲染失败，**务必显式声明**

---

## 页面模板与输出路径

引擎按固定名字查找页面模板，找不到就跳过该页面（或按下表退回）。路径中的 `tag`、`category` 等前缀可以在 Gridea Pro 的站点设置里改，主题里的链接应一律用变量（`post.link`、`tag.link`、`category.link`），不要手写。

| 模板名 | 输出 | 数据 | 缺失时 |
|--------|------|------|--------|
| `index` | `/`、`/page/2/` … | `posts`、`pagination` | **必需** |
| `post` | `/post/<fileName>/`（路径可配置） | `post` | **必需** |
| `blog` | `/<postPath>/`（默认 `/post/`，分页 `/post/page/N/`） | `posts`、`pagination` | 跳过 |
| `archives` | `/archives/`（分页） | `posts`、`archives`、`pagination` | 跳过 |
| `tags` | `/tags/` | `tags` | 跳过 |
| `tag` | `/tag/<slug>/`（分页） | `posts`、`tag`、`pagination` | 跳过 |
| `categories` | `/categories/` | `categories` | 退回用 `tags` 模板渲染 |
| `category` | `/category/<slug>/`（分页） | `posts`、`category`、`pagination` | 退回用 `tag` 模板渲染 |
| `links` | `/links/` | `links`（Jinja2）/ `site.customConfig.links` | 跳过 |
| `memos` | `/memos/` | `memos` | 跳过 |
| `404` | `/404.html` | — | 跳过 |
| `pages/<slug>` | `/<slug>/` | 全站数据 | — |

所有页面都能拿到全局数据：站点设置、自定义配置、菜单、全部标签、全部分类、评论设置、`theme_pages`。

> 旧主题里的 `friends.html` 不会被调用，友链页名字是 `links`。

### 文章专属模板（about / privacy 之类）

如果某篇文章的文件名（fileName）是 `about`，而 `templates/` 根目录正好有 `about.html`（或 `.ejs` / `.gohtml`），这篇文章会改用 `about` 模板渲染，并且不计算上一篇 / 下一篇。**没有这篇文章时，`about.html` 不会生成任何页面。**想要一个不依赖文章的「关于」页，请用 `templates/pages/about.html`。

---

## 独立页面 templates/pages/

`templates/pages/<slug>.<扩展名>` 渲染到站点的 `/<slug>/`，和归档页一样拿到全站数据，适合「关于」「项目」「友情链接说明」这类固定页面。

- slug 只能是小写字母、数字和连字符，不能以连字符开头（`^[a-z0-9][a-z0-9-]*$`）
- 不能和引擎占用的路径同名：`post`、`tag`、`tags`、`category`、`categories`、`links`、`memos`、`archives`、`page`、`api`、`images`、`media`、`post-images`、`styles`、`static`、`assets`，以及主题 `assets/` 下的任何子目录名（如 `scripts`、`fonts`）
- 页面模板里如果写了 `<meta name="description" content="…">`，引擎会把它的内容当作本页描述统一注入，并删掉原标签
- 模板可以通过 `theme_pages`（EJS 为 `themePages`，Go 为 `.ThemePages`）拿到全部独立页面名，用来生成导航
- Go 主题调用组件照常写 `{{ template "header" . }}`；EJS 的 include 要写 `../includes/header`

`validate_syntax.py` 会检查 slug 格式和保留名。

---

## 公共组件目录

| 引擎 | 目录 | 调用方式 |
|------|------|----------|
| Jinja2 | 任意（约定 `partials/`） | `{% include "partials/header.html" %}`，路径相对 `templates/` |
| Go Templates | **只能是 `includes/`** | `{{ template "header" . }}`，模板名 = 文件名去掉扩展名 |
| EJS | 任意（脚手架用 `includes/`） | `<%- include('./includes/header') %>`，路径相对当前文件 |

Go 主题把组件放在 `partials/` 里，引擎不会加载，页面里的 `{{ template "header" . }}` 会报 `no such template`。

---

## 渲染生命周期

1. **读取主题配置**：解析主题的 config.json（引擎、customConfig 默认值），再和用户保存在 `config/theme_setting.json` 的值合并（用户值优先）
2. **组装模板数据**：文章、标签、分类、菜单、闪念、分页、评论设置等组成 `TemplateData`；文章的字数、阅读时长、摘要、推荐阅读在这一步算好
3. **按引擎准备上下文**：
   - Jinja2：数据转成 map，并提供 `config` / `site` / `theme_config` / `links` / `now` 等别名
   - EJS：数据转成 JSON，变量名是 camelCase 键（`themeConfig`、`site.customConfig`）
   - Go：结构体原样传入（`.ThemeConfig`、`.Site.CustomConfig`）
4. **渲染页面**：按上表逐页渲染。`index` 或 `post` 模板报错时，该页写入带黄色横幅的降级页面（`fallback-banner`）；其余页面报错时**直接不生成**，只在应用里给一条渲染警告。别的页面照常生成
5. **后处理**：在 `</head>` 前注入 meta description、canonical、Open Graph、Twitter Card、JSON-LD、统计代码、站长验证（按 SEO 设置开关），见 `seo-and-meta.md`
6. **复制静态资源**：把主题 `assets/` 的内容复制到站点根目录，再复制用户的 favicon、图片等
7. **生成附加文件**：`/api/search.json`、RSS / Atom、sitemap、robots.txt、PWA manifest、llms.txt 等

---

## 静态资源路径规则

### 核心规则：assets/ 前缀在输出中被去除

| 主题中的文件路径 | 输出后的 URL 路径 |
|-----------------|-------------------|
| `assets/styles/main.css` | `/styles/main.css` |
| `assets/media/images/logo.png` | `/media/images/logo.png` |
| `assets/scripts/app.js` | `/scripts/app.js` |

```html
<!-- 正确 -->
<link rel="stylesheet" href="/styles/main.css">
<!-- 错误：不要带 assets/ -->
<link rel="stylesheet" href="/assets/styles/main.css">
```

### LESS

主题里写 `assets/styles/main.less`，Gridea Pro 自动编译成 `/styles/main.css`。

### favicon 和用户上传的图片

- 用户在 Gridea Pro 里设置的 favicon 会复制到站点根目录，模板写 `<link rel="icon" href="/favicon.ico">`
- 文章封面、头像等用户上传的图片通过变量获取（`post.feature`、`config.avatar`），不要手动拼路径

---

## 本机调试与配置缓存

### Gridea Pro 数据目录（macOS）

| 路径 | 内容 |
|------|------|
| `~/Documents/Gridea Pro/themes/` | 已安装主题（把开发中的主题目录复制到这里即可安装） |
| `~/Documents/Gridea Pro/output/` | 最近一次渲染的静态站点输出 |
| `~/Documents/Gridea Pro/config/theme_setting.json` | 主题设置：`themeName` 是当前主题，`customConfig` 是用户已保存的主题配置值（旧版本存在 `config/config.json`，升级时自动迁移） |

### ⚠️ 主题 config.json 有进程级缓存

Gridea Pro 按主题名缓存 config.json 的 schema（`theme_config_service` 的内存 cache，**没有失效接口**）。含义：

- 主题安装后**再修改 customConfig 声明或默认值**，渲染仍用旧 schema——必须**重启 Gridea Pro 应用**才生效
- 开发期热验证绕法：把主题目录复制成一个新名字（缓存按 themeName 为 key，新名字必然重新读取），验证完删除副本
- 模板文件（templates/、assets/）**没有**这个问题，每次渲染都读最新内容

### 渲染失败的识别与内容级验证

- `index` / `post` 模板渲染抛错时，引擎会写入**降级视图**兜底页：页面顶部有黄色横幅（HTML 中可 grep `fallback-banner`）。验证命令：`grep -rl fallback-banner output/ --include="*.html"`，命中即有模板报错
- 其余页面（blog、archives、tags、tag、categories、category、links、memos、404、`pages/*`）抛错时**不会**写降级页，而是跳过这一页并在应用里给警告。所以还要检查这些页面的输出文件是否存在，例如 `ls output/archives/index.html output/tags/index.html`
- **渲染成功 ≠ 内容正确**：Pongo2 对未定义变量、错误的键大小写（如 `group.year` vs `group.Year`）、`not x == y` 这类表达式都**静默输出空**。发布前务必抽查输出 HTML：列表是否非空、条件块是否按预期出现
- 主题默认配置与用户配置的合并：渲染时 `theme_config` = 主题 config.json 默认值 + 用户已保存值（用户优先）。模板仍应对关键项做 `|default:` 兜底，防御用户配置残缺的场景

---
