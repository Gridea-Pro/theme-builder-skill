# Gridea Pro 主题配置声明规范 (config.json)

> 本文件描述主题 config.json 的完整格式、字段类型和最佳实践。Gridea Pro 根据此文件自动生成 GUI 设置面板，用户无需编写代码即可配置主题。

## 目录

1. [为什么 config.json 重要](#为什么-configjson-重要)
2. [config.json 完整格式](#configjson-完整格式)
3. [字段详解](#字段详解)
4. [支持的配置类型](#支持的配置类型) · [数组配置](#数组配置) · [用 MCP 修改列表](#用-mcp-修改列表)
5. [分组 (group) 机制](#分组-group-机制)
6. [在模板中访问配置值](#在模板中访问配置值)
7. [完整示例](#完整示例)
8. [最佳实践](#最佳实践)

---

## 为什么 config.json 重要

config.json 是主题与 Gridea Pro 之间的契约：

1. **主题识别**：Gridea Pro 通过此文件识别有效主题，无此文件则不加载
2. **GUI 面板生成**：`customConfig` 数组中的每一项自动渲染为设置面板中的表单控件（输入框、文本域、下拉框、开关、图片上传）
3. **模板变量注入**：用户设置按[引擎的变量规则](#在模板中访问配置值)注入模板
4. **引擎声明**：`engine` 字段决定使用哪个模板引擎渲染

---

## config.json 完整格式

```json
{
  "name": "主题英文名",
  "version": "1.0.0",
  "author": "作者名",
  "description": "主题简短描述",
  "engine": "jinja2",
  "customConfig": [
    {
      "name": "字段标识符",
      "label": "GUI 中显示的标签",
      "group": "所属分组名",
      "type": "字段类型",
      "value": "默认值",
      "note": "帮助说明文字（可选）",
      "options": []
    }
  ]
}
```

---

## 字段详解

### 顶层字段

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `name` | string | 是 | 主题唯一标识符，使用英文短横线命名（如 `"my-theme"`） |
| `version` | string | 推荐 | 语义化版本号（如 `"1.0.0"`） |
| `author` | string | 推荐 | 作者名称 |
| `description` | string | 推荐 | 主题简短描述，显示在主题选择界面 |
| `engine` | string | **必需** | 模板引擎：`"jinja2"`、`"go"`、`"ejs"`。旧写法 `templateEngine` 仍可识别但 `engine` 优先；不写时 Gridea Pro 按模板文件猜测，容易猜错 |
| `customConfig` | array | 否 | 自定义配置项数组，每项生成一个 GUI 控件 |

### customConfig 子项字段

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `name` | string | 是 | 字段标识符，也是模板读取自定义设置时的键名。**必须唯一，使用 camelCase** |
| `label` | string | 是 | GUI 面板中显示的标签文字 |
| `group` | string | 否 | 分组名称，相同 group 的配置项在 GUI 中归入同一分组 |
| `type` | string | 是 | 配置类型（决定渲染什么 GUI 控件），见下方类型表 |
| `value` | varies | 是 | 默认值，类型随 `type` 变化 |
| `note` | string | 否 | 帮助文字，显示在控件下方，引导用户填写 |
| `options` | array | 条件 | `select` 和 `radio` 必需。每项提供 label 和 value |

---

## 支持的配置类型

> ⚠️ **只有下表中的 type 会被设置面板渲染**（逐条对照 `CustomSetting.vue` 的 v-if 分支核对）。写其他类型不会报错，但设置面板中只显示标题、**控件空白，用户无法配置**。

| type 值 | 渲染的 GUI 控件 | 值类型 | 额外字段 | 说明 |
|---------|-----------------|--------|----------|------|
| `input` | 单行文本输入框 | string | `card` 可选 | 短文本：标题、链接等 |
| `input` + `"card": "color"` | **取色器** | string | — | 颜色首选写法，值为 HEX（如 `#2563eb`） |
| `input` + `"card": "post"` | 文章选择器 | string | — | 保存网址字符串，匹配已发布文章时显示标题 |
| `textarea` | 多行文本域 | string | — | 长文本：自定义 CSS / JS、多行文案、注入代码 |
| `select` | 下拉选择框 | string | `options` **必需** | `options` 为 `[{"label":"显示名","value":"实际值"}]` 数组 |
| `radio` | 单选下拉框 | string | `options` **必需** | 当前与 `select` 使用同一控件 |
| `toggle` / `switch` | 开关 | boolean | — | 两者等价，值为 `true` 或 `false` |
| `markdown` | Markdown 编辑器 | string | — | 带编辑器的长文本 |
| `picture-upload` / `picture` / `image` | 图片上传控件 | string | — | 三者等价，值为图片路径字符串 |
| `array` | 可增删的卡片列表 | array | `arrayItems` **必需** | 见下方「数组配置」 |

`card` 只在 `type: input` 上生效，合法值仅 `color` 和 `post`。

### ❌ 无效类型与替代方案

以下类型**GUI 不支持**，请按对照表替换：

| ❌ 无效 type | ✅ 替代方案 |
|-------------|------------|
| `boolean` | `toggle`（语义相同） |
| `color` | `input` 加 `"card": "color"`，渲染真正的取色器 |
| `code` | `textarea` |
| `number` | `select`（枚举常用值）或 `input`；**模板中比较前必须 `\|default:N\|to_int`**（GUI 保存的值是字符串） |

### 数组配置

通用列表编辑器见 [Gridea Pro #181](https://github.com/Gridea-Pro/gridea-pro/pull/181)。若目标客户端未包含此改动，列表里的文章选择器、多行文本和单选下拉框需在对应版本实测。兼容旧版时可以保留原字段名，用普通 `input` 填写网址。

每个列表用 `arrayItems` 定义行内字段，`value` 是对象数组。字段名由主题决定，同层内必须唯一。下面是三套参考主题共用的首页推荐阅读配置。

```json
{
  "name": "featured",
  "label": "推荐阅读",
  "group": "首页",
  "type": "array",
  "value": [],
  "arrayItems": [
    { "name": "text", "label": "推荐文案", "type": "textarea", "value": "" },
    { "name": "url", "label": "关联文章", "type": "input", "card": "post", "value": "" }
  ]
}
```

| 列表子项 | 保存的值与编辑行为 |
|---|---|
| `input`、`textarea` | 字符串。单个普通输入项适合短句列表 |
| `input` + `card: post` | 可按标题或网址搜索已发布文章，也可手动填入链接。保存网址字符串，未匹配时显示原链接，清空后为 `""` |
| `select`、`radio` | 必须声明非空 `options`。列表中保留所选 `value` 的原始类型，能识别旧版保存的字符串。顶层控件写回字符串 |
| `switch`、`toggle` | JSON 布尔值，关闭用 `false` |
| `picture-upload`、`picture`、`image` | 图片路径字符串，使用与顶层相同的上传控件 |

子项支持 `label`、`note` 和 `value`。新增行时逐项复制默认值，包括 `0` 与 `false`。未提供默认值时，开关初始为 `false`，其余初始为 `""`。给枚举字段提供明确的有效默认值。只在顶层使用取色器、Markdown 编辑器和数组，列表里不支持嵌套列表。

文章字段继续沿用旧字段名即可。需要链接到具体文章时，使用文章的公开网址或以单个 `/` 开头的站内路径，避免把标题、ID 或 slug 写入链接。文章路径可由用户配置，不要写死 `/post/`。模板直接使用该字符串作为链接，展示文案单独保存。参见 [Jinja2](jinja2-guide.md#读取带文章选择器的列表)、[Go](go-templates-guide.md#读取带文章选择器的列表)、[EJS](ejs-guide.md#读取带文章选择器的列表)。

### 站点级 GEO 设置

llms.txt、Agent 搜索开关和公开网址由站点统一管理，不在主题 customConfig 重复声明。通过 [GEO 分区](seo-and-meta.md#8-geo-与-agent-搜索)配置，读取模板变量时使用 `agentSearchEndpoint`。

### 用 MCP 修改列表

1. 用 `get_theme_config` 读取当前 `themeName` 和 `customConfig`，从 `list_themes` 找到 `folder` 与之相同的主题，核对字段声明。仅在用户值缺失时采用声明的默认值。空数组、空字符串、零和关闭状态都是有效用户值。
2. 复制整个目标列表，只编辑指定行，保留其他字段与顺序。顶层按键更新，**一个数组会整体替换，包括每一行**。在写入之前比较前后差异，即使行数相同也要检查是否丢掉了其他字段。
3. 将改动的顶层键序列化为 `configJson` 字符串，调用 `update_theme_custom_config`。下面的示例假设最终只需保留这两条，实际操作应基于读到的数据生成。

```json
{
  "configJson": "{\"featured\":[{\"text\":\"设计主题\",\"url\":\"/post/theme/\"},{\"text\":\"写作笔记\",\"url\":\"/notes/\"}]}"
}
```

4. 检查工具声明是否有 `confirmArrayShrink`（[Gridea Pro #182](https://github.com/Gridea-Pro/gridea-pro/pull/182)）。仅在用户明确要求删减或清空时，才将此布尔参数作为 `configJson` 的同级参数传入。旧版没有这项保护，客户端仍须在写入前核对删除意图。遇到错误先检查字段路径，勿自动确认重试。
5. 回读 `get_theme_config` 核对数据，再做本地渲染。保存主题设置不会发布博客。

### 数字配置的完整模式

```json
{ "name": "recentCount", "label": "首页最近条数", "type": "select", "value": "8",
  "options": [ {"label":"5 条","value":"5"}, {"label":"8 条","value":"8"}, {"label":"10 条","value":"10"} ] }
```

```jinja2
{# 字符串 "8" 与整数 loop.index 比较前必须转型；default 兜底用户从未保存过配置的情况 #}
{% if loop.index <= theme_config.recentCount|default:8|to_int %}...{% endif %}
```

### 各类型详细示例

#### input — 单行文本

```json
{
  "name": "subtitle",
  "label": "副标题",
  "group": "基础设置",
  "type": "input",
  "value": "",
  "note": "显示在站点名称下方的一句话"
}
```

#### textarea — 多行文本

```json
{
  "name": "customCss",
  "label": "自定义 CSS",
  "group": "高级设置",
  "type": "textarea",
  "value": "",
  "note": "在此处添加自定义 CSS 样式代码"
}
```

#### input 普通颜色输入（更推荐 `"card": "color"` 取色器）

```json
{
  "name": "primaryColor",
  "label": "主题色",
  "group": "外观设置",
  "type": "input",
  "value": "#3366ff",
  "note": "HEX 颜色，如 #3366ff。链接、按钮等元素的主要颜色"
}
```

#### toggle — 开关

```json
{
  "name": "showSidebar",
  "label": "显示侧边栏",
  "group": "布局设置",
  "type": "toggle",
  "value": true,
  "note": "关闭后首页将采用全宽布局"
}
```

#### select — 下拉选择

```json
{
  "name": "headerStyle",
  "label": "顶栏样式",
  "group": "布局设置",
  "type": "select",
  "value": "fixed",
  "options": [
    { "label": "固定顶部", "value": "fixed" },
    { "label": "跟随滚动", "value": "static" },
    { "label": "隐藏", "value": "hidden" }
  ],
  "note": "选择页面顶栏的显示方式"
}
```

#### picture-upload — 图片上传

```json
{
  "name": "bannerImage",
  "label": "首页横幅图",
  "group": "外观设置",
  "type": "picture-upload",
  "value": "",
  "note": "推荐尺寸 1920×600"
}
```

#### textarea 兼作代码注入（没有 code 类型）

```json
{
  "name": "headerScript",
  "label": "头部注入代码",
  "group": "高级设置",
  "type": "textarea",
  "value": "",
  "note": "将在 </head> 标签前注入，可用于添加统计代码、自定义 meta 标签等"
}
```

#### 多条候选列表

条目只有一两个文本字段时，用 `array` 加 `input` 子项最直观；只要一列纯文本，也可以用 `textarea` 每行一条，前端 JS `split('\n')`：

```json
{
  "name": "subtitleList",
  "label": "副标题候选",
  "group": "基础设置",
  "type": "array",
  "value": [{ "text": "第一条文案" }, { "text": "第二条文案" }],
  "arrayItems": [{ "name": "text", "label": "文案", "type": "input" }]
}
```

---

## 分组 (group) 机制

`group` 字段将配置项归入同一面板，按分组切换显示。

### 工作原理

- 相同 `group` 值的配置项自动归入同一面板
- 面板标题即 `group` 值
- 面板按配置项出现的先后顺序排列
- 未设置 `group` 的配置项归入默认分组

### 推荐分组方案

| 分组名 | 包含内容 |
|--------|----------|
| 基础设置 | 副标题、页脚标语 |
| 外观设置 | 主题色、强调色、背景色、字体、横幅图 |
| 布局设置 | 侧边栏开关、顶栏样式、列表布局、内容宽度 |
| 社交设置 | 社交链接、GitHub 用户名 |
| 高级设置 | 自定义 CSS、头部注入代码、底部注入代码 |

---

## 在模板中访问配置值

自定义设置按 `name` 访问。Jinja2 使用 `theme_config`，Go 使用 `.Site.CustomConfig`，EJS 使用 `site.customConfig`。

### Jinja2 (Pongo2)

```jinja2
{# 访问主题色 #}
<style>
  :root {
    --primary-color: {{ theme_config.primaryColor }};
  }
</style>

{# 条件判断布尔值 #}
{% if theme_config.showSidebar %}
  {% include "partials/sidebar.html" %}
{% endif %}

{# 输出代码注入 #}
{{ theme_config.headerScript|safe }}

{# 带默认值 #}
{{ theme_config.subtitle|default:"" }}
```

### Go Templates

自定义配置在 `.Site.CustomConfig`（map）里，**不在** `.ThemeConfig`（那是只有内置字段的结构体，访问不存在的字段会报错）：

```go
{{/* 访问主题色：map 键可以用点号，也可以用 index */}}
<style>
  :root {
    --primary-color: {{ safeCSS .Site.CustomConfig.primaryColor }};
  }
</style>

{{/* 条件判断布尔值（键不存在时为假，不报错） */}}
{{ if .Site.CustomConfig.showSidebar }}
  {{ template "sidebar" . }}
{{ end }}

{{/* 输出代码注入：必须用 safeHTML，否则被转义 */}}
{{ safeHTML (index .Site.CustomConfig "headerScript") }}
```

### EJS

EJS 拿到的是 JSON 化的数据，自定义配置在 `site.customConfig`，内置站点设置在 `themeConfig`（**没有** `theme_config` / `config`）：

```ejs
<!-- 访问主题色 -->
<style>
  :root {
    --primary-color: <%= site.customConfig.primaryColor %>;
  }
</style>

<!-- 条件判断布尔值 -->
<% if (site.customConfig.showSidebar) { %>
  <%- include('./includes/sidebar') %>
<% } %>

<!-- 输出代码注入 -->
<%- site.customConfig.headerScript %>
```

### 重要区分

| 访问对象 | Jinja2 | Go Templates | EJS |
|----------|--------|--------------|-----|
| 站点名称（内置） | `config.siteName` / `theme_config.siteName` | `.ThemeConfig.SiteName` | `themeConfig.siteName` |
| 站点域名（内置） | `config.domain` | `.ThemeConfig.Domain` | `themeConfig.domain` |
| 头像 | `config.avatar` | `.Site.CustomConfig.avatar` | `site.customConfig.avatar` |
| 主题色（自定义） | `theme_config.primaryColor` | `.Site.CustomConfig.primaryColor` | `site.customConfig.primaryColor` |
| 侧边栏开关（自定义） | `theme_config.showSidebar` | `.Site.CustomConfig.showSidebar` | `site.customConfig.showSidebar` |
| 友链 | `links` | `.Site.CustomConfig.links` | `site.customConfig.links` |

**Jinja2 的合并规则**（`jinja2_renderer.go`）：`theme_config` = 内置站点字段 + customConfig，**同名时内置字段优先**；`config` / `site` = customConfig + theme_config 的键。所以：

- 自定义项**不要**和内置字段同名（`siteName`、`domain`、`showFeatureImage`、`postPageSize`、`dateFormat`、`language` 等），否则 Jinja2 里用户填的值会被内置值盖住、永远读不到。`validate_syntax.py` 会对 Jinja2 主题给出警告
- 每页文章数、文章 / 标签路径、日期格式由 Gridea Pro 的站点设置管理（`postPageSize`、`postPath`、`tagPath`、`dateFormat` …），主题不要再声明同类配置

### 配置值存在哪里

用户在设置面板保存的值写在站点目录的 `config/theme_setting.json`（`themeCustomConfigs` 下按主题目录名分别保存，共用设置放在 `sharedConfig`），渲染时和主题 config.json 里的默认 `value` 合并，用户值优先。

---

## 完整示例

以下是一个功能较完整的主题 config.json 示例：

```json
{
  "name": "aurora-theme",
  "version": "2.1.0",
  "author": "Theme Dev",
  "description": "极光主题 —— 简约优雅的 Gridea Pro 博客主题",
  "engine": "jinja2",
  "customConfig": [
    {
      "name": "subtitle",
      "label": "副标题",
      "group": "基础设置",
      "type": "input",
      "value": "一个热爱技术的博客",
      "note": "显示在站点名称下方"
    },
    {
      "name": "postsPerPage",
      "label": "每页文章数",
      "group": "基础设置",
      "type": "input",
      "value": "10",
      "note": "建议 5-20 之间"
    },
    {
      "name": "dateFormat",
      "label": "日期显示格式",
      "group": "基础设置",
      "type": "select",
      "value": "YYYY-MM-DD",
      "options": [
        { "label": "2026-02-27", "value": "YYYY-MM-DD" },
        { "label": "02/27/2026", "value": "MM/DD/YYYY" },
        { "label": "2026年2月27日", "value": "YYYY年M月D日" }
      ]
    },
    {
      "name": "primaryColor",
      "label": "主题色",
      "group": "外观设置",
      "type": "input",
      "value": "#6366f1",
      "note": "链接、按钮、选中态等元素的颜色"
    },
    {
      "name": "accentColor",
      "label": "强调色",
      "group": "外观设置",
      "type": "input",
      "value": "#f59e0b",
      "note": "标签、徽标等醒目元素的颜色"
    },
    {
      "name": "bannerImage",
      "label": "首页横幅图",
      "group": "外观设置",
      "type": "picture-upload",
      "value": "",
      "note": "留空则不显示横幅。推荐尺寸 1920×600"
    },
    {
      "name": "showSidebar",
      "label": "显示侧边栏",
      "group": "布局设置",
      "type": "toggle",
      "value": true,
      "note": "关闭后页面采用单栏全宽布局"
    },
    {
      "name": "headerStyle",
      "label": "顶栏样式",
      "group": "布局设置",
      "type": "select",
      "value": "fixed",
      "options": [
        { "label": "固定顶部", "value": "fixed" },
        { "label": "跟随滚动", "value": "static" },
        { "label": "透明悬浮", "value": "transparent" }
      ]
    },
    {
      "name": "contentWidth",
      "label": "内容区最大宽度",
      "group": "布局设置",
      "type": "select",
      "value": "800",
      "options": [
        { "label": "窄 (680px)", "value": "680" },
        { "label": "标准 (800px)", "value": "800" },
        { "label": "宽 (960px)", "value": "960" }
      ]
    },
    {
      "name": "githubUsername",
      "label": "GitHub 用户名",
      "group": "社交设置",
      "type": "input",
      "value": "",
      "note": "填写后在页脚显示 GitHub 图标链接"
    },
    {
      "name": "twitterUsername",
      "label": "Twitter / X 用户名",
      "group": "社交设置",
      "type": "input",
      "value": "",
      "note": "不含 @ 符号"
    },
    {
      "name": "customCss",
      "label": "自定义 CSS",
      "group": "高级设置",
      "type": "textarea",
      "value": "",
      "note": "此处的 CSS 会追加到主题样式末尾，可覆盖默认样式"
    },
    {
      "name": "headerScript",
      "label": "头部注入代码",
      "group": "高级设置",
      "type": "textarea",
      "value": "",
      "note": "在 </head> 前注入。可添加统计代码（Google Analytics、百度统计等）"
    },
    {
      "name": "footerScript",
      "label": "底部注入代码",
      "group": "高级设置",
      "type": "textarea",
      "value": "",
      "note": "在 </body> 前注入。可添加评论系统、客服组件等"
    }
  ]
}
```

---

## 最佳实践

### 1. 为每个配置项提供合理默认值

用户安装主题后应该开箱即用。所有 `value` 字段设置好默认值，确保即使用户不做任何修改，主题也能正常显示。

### 2. 使用有意义的 name

`name` 字段是程序标识符，在模板中通过 `theme_config.<name>` 引用：
- 使用 camelCase 命名：`primaryColor`、`showSidebar`
- 含义明确：`postsPerPage` 优于 `num`
- 避免与内置变量冲突：不要使用 `siteName`、`domain` 等已被 `config` 占用的名称

### 3. 编写清晰的 label 和 note

`label` 是用户在 GUI 中看到的名称，必须简洁明了。`note` 提供补充说明：
- label：`"主题色"`
- note：`"链接、按钮等元素的主要颜色"`

### 4. 合理使用分组

- 配置项超过 5 个时务必分组
- 分组名称简短（2-4 个字）
- 高频配置放在前面的分组
- "高级设置"放在最后

### 5. select 类型提供 3-5 个选项

选项太少不如用 boolean，太多用户难以选择。每个 option 的 `label` 要有直觉性：
- 好：`{ "label": "窄 (680px)", "value": "680" }`
- 差：`{ "label": "680", "value": "680" }`

### 6. 敏感默认值

- `toggle` 类型默认 `true`（开启功能）——用户更倾向于关掉不需要的，而非发现功能没开
- `color` 类型提供视觉协调的默认色值
- `number` 类型设置合理范围的中间值

### 7. 注入代码使用 safe 过滤器

`textarea` 类型的值如果包含 HTML/JS/CSS，在 Jinja2 中输出时必须加 `|safe`：

```jinja2
{# 正确 #}
{{ theme_config.headerScript|safe }}
{{ theme_config.customCss|safe }}

{# 错误 — HTML/JS 会被转义为纯文本 #}
{{ theme_config.headerScript }}
```
