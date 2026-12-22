# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 规范,版本号遵循 [SemVer](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Fixed / Changed

- 对齐 Gridea Pro #183 的 GEO 标签和自定义 Agent 搜索地址，补充 MCP 示例、三种模板变量、静态检查和跨域验收。

- 同步 Gridea Pro 通用列表编辑器的子项类型、文章选择器值格式和 MCP 整组更新流程。校验器检查字段名、控件组合、选项及默认行。三种引擎的参考主题共用可选的推荐阅读列表。

**2026-12-15 · 校验脚本和参考主题补齐（对照 Gridea Pro 自带主题的问题）**

- **Pongo2 否定包含的写法改正**：`not "about" in post.link` 会被解析为 `(not "about") in post.link`，恒为假且不报错（Gridea Pro 自带的 amore-jinja2 因此丢了文章页导航和标签）。`SKILL.md` 关键规则 11 和 `jinja2-guide.md` 原来推荐的正是这个写法，现在都改为 `not ("about" in post.link)`；`validate_syntax.py` 把不加括号的写法报为错误。已在 v1.4.0 真实引擎里验证。
- **跨行标签不再报警告**：Pongo2 本身不允许标签内换行，但 Gridea Pro 的 SanitizingLoader（v1.0 起就有）会在解析前把标签内的换行换成空格，所以跨行的 `{% %}` 和 `{{ }}` 能正常渲染。`validate_syntax.py` 去掉了这条误报警告，`jinja2-guide.md` 的差异 10 和踩坑 2 相应改写，差异 10 补充了标签内连续空格会被合并的提醒。
- **validate_syntax.py**：
  - config.json 没写 `engine`（或写错）时按 Gridea Pro 的规则从模板文件推断引擎，逐文件检查照常进行；以前会跳过全部逐文件检查，重复的 description 之类都查不出来。
  - 否定包含检查也认带过滤器的值（`not link|lower in x`）和括号包住的单个值（`not (link) in x`）；标签里的字符串字面量先去掉再查，`{{ "do not show in list" }}` 不再误报；`engine` 值先去首尾空格（和 Gridea Pro 一致）。
  - 模板自己 `{% set siteTitle %}` 时不再报 siteTitle；`.content` 接了 `striptags`、`truncatechars` 等转成纯文本的过滤器时不再要求 `|safe`。
- **参考主题（三种引擎）**：config.json 里的 `enableDarkMode`、`socialGithub`、`socialTwitter`、`footerSlogan`、`customJS` 原来声明了却没用到，现在都接上：深色模式跟随系统（`<html class="dark-mode-auto">` + CSS 变量），页脚显示标语和社交链接，`customJS` 放在页面末尾（Go 用 `safeJS`）。顶部导航支持一级子菜单（`menu.children`），悬停或键盘聚焦时展开，CSS 注释里写明触屏设备需要主题自己处理。`SKILL.md` 规则 18 补上 safeJS。
- **mock-data.json**：「归档」菜单带两个子菜单，用来测子菜单渲染。
- **render_test.py**：`check_post_nav` 的说明里写明它的局限（链接在页面别处出现时查不出导航缺失）。
- **`assets/starters/`** 用新脚手架重新生成。

**2026-12-15 · 对齐 Gridea Pro 最新代码（Go / EJS 脚手架修复、新功能补齐）**

逐项对照 Gridea Pro 的 `backend/internal/template/types.go`、`backend/internal/render/*`、`backend/internal/engine/*` 和 `CustomSetting.vue` 核对，并用真实渲染器验证。

- **Go 脚手架整站渲染失败**：旧模板用 `{{ template "base" . }}` 和 `partials/`，而 Go 渲染器只从 `templates/includes/` 加载组件、按文件名命名，所有页面都报 `no such template "base"`。现在每页写完整骨架，组件放 `includes/`，变量改用 `.ThemeConfig.SiteName`、`.Site.CustomConfig.x`。
- **EJS 脚手架整站渲染失败**：EJS 渲染器只读 `.ejs` 文件，旧脚手架生成的是 `.html`。现在全部改为 `.ejs`，变量改为 JSON 键名（`themeConfig`、`site.customConfig`、`site.utils.now`），数组循环加 `|| []` 兜底（Go 的空切片会变成 `null`，空站点的归档页原来会报错）。
- **补齐页面**：脚手架新增 `categories`、`category`、`pages/about`，三种引擎都生成引擎会调用的全部 11 个页面。删掉了不会被调用的 `friends.html` 和根目录 `about.html`。
- **config.json**：脚手架去掉了和内置字段同名、在 Jinja2 下永远读不到的 `showFeatureImage`，以及不起作用的 `postsPerPage`。
- **mock 数据改成 TemplateData 结构**：`themeConfig` / `site.customConfig` / `site.utils` / `categories` / `themePages` / `relatedPosts`，菜单带 `openType`，阅读时长改为「N 分钟阅读」（600 字/分钟），评论平台字段改为 `commentPlatform`。
- **render_test.py**：新增 `--gridea-pro <源码目录>`，把 `scripts/engine_harness.go.tmpl` 临时放进 Gridea Pro 源码，调用真实渲染器渲染三种引擎的全部页面；Jinja2 模拟上下文按 `jinja2_renderer.go` 重写；支持 `.gohtml` / `.jinja2` / `.j2` 和 `pages/`；`engine` 字段接受别名和 `templateEngine`。
- **validate_syntax.py**：新增 Go 的 `.Config` / `.Now` / `.Links` / `.ThemeConfig.小写字段` / `formatDate now` / 未知组件名检查，EJS 的 `config.` / `theme_config.` / 全局 `links` / `now` / `.html` 模板检查，Jinja2 的 `config.logo` / `commentSetting.platform` / `siteTitle` 检查；新增 `engine` 字段、arrayItems 子项类型、内置字段同名、`pages/` slug 与保留名、推荐页面、重复 SEO 标签等检查。
- **文档**：
  - `SKILL.md` 关键规则重写，新增引擎声明、SEO 交给引擎、Go 真实可用的函数、EJS 的 `.ejs` / JSON 变量 / null 数组、页面模板名、`pages/` 独立页面、`theme_setting.json` 等规则。
  - `template-variables.md` 新增三引擎变量路径对照、内置站点字段表、全局 `categories`（带 `cover` / `description`）、`post.relatedPosts`、`theme_pages`、`current_category`、菜单 `openType` / `children`；修正阅读时长、自动摘要、`search.json` 的 `date` 字段、页面表。
  - `go-templates-guide.md` / `ejs-guide.md` 改正全部 `.Config` / `config.` 写法和不存在的函数（`date`、`readingTime`、`excerpt` 等），完整示例改为指向已验证的 starter。
  - `seo-and-meta.md` 改写为「引擎自动注入了什么、主题还要写什么」。
  - `theme-architecture.md`、`theme-config-schema.md`、`jinja2-guide.md`、`quality-checklist.md` 同步更新（`engine` 字段、输出路径、`arrayItems` 支持的类型等）。
- **CI**：Go / EJS 也跑渲染测试；新增 `engine-render` job，拉取 Gridea Pro 源码用真实引擎渲染三种脚手架（含空站点数据）。
- **`assets/starters/`** 用新脚手架重新生成。
- **评审后的修正**：
  - Go 脚手架的上下篇导航不再用 `or` 判断：Gridea Pro 覆盖的 `or` 会把 nil 指针当成有值，最新一篇文章的导航整块消失。`go-templates-guide.md` 写明了这个坑，并改正了 `and` / `or` 的短路说明和用到不存在字段（`.Post.Status`、`.Post.WordCount`）的示例。
  - `render_test.py --gridea-pro` 会检查文章页的上一篇 / 下一篇链接有没有输出；config.json 没写 `engine` 时按 Gridea Pro 的规则从文件推断，不再直接退出；真实渲染和报告用同一份 mock 数据；超时给出提示。
  - 测试程序和引擎对齐：归档先按日期排序，`SiteTitle` 只在文章、标签、分类页有值。
  - 三种脚手架的 head 加上 RSS 的 `<link rel="alternate">`（引擎不注入）。
  - 文档：博客列表页路径改为 `/<postPath>/`（默认 `/post/`）；降级页只在 `index` / `post` 出错时生成，其余页面出错是直接跳过；`.SiteTitle` / `siteTitle` 只在文章、标签、分类页有值；哪些数组会是 `null`；SEO 首页标题、description 没有开关、`pages/` description 的写法要求。
  - CI 固定拉取 Gridea Pro v1.4.0。
  - 复审后：上下篇检查不再误报没有“推荐阅读”的主题（mock 第一篇的推荐阅读不再包含它的下一篇）；测试程序的归档页文章列表也按日期排序；引擎推断的 `.html` 嗅探改用 Gridea Pro 同款规则，`engine` 写了无效值时和 Gridea Pro 一样按文件推断并给出警告。

### Added

**2026-08-20 · DSH (DeepSeek Harness) 插件支持**

- 新增 `src/index.ts`：基于官方 `skill-badge` 模式，通过 `ctx.skills.registerProvider()` 注册 `gridea-theme-builder` skill provider，`resourceBase` 指向 bundle 根目录，模型可解析 `references/`、`scripts/`、`assets/` 的相对路径。
- `description` 运行时从 `SKILL.md` frontmatter 自动提取，无需在代码中维护两份。
- 新增 `package.json`、`tsconfig.json`、`cordis.patch.yml`、`overlay.yml` 等插件配置文件。
- 新增 `src/README.md`：DSH 插件安装、测试、卸载的完整文档。
- CI 新增 `check-lib-sync` job：检查 `lib/` 编译产物与 `src/` 源码是否同步。
- 原有 Claude Skill 用法不受影响，所有 Skill 内容文件未改动。

### Fixed / Changed

**2026-08-20 · 开源协议由 GPL-3.0 改为 MIT**

- 本仓库是主题开发的配套工具与模板（提示词、参考文档、Python 脚本、starter 模板），不是产品本体。GPL 的传染性会让用户用 `scaffold_theme.py` 生成的主题也被迫开源，这与本 Skill "降低做主题门槛"的目的相悖。改为 MIT 后，生成的主题归作者所有，可闭源商用。
- Gridea Pro 主项目仍为 GPL-3.0，不受影响。
- 变更范围：`LICENSE` 全文替换、README 徽章与「许可」章节。仓库全部 commit 均由单一作者贡献，无需第三方授权。
**2026-08-20 · customConfig type 白名单对齐真实 GUI（修复 CI 长期红灯）**

- **`type: "color"` 不存在，取色器是 `type: "input"` + `"card": "color"`**：`scaffold_theme.py` 生成的 `config.json` 用了 `type: "color"`，被 `validate_syntax.py` 判为非法 —— 脚手架的产物通不过自己的校验器，CI 三个引擎自 2026-07-09 起全红。现改为 `input` + `card: "color"`，用户拿到的是真正的取色器而不是纯文本框；三个 starter 的 `primaryColor` 同步跟进。
- **校验白名单漏了 6 种 GUI 实际支持的类型**：逐条对照 `CustomSetting.vue` 的 v-if 分支核对后，`radio`、`switch`、`markdown`、`array`、`picture`、`image` 均可正常渲染，此前被误判为非法并给出错误的替代建议。白名单与 `theme-config-schema.md` 的类型表一并重写。
- **新增三条 config.json 校验**：`card` 只允许 `color` / `post`；`type: array` 缺 `arrayItems` 报错（否则面板渲染空卡片）；`select` / `radio` 缺 `options` 报错（否则控件不渲染）。
- **文档补充数组配置写法**：`theme-config-schema.md` 增加 `arrayItems` 的完整示例。

**2026-07-08 · 基于 chatgpt 主题实战（真实引擎渲染）的修正与增强**

- **修正 `post.date` 类型描述（推翻上一轮"修正"）**：Jinja2 / EJS 渲染上下文经 `json.Marshal` 构建，`post.date` / `updatedAt` / `createdAt` 是 **RFC3339 字符串**；仅 Go Templates 直接传 struct 才是 `time.Time`。Jinja2 中对这些字段用 `|date:` 会报错并使整页降级（实战中曾导致首页 + 全部文章页降级）。`template-variables.md` / `jinja2-guide.md`（差异 8 重写）/ `SKILL.md` 规则 6 三处对齐，并给出正确用法：`dateFormat` / `|relative` / 直接输出 / `|slice`。
- **`archives` 分组键为大写 `Year` / `Posts`**（引擎 `ArchiveYearView` 无 json tag）：小写取值静默为空。`template-variables.md` 全局变量表 / 页面表 / 易错表更新。
- **新增 Pongo2 致命差异 13、14**（`jinja2-guide.md` 12 → 14 个）：
  - 13：`not x == y` 解析为 `(not x) == y`，恒 false 且不报错（if 块静默消失），不等判断必须用 `!=`；
  - 14：`loop.*` 由引擎 loader 自动映射到 `forloop.*`（两种写法都可用），但 `loop.length` 无映射不可用。
- **`theme-config-schema.md` 类型表重写**：GUI 实际只渲染 `input` / `textarea` / `select` / `toggle` / `picture-upload` 5 种；删除误列的 `number` / `color` / `boolean` / `code` / `image` / `array`，新增「无效类型 → 替代方案」对照表与数字配置完整模式（select + `|default:N|to_int`）。
- **`jinja2-guide.md` 自定义 filter 表补 `to_int`**：theme_config 数字经 GUI 保存后可能是字符串，与整数比较前必须转型。
- **`theme-architecture.md` 新增《本机调试与配置缓存》**：Gridea Pro 数据目录（`~/Documents/Gridea Pro/`）、主题 config.json 进程级缓存（改 customConfig 声明须重启应用，开发期可复制新目录名绕过）、降级视图识别（grep `fallback-banner`）、"渲染成功 ≠ 内容正确"的内容级验证要求。
- **`SKILL.md`**：工作流 5 步 → 6 步（新增第 6 步真实引擎验证）；关键规则 16 → 21 条（新增 `!=`、archives 大写键、`to_int`、customConfig 类型白名单、config.json 缓存）。
- **`scripts/validate_syntax.py` 新增 3 项静态检查**：`not x == y` 优先级陷阱（ERROR）、日期字段接 `|date:`（ERROR）、customConfig type 白名单（ERROR，附替代建议）。
- **`scripts/render_test.py` mock 精度提升**：`date` filter 严格化（字符串输入直接报错，模拟 Pongo2 真实行为——此前静默通过，测不出整页降级级错误）；`now` 注入 `datetime` 对象（对齐 time.Time，支持 Go layout 常用格式）；归档页注入大写 `Year` / `Posts` 分组数据；补 `to_int` filter 桩。
- **`assets/mock-data*.json`**：文章 `date` / `createdAt` / `updatedAt` 升级为 RFC3339 完整格式（对齐真实上下文，使 `|slice:"5:10"` 等字符串操作语义正确）。
- 回归验证：chatgpt 主题 12/12 通过；存量主题（flavor-theme / simplecho / writecho / muse / amore-jinja2）结果与改动前基线完全一致（零误伤）；注入 3 类真实坑的坏样本全部被新检查拦截。


- `references/template-variables.md`：补齐与 Gridea Pro 真实运行时之间的多处差距：
  - **Post 对象**：补 `id` / `abstract` / `description` / `toc` / `categories` / `tagsString` / `stats` / `prevPost` / `nextPost` / `createdAt` / `updatedAt` / `updatedAtFormat` / `published`；
  - **修正旧文档错误**：`post.date` 实际是 `time.Time`（不是字符串），展示日期首选 `post.dateFormat`；*（勘误：此条已于 2026-07-08 推翻——Jinja2/EJS 上下文经 JSON 序列化，`post.date` 是 RFC3339 字符串，仅 Go Templates 中是 time.Time，见上方条目）*；
  - **新增对象章节**：`Category` / `PostStats` / `SimplePostView`（prevPost / nextPost 的元素类型）；
  - **Tag 对象**：补 `slug` / `usedName`；**Memo 对象**：补 `id` / `tags` / `createdAt` / `createdAtISO` / `dateFormat`；
  - **Pagination**：补 `currentPage` / `totalPages` / `totalPosts` / `hasPrev` / `hasNext` / `prevURL` / `nextURL`，并保留 `prev` / `next` 兼容字段；
  - **全局变量表**：补 `category` / `current_tag`(别名) / `archives` / `links` / `commentSetting` / `site`(`config` 别名)；
  - **新增页面 `category.html`**：每个分类一份，由引擎 `RenderCategoryPages` 自动渲染到 `/category/<slug>/`；同时澄清「**没有 `categories.html`**」——引擎不暴露全站分类索引页和 `categories` 全局数组，要做总览得自己从 `posts[].categories` 聚合；
  - **新增章节《引擎自动生成的输出》**：列出 `/api/search.json`（schema：`[{title, link, date, tags, content}]`，content 已脱 HTML）/ `/feed.xml` / `/atom.xml` / `/sitemap.xml` / `/robots.txt` / `/manifest.json`，以及客户端 fetch 示例；
  - **上下篇导航语义警示**：`prevPost` 在 Gridea Pro 里实际是数组前一项（更新的一篇），与 Hexo / Hugo 习惯相反；从其他生态移植主题时不能照搬「上一篇 = 更早」的标签。
- `assets/mock-data.json`：首篇 mock 文章补 `id` / `abstract` / `description` / `toc` / `categories` / `stats` / `prevPost` / `nextPost` / `createdAt` / `updatedAt` 等新字段；新增 `category` 全局对象供 `category.html` 渲染；标签补 `slug`。
- `scripts/render_test.py`：补 `category.html` 模板的 context 构建分支（注入 `category` + 按 `post.categories` 过滤 posts），与真实运行时对齐。

## [0.1.0] - 2026-04-14

### Added

- 首个版本发布
- `SKILL.md`:Gridea Pro 主题开发专家 Skill 入口,包含 5 步工作流和 16 条关键规则
- 三种模板引擎支持:Jinja2 (Pongo2)、Go Templates、EJS
- `scripts/scaffold_theme.py`:主题脚手架生成器
- `scripts/validate_syntax.py`:模板语法与变量名静态校验
- `scripts/render_test.py`:基于 mock 数据的渲染测试
- `references/`:完整参考文档(变量清单、三大引擎指南、架构、config schema、CSS 模式、SEO、质量清单)
- `assets/starters/`:三种引擎的起始模板
- `assets/mock-data.json` / `mock-data-empty.json`:渲染测试 fixture
- 中文 README,含与 `frontend-design` 等前端设计 Skill 的组合使用方式和 5 个 Prompt 模板
