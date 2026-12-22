#!/usr/bin/env python3
"""
Gridea Pro 主题脚手架生成器

用法:
  python scaffold_theme.py <theme-name> --engine jinja2|go|ejs [--output-dir ./themes] [--author "Your Name"]

示例:
  python scaffold_theme.py my-blog --engine jinja2
  python scaffold_theme.py my-blog --engine go --output-dir ./themes --author "张三"
"""

import argparse
import os
import json
import sys
import textwrap
from pathlib import Path
from datetime import datetime

SUPPORTED_ENGINES = ("jinja2", "go", "ejs")

# 每种引擎生成的页面模板（文件名不含扩展名；EJS 写出时用 .ejs，其余用 .html）。
# 页面名与 Gridea Pro 渲染器调用的模板名一一对应（见 backend/internal/engine/page_renderer.go）：
#   index / blog / post / archives / tags / tag / categories / category / links / memos / 404
#   pages/<slug>  → 主题独立页面，输出到 /<slug>/（见 backend/internal/engine/theme_pages.go）
PAGE_FILES = [
    "index", "blog", "post", "archives", "tags", "tag",
    "categories", "category", "links", "memos", "404", "pages/about",
]

# 组件目录：Jinja2 自由命名（这里用 partials/），Go 和 EJS 由引擎固定为 includes/
COMPONENT_DIR = {"jinja2": "partials", "go": "includes", "ejs": "includes"}
FILE_EXT = {"jinja2": ".html", "go": ".html", "ejs": ".ejs"}


def _d(s):
    return textwrap.dedent(s)


# ---------------------------------------------------------------------------
# Jinja2 (Pongo2) templates
# ---------------------------------------------------------------------------
# 要点：site / config / theme_config 都能读到站点名等内置字段和 customConfig 项；
# 主题不要自己写 description / OG / JSON-LD，Gridea Pro 渲染后会统一注入。

JINJA2_TEMPLATES = {}

JINJA2_TEMPLATES["base"] = _d("""\
    <!DOCTYPE html>
    <html lang="{{ theme_config.language|default:"zh-CN" }}"{% if theme_config.enableDarkMode %} class="dark-mode-auto"{% endif %}>
    <head>
        {% include "partials/head.html" %}
        <title>{% block title %}{{ theme_config.siteName }}{% endblock %}</title>
    </head>
    <body class="{% block body_class %}page{% endblock %}">
        {% include "partials/header.html" %}

        <main class="site-main">
            {% block content %}{% endblock %}
        </main>

        {% include "partials/footer.html" %}

        {% block scripts %}{% endblock %}
    </body>
    </html>
""")

JINJA2_TEMPLATES["index"] = _d("""\
    {% extends "base.html" %}

    {% block body_class %}home{% endblock %}

    {% block content %}
    {% for item in theme_config.featured %}
        {% if item.text and item.url %}<p><a href="{{ item.url }}">{{ item.text }}</a></p>{% endif %}
    {% endfor %}
    <div class="post-list">
        {% for post in posts %}
            {% include "partials/post-card.html" %}
        {% endfor %}
    </div>
    {% include "partials/pagination.html" %}
    {% endblock %}
""")

JINJA2_TEMPLATES["blog"] = _d("""\
    {% extends "base.html" %}

    {% block title %}博客 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}blog{% endblock %}

    {% block content %}
    <div class="blog-page">
        <h1 class="page-title">博客</h1>
        <div class="post-list">
            {% for post in posts %}
                {% include "partials/post-card.html" %}
            {% endfor %}
        </div>
        {% include "partials/pagination.html" %}
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["post"] = _d("""\
    {% extends "base.html" %}

    {% block title %}{{ post.title }} | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}post-detail{% endblock %}

    {% block content %}
    <article class="post">
        <header class="post-header">
            <h1 class="post-title">{{ post.title }}</h1>
            <time class="post-date" datetime="{{ post.date }}">{{ post.dateFormat }}</time>
            <span class="post-reading">{{ post.stats.text }}</span>
            {% if post.categories %}
            <div class="post-categories">
                {% for category in post.categories %}
                    <a href="{{ category.link }}" class="category">{{ category.name }}</a>
                {% endfor %}
            </div>
            {% endif %}
            {% if post.tags %}
            <div class="post-tags">
                {% for tag in post.tags %}
                    <a href="{{ tag.link }}" class="tag">{{ tag.name }}</a>
                {% endfor %}
            </div>
            {% endif %}
        </header>

        {% if post.feature %}
        <div class="post-feature">
            <img src="{{ post.feature }}" alt="{{ post.title }}">
        </div>
        {% endif %}

        <div class="post-content">
            {{ post.content|safe }}
        </div>
    </article>

    {% if post.prevPost or post.nextPost %}
    <nav class="post-nav">
        {% if post.prevPost %}<a class="post-nav-prev" href="{{ post.prevPost.link }}">← {{ post.prevPost.title }}</a>{% endif %}
        {% if post.nextPost %}<a class="post-nav-next" href="{{ post.nextPost.link }}">{{ post.nextPost.title }} →</a>{% endif %}
    </nav>
    {% endif %}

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
    {% endblock %}
""")

JINJA2_TEMPLATES["archives"] = _d("""\
    {% extends "base.html" %}

    {% block title %}归档 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}archives{% endblock %}

    {% block content %}
    <div class="archives-page">
        <h1 class="page-title">归档</h1>
        {% for group in archives %}
        <section class="archive-year">
            <h2>{{ group.Year }}</h2>
            <ul class="archive-list">
                {% for post in group.Posts %}
                <li class="archive-item">
                    <time datetime="{{ post.date }}">{{ post.dateFormat }}</time>
                    <a href="{{ post.link }}">{{ post.title }}</a>
                </li>
                {% endfor %}
            </ul>
        </section>
        {% endfor %}
        {% include "partials/pagination.html" %}
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["tags"] = _d("""\
    {% extends "base.html" %}

    {% block title %}标签 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}tags{% endblock %}

    {% block content %}
    <div class="tags-page">
        <h1 class="page-title">标签</h1>
        <div class="tag-cloud">
            {% for tag in tags %}
                <a href="{{ tag.link }}" class="tag-item" title="{{ tag.count }} 篇文章">
                    {{ tag.name }} <span class="tag-count">({{ tag.count }})</span>
                </a>
            {% endfor %}
        </div>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["tag"] = _d("""\
    {% extends "base.html" %}

    {% block title %}{{ current_tag.name }} | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}tag{% endblock %}

    {% block content %}
    <div class="tag-page">
        <h1 class="page-title">标签：{{ current_tag.name }}</h1>
        <div class="post-list">
            {% for post in posts %}
                {% include "partials/post-card.html" %}
            {% endfor %}
        </div>
        {% include "partials/pagination.html" %}
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["categories"] = _d("""\
    {% extends "base.html" %}

    {% block title %}分类 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}categories{% endblock %}

    {% block content %}
    <div class="categories-page">
        <h1 class="page-title">分类</h1>
        <div class="category-list">
            {% for category in categories %}
            <a class="category-item" href="{{ category.link }}">
                {% if category.cover %}<img src="{{ category.cover }}" alt="{{ category.name }}">{% endif %}
                <span class="category-name">{{ category.name }}</span>
                <span class="category-count">{{ category.count }} 篇</span>
                {% if category.description %}<p class="category-desc">{{ category.description }}</p>{% endif %}
            </a>
            {% endfor %}
        </div>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["category"] = _d("""\
    {% extends "base.html" %}

    {% block title %}{{ current_category.name }} | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}category{% endblock %}

    {% block content %}
    <div class="category-page">
        <h1 class="page-title">分类：{{ current_category.name }}</h1>
        {% if current_category.description %}<p class="category-desc">{{ current_category.description }}</p>{% endif %}
        <div class="post-list">
            {% for post in posts %}
                {% include "partials/post-card.html" %}
            {% endfor %}
        </div>
        {% include "partials/pagination.html" %}
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["links"] = _d("""\
    {% extends "base.html" %}

    {% block title %}友情链接 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}links{% endblock %}

    {% block content %}
    <div class="links-page">
        <h1 class="page-title">友情链接</h1>
        <div class="links-list">
            {% for link in links %}
                <a class="link-item" href="{{ link.siteLink }}" target="_blank" rel="noopener">
                    {% if link.avatar %}<img src="{{ link.avatar }}" alt="{{ link.siteName }}">{% endif %}
                    <div>
                        <div class="link-name">{{ link.siteName }}</div>
                        {% if link.description %}<div class="link-desc">{{ link.description }}</div>{% endif %}
                    </div>
                </a>
            {% empty %}
                <p>暂无友情链接。</p>
            {% endfor %}
        </div>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["memos"] = _d("""\
    {% extends "base.html" %}

    {% block title %}闪念 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}memos{% endblock %}

    {% block content %}
    <div class="memos-page">
        <h1 class="page-title">闪念</h1>
        <div class="memos-list">
            {% for memo in memos %}
            <div class="memo-item" id="memo-{{ memo.id }}">
                <div class="memo-content">{{ memo.content|safe }}</div>
                <time class="memo-date" datetime="{{ memo.createdAtISO }}">{{ memo.createdAt }}</time>
            </div>
            {% endfor %}
        </div>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["404"] = _d("""\
    {% extends "base.html" %}

    {% block title %}页面未找到 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}error-page{% endblock %}

    {% block content %}
    <div class="error-404">
        <h1>404</h1>
        <p>页面未找到</p>
        <a href="/">返回首页</a>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["pages/about"] = _d("""\
    {% extends "base.html" %}

    {% block title %}关于 | {{ theme_config.siteName }}{% endblock %}
    {% block body_class %}about{% endblock %}

    {% block content %}
    <div class="about-page">
        <h1 class="page-title">关于</h1>
        <div class="about-content">
            {% if config.avatar %}<img class="about-avatar" src="{{ config.avatar }}" alt="{{ theme_config.siteName }}">{% endif %}
            <p>{{ theme_config.siteDescription }}</p>
        </div>
    </div>
    {% endblock %}
""")

JINJA2_TEMPLATES["partials/head"] = _d("""\
    {# Agent 搜索声明由引擎注入。自定义提示可读取 theme_config.agentSearchEndpoint。 #}
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico">
    {% if theme_config.feedEnabled %}<link rel="alternate" type="application/rss+xml" title="{{ theme_config.siteName }}" href="/feed.xml">{% endif %}
    <link rel="stylesheet" href="/styles/main.css">
    <style>:root { --color-primary: {{ theme_config.primaryColor|default:"#2563eb" }}; }</style>
    {% if theme_config.customCSS %}<style>{{ theme_config.customCSS|safe }}</style>{% endif %}
""")

JINJA2_TEMPLATES["partials/header"] = _d("""\
    <header class="site-header">
        <div class="header-inner">
            <a class="site-logo" href="/">
                {% if config.avatar %}<img src="{{ config.avatar }}" alt="{{ theme_config.siteName }}">{% endif %}
                <span>{{ theme_config.siteName }}</span>
            </a>
            <nav class="site-nav">
                {% for menu in menus %}
                    {% if menu.children %}
                    <div class="nav-item">
                        <a class="nav-link" href="{{ menu.link }}"{% if menu.openType == "External" %} target="_blank" rel="noopener"{% endif %}>{{ menu.name }}</a>
                        <div class="nav-sub">
                            {% for child in menu.children %}
                            <a class="nav-link" href="{{ child.link }}"{% if child.openType == "External" %} target="_blank" rel="noopener"{% endif %}>{{ child.name }}</a>
                            {% endfor %}
                        </div>
                    </div>
                    {% else %}
                    <a class="nav-link" href="{{ menu.link }}"{% if menu.openType == "External" %} target="_blank" rel="noopener"{% endif %}>{{ menu.name }}</a>
                    {% endif %}
                {% endfor %}
            </nav>
        </div>
    </header>
""")

JINJA2_TEMPLATES["partials/footer"] = _d("""\
    <footer class="site-footer">
        <div class="footer-inner">
            {% if theme_config.footerSlogan %}<p class="footer-slogan">{{ theme_config.footerSlogan }}</p>{% endif %}
            <p class="footer-copyright">&copy; {{ now|date:"2006" }} {{ theme_config.siteName }}</p>
            {% if theme_config.footerInfo %}
            <p class="footer-info">{{ theme_config.footerInfo|safe }}</p>
            {% endif %}
            {% if theme_config.socialGithub or theme_config.socialTwitter %}
            <p class="footer-social">
                {% if theme_config.socialGithub %}<a href="{{ theme_config.socialGithub }}" target="_blank" rel="noopener">GitHub</a>{% endif %}
                {% if theme_config.socialTwitter %}<a href="{{ theme_config.socialTwitter }}" target="_blank" rel="noopener">Twitter</a>{% endif %}
            </p>
            {% endif %}
        </div>
    </footer>
    {% if theme_config.customJS %}<script>{{ theme_config.customJS|safe }}</script>{% endif %}
""")

JINJA2_TEMPLATES["partials/pagination"] = _d("""\
    {% if pagination.prev or pagination.next %}
    <nav class="pagination">
        {% if pagination.prev %}<a class="pagination-prev" href="{{ pagination.prev }}">← 上一页</a>{% endif %}
        {% if pagination.next %}<a class="pagination-next" href="{{ pagination.next }}">下一页 →</a>{% endif %}
    </nav>
    {% endif %}
""")

JINJA2_TEMPLATES["partials/post-card"] = _d("""\
    <article class="post-card">
        {% if post.feature and theme_config.showFeatureImage %}
        <div class="post-card-image">
            <a href="{{ post.link }}"><img src="{{ post.feature }}" alt="{{ post.title }}"></a>
        </div>
        {% endif %}
        <div class="post-card-body">
            {% if post.isTop %}<span class="post-pin">置顶</span>{% endif %}
            <h2 class="post-card-title"><a href="{{ post.link }}">{{ post.title }}</a></h2>
            <time class="post-card-date" datetime="{{ post.date }}">{{ post.dateFormat }}</time>
            {% if post.abstract %}<div class="post-card-excerpt">{{ post.abstract|safe }}</div>{% endif %}
            {% if post.tags %}
            <div class="post-card-tags">
                {% for tag in post.tags %}<a href="{{ tag.link }}" class="tag">{{ tag.name }}</a>{% endfor %}
            </div>
            {% endif %}
        </div>
    </article>
""")


# ---------------------------------------------------------------------------
# Go Templates
# ---------------------------------------------------------------------------
# 要点（见 backend/internal/render/go_renderer.go）：
# - 模板拿到的是 TemplateData 本身：站点字段在 .ThemeConfig.*，自定义项在 .Site.CustomConfig.*，
#   没有 .Config / .Now / .Links。
# - 公共组件只从 templates/includes/ 加载，名字是去掉扩展名的文件名：{{ template "head" . }}。
# - 没有模板继承，每个页面写完整的 HTML 骨架，再调用组件。

GO_PAGE_SHELL = """\
<!DOCTYPE html>
<html lang="{{ with .ThemeConfig.Language }}{{ . }}{{ else }}zh-CN{{ end }}"{{ if .Site.CustomConfig.enableDarkMode }} class="dark-mode-auto"{{ end }}>
<head>
    {{ template "head" . }}
    <title>%(title)s</title>
</head>
<body class="%(body_class)s">
    {{ template "header" . }}

    <main class="site-main">
%(content)s
    </main>

    {{ template "footer" . }}
</body>
</html>
"""


def _go_page(title, body_class, content):
    content = textwrap.indent(_d(content).rstrip("\n"), "        ")
    return GO_PAGE_SHELL % {"title": title, "body_class": body_class, "content": content}


GO_TEMPLATES = {}

GO_TEMPLATES["index"] = _go_page("{{ .ThemeConfig.SiteName }}", "home", """\
    {{ range .Site.CustomConfig.featured }}
        {{ if and .text .url }}<p><a href="{{ .url }}">{{ .text }}</a></p>{{ end }}
    {{ end }}
    <div class="post-list">
        {{ range .Posts }}{{ template "post-card" . }}{{ end }}
    </div>
    {{ template "pagination" . }}
""")

GO_TEMPLATES["blog"] = _go_page("博客 | {{ .ThemeConfig.SiteName }}", "blog", """\
    <div class="blog-page">
        <h1 class="page-title">博客</h1>
        <div class="post-list">
            {{ range .Posts }}{{ template "post-card" . }}{{ end }}
        </div>
        {{ template "pagination" . }}
    </div>
""")

GO_TEMPLATES["post"] = _go_page("{{ .Post.Title }} | {{ .ThemeConfig.SiteName }}", "post-detail", """\
    {{ with .Post }}
    <article class="post">
        <header class="post-header">
            <h1 class="post-title">{{ .Title }}</h1>
            <time class="post-date" datetime="{{ formatDate .Date "YYYY-MM-DD" }}">{{ .DateFormat }}</time>
            <span class="post-reading">{{ .Stats.Text }}</span>
            {{ if .Categories }}
            <div class="post-categories">
                {{ range .Categories }}<a href="{{ .Link }}" class="category">{{ .Name }}</a>{{ end }}
            </div>
            {{ end }}
            {{ if .Tags }}
            <div class="post-tags">
                {{ range .Tags }}<a href="{{ .Link }}" class="tag">{{ .Name }}</a>{{ end }}
            </div>
            {{ end }}
        </header>

        {{ if .Feature }}
        <div class="post-feature"><img src="{{ .Feature }}" alt="{{ .Title }}"></div>
        {{ end }}

        <div class="post-content">{{ .Content }}</div>
    </article>

    {{/* PrevPost / NextPost 是指针，不能用 or 判断（Gridea Pro 的 or 把 nil 指针当成有值） */}}
    {{ $nav := false }}{{ if .PrevPost }}{{ $nav = true }}{{ end }}{{ if .NextPost }}{{ $nav = true }}{{ end }}
    {{ if $nav }}
    <nav class="post-nav">
        {{ with .PrevPost }}<a class="post-nav-prev" href="{{ .Link }}">← {{ .Title }}</a>{{ end }}
        {{ with .NextPost }}<a class="post-nav-next" href="{{ .Link }}">{{ .Title }} →</a>{{ end }}
    </nav>
    {{ end }}

    {{ if .RelatedPosts }}
    <section class="related-posts">
        <h2>推荐阅读</h2>
        <ul>
            {{ range .RelatedPosts }}<li><a href="{{ .Link }}">{{ .Title }}</a> <time>{{ .DateFormat }}</time></li>{{ end }}
        </ul>
    </section>
    {{ end }}
    {{ end }}
""")

GO_TEMPLATES["archives"] = _go_page("归档 | {{ .ThemeConfig.SiteName }}", "archives", """\
    <div class="archives-page">
        <h1 class="page-title">归档</h1>
        {{ range .Archives }}
        <section class="archive-year">
            <h2>{{ .Year }}</h2>
            <ul class="archive-list">
                {{ range .Posts }}
                <li class="archive-item">
                    <time datetime="{{ formatDate .Date "YYYY-MM-DD" }}">{{ .DateFormat }}</time>
                    <a href="{{ .Link }}">{{ .Title }}</a>
                </li>
                {{ end }}
            </ul>
        </section>
        {{ end }}
        {{ template "pagination" . }}
    </div>
""")

GO_TEMPLATES["tags"] = _go_page("标签 | {{ .ThemeConfig.SiteName }}", "tags", """\
    <div class="tags-page">
        <h1 class="page-title">标签</h1>
        <div class="tag-cloud">
            {{ range .Tags }}
            <a href="{{ .Link }}" class="tag-item" title="{{ .Count }} 篇文章">{{ .Name }} <span class="tag-count">({{ .Count }})</span></a>
            {{ end }}
        </div>
    </div>
""")

GO_TEMPLATES["tag"] = _go_page("{{ .Tag.Name }} | {{ .ThemeConfig.SiteName }}", "tag", """\
    <div class="tag-page">
        <h1 class="page-title">标签：{{ .Tag.Name }}</h1>
        <div class="post-list">
            {{ range .Posts }}{{ template "post-card" . }}{{ end }}
        </div>
        {{ template "pagination" . }}
    </div>
""")

GO_TEMPLATES["categories"] = _go_page("分类 | {{ .ThemeConfig.SiteName }}", "categories", """\
    <div class="categories-page">
        <h1 class="page-title">分类</h1>
        <div class="category-list">
            {{ range .Categories }}
            <a class="category-item" href="{{ .Link }}">
                {{ if .Cover }}<img src="{{ .Cover }}" alt="{{ .Name }}">{{ end }}
                <span class="category-name">{{ .Name }}</span>
                <span class="category-count">{{ .Count }} 篇</span>
                {{ if .Description }}<p class="category-desc">{{ .Description }}</p>{{ end }}
            </a>
            {{ end }}
        </div>
    </div>
""")

GO_TEMPLATES["category"] = _go_page("{{ .Category.Name }} | {{ .ThemeConfig.SiteName }}", "category", """\
    <div class="category-page">
        <h1 class="page-title">分类：{{ .Category.Name }}</h1>
        {{ if .Category.Description }}<p class="category-desc">{{ .Category.Description }}</p>{{ end }}
        <div class="post-list">
            {{ range .Posts }}{{ template "post-card" . }}{{ end }}
        </div>
        {{ template "pagination" . }}
    </div>
""")

GO_TEMPLATES["links"] = _go_page("友情链接 | {{ .ThemeConfig.SiteName }}", "links", """\
    <div class="links-page">
        <h1 class="page-title">友情链接</h1>
        <div class="links-list">
            {{ range .Site.CustomConfig.links }}
            <a class="link-item" href="{{ .siteLink }}" target="_blank" rel="noopener">
                {{ if .avatar }}<img src="{{ .avatar }}" alt="{{ .siteName }}">{{ end }}
                <div>
                    <div class="link-name">{{ .siteName }}</div>
                    {{ if .description }}<div class="link-desc">{{ .description }}</div>{{ end }}
                </div>
            </a>
            {{ else }}
            <p>暂无友情链接。</p>
            {{ end }}
        </div>
    </div>
""")

GO_TEMPLATES["memos"] = _go_page("闪念 | {{ .ThemeConfig.SiteName }}", "memos", """\
    <div class="memos-page">
        <h1 class="page-title">闪念</h1>
        <div class="memos-list">
            {{ range .Memos }}
            <div class="memo-item" id="memo-{{ .ID }}">
                <div class="memo-content">{{ .Content }}</div>
                <time class="memo-date" datetime="{{ .CreatedAtISO }}">{{ .CreatedAt }}</time>
            </div>
            {{ end }}
        </div>
    </div>
""")

GO_TEMPLATES["404"] = _go_page("页面未找到 | {{ .ThemeConfig.SiteName }}", "error-page", """\
    <div class="error-404">
        <h1>404</h1>
        <p>页面未找到</p>
        <a href="/">返回首页</a>
    </div>
""")

GO_TEMPLATES["pages/about"] = _go_page("关于 | {{ .ThemeConfig.SiteName }}", "about", """\
    <div class="about-page">
        <h1 class="page-title">关于</h1>
        <div class="about-content">
            {{ with .Site.CustomConfig.avatar }}<img class="about-avatar" src="{{ . }}" alt="avatar">{{ end }}
            <p>{{ .ThemeConfig.SiteDescription }}</p>
        </div>
    </div>
""")

GO_TEMPLATES["includes/head"] = _d("""\
    {{/* Agent 搜索声明由引擎注入。自定义提示可读取 .ThemeConfig.AgentSearchEndpoint。 */}}
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico">
    {{ if .ThemeConfig.FeedEnabled }}<link rel="alternate" type="application/rss+xml" title="{{ .ThemeConfig.SiteName }}" href="/feed.xml">{{ end }}
    <link rel="stylesheet" href="/styles/main.css">
    <style>:root { --color-primary: {{ with .Site.CustomConfig.primaryColor }}{{ safeCSS . }}{{ else }}#2563eb{{ end }}; }</style>
    {{ with .Site.CustomConfig.customCSS }}<style>{{ safeCSS . }}</style>{{ end }}
""")

GO_TEMPLATES["includes/header"] = _d("""\
    <header class="site-header">
        <div class="header-inner">
            <a class="site-logo" href="/">
                {{ with .Site.CustomConfig.avatar }}<img src="{{ . }}" alt="logo">{{ end }}
                <span>{{ .ThemeConfig.SiteName }}</span>
            </a>
            <nav class="site-nav">
                {{ range .Menus }}
                {{ if .Children }}
                <div class="nav-item">
                    <a class="nav-link" href="{{ .Link }}"{{ if eq .OpenType "External" }} target="_blank" rel="noopener"{{ end }}>{{ .Name }}</a>
                    <div class="nav-sub">
                        {{ range .Children }}
                        <a class="nav-link" href="{{ .Link }}"{{ if eq .OpenType "External" }} target="_blank" rel="noopener"{{ end }}>{{ .Name }}</a>
                        {{ end }}
                    </div>
                </div>
                {{ else }}
                <a class="nav-link" href="{{ .Link }}"{{ if eq .OpenType "External" }} target="_blank" rel="noopener"{{ end }}>{{ .Name }}</a>
                {{ end }}
                {{ end }}
            </nav>
        </div>
    </header>
""")

GO_TEMPLATES["includes/footer"] = _d("""\
    <footer class="site-footer">
        <div class="footer-inner">
            {{ with .Site.CustomConfig.footerSlogan }}<p class="footer-slogan">{{ . }}</p>{{ end }}
            <p class="footer-copyright">&copy; {{ .ThemeConfig.SiteName }}</p>
        {{/* now 返回 int64 时间戳，不能直接交给 formatDate（它只收 time.Time） */}}
            {{ with .ThemeConfig.FooterInfo }}<p class="footer-info">{{ safeHTML . }}</p>{{ end }}
            {{ if or .Site.CustomConfig.socialGithub .Site.CustomConfig.socialTwitter }}
            <p class="footer-social">
                {{ with .Site.CustomConfig.socialGithub }}<a href="{{ . }}" target="_blank" rel="noopener">GitHub</a>{{ end }}
                {{ with .Site.CustomConfig.socialTwitter }}<a href="{{ . }}" target="_blank" rel="noopener">Twitter</a>{{ end }}
            </p>
            {{ end }}
        </div>
    </footer>
    {{/* customJS 要用 safeJS，否则 html/template 会把它转义成一个 JS 字符串 */}}
    {{ with .Site.CustomConfig.customJS }}<script>{{ safeJS . }}</script>{{ end }}
""")

GO_TEMPLATES["includes/pagination"] = _d("""\
    {{ if or .Pagination.Prev .Pagination.Next }}
    <nav class="pagination">
        {{ with .Pagination.Prev }}<a class="pagination-prev" href="{{ . }}">← 上一页</a>{{ end }}
        {{ with .Pagination.Next }}<a class="pagination-next" href="{{ . }}">下一页 →</a>{{ end }}
    </nav>
    {{ end }}
""")

# 在 {{ range .Posts }} 里调用，点（.）是单篇 PostView，拿不到站点级字段
GO_TEMPLATES["includes/post-card"] = _d("""\
    <article class="post-card">
        {{ if .Feature }}
        <div class="post-card-image">
            <a href="{{ .Link }}"><img src="{{ .Feature }}" alt="{{ .Title }}"></a>
        </div>
        {{ end }}
        <div class="post-card-body">
            {{ if .IsTop }}<span class="post-pin">置顶</span>{{ end }}
            <h2 class="post-card-title"><a href="{{ .Link }}">{{ .Title }}</a></h2>
            <time class="post-card-date" datetime="{{ formatDate .Date "YYYY-MM-DD" }}">{{ .DateFormat }}</time>
            {{ if .Abstract }}<div class="post-card-excerpt">{{ .Abstract }}</div>{{ end }}
            {{ if .Tags }}
            <div class="post-card-tags">
                {{ range .Tags }}<a href="{{ .Link }}" class="tag">{{ .Name }}</a>{{ end }}
            </div>
            {{ end }}
        </div>
    </article>
""")


# ---------------------------------------------------------------------------
# EJS templates
# ---------------------------------------------------------------------------
# 要点（见 backend/internal/render/ejs_renderer.go）：
# - 文件必须是 .ejs，引擎不读 .html。
# - 数据是 TemplateData 的 JSON：themeConfig / site.customConfig / posts / post / menus / pagination /
#   commentSetting / siteTitle / tags / tag / categories / category / memos / archives / themePages。
#   没有 config / theme_config / links / now。
# - include 路径相对当前模板文件：include('./includes/head')。

EJS_TEMPLATES = {}


def _ejs_page(title, body_class, content, prefix="./"):
    content = textwrap.indent(_d(content).rstrip("\n"), "        ")
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"<%= themeConfig.language || 'zh-CN' %>\"<% if (site.customConfig.enableDarkMode) { %> class=\"dark-mode-auto\"<% } %>>\n"
        "<head>\n"
        f"    <%- include('{prefix}includes/head') %>\n"
        f"    <title>{title}</title>\n"
        "</head>\n"
        f"<body class=\"{body_class}\">\n"
        f"    <%- include('{prefix}includes/header') %>\n\n"
        "    <main class=\"site-main\">\n"
        f"{content}\n"
        "    </main>\n\n"
        f"    <%- include('{prefix}includes/footer') %>\n"
        "</body>\n"
        "</html>\n"
    )


EJS_TEMPLATES["index"] = _ejs_page("<%= themeConfig.siteName %>", "home", """\
    <% (site.customConfig.featured || []).forEach(function (item) { %>
        <% if (item.text && item.url) { %><p><a href="<%= item.url %>"><%= item.text %></a></p><% } %>
    <% }) %>
    <div class="post-list">
        <% (posts || []).forEach(function (post) { %>
            <%- include('./includes/post-card', { post: post }) %>
        <% }) %>
    </div>
    <%- include('./includes/pagination') %>
""")

EJS_TEMPLATES["blog"] = _ejs_page("博客 | <%= themeConfig.siteName %>", "blog", """\
    <div class="blog-page">
        <h1 class="page-title">博客</h1>
        <div class="post-list">
            <% (posts || []).forEach(function (post) { %>
                <%- include('./includes/post-card', { post: post }) %>
            <% }) %>
        </div>
        <%- include('./includes/pagination') %>
    </div>
""")

EJS_TEMPLATES["post"] = _ejs_page("<%= post.title %> | <%= themeConfig.siteName %>", "post-detail", """\
    <article class="post">
        <header class="post-header">
            <h1 class="post-title"><%= post.title %></h1>
            <time class="post-date" datetime="<%= post.date %>"><%= post.dateFormat %></time>
            <span class="post-reading"><%= post.stats.text %></span>
            <% if (post.categories && post.categories.length) { %>
            <div class="post-categories">
                <% (post.categories || []).forEach(function (category) { %><a href="<%= category.link %>" class="category"><%= category.name %></a><% }) %>
            </div>
            <% } %>
            <% if (post.tags && post.tags.length) { %>
            <div class="post-tags">
                <% (post.tags || []).forEach(function (tag) { %><a href="<%= tag.link %>" class="tag"><%= tag.name %></a><% }) %>
            </div>
            <% } %>
        </header>

        <% if (post.feature) { %>
        <div class="post-feature"><img src="<%= post.feature %>" alt="<%= post.title %>"></div>
        <% } %>

        <div class="post-content"><%- post.content %></div>
    </article>

    <% if (post.prevPost || post.nextPost) { %>
    <nav class="post-nav">
        <% if (post.prevPost) { %><a class="post-nav-prev" href="<%= post.prevPost.link %>">← <%= post.prevPost.title %></a><% } %>
        <% if (post.nextPost) { %><a class="post-nav-next" href="<%= post.nextPost.link %>"><%= post.nextPost.title %> →</a><% } %>
    </nav>
    <% } %>

    <% if (post.relatedPosts && post.relatedPosts.length) { %>
    <section class="related-posts">
        <h2>推荐阅读</h2>
        <ul>
            <% (post.relatedPosts || []).forEach(function (item) { %><li><a href="<%= item.link %>"><%= item.title %></a> <time><%= item.dateFormat %></time></li><% }) %>
        </ul>
    </section>
    <% } %>
""")

EJS_TEMPLATES["archives"] = _ejs_page("归档 | <%= themeConfig.siteName %>", "archives", """\
    <div class="archives-page">
        <h1 class="page-title">归档</h1>
        <% (archives || []).forEach(function (group) { %>
        <section class="archive-year">
            <h2><%= group.Year %></h2>
            <ul class="archive-list">
                <% (group.Posts || []).forEach(function (post) { %>
                <li class="archive-item">
                    <time datetime="<%= post.date %>"><%= post.dateFormat %></time>
                    <a href="<%= post.link %>"><%= post.title %></a>
                </li>
                <% }) %>
            </ul>
        </section>
        <% }) %>
        <%- include('./includes/pagination') %>
    </div>
""")

EJS_TEMPLATES["tags"] = _ejs_page("标签 | <%= themeConfig.siteName %>", "tags", """\
    <div class="tags-page">
        <h1 class="page-title">标签</h1>
        <div class="tag-cloud">
            <% (tags || []).forEach(function (tag) { %>
            <a href="<%= tag.link %>" class="tag-item" title="<%= tag.count %> 篇文章"><%= tag.name %> <span class="tag-count">(<%= tag.count %>)</span></a>
            <% }) %>
        </div>
    </div>
""")

EJS_TEMPLATES["tag"] = _ejs_page("<%= tag.name %> | <%= themeConfig.siteName %>", "tag", """\
    <div class="tag-page">
        <h1 class="page-title">标签：<%= tag.name %></h1>
        <div class="post-list">
            <% (posts || []).forEach(function (post) { %>
                <%- include('./includes/post-card', { post: post }) %>
            <% }) %>
        </div>
        <%- include('./includes/pagination') %>
    </div>
""")

EJS_TEMPLATES["categories"] = _ejs_page("分类 | <%= themeConfig.siteName %>", "categories", """\
    <div class="categories-page">
        <h1 class="page-title">分类</h1>
        <div class="category-list">
            <% (categories || []).forEach(function (category) { %>
            <a class="category-item" href="<%= category.link %>">
                <% if (category.cover) { %><img src="<%= category.cover %>" alt="<%= category.name %>"><% } %>
                <span class="category-name"><%= category.name %></span>
                <span class="category-count"><%= category.count %> 篇</span>
                <% if (category.description) { %><p class="category-desc"><%= category.description %></p><% } %>
            </a>
            <% }) %>
        </div>
    </div>
""")

EJS_TEMPLATES["category"] = _ejs_page("<%= category.name %> | <%= themeConfig.siteName %>", "category", """\
    <div class="category-page">
        <h1 class="page-title">分类：<%= category.name %></h1>
        <% if (category.description) { %><p class="category-desc"><%= category.description %></p><% } %>
        <div class="post-list">
            <% (posts || []).forEach(function (post) { %>
                <%- include('./includes/post-card', { post: post }) %>
            <% }) %>
        </div>
        <%- include('./includes/pagination') %>
    </div>
""")

EJS_TEMPLATES["links"] = _ejs_page("友情链接 | <%= themeConfig.siteName %>", "links", """\
    <% var links = site.customConfig.links || []; %>
    <div class="links-page">
        <h1 class="page-title">友情链接</h1>
        <div class="links-list">
            <% if (links.length) { links.forEach(function (link) { %>
            <a class="link-item" href="<%= link.siteLink %>" target="_blank" rel="noopener">
                <% if (link.avatar) { %><img src="<%= link.avatar %>" alt="<%= link.siteName %>"><% } %>
                <div>
                    <div class="link-name"><%= link.siteName %></div>
                    <% if (link.description) { %><div class="link-desc"><%= link.description %></div><% } %>
                </div>
            </a>
            <% }) } else { %>
            <p>暂无友情链接。</p>
            <% } %>
        </div>
    </div>
""")

EJS_TEMPLATES["memos"] = _ejs_page("闪念 | <%= themeConfig.siteName %>", "memos", """\
    <div class="memos-page">
        <h1 class="page-title">闪念</h1>
        <div class="memos-list">
            <% (memos || []).forEach(function (memo) { %>
            <div class="memo-item" id="memo-<%= memo.id %>">
                <div class="memo-content"><%- memo.content %></div>
                <time class="memo-date" datetime="<%= memo.createdAtISO %>"><%= memo.createdAt %></time>
            </div>
            <% }) %>
        </div>
    </div>
""")

EJS_TEMPLATES["404"] = _ejs_page("页面未找到 | <%= themeConfig.siteName %>", "error-page", """\
    <div class="error-404">
        <h1>404</h1>
        <p>页面未找到</p>
        <a href="/">返回首页</a>
    </div>
""")

EJS_TEMPLATES["pages/about"] = _ejs_page("关于 | <%= themeConfig.siteName %>", "about", """\
    <div class="about-page">
        <h1 class="page-title">关于</h1>
        <div class="about-content">
            <% if (site.customConfig.avatar) { %><img class="about-avatar" src="<%= site.customConfig.avatar %>" alt="avatar"><% } %>
            <p><%= themeConfig.siteDescription %></p>
        </div>
    </div>
""", prefix="../")

EJS_TEMPLATES["includes/head"] = _d("""\
    <%# Agent 搜索声明由引擎注入。自定义提示可读取 themeConfig.agentSearchEndpoint。 %>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico">
    <% if (themeConfig.feedEnabled) { %><link rel="alternate" type="application/rss+xml" title="<%= themeConfig.siteName %>" href="/feed.xml"><% } %>
    <link rel="stylesheet" href="/styles/main.css">
    <style>:root { --color-primary: <%= site.customConfig.primaryColor || '#2563eb' %>; }</style>
    <% if (site.customConfig.customCSS) { %><style><%- site.customConfig.customCSS %></style><% } %>
""")

EJS_TEMPLATES["includes/header"] = _d("""\
    <header class="site-header">
        <div class="header-inner">
            <a class="site-logo" href="/">
                <% if (site.customConfig.avatar) { %><img src="<%= site.customConfig.avatar %>" alt="logo"><% } %>
                <span><%= themeConfig.siteName %></span>
            </a>
            <nav class="site-nav">
                <% (menus || []).forEach(function (menu) { %>
                <% if (menu.children && menu.children.length) { %>
                <div class="nav-item">
                    <a class="nav-link" href="<%= menu.link %>"<% if (menu.openType === 'External') { %> target="_blank" rel="noopener"<% } %>><%= menu.name %></a>
                    <div class="nav-sub">
                        <% menu.children.forEach(function (child) { %>
                        <a class="nav-link" href="<%= child.link %>"<% if (child.openType === 'External') { %> target="_blank" rel="noopener"<% } %>><%= child.name %></a>
                        <% }) %>
                    </div>
                </div>
                <% } else { %>
                <a class="nav-link" href="<%= menu.link %>"<% if (menu.openType === 'External') { %> target="_blank" rel="noopener"<% } %>><%= menu.name %></a>
                <% } %>
                <% }) %>
            </nav>
        </div>
    </header>
""")

EJS_TEMPLATES["includes/footer"] = _d("""\
    <footer class="site-footer">
        <div class="footer-inner">
            <% if (site.customConfig.footerSlogan) { %><p class="footer-slogan"><%= site.customConfig.footerSlogan %></p><% } %>
            <p class="footer-copyright">&copy; <%= new Date(site.utils.now * 1000).getFullYear() %> <%= themeConfig.siteName %></p>
            <% if (themeConfig.footerInfo) { %><p class="footer-info"><%- themeConfig.footerInfo %></p><% } %>
            <% if (site.customConfig.socialGithub || site.customConfig.socialTwitter) { %>
            <p class="footer-social">
                <% if (site.customConfig.socialGithub) { %><a href="<%= site.customConfig.socialGithub %>" target="_blank" rel="noopener">GitHub</a><% } %>
                <% if (site.customConfig.socialTwitter) { %><a href="<%= site.customConfig.socialTwitter %>" target="_blank" rel="noopener">Twitter</a><% } %>
            </p>
            <% } %>
        </div>
    </footer>
    <% if (site.customConfig.customJS) { %><script><%- site.customConfig.customJS %></script><% } %>
""")

EJS_TEMPLATES["includes/pagination"] = _d("""\
    <% if (pagination.prev || pagination.next) { %>
    <nav class="pagination">
        <% if (pagination.prev) { %><a class="pagination-prev" href="<%= pagination.prev %>">← 上一页</a><% } %>
        <% if (pagination.next) { %><a class="pagination-next" href="<%= pagination.next %>">下一页 →</a><% } %>
    </nav>
    <% } %>
""")

EJS_TEMPLATES["includes/post-card"] = _d("""\
    <article class="post-card">
        <% if (post.feature && themeConfig.showFeatureImage) { %>
        <div class="post-card-image">
            <a href="<%= post.link %>"><img src="<%= post.feature %>" alt="<%= post.title %>"></a>
        </div>
        <% } %>
        <div class="post-card-body">
            <% if (post.isTop) { %><span class="post-pin">置顶</span><% } %>
            <h2 class="post-card-title"><a href="<%= post.link %>"><%= post.title %></a></h2>
            <time class="post-card-date" datetime="<%= post.date %>"><%= post.dateFormat %></time>
            <% if (post.abstract) { %><div class="post-card-excerpt"><%- post.abstract %></div><% } %>
            <% if (post.tags && post.tags.length) { %>
            <div class="post-card-tags">
                <% (post.tags || []).forEach(function (tag) { %><a href="<%= tag.link %>" class="tag"><%= tag.name %></a><% }) %>
            </div>
            <% } %>
        </div>
    </article>
""")


# ---------------------------------------------------------------------------
# Starter CSS
# ---------------------------------------------------------------------------

STARTER_CSS = textwrap.dedent("""\
    /* ============================================
       Gridea Theme — 基础样式
       ============================================ */

    /* --- Reset & Base --- */
    *, *::before, *::after {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }

    :root {
        --color-primary: #2563eb;
        --color-text: #1f2937;
        --color-text-secondary: #6b7280;
        --color-bg: #ffffff;
        --color-bg-secondary: #f9fafb;
        --color-border: #e5e7eb;
        --font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
                     'Helvetica Neue', Arial, 'Noto Sans SC', sans-serif;
        --font-mono: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        --max-width: 720px;
        --header-height: 64px;
    }

    html {
        font-size: 16px;
        line-height: 1.75;
        -webkit-font-smoothing: antialiased;
    }

    body {
        font-family: var(--font-sans);
        color: var(--color-text);
        background-color: var(--color-bg);
    }

    a {
        color: var(--color-primary);
        text-decoration: none;
        transition: color 0.2s;
    }

    a:hover {
        text-decoration: underline;
    }

    img {
        max-width: 100%;
        height: auto;
    }

    /* --- Layout --- */
    .site-header {
        position: sticky;
        top: 0;
        z-index: 100;
        height: var(--header-height);
        background: var(--color-bg);
        border-bottom: 1px solid var(--color-border);
    }

    .header-inner {
        max-width: var(--max-width);
        margin: 0 auto;
        padding: 0 1.5rem;
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .site-logo img {
        height: 32px;
    }

    .site-logo span {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--color-text);
    }

    .site-nav {
        display: flex;
        gap: 1.25rem;
    }

    .nav-link {
        font-size: 0.9rem;
        color: var(--color-text-secondary);
    }

    .nav-link:hover {
        color: var(--color-primary);
        text-decoration: none;
    }

    .site-main {
        max-width: var(--max-width);
        margin: 2rem auto;
        padding: 0 1.5rem;
        min-height: calc(100vh - var(--header-height) - 200px);
    }

    .site-footer {
        border-top: 1px solid var(--color-border);
        padding: 2rem 1.5rem;
        text-align: center;
        color: var(--color-text-secondary);
        font-size: 0.875rem;
    }

    .footer-inner {
        max-width: var(--max-width);
        margin: 0 auto;
    }

    /* --- 二级菜单（menu.children） ---
       悬停或键盘聚焦（:focus-within）时展开。触屏设备上点父菜单会直接跳转，
       子菜单不好点到；需要支持手机的主题请自己加点击展开的逻辑。 */
    .nav-item {
        position: relative;
    }

    .nav-sub {
        display: none;
        position: absolute;
        top: 100%;
        left: 0;
        z-index: 20;
        min-width: 8rem;
        padding: 0.5rem 0;
        background: var(--color-bg);
        border: 1px solid var(--color-border);
        border-radius: 6px;
    }

    .nav-item:hover .nav-sub,
    .nav-item:focus-within .nav-sub {
        display: block;
    }

    .nav-sub .nav-link {
        display: block;
        padding: 0.25rem 1rem;
        white-space: nowrap;
    }

    .footer-slogan {
        margin-bottom: 0.5rem;
        color: var(--color-text);
    }

    .footer-social {
        display: flex;
        justify-content: center;
        gap: 1rem;
        margin-top: 0.5rem;
    }

    .footer-social a {
        color: var(--color-text-secondary);
    }

    .footer-social a:hover {
        color: var(--color-primary);
    }

    /* --- Page Titles --- */
    .page-title {
        font-size: 1.75rem;
        margin-bottom: 2rem;
        padding-bottom: 0.75rem;
        border-bottom: 2px solid var(--color-border);
    }

    /* --- Post Card --- */
    .post-card {
        margin-bottom: 2.5rem;
        padding-bottom: 2.5rem;
        border-bottom: 1px solid var(--color-border);
    }

    .post-card:last-child {
        border-bottom: none;
    }

    .post-card-image img {
        width: 100%;
        border-radius: 8px;
        margin-bottom: 1rem;
    }

    .post-pin {
        display: inline-block;
        font-size: 0.75rem;
        background: var(--color-primary);
        color: #fff;
        padding: 0.1rem 0.5rem;
        border-radius: 4px;
        margin-bottom: 0.5rem;
    }

    .post-card-title {
        font-size: 1.35rem;
        line-height: 1.4;
        margin-bottom: 0.5rem;
    }

    .post-card-title a {
        color: var(--color-text);
    }

    .post-card-title a:hover {
        color: var(--color-primary);
        text-decoration: none;
    }

    .post-card-date {
        display: block;
        font-size: 0.85rem;
        color: var(--color-text-secondary);
        margin-bottom: 0.5rem;
    }

    .post-card-tags {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    /* --- Tags --- */
    .tag {
        display: inline-block;
        font-size: 0.8rem;
        padding: 0.15rem 0.6rem;
        background: var(--color-bg-secondary);
        border: 1px solid var(--color-border);
        border-radius: 4px;
        color: var(--color-text-secondary);
    }

    .tag:hover {
        background: var(--color-primary);
        color: #fff;
        border-color: var(--color-primary);
        text-decoration: none;
    }

    .tag-cloud {
        display: flex;
        flex-wrap: wrap;
        gap: 0.75rem;
    }

    .tag-item {
        font-size: 0.95rem;
        padding: 0.3rem 0.8rem;
        background: var(--color-bg-secondary);
        border: 1px solid var(--color-border);
        border-radius: 6px;
        color: var(--color-text);
    }

    .tag-item:hover {
        background: var(--color-primary);
        color: #fff;
        border-color: var(--color-primary);
        text-decoration: none;
    }

    .tag-count {
        color: var(--color-text-secondary);
        font-size: 0.8rem;
    }

    /* --- Post Detail --- */
    .post-header {
        margin-bottom: 2rem;
    }

    .post-title {
        font-size: 2rem;
        line-height: 1.3;
        margin-bottom: 0.75rem;
    }

    .post-date {
        display: block;
        font-size: 0.9rem;
        color: var(--color-text-secondary);
        margin-bottom: 0.75rem;
    }

    .post-tags {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .post-feature {
        margin-bottom: 2rem;
    }

    .post-feature img {
        width: 100%;
        border-radius: 8px;
    }

    .post-content {
        line-height: 1.8;
    }

    .post-content h2 {
        font-size: 1.5rem;
        margin: 2rem 0 1rem;
    }

    .post-content h3 {
        font-size: 1.25rem;
        margin: 1.5rem 0 0.75rem;
    }

    .post-content p {
        margin-bottom: 1rem;
    }

    .post-content ul, .post-content ol {
        margin: 1rem 0;
        padding-left: 1.5rem;
    }

    .post-content li {
        margin-bottom: 0.25rem;
    }

    .post-content blockquote {
        margin: 1rem 0;
        padding: 0.75rem 1.25rem;
        border-left: 4px solid var(--color-primary);
        background: var(--color-bg-secondary);
        color: var(--color-text-secondary);
    }

    .post-content pre {
        margin: 1rem 0;
        padding: 1rem;
        background: #1e293b;
        color: #e2e8f0;
        border-radius: 8px;
        overflow-x: auto;
        font-family: var(--font-mono);
        font-size: 0.875rem;
        line-height: 1.6;
    }

    .post-content code {
        font-family: var(--font-mono);
        font-size: 0.875em;
        background: var(--color-bg-secondary);
        padding: 0.15em 0.35em;
        border-radius: 4px;
    }

    .post-content pre code {
        background: none;
        padding: 0;
    }

    .post-content table {
        width: 100%;
        margin: 1rem 0;
        border-collapse: collapse;
    }

    .post-content th, .post-content td {
        padding: 0.5rem 0.75rem;
        border: 1px solid var(--color-border);
        text-align: left;
    }

    .post-content th {
        background: var(--color-bg-secondary);
        font-weight: 600;
    }

    .post-content img {
        border-radius: 8px;
        margin: 1rem 0;
    }

    .post-content hr {
        margin: 2rem 0;
        border: none;
        border-top: 1px solid var(--color-border);
    }

    .post-content a {
        text-decoration: underline;
    }

    /* --- Pagination --- */
    .pagination {
        display: flex;
        justify-content: space-between;
        margin-top: 2rem;
        padding-top: 1.5rem;
        border-top: 1px solid var(--color-border);
    }

    .pagination a {
        font-size: 0.9rem;
    }

    /* --- Archives --- */
    .archive-list {
        list-style: none;
    }

    .archive-item {
        display: flex;
        gap: 1rem;
        padding: 0.5rem 0;
        border-bottom: 1px dashed var(--color-border);
    }

    .archive-item time {
        flex-shrink: 0;
        color: var(--color-text-secondary);
        font-size: 0.9rem;
        font-family: var(--font-mono);
    }

    /* --- Memos --- */
    .memo-item {
        padding: 1.25rem;
        margin-bottom: 1rem;
        background: var(--color-bg-secondary);
        border-radius: 8px;
        border: 1px solid var(--color-border);
    }

    .memo-content {
        white-space: pre-wrap;
        margin-bottom: 0.75rem;
        line-height: 1.6;
    }

    .memo-date {
        display: block;
        font-size: 0.8rem;
        color: var(--color-text-secondary);
    }

    /* --- About --- */
    .about-avatar {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        margin-bottom: 1rem;
    }

    .about-content {
        text-align: center;
    }

    /* --- 404 --- */
    .error-404 {
        text-align: center;
        padding: 5rem 0;
    }

    .error-404 h1 {
        font-size: 6rem;
        color: var(--color-border);
        line-height: 1;
        margin-bottom: 1rem;
    }

    .error-404 p {
        font-size: 1.25rem;
        color: var(--color-text-secondary);
        margin-bottom: 2rem;
    }

    /* --- 深色模式：主题设置里打开 enableDarkMode 后，<html> 带 dark-mode-auto，跟随系统 --- */
    @media (prefers-color-scheme: dark) {
        html.dark-mode-auto {
            --color-text: #e5e7eb;
            --color-text-secondary: #9ca3af;
            --color-bg: #111827;
            --color-bg-secondary: #1f2937;
            --color-border: #374151;
            color-scheme: dark;
        }
    }

    /* --- Responsive --- */
    @media (max-width: 640px) {
        :root {
            --max-width: 100%;
        }

        .site-nav {
            gap: 0.75rem;
        }

        .nav-link {
            font-size: 0.8rem;
        }

        .post-title {
            font-size: 1.5rem;
        }

        .page-title {
            font-size: 1.5rem;
        }
    }
""")


# ---------------------------------------------------------------------------
# Config generator
# ---------------------------------------------------------------------------

def build_config(theme_name, engine, author):
    """Build the config.json content for a theme."""
    config = {
        "name": theme_name,
        "version": "1.0.0",
        "engine": engine,
        "author": author or "Anonymous",
        "description": f"A Gridea Pro theme using {engine} engine.",
        "repository": "",
        # 注意：customConfig 项不要和站点内置字段同名（siteName、domain、showFeatureImage 等），
        # Jinja2 的 theme_config 里同名时内置字段优先，自定义值会被遮住。
        # 每页文章数、文章路径等由 Gridea Pro 的「主题设置」管理，也不要在这里重复定义。
        "customConfig": [
            {
                "name": "featured",
                "label": "推荐阅读",
                "group": "首页",
                "type": "array",
                "value": [],
                "arrayItems": [
                    {"name": "text", "label": "推荐文案", "type": "textarea", "value": ""},
                    {"name": "url", "label": "关联文章", "type": "input", "card": "post", "value": ""}
                ]
            },
            {
                "name": "primaryColor",
                "label": "主色调",
                "group": "样式",
                "type": "input",
                "card": "color",
                "value": "#2563eb",
                "note": "主题的主要颜色（HEX，如 #2563eb）"
            },
            {
                "name": "enableDarkMode",
                "label": "暗色模式",
                "group": "样式",
                "type": "toggle",
                "value": False,
                "note": "打开后，访客系统是深色外观时自动切到深色配色"
            },
            {
                "name": "socialGithub",
                "label": "GitHub",
                "group": "社交",
                "type": "input",
                "value": "",
                "note": "GitHub 主页链接，填了才在页脚显示"
            },
            {
                "name": "socialTwitter",
                "label": "Twitter",
                "group": "社交",
                "type": "input",
                "value": "",
                "note": "Twitter / X 主页链接，填了才在页脚显示"
            },
            {
                "name": "footerSlogan",
                "label": "页脚标语",
                "group": "基础",
                "type": "input",
                "value": "",
                "note": "显示在页脚的一句话"
            },
            {
                "name": "customCSS",
                "label": "自定义 CSS",
                "group": "高级",
                "type": "textarea",
                "value": "",
                "note": "自定义 CSS 样式代码"
            },
            {
                "name": "customJS",
                "label": "自定义 JS",
                "group": "高级",
                "type": "textarea",
                "value": "",
                "note": "自定义 JavaScript 代码（不用写 <script> 标签），放在页面末尾"
            }
        ]
    }
    return config


# ---------------------------------------------------------------------------
# Main scaffolding logic
# ---------------------------------------------------------------------------

def select_templates(engine):
    """Return the template dict for the given engine."""
    if engine == "jinja2":
        return JINJA2_TEMPLATES
    elif engine == "go":
        return GO_TEMPLATES
    elif engine == "ejs":
        return EJS_TEMPLATES
    else:
        raise ValueError(f"不支持的引擎类型: {engine}")


def create_theme(theme_name, engine, output_dir, author):
    """Create the full theme directory structure and files."""
    templates = select_templates(engine)
    theme_dir = Path(output_dir) / theme_name
    ext = FILE_EXT[engine]
    comp_dir = COMPONENT_DIR[engine]

    if theme_dir.exists():
        print(f"❌ 错误: 目录 '{theme_dir}' 已存在，请删除后重试或使用其他名称。")
        sys.exit(1)

    # Create directories
    dirs = [
        theme_dir / "assets" / "media" / "images",
        theme_dir / "assets" / "styles",
        theme_dir / "templates" / comp_dir,
        theme_dir / "templates" / "pages",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Write config.json
    config = build_config(theme_name, engine, author)
    config_path = theme_dir / "config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")

    # Write template files（键名不含扩展名，按引擎补 .html 或 .ejs）
    for name, content in templates.items():
        filepath = theme_dir / "templates" / (name + ext)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    # Write CSS
    css_path = theme_dir / "assets" / "styles" / "main.css"
    with open(css_path, "w", encoding="utf-8") as f:
        f.write(STARTER_CSS)

    # Keep the empty images directory
    readme_path = theme_dir / "assets" / "media" / "images" / ".gitkeep"
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("")

    return theme_dir


def print_success(theme_dir, engine, theme_name):
    """Print a success message with next steps."""
    engine_label = {"jinja2": "Jinja2 (Pongo2)", "go": "Go Templates", "ejs": "EJS"}
    label = engine_label.get(engine, engine)

    tree_lines = []
    for root, dirs, files in os.walk(theme_dir):
        # Sort for consistent output
        dirs.sort()
        files.sort()
        level = len(Path(root).relative_to(theme_dir).parts)
        indent = "│   " * level
        basename = os.path.basename(root)
        if level == 0:
            tree_lines.append(f"{theme_name}/")
        else:
            tree_lines.append(f"{indent[:-4]}├── {basename}/")
        for i, fname in enumerate(files):
            connector = "└── " if i == len(files) - 1 and not dirs else "├── "
            tree_lines.append(f"{indent}{connector}{fname}")

    tree_str = "\n".join(tree_lines)

    file_count = sum(len(files) for _, _, files in os.walk(theme_dir))

    print(f"""
╔═══════════════════════════════════════════════════════╗
║          Gridea Theme Scaffold — 创建成功             ║
╚═══════════════════════════════════════════════════════╝

  主题名称: {theme_name}
  模板引擎: {label}
  输出路径: {theme_dir.resolve()}
  文件数量: {file_count}

  目录结构:
  {tree_str}

  下一步操作:
  ─────────────────────────────────────
  1. 编辑 config.json 中的 customConfig 配置项
  2. 修改 templates/ 中的模板文件
  3. 自定义 assets/styles/main.css 样式
  4. 运行语法验证:
     python validate_syntax.py {theme_dir}
  5. 运行渲染测试:
     python render_test.py {theme_dir}
  6. 将主题目录复制到 Gridea Pro 的 themes 目录中预览
""")


def main():
    parser = argparse.ArgumentParser(
        description="Gridea Pro 主题脚手架生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            支持的模板引擎:
              jinja2  — Jinja2 (Pongo2 兼容) 模板
              go      — Go Templates 模板
              ejs     — EJS 模板

            示例:
              python scaffold_theme.py my-blog --engine jinja2
              python scaffold_theme.py my-blog --engine go --output-dir ./themes --author "张三"
        """),
    )
    parser.add_argument(
        "theme_name",
        help="主题名称 (将作为目录名)",
    )
    parser.add_argument(
        "--engine",
        required=True,
        choices=SUPPORTED_ENGINES,
        help="模板引擎类型: jinja2, go, ejs",
    )
    parser.add_argument(
        "--output-dir",
        default=".",
        help="输出目录 (默认: 当前目录)",
    )
    parser.add_argument(
        "--author",
        default="",
        help="主题作者名称",
    )

    args = parser.parse_args()

    # Validate theme name
    if not args.theme_name.replace("-", "").replace("_", "").isalnum():
        print("❌ 错误: 主题名称只能包含字母、数字、短横线和下划线。")
        sys.exit(1)

    # Create the theme
    print(f"\n🔧 正在创建主题 '{args.theme_name}' (引擎: {args.engine})...\n")

    try:
        theme_dir = create_theme(
            args.theme_name,
            args.engine,
            args.output_dir,
            args.author,
        )
    except Exception as e:
        print(f"❌ 创建主题时发生错误: {e}")
        sys.exit(1)

    print_success(theme_dir, args.engine, args.theme_name)


if __name__ == "__main__":
    main()
