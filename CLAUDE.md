# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

This is **not** a Gridea theme or a software project to build/test. It is a **Claude Skill package** (`gridea-theme-builder`) that teaches Claude how to author Gridea Pro blog themes. The deliverable is `SKILL.md` + `references/` + `scripts/` + `assets/`, consumed as a skill — there is no build system, no package manager, no test suite for the repo itself.

When a user asks you to create/modify a Gridea theme, follow the workflow in `SKILL.md`. When the user asks you to edit this skill (improve docs, fix a script, add a reference), treat it as a content/script edit task.

## Repository layout

- `SKILL.md` — entry point and workflow contract. The 5-step workflow and "关键规则" section at the bottom are load-bearing; don't paraphrase them away when editing.
- `references/` — documentation Claude reads on demand while authoring a theme. `template-variables.md` is the single most important file (per SKILL.md, ~80% of render errors come from wrong variable names). Engine-specific guides: `jinja2-guide.md`, `go-templates-guide.md`, `ejs-guide.md`.
- `scripts/` — Python tools invoked during theme authoring:
  - `scaffold_theme.py <name> --engine jinja2|go|ejs [--output-dir ./themes]` — generate a starter theme. The templates live inside the script (`JINJA2_TEMPLATES` / `GO_TEMPLATES` / `EJS_TEMPLATES`); it does not read `assets/starters/`.
  - `validate_syntax.py <theme-dir>` — static checks for tag pairing, engine-specific traps (wrong variable paths, missing components, file extensions), config.json rules, page structure and SEO duplicates. The rules are hard-coded in the script.
  - `render_test.py <theme-dir> [--mock-data …] [--output-dir ./test-output] [--gridea-pro <src>]` — render all pages with mock data, flag render errors and leftover template tags (`{{`, `{%`, `<%`). With `--gridea-pro` it copies `scripts/engine_harness.go.tmpl` into a Gridea Pro checkout and renders through the real engine (needs Go). It covers template rendering only, not the engine's HTML post-processing (SEO injection). Without `engine` in config.json it guesses the engine from file extensions, like Gridea Pro does.
- `assets/starters/{jinja2,go-templates,ejs}/` — a snapshot of `scaffold_theme.py` output (theme name `starter`) for reading. Regenerate after changing the scaffold: `python scripts/scaffold_theme.py starter --engine <engine> --output-dir /tmp/st` and copy over the matching folder.
- `assets/mock-data.json`, `mock-data-empty.json` — fixtures shaped like Gridea Pro's `TemplateData` JSON (`themeConfig`, `site.customConfig`, `posts`, …). The empty variant tests zero posts / null arrays.

## Three template engines, three rule sets

Gridea Pro supports Jinja2 (Pongo2), Go Templates, and EJS. These are not interchangeable — each has a distinct set of footguns enumerated in SKILL.md "关键规则". When editing a reference or script, keep these engine-specific invariants consistent across `SKILL.md`, the engine guide under `references/`, and the corresponding starter under `assets/starters/`:

- **Jinja2/Pongo2**: filter args use colon not parens (`|default:"x"`), `post.date` is already a string, `include` paths are relative to `templates/` root, HTML output needs `|safe`, `theme_config` = built-in fields + customConfig (built-in wins).
- **Go Templates**: the template gets the `TemplateData` struct — `.ThemeConfig.SiteName`, `.Site.CustomConfig.x` (a map; dot or `index`), no `.Config` / `.Now` / `.Links`; components load only from `templates/includes/` by file name; only the functions in `backend/internal/template/funcs.go` exist; `safeHTML`/`safeCSS` for raw content; no template inheritance.
- **EJS**: templates must be `.ejs`; data is the JSON of `TemplateData` (`themeConfig`, `site.customConfig`, `site.utils.now`); the engine fills `posts`/`tags`/`categories`/`memos`/`menus` with `[]`, but `archives`, `themePages`, `relatedPosts` and menu `children` can be `null`, so loops use `(x || [])`; no `require()`.
- **All engines**: SEO tags (description, OG, Twitter, JSON-LD, canonical) are injected by the engine; themes must not duplicate them.
- **Static assets**: the `assets/` prefix is stripped at build time — templates reference `/styles/main.css`, not `assets/styles/main.css`.

## Editing guidelines specific to this skill

- When adding a new variable, trap, or rule, update **all three** of: `SKILL.md` 关键规则 (if it's a must-not-violate rule), the relevant `references/*-guide.md`, and the starter under `assets/starters/` so validation and render tests stay in sync.
- The source of truth is the Gridea Pro code (`backend/internal/template/types.go`, `backend/internal/render/*`, `backend/internal/engine/*`, `frontend/src/views/theme/components/CustomSetting.vue`). When a reference and the code disagree, fix the reference.
- After touching the scaffold, run `render_test.py --gridea-pro` for all three engines with both mock files; CI does the same against Gridea Pro v1.4.0 (pinned in `.github/workflows/ci.yml`). When the docs are updated for a newer Gridea Pro, bump that `ref` in the same PR.
- The skill is written in Chinese. Keep new content in Chinese to match voice unless the user asks otherwise.
