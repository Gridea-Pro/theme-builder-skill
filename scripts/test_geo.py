import json
import re
import unittest
from pathlib import Path

from validate_syntax import _validate_fields, _validate_seo_duplicates


class GeoTests(unittest.TestCase):
    def test_endpoint_hint(self):
        def check(tag):
            return _validate_seo_duplicates("templates/head.html", tag, ".")
        self.assertTrue(check('<meta name="agent:endpoint" content="/.well-known/search?q={query}">'))
        self.assertTrue(check("<meta content='https://example.org/find' name='agent:endpoint'>"))
        self.assertFalse(check('<meta name="agent:endpoint" content="{{ theme_config.agentSearchEndpoint }}">'))
        self.assertFalse(check('<meta name="agent:documentation" content="https://example.org/openapi.json">'))
        self.assertTrue(_validate_fields([{"name": "agentSearchEndpoint", "type": "input"}], "jinja2"))

    def test_mcp_example_and_fixtures(self):
        root = Path(__file__).resolve().parents[1]
        doc = (root / "references/seo-and-meta.md").read_text(encoding="utf-8")
        match = re.search(r"```json\n(.*?)\n```", doc.split("### MCP 读写")[1], re.S)
        request = json.loads(match.group(1))
        self.assertEqual(request["section"], "geo")
        patch = json.loads(request["configJson"])
        self.assertTrue(patch["agentSearchEnabled"])
        for name, expected in [("mock-data", patch["agentSearchUrl"] + "?q={query}"), ("mock-data-empty", "")]:
            mock = json.loads((root / "assets" / (name + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(mock["themeConfig"]["agentSearchEndpoint"], expected)
