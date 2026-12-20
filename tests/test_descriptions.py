"""The marketplace's shape checks (CLAUDE.md § Plugin descriptions, § Placement and content).

The plugin menu shows a plugin's whole description, and a long one overflows it. For every
plugins/*/.claude-plugin/plugin.json and every .claude-plugin/marketplace.json entry:

- the summary, the text before the first " (", is at most SUMMARY_MAX characters;
- the whole description is at most TOTAL_MAX characters;
- the plugin.json description and the marketplace.json entry's are identical;
- every plugin directory is listed in marketplace.json, and every entry has a directory;
- every plugin directory has a row in README.md's catalog table, and every row names a
  plugin directory (CLAUDE.md § Layout: a new plugin adds its README catalog row);
- no plugin ships hooks, monitors or settings: no hooks/ or monitors/ directory, no
  hooks.json and no settings.json anywhere in its tree, and no `hooks`, `monitors` or
  `experimental.monitors` key in its plugin.json or its marketplace.json entry, where a
  manifest can declare them inline (https://code.claude.com/docs/en/plugins-reference).

Each check is a plain function returning a list of problems, and one test runs it over the
real files. Standard library only. Run from the repo root:

    python3 -m unittest discover -s tests -q
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"
PLUGINS = REPO / "plugins"
README = REPO / "README.md"

SUMMARY_MAX = 120
TOTAL_MAX = 420


def summary(desc):
    """The summary sentence: the text before the first ' ('."""
    return desc.split(" (", 1)[0]


def marketplace_entries():
    return {p["name"]: p for p in json.loads(MARKETPLACE.read_text())["plugins"]}


def plugin_dirs():
    return sorted(d.name for d in PLUGINS.iterdir() if d.is_dir())


def plugin_description(name):
    return json.loads(
        (PLUGINS / name / ".claude-plugin" / "plugin.json").read_text())["description"]


def all_descriptions():
    """(where, description) for every plugin.json and every marketplace entry."""
    out = [(f"plugins/{n}/.claude-plugin/plugin.json", plugin_description(n))
           for n in plugin_dirs()]
    out += [(f"marketplace.json:{n}", e["description"])
            for n, e in marketplace_entries().items()]
    return out


def check_summary(where, desc):
    n = len(summary(desc))
    return [f"{where}: summary is {n} chars, over {SUMMARY_MAX}"] if n > SUMMARY_MAX else []


def check_total(where, desc):
    n = len(desc)
    return [f"{where}: description is {n} chars, over {TOTAL_MAX}"] if n > TOTAL_MAX else []


def check_identical(name, plugin_desc, market_desc):
    if plugin_desc != market_desc:
        return [f"{name}: plugin.json and marketplace.json descriptions differ"]
    return []


def check_listed(dirs, entries):
    problems = [f"plugins/{d} is not listed in marketplace.json"
                for d in sorted(set(dirs) - set(entries))]
    problems += [f"marketplace.json lists {e}, which has no plugins/{e} directory"
                 for e in sorted(set(entries) - set(dirs))]
    for name, entry in entries.items():
        if entry.get("source") != f"./plugins/{name}":
            problems.append(f"marketplace.json:{name}: source is not ./plugins/{name}")
    return problems


def catalog_rows(readme_text):
    """Plugin names from the README's catalog table: the backticked first cell of each row
    under the '## Catalog' heading, up to the next heading."""
    section = re.search(r"^## Catalog\s*$(.*?)(?=^#{1,2} |\Z)", readme_text, re.M | re.S)
    if not section:
        return []
    return re.findall(r"^\|\s*`([^`]+)`\s*\|", section.group(1), re.M)


def check_catalog(dirs, rows):
    problems = [f"plugins/{d} has no row in README.md's catalog"
                for d in sorted(set(dirs) - set(rows))]
    problems += [f"README.md's catalog lists {r}, which has no plugins/{r} directory"
                 for r in sorted(set(rows) - set(dirs))]
    return problems


HARNESS_DIRS = ("hooks", "monitors")
HARNESS_KEYS = ("hooks", "monitors")


def check_no_harness(plugin_root):
    """A content plugin never ships hooks, monitors or settings in its tree."""
    problems = []
    for p in sorted(plugin_root.rglob("*")):
        rel = p.relative_to(plugin_root.parent)
        if p.is_dir() and p.name in HARNESS_DIRS:
            problems.append(f"{rel}: a {p.name} directory")
        elif p.is_file() and p.name in ("hooks.json", "settings.json"):
            problems.append(f"{rel}: a {p.name}")
    return problems


def check_manifest_keys(where, manifest):
    """A plugin.json or marketplace entry declares no hooks or monitors inline."""
    problems = [f"{where}: a {k!r} key" for k in HARNESS_KEYS if k in manifest]
    experimental = manifest.get("experimental")
    if isinstance(experimental, dict) and "monitors" in experimental:
        problems.append(f"{where}: an 'experimental.monitors' key")
    return problems


def all_manifests():
    """(where, manifest) for every plugin.json and every marketplace entry."""
    out = [(f"plugins/{n}/.claude-plugin/plugin.json",
            json.loads((PLUGINS / n / ".claude-plugin" / "plugin.json").read_text()))
           for n in plugin_dirs()]
    out += [(f"marketplace.json:{n}", e) for n, e in marketplace_entries().items()]
    return out


class Descriptions(unittest.TestCase):
    def test_summary_length(self):
        problems = [x for w, d in all_descriptions() for x in check_summary(w, d)]
        self.assertEqual(problems, [])

    def test_total_length(self):
        problems = [x for w, d in all_descriptions() for x in check_total(w, d)]
        self.assertEqual(problems, [])

    def test_plugin_json_equals_marketplace(self):
        entries = marketplace_entries()
        problems = [x for n in plugin_dirs() if n in entries
                    for x in check_identical(n, plugin_description(n),
                                             entries[n]["description"])]
        self.assertEqual(problems, [])

    def test_every_plugin_listed_and_every_entry_present(self):
        self.assertEqual(check_listed(plugin_dirs(), marketplace_entries()), [])

    def test_every_plugin_in_readme_catalog(self):
        self.assertEqual(check_catalog(plugin_dirs(), catalog_rows(README.read_text())), [])

    def test_no_hooks_or_settings(self):
        problems = [x for n in plugin_dirs() for x in check_no_harness(PLUGINS / n)]
        self.assertEqual(problems, [])

    def test_no_hooks_or_monitors_in_manifests(self):
        problems = [x for w, m in all_manifests() for x in check_manifest_keys(w, m)]
        self.assertEqual(problems, [])


class Checks(unittest.TestCase):
    """Each check fails a bad input, so a passing scan above means something."""

    def test_checks_catch_bad_input(self):
        self.assertTrue(check_summary("x", "a" * (SUMMARY_MAX + 1)))
        self.assertFalse(check_summary("x", "a" * SUMMARY_MAX + " (external, required: b)"))
        self.assertTrue(check_total("x", "a" * (TOTAL_MAX + 1)))
        self.assertTrue(check_identical("x", "a", "b"))
        self.assertTrue(check_listed(["a", "b"], {"a": {"source": "./plugins/a"}}))
        self.assertTrue(check_listed(["a"], {"a": {"source": "./plugins/a"},
                                             "c": {"source": "./plugins/c"}}))
        self.assertTrue(check_listed(["a"], {"a": {"source": "./elsewhere"}}))
        table = ("## Catalog\n\n| Plugin | Aim |\n|---|---|\n| `a` | x |\n| `b` | y |\n"
                 "\n## Setup\n\n| `c` | not a catalog row |\n")
        self.assertEqual(catalog_rows(table), ["a", "b"])
        self.assertFalse(check_catalog(["a", "b"], catalog_rows(table)))
        self.assertTrue(check_catalog(["a", "b", "c"], catalog_rows(table)))
        self.assertTrue(check_catalog(["a"], catalog_rows(table)))
        self.assertTrue(check_catalog(["a"], catalog_rows("# no catalog here\n")))
        for bad in ("hooks/x.py", "hooks.json", "skills/s/settings.json", "monitors/m.json"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "p"
                (root / bad).parent.mkdir(parents=True, exist_ok=True)
                (root / bad).write_text("{}")
                self.assertTrue(check_no_harness(root), bad)
        self.assertFalse(check_manifest_keys("x", {"name": "a", "description": "b"}))
        self.assertTrue(check_manifest_keys("x", {"hooks": "./hooks/hooks.json"}))
        self.assertTrue(check_manifest_keys("x", {"hooks": {"PreToolUse": []}}))
        self.assertTrue(check_manifest_keys("x", {"monitors": []}))
        self.assertTrue(check_manifest_keys("x", {"experimental": {"monitors": []}}))
        self.assertFalse(check_manifest_keys("x", {"experimental": {}}))


if __name__ == "__main__":
    unittest.main()
