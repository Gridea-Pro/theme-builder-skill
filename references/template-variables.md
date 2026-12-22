# Gridea Pro 模板变量完整参考

> **这是主题开发中最重要的文件。** 渲染出错 80% 的原因是变量名拼写错误。编写任何模板代码之前，必须先查阅本文件。
>
> 依据：`backend/internal/template/types.go`（TemplateData 结构）和 `backend/internal/render/*_renderer.go`（三种引擎各自怎么把数据交给模板）。
> **本文的 `config.xxx` / `theme_config.xxx` 写法是 Jinja2 的。** Go 和 EJS 的变量名不同，见 [三引擎变量路径对照](#三引擎变量路径对照)。

## 目录

1. [全局变量](#全局变量)（含 [三引擎变量路径对照](#三引擎变量路径对照)）
2. [Post 对象](#post-对象)
3. [Tag 对象](#tag-对象)
4. [Category 对象](#category-对象)
5. [PostStats 对象](#poststats-对象)
6. [SimplePostView 对象（prevPost / nextPost）](#simplepostview-对象prevpost--nextpost)
7. [Menu 对象](#menu-对象)
8. [Pagination 对象](#pagination-对象)
9. [Memo 对象](#memo-对象)
10. [Link 对象](#link-对象)
11. [各页面可用变量表](#各页面可用变量表)
12. [引擎自动生成的输出](#引擎自动生成的输出)
13. [三引擎语法对照表](#三引擎语法对照表)
14. [易错变量速查](#易错变量速查)

---

## 全局变量

以下变量在**所有页面**中均可使用（Jinja2 写法）：

| 变量 | 类型 | 说明 |
|------|------|------|
| `config` / `site` | Object | 同一个对象：`customConfig`、`utils`，加上 `theme_config` 的全部键，再加 `posts` / `tags` / `categories` / `menus` 别名 |
| `config.domain` | string | 站点域名，含协议头，无尾部斜杠。示例：`"https://myblog.com"` |
| `config.siteName` | string | 站点名称 |
| `config.siteDescription` | string | 站点描述 |
| `config.avatar` | string | 头像图片路径（来自站点数据 customConfig.avatar） |
| `theme_config` | Object | 内置站点设置（见下表）+ 主题 customConfig 的值。**同名时内置字段优先** |
| `theme_config.xxx` | 视定义而定 | customConfig 各项的 `name`，如 `theme_config.primaryColor` |
| `menus` | []Menu | 导航菜单列表 |
| `tags` | []Tag | 所有标签 |
| `categories` | []Category | **所有分类**（带 `cover`、`description`、`count`） |
| `current_tag` / `tag` / `currentTag` | Tag | 当前标签（仅 `tag` 页有值） |
| `current_category` / `category` / `currentCategory` | Category | 当前分类（仅 `category` 页有值） |
| `archives` | []ArchiveYear | 按年份分组的归档。**分组键是大写的 `Year` / `Posts`**（`ArchiveYearView` 没加 json tag），写小写 `group.year` 会**静默取到空值**。仅 `archives` 页有值 |
| `links` | []Link | 友链列表（详见 [Link 对象](#link-对象)） |
| `theme_pages` | []string | `templates/pages/` 下独立页面的名字，如 `["about", "projects"]` |
| `commentSetting` | Object | 评论设置：`showComment`、`commentPlatform`、`appId`、`serverURLs`、`repo`、`repoId`、`category`、`categoryId` 等 |
| `pagination` | Pagination | 分页信息（列表页有值） |
| `now` | time.Time | 当前时间（Go 的 `time.Time`，可用 `\|date:"2006"` 格式化） |

> ❌ 没有 `config.logo`、`siteTitle`、`commentSetting.platform`（平台字段叫 `commentPlatform`）。
> `siteTitle` 只在 Go（`.SiteTitle`）和 EJS（`siteTitle`）里有，Jinja2 需要自己拼标题。

### 内置站点设置（theme_config 的固定字段）

这些字段由 Gridea Pro 的站点设置提供，主题不能改名，也**不要在 customConfig 里声明同名项**（Jinja2 下会被内置值盖住，永远读不到用户填的值）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `siteName` / `siteDescription` / `domain` | string | 站点名称 / 描述 / 域名 |
| `footerInfo` | string | 页脚信息（HTML，需 `\|safe`） |
| `language` | string | 站点语言，如 `zh-CN` |
| `dateFormat` | string | 日期格式 |
| `showFeatureImage` | bool | 是否在列表显示封面图 |
| `postPageSize` / `archivesPageSize` | int | 每页文章数 |
| `feedEnabled` / `feedFullText` / `feedCount` | bool / bool / int | RSS 设置 |
| `postPath` / `tagPath` / `tagsPath` / `categoryPath` / `categoriesPath` / `linkPath` / `memosPath` | string | 各类页面的路径前缀（用户可改，所以链接一律用 `post.link`、`tag.link` 等变量） |
| `postUrlFormat` / `tagUrlFormat` / `themeName` | string | 其他内部设置 |

### config 与 theme_config 的区别

- **`theme_config`**：内置站点设置 + 主题 customConfig 的值，推荐用它读主题配置：`theme_config.primaryColor`
- **`config` / `site`**：customConfig 和 theme_config 的合集，`config.siteName`、`config.avatar`、`config.primaryColor` 都能读到

实际使用时，站点信息写 `config.siteName`，主题自定义项写 `theme_config.xxx`，可读性最好。

### 三引擎变量路径对照

| 数据 | Jinja2 | Go Templates | EJS |
|------|--------|--------------|-----|
| 站点名称 | `config.siteName` | `.ThemeConfig.SiteName` | `themeConfig.siteName` |
| Agent 检索模板（含 `?q={query}`，关闭为空，需 #183） | `theme_config.agentSearchEndpoint` | `.ThemeConfig.AgentSearchEndpoint` | `themeConfig.agentSearchEndpoint` |
| 站点域名 | `config.domain` | `.ThemeConfig.Domain` | `themeConfig.domain` |
| 页脚信息 | `theme_config.footerInfo\|safe` | `safeHTML .ThemeConfig.FooterInfo` | `<%- themeConfig.footerInfo %>` |
| 头像 | `config.avatar` | `.Site.CustomConfig.avatar` | `site.customConfig.avatar` |
| 自定义配置 | `theme_config.primaryColor` | `.Site.CustomConfig.primaryColor` | `site.customConfig.primaryColor` |
| 友链 | `links` | `.Site.CustomConfig.links` | `site.customConfig.links` |
| 当前时间 | `now`（time.Time） | `.Site.Utils.Now`（Unix 秒，int64） | `site.utils.now`（Unix 秒） |
| 页面标题 | 自己拼 | 自己拼（`.SiteTitle` 只在文章、标签、分类页有值） | 自己拼（`siteTitle` 同左） |
| 文章列表 / 当前文章 | `posts` / `post` | `.Posts` / `.Post` | `posts` / `post` |
| 当前标签 / 分类 | `current_tag` / `current_category` | `.Tag` / `.Category` | `tag` / `category` |
| 全部分类 | `categories` | `.Categories` | `categories` |
| 独立页面列表 | `theme_pages` | `.ThemePages` | `themePages` |
| 文章字段 | `post.dateFormat` | `.Post.DateFormat` | `post.dateFormat` |

- **Go** 拿到的是结构体：字段用 PascalCase，访问不存在的字段（`.Config`、`.Now`、`.Links`、`.ThemeConfig.primaryColor`）**直接报错**；只有 `.Site.CustomConfig` 是 map，键名按 config.json 原样写
- **EJS** 拿到的是 JSON：键名是 camelCase，`config`、`theme_config`、`links`、`now` 都是 undefined；`posts`、`tags`、`categories`、`memos`、`menus` 和文章的 `tags` / `categories` 引擎会补成 `[]`，但 `archives`、`themePages`、`post.relatedPosts`、菜单的 `children` 可能是 **`null`**，所以循环一律写 `(xxx || []).forEach(...)`

---

## Post 对象

文章对象，在列表页通过循环 `posts` 获取，在文章详情页通过 `post` 直接访问。

| 字段 | 类型 | 说明 |
|------|------|------|
| `post.id` | string | 文章 ID |
| `post.title` | string | 文章标题 |
| `post.content` | template.HTML | 渲染后的 HTML 内容。**Jinja2 中必须用 `\|safe` 过滤器输出**，否则 HTML 标签会被转义 |
| `post.abstract` | template.HTML | 摘要 HTML：正文有 `<!-- more -->` 时取它之前的内容；没有时引擎**自动截取**正文前 200 字（正文不足 200 字则为空）。需要 `\|safe` 输出 |
| `post.description` | string | 文章描述纯文本（无 HTML），适合用作 meta description |
| `post.toc` | template.HTML | 自动生成的目录 HTML（基于正文 h2/h3）。需要 `\|safe` 输出，无目录时为空字符串 |
| `post.date` | 引擎相关（见下） | 发布日期。**Jinja2 / EJS 中是 RFC3339 字符串**（如 `"2026-04-06T10:00:00+08:00"`，模板上下文经 JSON 序列化）；仅 Go Templates 中是 `time.Time`。**Jinja2 中对它用 `\|date:` 过滤器会直接报错、整页降级**；展示用 `post.dateFormat`，相对时间用 `post.date\|relative`，`datetime` 属性 / JSON-LD 直接输出 `{{ post.date }}`（RFC3339 本身合法） |
| `post.dateFormat` | string | 已经按站点 `DateFormat` 格式化好的日期显示字符串，**展示日期首选这个** |
| `post.createdAt` | 引擎相关 | 创建时间（与 `post.date` 同源、同类型规则） |
| `post.updatedAt` | 引擎相关 | 最后修改时间（同 `post.date` 类型规则） |
| `post.updatedAtFormat` | string | 格式化后的修改时间显示字符串 |
| `post.link` | string | 文章 URL 路径（相对路径） |
| `post.tags` | []Tag | 文章的标签列表 |
| `post.tagsString` | string | 标签名以逗号分隔的字符串（meta keywords 直接可用） |
| `post.categories` | []Category | 文章的分类列表（详见 [Category 对象](#category-对象)） |
| `post.feature` | string | 特色图片 URL。无特色图片时为空字符串 `""` |
| `post.stats` | PostStats | 文章统计信息（字数、阅读分钟数等，详见 [PostStats 对象](#poststats-对象)） |
| `post.prevPost` | SimplePostView \| null | **数组中更早一项的文章**（按 CreatedAt 降序排序后的 i-1）。**注意 Gridea Pro 的语义与 Hexo / Hugo 相反：prevPost 实际是更新的一篇**。详见 [SimplePostView](#simplepostview-对象prevpost--nextpost) |
| `post.nextPost` | SimplePostView \| null | **数组中更晚一项的文章**（i+1，即更老的一篇）。访问前用 `{% if post.nextPost %}` 判空 |
| `post.relatedPosts` | []SimplePostView | **推荐阅读**：引擎按标题、正文、标签、分类的相似度算出的最多 4 篇相关文章，可能为空数组。元素字段同 SimplePostView，另有 `dateFormat` |
| `post.isTop` | bool | 是否置顶 |
| `post.published` | bool | 是否已发布 |
| `post.hideInList` | bool | 是否在列表中隐藏 |
| `post.fileName` | string | 源文件名（不含扩展名） |

### 关键注意事项

- **`post.content` 是 HTML**：已经由 Markdown 渲染为 HTML，在 Jinja2 中必须使用 `{{ post.content|safe }}` 输出，在 Go Templates 中使用 `{{ .Post.Content }}`（默认不转义），在 EJS 中使用 `<%- post.content %>`（注意是 `<%-` 不是 `<%=`）
- **`post.date` 的类型取决于引擎**（这一点历史上反复写错，以本条为准，依据 `backend/internal/render/*_renderer.go`）：Jinja2 与 EJS 的渲染上下文经 `json.Marshal` 转换，`time.Time` 序列化为 **RFC3339 字符串**；Go Templates 直接传 struct，`.Post.Date` 才是 `time.Time`。因此 **Jinja2 中 `{{ post.date|date:"2006-01-02" }}` 会抛 "filter input argument must be of type 'time.Time'"，整页进入降级视图**。正确做法：展示用 `{{ post.dateFormat }}`，相对时间用 `{{ post.date|relative }}`（该 filter 对 RFC3339 字符串健壮），`<time datetime>` 属性和 JSON-LD 的 `datePublished` 直接输出 `{{ post.date }}`。只有全局变量 `now` 是真 `time.Time`，`{{ now|date:"2006" }}` 合法
- **`post.feature` 可能为空**：展示特色图片前必须判断是否为空字符串
- **`post.prevPost` / `post.nextPost` 可能为 `null`**：第一篇/最后一篇会缺一个方向；模板中务必先判空再用
- **`post.prevPost` 的方向语义反直觉**：在 Hexo / Hugo 习惯里 prev = 更早，但 Gridea Pro 的 `prevPost` 实际是数组前一项（即更新的一篇）。如果是从其他生态移植主题，**别照搬"上一篇 = 更早"的标签**，要么按 Gridea 实际方向写，要么交换 prevPost / nextPost 的位置
- **`post.toc` / `post.abstract` 可能为空字符串**：未生成时不会报错，可直接 `{% if post.toc %}` 判空
- **专属模板的文章没有上下篇和推荐阅读**：用 `about.html` 这类文章专属模板渲染时，`prevPost` / `nextPost` / `relatedPosts` 都不计算

### 推荐阅读示例

```jinja2
{% if post.relatedPosts %}
<section class="related-posts">
  <h2>推荐阅读</h2>
  <ul>
    {% for item in post.relatedPosts %}
      <li><a href="{{ item.link }}">{{ item.title }}</a> <time>{{ item.dateFormat }}</time></li>
    {% endfor %}
  </ul>
</section>
{% endif %}
```

---

## Tag 对象

| 字段 | 类型 | 说明 |
|------|------|------|
| `tag.name` | string | 标签名称（用户可见） |
| `tag.slug` | string | URL 用的 slug（**唯一**，按 slug 匹配文章；用 `name` 匹配可能撞重名） |
| `tag.link` | string | 标签页 URL，例如 `/tag/<slug>/` |
| `tag.count` | int | 使用该标签的文章数量 |
| `tag.usedName` | string | 兼容旧版的别名（一般无需关心） |

---

## Category 对象

`post.categories[]`、全局 `categories`、当前分类 `current_category`（`category`）都是这个结构。

| 字段 | 类型 | 说明 |
|------|------|------|
| `category.name` | string | 分类名称 |
| `category.slug` | string | URL 用的 slug |
| `category.link` | string | 分类页 URL，例如 `/category/<slug>/` |
| `category.count` | int | 该分类的文章数量 |
| `category.cover` | string | 分类封面图（用户在分类设置里上传，可能为空） |
| `category.description` | string | 分类描述（可能为空） |

> 引擎会为每个有文章的分类渲染 `/category/<slug>/`（模板 `category`，缺失时退回 `tag` 模板），并渲染全部分类页 `/categories/`（模板 `categories`，缺失时退回 `tags` 模板）。全局 `categories` 在所有页面都能用。

### 分类总览页示例（categories.html）

```jinja2
{% for category in categories %}
  <a class="category-card" href="{{ category.link }}">
    {% if category.cover %}<img src="{{ category.cover }}" alt="{{ category.name }}" loading="lazy">{% endif %}
    <h2>{{ category.name }} <span>{{ category.count }}</span></h2>
    {% if category.description %}<p>{{ category.description }}</p>{% endif %}
  </a>
{% empty %}
  <p>还没有分类</p>
{% endfor %}
```

### 在文章卡片上展示分类

```jinja2
{% if post.categories|length > 0 %}
  <span class="post-cats">
    {% for cat in post.categories %}
      <a href="{{ cat.link }}">{{ cat.name }}</a>{% if not forloop.Last %} · {% endif %}
    {% endfor %}
  </span>
{% endif %}
```

---

## PostStats 对象

`post.stats` 字段，由引擎在构建阶段算好。

| 字段 | 类型 | 说明 |
|------|------|------|
| `post.stats.words` | int | 字数（CJK 字符感知） |
| `post.stats.minutes` | int | 阅读分钟数（按约 **600 字/分钟**，最少 1） |
| `post.stats.text` | string | 已格式化的阅读时长，如 `"5 分钟阅读"` |

> Jinja2 还提供 `post.content|reading_time` / `post.content|word_count` 过滤器，但 `reading_time` 按 **400 字/分钟**算，和 `post.stats.minutes` 的结果不一样。同一主题里请统一用 `post.stats`。

---

## SimplePostView 对象（prevPost / nextPost）

`post.prevPost` / `post.nextPost` 字段的元素类型——上下篇导航专用，不是完整 PostView，只暴露最少需要的展示字段。

| 字段 | 类型 | 说明 |
|------|------|------|
| `post.prevPost.title` | string | 邻接文章标题 |
| `post.prevPost.link` | string | 邻接文章 URL |
| `post.prevPost.fileName` | string | 邻接文章源文件名 |
| `post.prevPost.feature` | string | 邻接文章特色图片 URL（可能为空） |
| `item.dateFormat` | string | 仅 `relatedPosts` 的元素有值：格式化好的日期 |

`post.nextPost` 字段集合相同。两者**都可能为 `null`**（例如第一篇没有 `prevPost`），使用前必须判空。

### 上下篇导航示例

```jinja2
<nav class="post-nav">
  {% if post.prevPost %}
    <a href="{{ post.prevPost.link }}" rel="prev">&laquo; 上一篇：{{ post.prevPost.title }}</a>
  {% endif %}
  {% if post.nextPost %}
    <a href="{{ post.nextPost.link }}" rel="next">下一篇：{{ post.nextPost.title }} &raquo;</a>
  {% endif %}
</nav>
```

> ⚠️ 别在 `<a>` 标签里写"更早 / 更新"的方向暗示——Gridea Pro 把数组**前一项（更新）**赋给 `prevPost`，与 Hexo / Hugo 习惯相反。要么照 Gridea 的方向写、要么把 prevPost / nextPost 的位置交换，**两种都可以**，但不要给读者错误预期。

---

## Menu 对象

| 字段 | 类型 | 说明 |
|------|------|------|
| `menu.name` | string | 菜单显示名称 |
| `menu.link` | string | 菜单链接 URL |
| `menu.openType` | string | `"Internal"` 或 `"External"`。External 应该加 `target="_blank" rel="noopener"` |
| `menu.children` | []Menu | 子菜单（可能不存在或为空） |

```jinja2
{% for menu in menus %}
  <a href="{{ menu.link }}"{% if menu.openType == "External" %} target="_blank" rel="noopener"{% endif %}>{{ menu.name }}</a>
{% endfor %}
```

---

## Pagination 对象

分页对象，在分页的列表页中有值：index、blog、archives、tag、category。

| 字段 | 类型 | 说明 |
|------|------|------|
| `pagination.currentPage` | int | 当前页码（**从 1 开始**） |
| `pagination.totalPages` | int | 总页数 |
| `pagination.totalPosts` | int | 该列表的文章总数 |
| `pagination.hasPrev` | bool | 是否有上一页 |
| `pagination.hasNext` | bool | 是否有下一页 |
| `pagination.prevURL` | string | 上一页 URL（无则为空字符串） |
| `pagination.nextURL` | string | 下一页 URL（无则为空字符串） |
| `pagination.prev` | string | `prevURL` 的别名（兼容旧主题，与之指向同一数据） |
| `pagination.next` | string | `nextURL` 的别名（兼容旧主题，与之指向同一数据） |

### 分页使用示例（Jinja2）

```jinja2
<nav class="pagination">
  {% if pagination.hasPrev %}
    <a href="{{ pagination.prevURL }}" rel="prev">&laquo; 上一页</a>
  {% endif %}
  <span>第 {{ pagination.currentPage }} / {{ pagination.totalPages }} 页</span>
  {% if pagination.hasNext %}
    <a href="{{ pagination.nextURL }}" rel="next">下一页 &raquo;</a>
  {% endif %}
</nav>
```

---

## Memo 对象

短想法/灵感记录对象，仅在 memos.html 中通过 `memos` 列表访问。

| 字段 | 类型 | 说明 |
|------|------|------|
| `memo.id` | string | Memo ID |
| `memo.content` | template.HTML | Memo 正文 HTML（需 `\|safe` 输出） |
| `memo.tags` | []string | 标签名数组（注意是字符串数组，不是 Tag 对象） |
| `memo.createdAt` | string | 按站点 `DateFormat` 格式化好的发布时间，**展示首选这个** |
| `memo.createdAtISO` | string | 固定 `YYYY-MM-DD` 格式（不随用户配置变），适合做热力图 / 归档的稳定 key |
| `memo.dateFormat` | string | 站点当前的 `DateFormat` 字符串（一般无需关心） |

---

## Link 对象

友链条目对象。友链存放在站点数据的 `customConfig.links` 里。Jinja2 同时暴露为两条路径，指向同一份数据：

- `links` —— 顶层变量，所有页面都可用
- `theme_config.links` —— 经由 customConfig 合并到 `theme_config` 上

Go 写 `.Site.CustomConfig.links`，EJS 写 `site.customConfig.links`（两者都**没有**顶层 links）。

> ⚠️ 字段名是从 domain.Link 注入时**重命名**过的（参见 `backend/internal/engine/data_builder.go`）。模板中**不能**写 `link.name` / `link.url`，必须用下表的字段名。

| 字段 | 类型 | 说明 |
|------|------|------|
| `link.siteName` | string | 站点名称（来源于 `domain.Link.Name`） |
| `link.siteLink` | string | 站点 URL（来源于 `domain.Link.Url`） |
| `link.description` | string | 站点描述，可能为空字符串 |
| `link.avatar` | string | 站点头像 URL，可能为空字符串 |

### 友链遍历示例

```jinja2
{# 推荐写法 1：直接遍历顶层 links #}
{% if links and links|length > 0 %}
  {% for link in links %}
    <a class="flink" href="{{ link.siteLink }}" target="_blank" rel="noopener">
      {% if link.avatar %}
        <img src="{{ link.avatar }}" alt="{{ link.siteName }}">
      {% endif %}
      <h4>{{ link.siteName }}</h4>
      {% if link.description %}<p>{{ link.description }}</p>{% endif %}
    </a>
  {% endfor %}
{% endif %}

{# 写法 2：从 theme_config.links 取，效果完全等同 #}
{% for link in theme_config.links %}...{% endfor %}
```

### 易错变量速查（友链专用）

| 错误写法 | 正确写法 | 原因 |
|----------|----------|------|
| `link.name` | `link.siteName` | 注入时被重命名 |
| `link.url` | `link.siteLink` | 注入时被重命名 |
| `link.title` | `link.siteName` | 没有 title 字段 |
| `link.desc` | `link.description` | 没有缩写 |
| `link.icon` | `link.avatar` | 没有 icon 字段 |

---

## 各页面可用变量表

> **全局变量（所有页面都有）**：`config` / `site` / `theme_config` / `menus` / `tags` / `categories` / `links` / `theme_pages` / `commentSetting` / `now`。下表只列出每个页面**额外**有值的变量。

| 页面模板 | 额外有值的变量 | 输出 |
|----------|----------------|------|
| `index` | `posts`, `pagination` | `/`、`/page/2/` …（**必需**） |
| `post` | `post` | 每篇文章一页（**必需**），`post.prevPost` / `nextPost` / `relatedPosts` 已算好 |
| `blog` | `posts`, `pagination` | `/<postPath>/`（默认 `/post/`，分页 `/post/page/N/`） |
| `archives` | `posts`, `archives`, `pagination` | `/archives/`（`archives` 分组键为大写 `Year` / `Posts`） |
| `tags` | （仅全局） | `/tags/` |
| `tag` | `posts`, `current_tag`（`tag`）, `pagination` | 每个标签一页 `/tag/<slug>/` |
| `categories` | （仅全局，用 `categories`） | `/categories/`；没有这个模板时用 `tags` 模板渲染 |
| `category` | `posts`, `current_category`（`category`）, `pagination` | 每个分类一页 `/category/<slug>/`；没有这个模板时用 `tag` 模板渲染 |
| `links` | （仅全局，`links` 即友链） | `/links/` |
| `memos` | `memos` | `/memos/` |
| `404` | （仅全局） | `/404.html` |
| `pages/<slug>` | （仅全局） | `/<slug>/`，见 `theme-architecture.md` |

### 关键区别

- **`index` vs `blog`**：两者结构基本一样、都有 `posts` 和 `pagination`
- **`tags` 没有 `posts`**：只有全局 `tags` 列表
- **列表页的 `posts` 已过滤**：index / blog / archives / tag / category 的 `posts` 不含 `hideInList` 的文章
- **根目录的 `about.html` 不是「关于页」模板**：它只在存在文件名为 `about` 的文章时，作为这篇文章的专属模板使用（变量同 `post`）。独立的关于页请写 `templates/pages/about.html`

---

## 引擎自动生成的输出

下面这些是 Gridea Pro 引擎在 build 阶段**直接生成**的产物，**不是模板**——主题不需要也不应该自己写文件去模拟。客户端（JS / 搜索框等）可以直接 fetch 这些路径。

| 路径 | 说明 | 何时生成 |
|------|------|----------|
| `/api/search.json` | 全站搜索索引 JSON。schema：`[{title, link, date, tags, content}]`。`date` 是按站点日期格式**格式化好的字符串**（不是 ISO 时间），`tags` 是标签名数组，`content` 是去 HTML 后的纯文本前 3000 字；不含 `hideInList` 的文章 | 始终生成 |
| `/feed.xml` | RSS 订阅源 | 当主题配置里 `feedEnabled = true` 时生成 |
| `/atom.xml` | Atom 订阅源 | 同上 |
| `/sitemap.xml` | 站点地图 | 当 SEO 设置里 `sitemapEnabled = true` 时生成 |
| `/robots.txt` | 爬虫规则 | 当 SEO 设置里 `robotsEnabled = true` 时生成 |
| `/manifest.json` | PWA Manifest | 当 PWA 启用时生成 |
| `/llms.txt` | 给大模型读的站点索引 | 默认生成；站点 `static/` 里有自定义 llms.txt 时用用户的 |
| `<head>` 里的 SEO 标签 | meta description、canonical、Open Graph、Twitter Card、JSON-LD、统计代码 | 按 SEO 设置开关注入，见 `seo-and-meta.md` |

### 用 `/api/search.json` 做客户端搜索

```javascript
// 主题里的搜索 JS：直接 fetch 引擎产物，不需要主题在 templates/ 里写 search-index.html
fetch('/api/search.json')
  .then(r => r.ok ? r.json() : [])
  .then(entries => {
    // entries = [{title, link, date, tags, content}, ...]
    // 自己实现搜索匹配逻辑
  });
```

> 历史教训：早期主题（mango / liushen 等）见不到 `/api/search.json` 自动生成，自己 fetch `/atom.xml` 用 DOMParser 解析做搜索；现在直接用 `/api/search.json` 即可，schema 稳定、性能更好、内容已脱 HTML 标签。

---

## 三引擎语法对照表

以下对照表展示同一操作在 Jinja2 (Pongo2)、Go Templates、EJS 中的写法。**注意 Pongo2 与标准 Jinja2 存在差异，此处以 Pongo2 实际语法为准。**

### 输出文本变量

```jinja2
{# Jinja2 (Pongo2) #}
{{ config.siteName }}
```

```go
{{/* Go Templates */}}
{{ .ThemeConfig.SiteName }}
```

```ejs
<!-- EJS -->
<%= themeConfig.siteName %>
```

### 输出原始 HTML（不转义）

```jinja2
{# Jinja2 (Pongo2) #}
{{ post.content|safe }}
```

```go
{{/* Go Templates — 默认不转义 */}}
{{ .Post.Content }}
```

```ejs
<!-- EJS — 使用 <%- 而非 <%= -->
<%- post.content %>
```

### 循环遍历文章列表

```jinja2
{# Jinja2 (Pongo2) #}
{% for post in posts %}
  <h2>{{ post.title }}</h2>
{% endfor %}
```

```go
{{/* Go Templates */}}
{{ range .Posts }}
  <h2>{{ .Title }}</h2>
{{ end }}
```

```ejs
<!-- EJS -->
<% posts.forEach(function(post) { %>
  <h2><%= post.title %></h2>
<% }); %>
```

### 条件判断

```jinja2
{# Jinja2 (Pongo2) #}
{% if post.isTop %}
  <span>置顶</span>
{% endif %}
```

```go
{{/* Go Templates */}}
{{ if .Post.IsTop }}
  <span>置顶</span>
{{ end }}
```

```ejs
<!-- EJS -->
<% if (post.isTop) { %>
  <span>置顶</span>
<% } %>
```

### 判断变量是否存在或有值

```jinja2
{# Jinja2 (Pongo2) #}
{% if post.feature %}
  <img src="{{ post.feature }}" />
{% endif %}
```

```go
{{/* Go Templates — 必须判空防 nil panic */}}
{{ if .Post.Feature }}
  <img src="{{ .Post.Feature }}" />
{{ end }}
```

```ejs
<!-- EJS -->
<% if (post.feature) { %>
  <img src="<%= post.feature %>" />
<% } %>
```

### 访问嵌套字段

```jinja2
{# Jinja2 (Pongo2) #}
{{ config.siteName }}
{{ theme_config.primaryColor }}
```

```go
{{/* Go Templates */}}
{{ .ThemeConfig.SiteName }}
{{ .Site.CustomConfig.primaryColor }}
```

```ejs
<!-- EJS -->
<%= themeConfig.siteName %>
<%= site.customConfig.primaryColor %>
```

### 带索引的循环

```jinja2
{# Jinja2 (Pongo2) — 使用 forloop 内置对象 #}
{% for post in posts %}
  <span>{{ forloop.Counter }}. {{ post.title }}</span>
{% endfor %}
```

```go
{{/* Go Templates */}}
{{ range $index, $post := .Posts }}
  <span>{{ $index }}. {{ $post.Title }}</span>
{{ end }}
```

```ejs
<!-- EJS -->
<% posts.forEach(function(post, index) { %>
  <span><%= index + 1 %>. <%= post.title %></span>
<% }); %>
```

### 引入局部模板

```jinja2
{# Jinja2 (Pongo2) — 路径相对于 templates/ 根目录 #}
{% include "partials/header.html" %}
```

```go
{{/* Go Templates：组件放 templates/includes/header.html，模板名就是文件名 */}}
{{ template "header" . }}
```

```ejs
<!-- EJS：路径相对当前文件，组件文件必须是 .ejs -->
<%- include('./includes/header') %>
```

### 模板继承

```jinja2
{# Jinja2 (Pongo2) — base.html #}
<!DOCTYPE html>
<html>
<head><title>{% block title %}{% endblock %}</title></head>
<body>{% block content %}{% endblock %}</body>
</html>

{# index.html #}
{% extends "base.html" %}
{% block title %}{{ config.siteName }}{% endblock %}
{% block content %}
  <h1>文章列表</h1>
{% endblock %}
```

```go
{{/* Go Templates — 没有继承，每个页面写完整骨架，用 includes 组件组装 */}}
{{/* index.html */}}
<!DOCTYPE html>
<html>
<head>{{ template "head" . }}<title>{{ .ThemeConfig.SiteName }}</title></head>
<body>
  {{ template "header" . }}
  <h1>文章列表</h1>
  {{ template "footer" . }}
</body>
</html>
```

```ejs
<!-- EJS — 无继承，同样每页写完整骨架 + include -->
<!-- index.ejs -->
<!DOCTYPE html>
<html>
<head><%- include('./includes/head') %><title><%= themeConfig.siteName %></title></head>
<body>
  <%- include('./includes/header') %>
  <h1>文章列表</h1>
  <%- include('./includes/footer') %>
</body>
</html>
```

### 访问站点配置与主题配置

```jinja2
{# Jinja2 (Pongo2) #}
站点名称：{{ config.siteName }}
主题自定义色：{{ theme_config.primaryColor }}
```

```go
{{/* Go Templates */}}
站点名称：{{ .ThemeConfig.SiteName }}
主题自定义色：{{ .Site.CustomConfig.primaryColor }}
```

```ejs
<!-- EJS -->
站点名称：<%= themeConfig.siteName %>
主题自定义色：<%= site.customConfig.primaryColor %>
```

### 日期格式化

```jinja2
{# Jinja2 (Pongo2) #}
{# now 是 time.Time，可用 date 过滤器 #}
{{ now|date:"2006-01-02" }}

{# ⚠️ post.date 在 Jinja2 上下文中是 RFC3339 字符串，禁止再接 |date: 过滤器（会报错整页降级） #}
{# 展示首选 post.dateFormat（已按站点配置格式化好） #}
{{ post.dateFormat }}

{# 相对时间（"3 天前"），relative 对 RFC3339 字符串健壮 #}
{{ post.date|relative }}

{# datetime 属性 / JSON-LD 直接输出原始字符串即可 #}
<time datetime="{{ post.date }}">{{ post.dateFormat }}</time>

{# 想截取年份 / 月-日：用 slice 过滤器（字符串切片） #}
{{ post.date|slice:":4" }}   {# "2026" #}
{{ post.date|slice:"5:10" }} {# "04-06" #}
```

```go
{{/* Go Templates：.Post.Date 是 time.Time；没有 .Now，now 函数返回 int64 */}}
{{ .Post.DateFormat }}                         {{/* 已格式化好的字符串 */}}
{{ formatDate .Post.Date "YYYY-MM-DD" }}       {{/* 自定义格式 */}}
{{ .Post.Date.Format "2006-01-02" }}           {{/* 同上 */}}
```

```ejs
<!-- EJS：post.date 是 RFC3339 字符串；当前时间是 site.utils.now（Unix 秒） -->
<%= post.dateFormat %>
<%= new Date(site.utils.now * 1000).getFullYear() %>
```

### 字符串长度

```jinja2
{# Jinja2 (Pongo2) #}
{{ post.title|length }}
```

```go
{{/* Go Templates — 内置 len 函数 */}}
{{ len .Post.Title }}
```

```ejs
<!-- EJS -->
<%= post.title.length %>
```

### 默认值

```jinja2
{# Jinja2 (Pongo2) — 参数用冒号，不用括号！ #}
{{ post.feature|default:"/images/default-cover.jpg" }}
```

```go
{{/* Go Templates — 使用 if-else */}}
{{ if .Post.Feature }}{{ .Post.Feature }}{{ else }}/images/default-cover.jpg{{ end }}
```

```ejs
<!-- EJS -->
<%= post.feature || '/images/default-cover.jpg' %>
```

---

## 易错变量速查

| 错误写法 | 正确写法 | 原因 |
|----------|----------|------|
| `post.url` | `post.link` | Gridea 用 `link` 不用 `url` |
| `post.body` | `post.content` | 正文 HTML 字段名是 `content` |
| `post.image` | `post.feature` | 特色图片字段名为 `feature` |
| `post.pinned` | `post.isTop` | 置顶字段名为 `isTop` |
| `post.toc_html` / `post.tableOfContents` | `post.toc` | 目录字段名简写为 `toc`，需 `\|safe` |
| `{{ post.date\|date:"2006-01-02" }}` | `{{ post.dateFormat }}` / `{{ post.date\|relative }}` / `{{ post.date\|slice:":10" }}` | Jinja2 中 `post.date` 是 RFC3339 字符串，`\|date:` 过滤器要求 time.Time，**用错直接报错整页降级** |
| `{% for g in archives %}{{ g.year }} … {{ g.posts }}` | `{{ g.Year }}` / `{{ g.Posts }}` | archives 分组键是大写（struct 无 json tag），小写静默取空 |
| `{% if not x == y %}` | `{% if x != y %}` | Pongo2 中解析为 `(not x) == y`，恒 false 且不报错 |
| `post.readingTime` | `post.stats.text` 或 `post.stats.minutes` | 阅读时长在 `post.stats` 子对象里（`text` 形如「5 分钟阅读」） |
| `post.related` / `relatedPosts`（全局） | `post.relatedPosts` | 推荐阅读挂在文章对象上 |
| `post.next` / `post.prev` | `post.nextPost` / `post.prevPost` | 字段名带 `Post` 后缀，且**注意 prev / next 的方向语义与 Hexo 相反**（见 [SimplePostView](#simplepostview-对象prevpost--nextpost)） |
| `config.logo` | `config.avatar`，或在 customConfig 里自己声明一个 logo 项 | 没有 logo 字段 |
| `commentSetting.platform` | `commentSetting.commentPlatform` | JSON 键名是 `commentPlatform` |
| `siteTitle`（Jinja2） | `{{ post.title }} \| {{ config.siteName }}` | Jinja2 上下文没有 siteTitle，只有 Go / EJS 有 |
| `loop.length` | `posts\|length` | Pongo2 的 `loop.*` 会映射到 `forloop`，但没有 length |
| `config.title` | `config.siteName` | 站点名称字段为 `siteName` |
| `config.url` | `config.domain` | 域名字段为 `domain` |
| `tag.posts_count` | `tag.count` | 标签文章数字段为 `count` |
| `link.name` | `link.siteName` | 友链注入时被重命名（来源 `domain.Link.Name`） |
| `link.url` | `link.siteLink` | 友链注入时被重命名（来源 `domain.Link.Url`） |
| `link.desc` | `link.description` | 友链描述字段为 `description`，无缩写 |
| `link.icon` | `link.avatar` | 友链头像字段为 `avatar`，没有 `icon` |
| `theme_config` 写成 `themeConfig` | `theme_config` | 模板中使用下划线命名 |
| `pagination.previous` | `pagination.prev` 或 `pagination.prevURL` | 字段简写为 `prev` / `next`（也有 `prevURL` / `nextURL` 全名） |
| Go：`.Config.SiteName` | `.ThemeConfig.SiteName` | Go 没有 `.Config`，访问即报错 |
| Go：`.ThemeConfig.primaryColor` | `.Site.CustomConfig.primaryColor` | 自定义配置在 map 里 |
| EJS：`config.siteName` / `theme_config.x` | `themeConfig.siteName` / `site.customConfig.x` | EJS 拿到的是 JSON 键名 |
| `{{ value\|default("x") }}` | `{{ value\|default:"x" }}` | Pongo2 过滤器参数用冒号 |
