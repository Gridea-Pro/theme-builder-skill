# Gridea Pro Go Templates 主题开发指南

> 本指南面向使用 Go Templates 引擎开发 Gridea Pro 博客主题的开发者和 AI 助手。
> 涵盖完整语法、踩坑清单、常用模式和完整示例。

---

## 目录

1. [基础语法速查](#1-基础语法速查)
2. [Go Templates 核心概念](#2-go-templates-核心概念)
3. [踩坑清单](#3-踩坑清单)
4. [常用模式代码](#4-常用模式代码)
5. [内置函数参考](#5-内置函数参考)
6. [Gridea Pro 自定义函数/Filter](#6-gridea-pro-自定义函数filter)
7. [完整主题模板示例](#7-完整主题模板示例)
8. [从 Jinja2/EJS 迁移速查表](#8-从-jinja2ejs-迁移速查表)

---

## 1. 基础语法速查

### 1.1 变量输出

Go Templates 使用双花括号 `{{ }}` 包裹表达式。Gridea Pro 底层使用 Go 的 `html/template` 包，
默认对输出进行 HTML 转义。

```go-template
{{/* 基本变量输出（自动 HTML 转义） */}}
<h1>{{ .ThemeConfig.SiteName }}</h1>
<p>{{ .ThemeConfig.SiteDescription }}</p>
<img src="{{ .Site.CustomConfig.avatar }}" alt="头像">
<a href="{{ .ThemeConfig.Domain }}">首页</a>
```

**关于 HTML 内容输出：**

Gridea Pro 中 `.Post.Content` 已被标记为 `template.HTML` 类型，不会被二次转义，
可以直接输出：

```go-template
{{/* 文章内容：已标记为安全 HTML，不会被转义 */}}
<article>{{ .Post.Content }}</article>
```

**重要提示：** Go 渲染器把 `*TemplateData` 结构体**原样**交给模板（`backend/internal/template/types.go`），
结构体字段统一使用 **PascalCase**；只有 `.Site.CustomConfig` 是 map，键名就是 config.json 里 `customConfig[].name` 的原样写法。

| 变量路径 | 说明 |
|---|---|
| `.ThemeConfig.SiteName` | 站点名称 |
| `.ThemeConfig.SiteDescription` | 站点描述 |
| `.ThemeConfig.Domain` | 站点域名（含协议头） |
| `.ThemeConfig.FooterInfo` | 页脚信息（HTML，用 `safeHTML` 输出） |
| `.ThemeConfig.Language` / `.DateFormat` / `.ShowFeatureImage` / `.PostPageSize` … | 其余内置站点设置，完整列表见 `template-variables.md` |
| `.Site.CustomConfig.avatar` | 头像（站点头像存在 customConfig 里） |
| `.Site.CustomConfig.<name>` | 主题自定义配置（map，点号和 `index` 都能访问） |
| `.Site.Utils.Now` | 渲染时刻的 Unix 秒数（int64） |
| `.SiteTitle` | 引擎拼好的页面标题（「文章标题 \| 站点名」），**只在文章页、标签页、分类页有值**，其余页面是空字符串 |
| `.Posts` | 文章列表 |
| `.Post` | 当前文章（文章页） |
| `.Tags` / `.Categories` | 所有标签 / 所有分类 |
| `.Tag` / `.Category` | 当前标签 / 当前分类（tag / category 页） |
| `.Menus` | 导航菜单 |
| `.Memos` | 闪念列表 |
| `.Archives` | 按年份分组的归档（`.Year` / `.Posts`） |
| `.Pagination` | 分页信息 |
| `.CommentSetting` | 评论设置（`.ShowComment` / `.Platform` …） |
| `.ThemePages` | `templates/pages/` 下的独立页面名列表 |

> ❌ **没有** `.Config`、`.Now`、`.Links`、`.CurrentTag`、`.Config.Logo`。访问不存在的结构体字段会**直接报错**
> （`can't evaluate field Config`），整页渲染失败。友链在 `.Site.CustomConfig.links`。

### 1.2 Actions 和 Pipelines

Go Templates 的核心是 **action**（`{{ }}` 内的指令）和 **pipeline**（管道串联）。

```go-template
{{/* 基本 action */}}
{{ .ThemeConfig.SiteName }}

{{/* pipeline：用 | 将值传入函数 */}}
{{ .Post.Title | printf "文章: %s" }}

{{/* 多级管道 */}}
{{ .Post.Description | truncate 80 | printf "摘要: %s" }}
```

### 1.3 条件判断 (if / else if / else)

Go Templates **支持** `else if` 语法。条件表达式中比较运算符是**函数形式**。

```go-template
{{/* 基本 if */}}
{{ if .Post.Feature }}
  <img src="{{ .Post.Feature }}" alt="特色图片">
{{ end }}

{{/* if-else */}}
{{ if .Posts }}
  <p>共有 {{ len .Posts }} 篇文章</p>
{{ else }}
  <p>暂无文章</p>
{{ end }}

{{/* if - else if - else */}}
{{ if .Post.IsTop }}
  <span class="badge">置顶</span>
{{ else if .Post.Categories }}
  <span class="badge badge-gray">{{ (index .Post.Categories 0).Name }}</span>
{{ else }}
  <span class="badge badge-yellow">未分类</span>
{{ end }}

{{/* 比较运算符都是函数 */}}
{{ if gt (len .Posts) 0 }}有文章{{ end }}
{{ if ne .Tag.Name "" }}标签非空{{ end }}
{{ if le .Post.Stats.Words 100 }}短文{{ end }}
```

### 1.4 Range（循环）

`range` 用于遍历切片（slice）或映射（map）。**进入 range 后，`.` 变为当前元素。**

```go-template
{{/* 遍历文章列表 */}}
{{ range .Posts }}
  <article>
    <h2><a href="{{ .Link }}">{{ .Title }}</a></h2>
    <time>{{ .DateFormat }}</time>
    {{ if .Tags }}
      <div class="tags">
        {{ range .Tags }}
          <a href="{{ .Link }}">{{ .Name }}</a>
        {{ end }}
      </div>
    {{ end }}
  </article>
{{ end }}

{{/* 带 index 的遍历 */}}
{{ range $index, $post := .Posts }}
  <div class="post-item post-{{ $index }}">
    <h2>{{ $post.Title }}</h2>
  </div>
{{ end }}

{{/* range-else：空切片时的 fallback */}}
{{ range .Posts }}
  <article>{{ .Title }}</article>
{{ else }}
  <p>暂无文章</p>
{{ end }}
```

### 1.5 With（作用域切换）

`with` 将 `.` 重新绑定到指定值。如果值为空（零值），则不执行内部块。

```go-template
{{/* 缩短长路径 */}}
{{ with .ThemeConfig }}
  <header>
    <h1>{{ .SiteName }}</h1>
    <p>{{ .SiteDescription }}</p>
  </header>
{{ end }}

{{/* with-else：值为空时的 fallback */}}
{{ with .Post.Feature }}
  <img src="{{ . }}" alt="特色图片">
{{ else }}
  <img src="/images/default.jpg" alt="默认图片">
{{ end }}
```

### 1.6 Define 和 Template（组件包裹器模式）

🔴 **Go Templates 原生拒绝继承（Inheritance）**——没有 `extends`、没有 `block`、没有 `super()`。
从 Jinja2/EJS 迁移时必须彻底重构思维：每个页面文件（如 post.html）必须是一份**完整的 HTML 骨架片段组合**，
通过 `define` + `template` 实现「组件包裹器模式」：

```go-template
{{/* 每个页面都是完整骨架，不依赖继承 */}}
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  {{ template "head" . }}  {{/* 🔴 末尾务必带 '.' 传递全局上下文 */}}
</head>
<body>
  {{ template "header" . }}
  <!-- 本页面独有内容 -->
  {{ template "footer" . }}
</body>
</html>
```

**组件定义（在 includes 文件中）：**

> Gridea Pro 会把 `templates/includes/*.html`（或 `.gohtml`）逐个加载，**模板名就是文件名去掉扩展名**：
> `includes/post-card.html` 直接用 `{{ template "post-card" . }}` 调用，文件里不写 `define` 也可以。
> 只有 `includes/` 目录会被加载，放在 `partials/` 里的文件 Go 引擎**找不到**。

```go-template
{{/* 定义一个可复用的模板片段 */}}
{{ define "post-card" }}
<article class="post-card">
  <h2><a href="{{ .Link }}">{{ .Title }}</a></h2>
  <time>{{ .DateFormat }}</time>
  <p>{{ .Abstract }}</p>
</article>
{{ end }}

{{/* 调用模板片段，必须传递上下文 */}}
{{ range .Posts }}
  {{ template "post-card" . }}
{{ end }}
```

### 1.7 变量 ($)

`$` 始终指向模板的顶层上下文（根数据）。自定义变量用 `:=` 声明。

```go-template
{{/* $ 访问顶层数据 */}}
{{ range .Posts }}
  {{/* 此处 . 是当前 post，用 $ 访问全局 */}}
  <p>{{ .Title }} — 来自 {{ $.ThemeConfig.SiteName }}</p>
{{ end }}

{{/* 声明局部变量 */}}
{{ $title := .ThemeConfig.SiteName }}
<title>{{ $title }}</title>

{{/* 在 range 中声明变量 */}}
{{ range $i, $tag := .Tags }}
  <span>{{ $i }}: {{ $tag.Name }} ({{ $tag.Count }})</span>
{{ end }}
```

### 1.8 函数与管道

函数调用语法为 `函数名 参数1 参数2 ...`，管道则将前一个值作为最后一个参数传入。

```go-template
{{/* 函数调用 */}}
{{ len .Posts }}
{{ printf "共 %d 篇文章" (len .Posts) }}

{{/* 管道：值作为最后一个参数 */}}
{{ .Post.Title | printf "标题: %s" }}
{{/* 等价于 */}}
{{ printf "标题: %s" .Post.Title }}

{{/* 多级管道 */}}
{{ .Post.Description | truncate 100 }}
```

---

## 2. Go Templates 核心概念

### 2.1 Dot (.) 上下文

`.`（dot）是 Go Templates 最核心的概念。它代表**当前上下文对象**，随作用域而变化。

```go-template
{{/* 顶层：. 是整个数据对象 */}}
{{ .ThemeConfig.SiteName }}

{{/* range 内部：. 变为当前遍历元素 */}}
{{ range .Posts }}
  {{ .Title }}        {{/* . 是当前 post */}}
  {{ $.ThemeConfig.Domain }} {{/* $ 回到顶层 */}}
{{ end }}

{{/* with 内部：. 变为 with 的参数 */}}
{{ with .Post }}
  {{ .Title }}  {{/* . 是 .Post */}}
{{ end }}

{{/* template 调用：. 是你传入的参数 */}}
{{ template "header" . }}  {{/* 将当前 . 传给 header */}}
```

### 2.2 $ 全局变量

`$` 在任何嵌套层级中始终指向**模板接收到的原始数据**。这是避免作用域问题的关键。

```go-template
{{ range .Posts }}
  {{ range .Tags }}
    {{/* 此处 . 是 tag 对象 */}}
    {{/* 需要访问 config 只能用 $ */}}
    <a href="{{ $.ThemeConfig.Domain }}{{ .Link }}">{{ .Name }}</a>
  {{ end }}
{{ end }}
```

### 2.3 管道 (Pipeline)

管道是 Go Templates 的函数式编程机制。管道将前一个命令的输出作为下一个命令的**最后一个参数**。

```go-template
{{/* 单级管道 */}}
{{ .Post.Title | printf "《%s》" }}

{{/* 多级管道 */}}
{{ .Post.Description | truncate 120 | printf "%s" }}

{{/* 条件里直接用函数（gt 不是管道写法更清楚） */}}
{{ if gt .Post.Stats.Words 1000 }}
  <span>长文</span>
{{ end }}
```

**注意管道的参数顺序：** 被管道传入的值是函数的**最后一个**参数。

```go-template
{{/* "hello" 会作为 printf 的最后一个参数 */}}
{{ "hello" | printf "说: %s" }}
{{/* 输出: 说: hello */}}
```

### 2.4 空白控制 ({{- -}})

在 `{{` 后加 `-` 或在 `}}` 前加 `-`，可以去除相邻的空白字符（包括换行符）。

```go-template
{{/* 不控制空白 — 输出会保留换行和缩进 */}}
{{ range .Posts }}
  <li>{{ .Title }}</li>
{{ end }}

{{/* 控制空白 — 去除标签周围多余空白 */}}
{{- range .Posts }}
  <li>{{- .Title -}}</li>
{{- end }}

{{/* 只去除左侧空白 */}}
<div>
  {{- .ThemeConfig.SiteName }}
</div>
{{/* 输出: <div>站点名称\n</div> */}}
```

**警告：** 过度使用 `{{- -}}` 会导致 HTML 标签被挤压到一起，可能破坏页面布局。建议只在需要精确控制输出格式的地方使用。

---

## 3. 踩坑清单

### 🔴 致命错误（渲染直接失败 / panic）

#### 1. 变量作用域陷阱：range 内部 `.` 变化

进入 `range` 后，`.` 变为当前遍历元素，不再是顶层数据。要访问顶层数据必须使用 `$`。

```go-template
{{/* ❌ 错误：range 内 .ThemeConfig 不存在，因为 . 已经是 post */}}
{{ range .Posts }}
  <h1>{{ .ThemeConfig.SiteName }}</h1>
  <h2>{{ .Title }}</h2>
{{ end }}

{{/* ✅ 正确：使用 $ 访问顶层 */}}
{{ range .Posts }}
  <h1>{{ $.ThemeConfig.SiteName }}</h1>
  <h2>{{ .Title }}</h2>
{{ end }}
```

#### 2. nil 值访问导致 panic

访问 nil 指针的字段会让模板报错。`.Post` 是结构体值，不会是 nil；真正可能为 nil 的是指针字段，例如 `.Post.PrevPost` / `.Post.NextPost`（最新、最旧的一篇各缺一个方向）。

```go-template
{{/* ❌ 危险：最新一篇没有 PrevPost，访问 .Title 会报 nil pointer evaluating */}}
<a href="{{ .Post.PrevPost.Link }}">{{ .Post.PrevPost.Title }}</a>

{{/* ✅ 安全：用 with 判空，块内的 . 就是 PrevPost */}}
{{ with .Post.PrevPost }}
  <a href="{{ .Link }}">{{ .Title }}</a>
{{ end }}
```

#### 3. `or` 被 Gridea Pro 覆盖，不能用来判断指针

Go 1.18 起内置的 `and` / `or` 会短路，但 Gridea Pro 用自己的 `or` 覆盖了内置版本（`backend/internal/template/funcs.go`）。它是普通函数：参数会**全部求值**，并且用 `v != nil` 判断“有值”。nil 的指针装进 `interface{}` 后不等于 nil，所以 `or` 会把 nil 指针当成有值直接返回，`if` 再把它判为假。

```go-template
{{/* ❌ 错误：最新一篇 PrevPost 是 nil、NextPost 有值，
       or 返回 nil 指针，整块导航都不输出 */}}
{{ if or .Post.PrevPost .Post.NextPost }}
  <nav class="post-nav">…</nav>
{{ end }}

{{/* ✅ 正确：分别用 if 判断（内置 if 能正确识别 nil 指针） */}}
{{ $nav := false }}{{ if .Post.PrevPost }}{{ $nav = true }}{{ end }}{{ if .Post.NextPost }}{{ $nav = true }}{{ end }}
{{ if $nav }}
  <nav class="post-nav">
    {{ with .Post.PrevPost }}<a href="{{ .Link }}">← {{ .Title }}</a>{{ end }}
    {{ with .Post.NextPost }}<a href="{{ .Link }}">{{ .Title }} →</a>{{ end }}
  </nav>
{{ end }}
```

`or` 只适合给字符串取默认值，例如 `{{ or .Post.Feature "/images/cover.jpg" }}`。`and` 没有被覆盖，是会短路的内置版本。

#### 4. 比较运算符是函数，不能用 == / != / < / >

Go Templates 不支持中缀运算符，所有比较必须使用函数形式。

```go-template
{{/* ❌ 语法错误：不支持 == 运算符 */}}
{{ if .Count == 0 }}
{{ if .Tag.Name != "" }}
{{ if .Post.Stats.Words > 500 }}

{{/* ✅ 正确：使用比较函数 */}}
{{ if eq .Count 0 }}
{{ if ne .Tag.Name "" }}
{{ if gt .Post.Stats.Words 500 }}
```

#### 5. template 调用忘记传递上下文

`{{ template "name" }}` 不传入任何数据，模板内部的 `.` 为 nil。

```go-template
{{/* ❌ 错误：header 模板内 . 为 nil，访问任何字段都会 panic */}}
{{ template "header" }}

{{/* ✅ 正确：传入当前上下文 */}}
{{ template "header" . }}

{{/* ✅ 也可以传入部分数据 */}}
{{ template "header" .ThemeConfig }}
```

#### 6. define 必须在顶层

`define` 块不能嵌套在 `if`、`range` 等其他 action 内部。

```go-template
{{/* ❌ 错误：define 不能放在 if 里 */}}
{{ if .ThemeConfig }}
  {{ define "header" }}
    <h1>{{ .SiteName }}</h1>
  {{ end }}
{{ end }}

{{/* ✅ 正确：define 放在顶层 */}}
{{ define "header" }}
  {{ if . }}
    <h1>{{ .SiteName }}</h1>
  {{ end }}
{{ end }}
```

#### 7. 把自定义配置写到 `.ThemeConfig` 上

`.ThemeConfig` 是**结构体**（ThemeConfigView），只有固定的内置字段（SiteName、Domain、PostPageSize 等）。
主题在 config.json 里声明的 `customConfig` 项都在 `.Site.CustomConfig` 这个 **map** 里。

```go-template
{{/* ❌ 错误：ThemeConfig 没有这个字段，渲染直接报错 can't evaluate field primaryColor */}}
{{ .ThemeConfig.primaryColor }}

{{/* ✅ 正确：map 键可以用点号访问 */}}
{{ .Site.CustomConfig.primaryColor }}

{{/* ✅ 也可以用 index；键名含连字符等非标识符字符时只能用 index */}}
{{ index .Site.CustomConfig "primaryColor" }}

{{/* ✅ 结合条件判断（键不存在时取到 nil，if 判断为假，不会报错） */}}
{{ if .Site.CustomConfig.showSearch }}
  {{ template "search" . }}
{{ end }}
```

🔴 **Go Templates 引擎下，自定义配置的访问路径是 `.Site.CustomConfig.<name>`。** 键名大小写要和 config.json 里的 `name` 完全一致。

#### 8. CustomConfig 中的 HTML/CSS 内容被自动转义

Go 的 `html/template` 安全机制极其严厉——所有字符串默认 HTML 转义。后台填写的富文本、自定义 CSS 会被转成文本。

```go-template
{{/* ❌ 错误：HTML 标签被转义成 &lt;p&gt; 等文本 */}}
{{ index .Site.CustomConfig "aboutContent" }}
{{ index .Site.CustomConfig "customCss" }}

{{/* ✅ 正确：用对应的 safe 函数解除转义 */}}
{{ safeHTML (index .Site.CustomConfig "aboutContent") }}
{{ safeCSS (index .Site.CustomConfig "customCss") }}

{{/* 注意：系统级字段如 .Post.Content 已标记为 template.HTML，无需额外处理 */}}
{{ .Post.Content }}  {{/* 直接输出即可，已是安全类型 */}}
```

### 🟡 常见错误（不会崩溃但结果不符合预期）

#### 9. range 空切片不渲染且无提示

如果 `.Posts` 是空切片，`range` 内部不会执行，也不会有任何输出。需要显式处理空状态。

```go-template
{{/* ❌ 问题：Posts 为空时页面空白，无任何提示 */}}
<div class="post-list">
  {{ range .Posts }}
    <article>{{ .Title }}</article>
  {{ end }}
</div>

{{/* ✅ 方案一：range-else */}}
<div class="post-list">
  {{ range .Posts }}
    <article>{{ .Title }}</article>
  {{ else }}
    <p class="empty">暂无文章，敬请期待</p>
  {{ end }}
</div>

{{/* ✅ 方案二：if + range */}}
{{ if .Posts }}
  <p>共 {{ len .Posts }} 篇文章</p>
  {{ range .Posts }}
    <article>{{ .Title }}</article>
  {{ end }}
{{ else }}
  <p class="empty">暂无文章</p>
{{ end }}
```

#### 10. 管道参数顺序反直觉

管道传入的值是函数的**最后一个参数**，不是第一个。

```go-template
{{/* "world" 作为 printf 的最后一个参数 */}}
{{ "world" | printf "hello %s" }}
{{/* 输出: hello world ✅ */}}

{{/* 注意区分：直接调用 vs 管道 */}}
{{ printf "hello %s" "world" }}  {{/* 直接调用 ✅ */}}
{{ "world" | printf "hello %s" }} {{/* 管道调用 ✅ 等价 */}}
```

#### 11. 字符串比较必须用 eq 函数

与其他语言不同，不能使用 `==` 进行字符串比较。

```go-template
{{/* ❌ 语法错误 */}}
{{ if .Tag.Name == "tech" }}

{{/* ✅ 正确 */}}
{{ if eq .Tag.Name "tech" }}
```

#### 12. 空白控制过度使用破坏布局

`{{- -}}` 会吞掉**所有**相邻空白字符，包括有意义的换行和缩进。

```go-template
{{/* ❌ 过度使用：所有内容挤成一行 */}}
<ul>
  {{- range .Menus -}}
    <li>{{- .Name -}}</li>
  {{- end -}}
</ul>
{{/* 输出: <ul><li>首页</li><li>归档</li><li>关于</li></ul> */}}

{{/* ✅ 适度使用：只在需要的地方控制 */}}
<ul>
  {{ range .Menus }}
    <li>{{ .Name }}</li>
  {{- end }}
</ul>
```

#### 13. 布尔值判断的零值问题

Go 的零值（空字符串 `""`、数字 `0`、nil、false、空切片）在 if 中都判定为 false。

```go-template
{{/* 数字 0 是假值 */}}
{{ if .Tag.Count }}
  {{/* Count 为 0 时不会进入这里 */}}
  标签文章数: {{ .Tag.Count }}
{{ end }}

{{/* 如果需要区分 0 和不存在 */}}
{{ if ge .Tag.Count 0 }}
  标签文章数: {{ .Tag.Count }}
{{ end }}
```

### 🟢 最佳实践

#### 14. 始终用 $ 访问全局数据（在 range 内部）

```go-template
{{ range .Posts }}
  {{/* 养成习惯：全局数据一律用 $ */}}
  <a href="{{ $.ThemeConfig.Domain }}{{ .Link }}">{{ .Title }}</a>
{{ end }}
```

#### 15. 对可能为空的变量先 if 判断

```go-template
{{ if .Post.Feature }}
  <div class="hero" style="background-image: url('{{ .Post.Feature }}')"></div>
{{ end }}

{{ if .Post.Tags }}
  <div class="tags">
    {{ range .Post.Tags }}
      <a href="{{ .Link }}">#{{ .Name }}</a>
    {{ end }}
  </div>
{{ end }}
```

#### 16. 善用 with 缩短长路径

```go-template
{{/* ❌ 冗长 */}}
<h1>{{ .ThemeConfig.SiteName }}</h1>
<p>{{ .ThemeConfig.SiteDescription }}</p>
<p>{{ .ThemeConfig.Domain }}</p>

{{/* ✅ 简洁 */}}
{{ with .ThemeConfig }}
  <h1>{{ .SiteName }}</h1>
  <p>{{ .SiteDescription }}</p>
  <p>{{ .Domain }}</p>
{{ end }}
```

#### 17. 适度使用空白控制

只在需要精确控制的场景（如内联元素间距）使用 `{{- -}}`，不要全局滥用。

#### 18. IDE 内联模板变量导致 \<style\>/\<script\> 误报（碎尸打散法）

在 `<style>` 或 `<script>` 内使用模板变量注入时，VSCode/Monaco 的静态解析器会将 `{{` 当作非法 CSS/JS 语法报错。

```go-template
{{/* ❌ 功能正常但 IDE 疯狂报错："应为 @ 规则或选择器" */}}
<style>{{ safeCSS (index .Site.CustomConfig "customCss") }}</style>

{{/* ✅ 碎尸打散法：截断标签关键词，骗过 IDE 静态解析器 */}}
{{ safeHTML "<" }}style{{ safeHTML ">" }}
  {{ safeCSS (index .Site.CustomConfig "customCss") }}
{{ safeHTML "</" }}style{{ safeHTML ">" }}
```

原理：HTML 扫描器无法识别被打散的标签文本而放行，真实引擎编译时会完整拼接还原。适用于所有需要在 `<style>` 或 `<script>` 中注入模板变量的场景。

---

## 4. 常用模式代码

### 4.1 文章列表（带空状态和置顶）

```go-template
<main class="post-list">
  {{ range .Posts }}
    <article class="post-card{{ if .IsTop }} post-top{{ end }}{{ if .HideInList }} post-hidden{{ end }}">
      {{ if .IsTop }}
        <span class="pin-badge">置顶</span>
      {{ end }}
      {{ if .Feature }}
        <div class="post-cover">
          <a href="{{ .Link }}">
            <img src="{{ .Feature }}" alt="{{ .Title }}" loading="lazy">
          </a>
        </div>
      {{ end }}
      <div class="post-info">
        <h2 class="post-title">
          <a href="{{ .Link }}">{{ .Title }}</a>
        </h2>
        <div class="post-meta">
          <time datetime="{{ .Date }}">{{ .DateFormat }}</time>
          {{ if .Tags }}
            <span class="post-tags">
              {{ range .Tags }}
                <a href="{{ .Link }}" class="tag">#{{ .Name }}</a>
              {{ end }}
            </span>
          {{ end }}
        </div>
        {{ if .Content }}
          <p class="post-excerpt">{{ .Abstract }}</p>
        {{ end }}
      </div>
    </article>
  {{ else }}
    <div class="empty-state">
      <p>暂无文章，敬请期待。</p>
    </div>
  {{ end }}
</main>
```

### 4.2 分页导航

```go-template
{{ if or .Pagination.Prev .Pagination.Next }}
  <nav class="pagination" role="navigation" aria-label="分页导航">
    {{ if .Pagination.Prev }}
      <a class="pagination-prev" href="{{ .Pagination.Prev }}" rel="prev">
        &larr; 上一页
      </a>
    {{ else }}
      <span class="pagination-prev disabled">&larr; 上一页</span>
    {{ end }}

    {{ if .Pagination.Next }}
      <a class="pagination-next" href="{{ .Pagination.Next }}" rel="next">
        下一页 &rarr;
      </a>
    {{ else }}
      <span class="pagination-next disabled">下一页 &rarr;</span>
    {{ end }}
  </nav>
{{ end }}
```

### 4.3 标签云

```go-template
{{ if .Tags }}
  <div class="tag-cloud">
    <h3>标签</h3>
    <div class="tag-list">
      {{ range .Tags }}
        <a href="{{ .Link }}" class="tag-item" title="{{ .Name }} ({{ .Count }} 篇)">
          {{ .Name }}
          <span class="tag-count">({{ .Count }})</span>
        </a>
      {{ end }}
    </div>
  </div>
{{ end }}
```

### 4.4 文章详情（完整）

```go-template
{{ if .Post }}
  <article class="post-detail">
    <header class="post-header">
      <h1 class="post-title">{{ .Post.Title }}</h1>
      <div class="post-meta">
        <time datetime="{{ .Post.Date }}">{{ .Post.DateFormat }}</time>
        <span class="reading-time">{{ .Post.Stats.Text }}</span>
        <span class="word-count">{{ .Post.Stats.Words }} 字</span>
      </div>
      {{ if .Post.Tags }}
        <div class="post-tags">
          {{ range .Post.Tags }}
            <a href="{{ .Link }}" class="tag">#{{ .Name }}</a>
          {{ end }}
        </div>
      {{ end }}
    </header>

    {{ if .Post.Feature }}
      <div class="post-feature">
        <img src="{{ .Post.Feature }}" alt="{{ .Post.Title }}">
      </div>
    {{ end }}

    <div class="post-content markdown-body">
      {{ .Post.Content }}
    </div>

    <footer class="post-footer">
      {{/* 上下篇在 .Post.PrevPost / .Post.NextPost（指针，可能为 nil），不是 .Pagination */}}
      <nav class="post-nav">
        {{ with .Post.PrevPost }}
          <a class="nav-prev" href="{{ .Link }}">&larr; {{ .Title }}</a>
        {{ end }}
        {{ with .Post.NextPost }}
          <a class="nav-next" href="{{ .Link }}">{{ .Title }} &rarr;</a>
        {{ end }}
      </nav>
      {{ if .Post.RelatedPosts }}
        <section class="related-posts">
          <h2>推荐阅读</h2>
          <ul>
            {{ range .Post.RelatedPosts }}
              <li><a href="{{ .Link }}">{{ .Title }}</a></li>
            {{ end }}
          </ul>
        </section>
      {{ end }}
    </footer>
  </article>
{{ end }}
```

### 4.5 导航菜单

```go-template
<nav class="site-nav" role="navigation">
  <div class="nav-brand">
    {{ with .Site.CustomConfig.avatar }}
      <a href="/"><img src="{{ . }}" alt="{{ $.ThemeConfig.SiteName }}" class="nav-logo"></a>
    {{ end }}
    <a href="/" class="nav-title">{{ .ThemeConfig.SiteName }}</a>
  </div>
  {{ if .Menus }}
    <ul class="nav-links">
      {{ range .Menus }}
        <li class="nav-item">
          {{/* OpenType 为 "External" 时在新窗口打开 */}}
          <a href="{{ .Link }}" class="nav-link"{{ if eq .OpenType "External" }} target="_blank" rel="noopener"{{ end }}>{{ .Name }}</a>
          {{ if .Children }}
            <ul class="nav-sub">
              {{ range .Children }}<li><a href="{{ .Link }}">{{ .Name }}</a></li>{{ end }}
            </ul>
          {{ end }}
        </li>
      {{ end }}
    </ul>
  {{ end }}
</nav>
```

### 4.6 条件加载（根据主题配置）

```go-template
{{/* 主题自定义配置都在 .Site.CustomConfig（map）里 */}}
{{ with .Site.CustomConfig }}
  {{ if .showSidebar }}
    <aside class="sidebar">
      {{ with .sidebarBio }}
        <div class="sidebar-bio">
          {{ with $.Site.CustomConfig.avatar }}
            <img src="{{ . }}" alt="头像" class="sidebar-avatar">
          {{ end }}
          <p>{{ . }}</p>
        </div>
      {{ end }}
      {{ if and .showTagCloud $.Tags }}
        <div class="sidebar-tags">
          <h4>标签</h4>
          {{ range $.Tags }}
            <a href="{{ .Link }}">{{ .Name }}</a>
          {{ end }}
        </div>
      {{ end }}
    </aside>
  {{ end }}
{{ end }}

{{/* 自定义 CSS：必须用 safeCSS，否则被转义 */}}
{{ with .Site.CustomConfig.customCSS }}
  <style>{{ safeCSS . }}</style>
{{ end }}
```

> 统计代码（Google Analytics、百度统计、Plausible、Umami 等）由 Gridea Pro 的 SEO 设置统一注入，主题不需要再提供配置项。

---

## 5. 内置函数参考

Go Templates 提供以下内置函数：

| 函数 | 说明 | 示例 |
|---|---|---|
| `and` | 逻辑与（Go 1.18 起短路） | `{{ if and .A .B }}` |
| `or` | 被 Gridea Pro 覆盖，见下表 | |
| `not` | 逻辑非 | `{{ if not .IsTop }}` |
| `len` | 长度 | `{{ len .Posts }}` |
| `index` | 索引访问 | `{{ index .Posts 0 }}` |
| `slice` | 切片 | `{{ slice .Posts 0 3 }}` |
| `print` | 等同 fmt.Sprint | `{{ print .A .B }}` |
| `printf` | 等同 fmt.Sprintf | `{{ printf "%d篇" (len .Posts) }}` |
| `println` | 等同 fmt.Sprintln | `{{ println .Title }}` |
| `html` | HTML 转义 | `{{ html .RawString }}` |
| `urlquery` | URL 编码 | `{{ urlquery .Tag.Name }}` |
| `js` | JS 字符串转义 | `{{ js .Title }}` |
| `call` | 调用函数值 | `{{ call .FuncField .Arg }}` |
| `eq` | 等于 | `{{ if eq .A "value" }}` |
| `ne` | 不等于 | `{{ if ne .Count 0 }}` |
| `lt` | 小于 | `{{ if lt .Count 10 }}` |
| `le` | 小于等于 | `{{ if le .Count 10 }}` |
| `gt` | 大于 | `{{ if gt .Count 0 }}` |
| `ge` | 大于等于 | `{{ if ge .Count 5 }}` |

**eq 的多值比较：** `eq` 可以接受多个参数，等价于 OR 比较：

```go-template
{{/* 等价于 .Status == "a" || .Status == "b" || .Status == "c" */}}
{{ if eq .Status "a" "b" "c" }}
  匹配到了其中一个值
{{ end }}
```

**index 访问嵌套结构：**

```go-template
{{/* 获取第一篇文章 */}}
{{ $first := index .Posts 0 }}
<h1>{{ $first.Title }}</h1>

{{/* 访问 map 类型的配置 */}}
{{ index .Site.CustomConfig "customField" }}
```

---

## 6. Gridea Pro 自定义函数/Filter

Go 渲染器注册的函数以 `backend/internal/template/funcs.go` 为准，**只有下面这些**：

| 函数 | 签名 | 示例 |
|---|---|---|
| `safeHTML` | `safeHTML string` | `{{ safeHTML .ThemeConfig.FooterInfo }}` |
| `safeCSS` | `safeCSS string` | `{{ safeCSS .Site.CustomConfig.customCSS }}` |
| `safeJS` | `safeJS string` | `{{ safeJS .Site.CustomConfig.customJS }}` |
| `safeURL` | `safeURL string` | `<a href="{{ safeURL .Site.CustomConfig.rssLink }}">` |
| `formatDate` | `formatDate time.Time format` | `{{ formatDate .Post.Date "YYYY-MM-DD" }}` |
| `default` | `default 默认值 值` | `{{ default "#2563eb" .Site.CustomConfig.primaryColor }}` |
| `truncate` | `truncate 长度 string` | `{{ truncate 120 .Post.Description }}` |
| `join` | `join 分隔符 []string` | `{{ join ", " .Memo.Tags }}`（只接受 `[]string`） |
| `empty` / `notEmpty` | 判断空字符串、空切片 | `{{ if notEmpty .Site.CustomConfig.hero }}` |
| `or` | 返回第一个非空值（**覆盖了**内置 `or`，参数全部求值；nil 指针会被当成有值，**不要用它判断指针**，见第 3 节坑 #3） | `{{ or .Post.Feature "/images/cover.jpg" }}` |
| `now` | 返回当前 **Unix 秒数（int64）** | 只适合做缓存参数：`main.css?v={{ now }}` |
| `urlJoin` | `urlJoin 片段...` | `{{ urlJoin "/tag" .Tag.Slug }}` |

> ❌ **没有** `date`、`readingTime`、`wordCount`、`excerpt`、`stripHTML` 这些函数，写了会在解析阶段报
> `function "xxx" not defined`。对应数据引擎已经算好：阅读时长 `.Post.Stats.Text` / `.Post.Stats.Minutes`，
> 字数 `.Post.Stats.Words`，摘要 `.Post.Abstract`（HTML），纯文本描述 `.Post.Description`。

### formatDate 详解

`formatDate` 第一个参数**必须是 `time.Time`**，格式可以写 `YYYY-MM-DD` 这类常见写法（会被转换成 Go 布局），也可以直接写 Go 布局：

```go-template
{{ formatDate .Post.Date "YYYY-MM-DD" }}      {{/* 2026-02-27 */}}
{{ formatDate .Post.Date "2006年01月02日" }}   {{/* 2026年02月27日 */}}
{{ .Post.Date.Format "Jan 2, 2006" }}         {{/* time.Time 自带的 Format 方法也能用 */}}
{{ .Post.DateFormat }}                        {{/* 按站点日期格式已经格式化好的字符串，展示首选 */}}
```

🔴 `now` 返回的是 int64，`{{ formatDate now "YYYY" }}` 会报错。页脚年份没有直接可用的 time.Time，
建议只写站点名（`&copy; {{ .ThemeConfig.SiteName }}`），或者用 `.ThemeConfig.FooterInfo` 让用户自己填。

### 使用示例

```go-template
{{/* 文章摘要卡片 */}}
<div class="post-summary">
  <h2>{{ .Post.Title }}</h2>
  <div class="excerpt">{{ .Post.Abstract }}</div>
  <div class="meta">
    <span>{{ .Post.Stats.Words }} 字</span>
    <span>{{ .Post.Stats.Text }}</span>
  </div>
</div>
```

> meta description、Open Graph、JSON-LD 由引擎在 `</head>` 前自动注入，模板里**不要**再写，详见 `seo-and-meta.md`。

---

## 7. 完整主题模板示例

完整、可直接运行的 Go Templates 主题见 **`assets/starters/go-templates/`**（由 `scripts/scaffold_theme.py --engine go` 生成，
并用 Gridea Pro 的真实渲染器测过全部页面）。它的结构：

```
my-theme/
├── config.json                 # "engine": "go"
├── assets/styles/main.css
└── templates/
    ├── includes/               # 只有这个目录会作为组件加载，模板名 = 文件名
    │   ├── head.html           # charset、viewport、favicon、样式、customCSS
    │   ├── header.html
    │   ├── footer.html
    │   ├── pagination.html
    │   └── post-card.html
    ├── index.html  blog.html  post.html  archives.html
    ├── tags.html  tag.html  categories.html  category.html
    ├── links.html  memos.html  404.html
    └── pages/about.html        # 独立页面 → /about/
```

每个页面都是完整的 HTML 骨架，用 `template` 组装组件：

```go-template
<!DOCTYPE html>
<html lang="{{ default "zh-CN" .ThemeConfig.Language }}">
<head>
    {{ template "head" . }}
    <title>{{ .ThemeConfig.SiteName }}</title>
</head>
<body class="home">
    {{ template "header" . }}
    <main class="site-main">
        {{ range .Posts }}
            {{ template "post-card" . }}   {{/* range 里的 . 是单篇文章 */}}
        {{ else }}
            <p class="empty">还没有文章</p>
        {{ end }}
        {{ template "pagination" . }}
    </main>
    {{ template "footer" . }}
</body>
</html>
```

`includes/head.html`：

```go-template
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="/favicon.ico">
<link rel="stylesheet" href="/styles/main.css">
{{ with .Site.CustomConfig.primaryColor }}<style>:root { --color-primary: {{ safeCSS . }}; }</style>{{ end }}
{{ with .Site.CustomConfig.customCSS }}<style>{{ safeCSS . }}</style>{{ end }}
```

要点：

- 页面找 `name.html`，找不到再找 `name.gohtml`；`pages/<slug>.html` 渲染到 `/<slug>/`
- 组件调用写 `{{ template "head" . }}`，**不要**写成 `{{ template "includes/head.html" . }}`
- 没有 `base.html` 继承；`{{ template "base" . }}` 会报 `no such template "base"`
- 样式路径不带 `assets/` 前缀：`/styles/main.css`

---

## 8. 从 Jinja2/EJS 迁移速查表

从其他引擎迁移到 Go Templates 时，以下对照表覆盖最常见的语法转换：

### 模板结构

| 操作 | Jinja2 / EJS | Go Templates |
|------|-------------|--------------|
| 模板继承 | `{% extends "base.html" %}` | 🔴 不支持。每页写完整骨架 + `{{ template "head" . }}` |
| 内容块 | `{% block content %}...{% endblock %}` | 🔴 不支持。用 `{{ define "xxx" }}...{{ end }}` 代替 |
| 包含组件 | `{% include "partials/header.html" %}` | `{{ template "header" . }}` 🔴 末尾必须带 `.`；文件放 `templates/includes/header.html` |
| 变量输出 | `{{ post.title }}` | `{{ .Post.Title }}` 🔴 PascalCase |
| 配置访问 | `{{ theme_config.primaryColor }}` | `{{ .Site.CustomConfig.primaryColor }}`（或 `index`）🔴 不是 `.ThemeConfig` |
| 站点名 | `{{ config.siteName }}` | `{{ .ThemeConfig.SiteName }}` 🔴 没有 `.Config` |

### 循环与条件

| 操作 | Jinja2 / EJS | Go Templates |
|------|-------------|--------------|
| 循环 | `{% for post in posts %}` | `{{ range .Posts }}` 🔴 `.` 变为当前元素 |
| 循环+索引 | `{{ forloop.Counter0 }}` | `{{ range $i, $post := .Posts }}` 用 `$i` |
| 空判断 | `{% if not posts %}` | `{{ if not .Posts }}` 或 `{{ if empty ... }}` |
| 截断 | `{{ post.description\|truncatechars:200 }}` | `{{ truncate 200 .Post.Description }}` 🔴 函数前置 |
| 日期 | `{{ post.dateFormat }}` | `{{ .Post.DateFormat }}` 或 `{{ formatDate .Post.Date "YYYY-MM-DD" }}` |
| HTML 输出 | `{{ post.content\|safe }}` | `{{ .Post.Content }}` (已标记安全) 或 `{{ safeHTML .Var }}` |
| 字符串比较 | `{% if tag.name == "tech" %}` | `{{ if eq .Tag.Name "tech" }}` 🔴 函数式比较 |
| 长度 | `{{ posts\|length }}` | `{{ len .Posts }}` |

### 数据安全

| 场景 | 处理方式 |
|------|---------|
| 系统字段（.Post.Content） | 直接输出，已标记 `template.HTML` |
| CustomConfig 中的 HTML | `{{ safeHTML (index .Site.CustomConfig "xxx") }}` |
| CustomConfig 中的 CSS | `{{ safeCSS (index .Site.CustomConfig "customCss") }}` |
| 普通字符串 | 自动转义，无需处理 |

---

> **提示：** Go Templates 语法严格，任何拼写错误（如字段名大小写不对）都会导致渲染失败。
> 开发时用 `python scripts/render_test.py <主题目录> --gridea-pro <Gridea Pro 源码目录>` 走一遍真实渲染器。

## 读取带文章选择器的列表

参考主题的首页使用 [featured 配置](theme-config-schema.md#数组配置)。选择器显示文章标题，模板拿到的是网址。用独立的文案字段控制显示文字，链接或文案为空时跳过这一项。

```gotemplate
{{ range .Site.CustomConfig.featured }}
    {{ if and .text .url }}<p><a href="{{ .url }}">{{ .text }}</a></p>{{ end }}
{{ end }}
```

## 读取 Agent 搜索入口

包含 [GEO 设置](seo-and-meta.md#8-geo-与-agent-搜索) 的版本提供 `.ThemeConfig.AgentSearchEndpoint`。仅在显示自定义提示时读取该值。以下示例按纯文本展示查询模板，不重复写入 head；关闭搜索时隐藏提示。

```gotemplate
{{ with .ThemeConfig.AgentSearchEndpoint }}<code>{{ . }}</code>{{ end }}
```
