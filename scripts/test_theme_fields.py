import json
import re
import unittest
from pathlib import Path

from validate_syntax import ERROR, WARN, _validate_fields


class ThemeFieldTests(unittest.TestCase):
    def setUp(self):
        self.article = {"name": "target", "type": "input", "card": "post"}
        self.field = {"name": "cards", "type": "array", "arrayItems": [self.article], "value": []}

    def assert_error(self, fields, path):
        errors = [i.message for i in _validate_fields(fields, "jinja2") if i.severity == ERROR]
        self.assertTrue(any(path in message for message in errors), errors)

    def test_supported_fields(self):
        children = [self.article]
        for kind in ("textarea", "picture", "image", "picture-upload"):
            children.append({"name": kind, "type": kind, "value": ""})
        for kind in ("toggle", "switch"):
            children.append({"name": kind, "type": kind, "value": False})
        for kind in ("select", "radio"):
            children.append({"name": kind, "type": kind, "options": [{"value": False}, {"value": 0}],
                             "value": 0})
        self.field.update(arrayItems=children, value=[
            {"target": "/notes/", "radio": False, "select": "0"},
            {"target": "https://example.org/文章/", "toggle": True},
            {"target": "", "select": "false", "radio": 0.0},
        ])
        fields = [self.field, self.article, {"name": "accent", "type": "input", "card": "color"},
                  {"name": "intro", "type": "markdown"}]
        self.assertEqual(_validate_fields(fields, "go"), [])

    def test_invalid_declarations(self):
        for fields in (None, {}, [], ["url"], [{}], [self.article, self.article],
                       [{"name": "url", "type": "textarea", "card": "post"}],
                       [{"name": "color", "type": "input", "card": "color"}],
                       [{"name": "size", "type": "radio", "options": [{}]}],
                       [{"name": "size", "type": "select", "options": []}],
                       [{"name": "bad", "type": "markdown"}],
                       [{"name": "bad", "type": "number"}],
                       [{"name": "bad", "type": "array"}]):
            with self.subTest(fields=fields):
                self.assert_error([dict(self.field, arrayItems=fields)], "cards.arrayItems")
        self.assert_error([self.field, self.field], "重复")
        self.assert_error([{"name": "text", "type": "textarea", "card": "post"}], "text")
        self.assert_error({"bad": 1}, "customConfig")

    def test_invalid_defaults(self):
        for rows in (None, "bad", {}, [None], [{"typo": ""}], [{"target": 1}]):
            with self.subTest(rows=rows):
                self.assert_error([dict(self.field, value=rows)], "cards.value")
        for url in ("文章标题", "javascript:alert(1)", "//example.org/", "/\\host", "https://", "https://["):
            with self.subTest(url=url):
                self.assert_error([dict(self.article, value=url)], "target.value")
                self.assert_error([dict(self.field, value=[{"target": url}])], "cards.value[0].target")
        for kind, value in [("switch", "false"), ("image", False), ("textarea", []), ("select", False)]:
            field = {"name": "foo", "type": kind, "value": value, "options": [{"value": 0}]}
            self.assert_error([field], "foo.value")

    def test_jinja_builtin_names_only_at_top_level(self):
        field = {"name": "domain", "type": "input"}
        self.assertEqual([i.severity for i in _validate_fields([field], "jinja2")], [WARN])
        self.assertEqual(_validate_fields([dict(self.field, arrayItems=[field])], "jinja2"), [])

    def test_documented_patch_matches_starters(self):
        root = Path(__file__).resolve().parents[1]
        doc = (root / "references/theme-config-schema.md").read_text(encoding="utf-8")
        section = doc.split("### 数组配置", 1)[1].split("### 数字配置", 1)[0]
        schema, request = [json.loads(s) for s in re.findall(r"```json\n(.*?)\n```", section, re.S)]
        rows = json.loads(request["configJson"])[schema["name"]]
        self.assertEqual(_validate_fields([dict(schema, value=rows)], "go"), [])
        for engine in ("jinja2", "go-templates", "ejs"):
            config = root / "assets/starters" / engine / "config.json"
            self.assertIn(schema, json.loads(config.read_text(encoding="utf-8"))["customConfig"])
