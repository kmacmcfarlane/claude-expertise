"""Every plugin's own test suite runs as part of the repo check (CLAUDE.md § Check).

A plugin suite is a directory matching SUITE_GLOB, under plugins/, that holds at least one
test_*.py file: plugins/<name>/skills/<skill>/scripts/tests/. Each suite runs in its own
subprocess, from its scripts directory, as

    PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q

so two plugins' same-named modules never share an interpreter, and no bytecode is written.
A suite that exits non-zero fails the check, with its output in the failure message. The
environment is passed through, so a suite's own switches (an env variable it reads) work
here as they do when the suite is run by hand. No list of suites to keep in step: a new
plugin's suite is found by the glob.

Standard library only. Run from the repo root:

    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGINS = REPO / "plugins"

SUITE_GLOB = "*/skills/*/scripts/tests"
TIMEOUT = 600


def find_suites(plugins_root):
    """Suite directories under plugins_root that hold at least one test_*.py, sorted."""
    return sorted(d for d in plugins_root.glob(SUITE_GLOB)
                  if d.is_dir() and any(d.glob("test_*.py")))


def run_suite(suite):
    """Run one suite in its own subprocess; return (exit code, combined output)."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", suite.name, "-q"],
        cwd=suite.parent, env=env, capture_output=True, text=True,
        timeout=TIMEOUT, check=False)
    return proc.returncode, proc.stdout + proc.stderr


def check_suite(where, suite):
    """A problem line, with the suite's output, when the suite fails; else nothing."""
    code, output = run_suite(suite)
    if code != 0:
        return [f"{where}: exited {code}\n{output}"]
    return []


class PluginSuites(unittest.TestCase):
    def test_every_plugin_suite_passes(self):
        for suite in find_suites(PLUGINS):
            where = str(suite.relative_to(REPO))
            with self.subTest(suite=where):
                problems = check_suite(where, suite)
                if problems:
                    self.fail("\n".join(problems))


def write_suite(plugins_root, plugin, body):
    """A one-file suite at plugins_root/<plugin>/skills/<plugin>/scripts/tests."""
    tests = plugins_root / plugin / "skills" / plugin / "scripts" / "tests"
    tests.mkdir(parents=True)
    (tests / "test_x.py").write_text(
        "import unittest\n\n\nclass T(unittest.TestCase):\n"
        f"    def test_x(self):\n        {body}\n")
    return tests


class Checks(unittest.TestCase):
    """The finder and the runner fail a bad input, so a passing run above means something."""

    def test_checks_catch_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = write_suite(root, "a", "self.assertTrue(True)")
            bad = write_suite(root, "b", "self.assertTrue(False)")
            (root / "c" / "skills" / "c" / "scripts" / "tests").mkdir(parents=True)
            (root / "d" / "tests").mkdir(parents=True)
            (root / "d" / "tests" / "test_y.py").write_text("")
            self.assertEqual(find_suites(root), [good, bad])
            self.assertFalse(check_suite("a", good))
            self.assertTrue(check_suite("b", bad))
            self.assertEqual(list(root.rglob("__pycache__")), [])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(find_suites(Path(tmp)), [])


if __name__ == "__main__":
    unittest.main()
