"""Every plugin's own test suite runs as part of the repo check (CLAUDE.md § Check).

A plugin suite is a directory matching SUITE_GLOB, under plugins/, that holds at least one
test_*.py file: plugins/<name>/skills/<skill>/scripts/tests/. Each suite runs in its own
subprocess, from its scripts directory, under the interpreter that runs this check
(sys.executable, not a bare python3 from PATH), as

    PYTHONDONTWRITEBYTECODE=1 <interpreter> -B -m unittest discover -s tests -q

so two plugins' same-named modules never share an interpreter, and no bytecode is written.
Its stdin is /dev/null, so a suite that reads stdin gets end-of-file at once instead of
blocking until the timeout. A suite that exits non-zero, or runs past TIMEOUT seconds, fails
the check, with the last TAIL_LINES lines of its output in the failure message (a note says
when lines were trimmed). The environment is passed through, so a suite's own switches (an
env variable it reads) work here as they do when the suite is run by hand. No list of
suites to keep in step: a new plugin's suite is found by the glob.

A test_*.py anywhere under plugins/ that no found suite would run (outside every suite
directory, or in a subdirectory of one that unittest discovery does not enter) fails the
check, naming the file and the path it belongs at, so a misplaced suite is never silently
skipped.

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
SUITE_CONVENTION = "plugins/<name>/skills/<skill>/scripts/tests/test_*.py"
TIMEOUT = 600
TAIL_LINES = 200


def find_suites(plugins_root):
    """Suite directories under plugins_root that hold at least one test_*.py, sorted."""
    return sorted(d for d in plugins_root.glob(SUITE_GLOB)
                  if d.is_dir() and any(d.glob("test_*.py")))


def discovered_by(test_file, suite):
    """True when `unittest discover -s <suite>` would load test_file: it sits in the suite
    directory, or in a subdirectory whose every level is a package (has __init__.py)."""
    try:
        rel = test_file.relative_to(suite)
    except ValueError:
        return False
    d = suite
    for part in rel.parts[:-1]:
        d = d / part
        if not (d / "__init__.py").is_file():
            return False
    return True


def check_orphans(plugins_root, suites, rel_to):
    """A problem line for every test_*.py under plugins_root that no suite would run."""
    return [f"{f.relative_to(rel_to)}: no plugin suite runs this test file; "
            f"put it at {SUITE_CONVENTION}"
            for f in sorted(plugins_root.rglob("test_*.py"))
            if f.is_file() and not any(discovered_by(f, s) for s in suites)]


def text(out):
    """Captured output as text: a TimeoutExpired carries bytes even when text=True."""
    if out is None:
        return ""
    return out.decode(errors="replace") if isinstance(out, bytes) else out


def tail(output, n=TAIL_LINES):
    """The last n lines of output, with a note first when lines were trimmed."""
    lines = output.splitlines()
    if len(lines) <= n:
        return output
    return (f"[output trimmed: last {n} of {len(lines)} lines shown]\n"
            + "\n".join(lines[-n:]))


def run_suite(suite, timeout=TIMEOUT):
    """Run one suite in its own subprocess, stdin from /dev/null; return (exit code,
    combined output). The exit code is None when the suite ran past timeout seconds; the
    output is then whatever it wrote before it was killed."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", suite.name, "-q"],
            cwd=suite.parent, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as e:
        return None, text(e.stdout) + text(e.stderr)
    return proc.returncode, proc.stdout + proc.stderr


def check_suite(where, suite, timeout=TIMEOUT):
    """A problem line, with the tail of the suite's output, when the suite fails or times
    out; else nothing."""
    code, output = run_suite(suite, timeout)
    if code is None:
        return [f"{where}: timed out after {timeout} s\n{tail(output)}"]
    if code != 0:
        return [f"{where}: exited {code}\n{tail(output)}"]
    return []


class PluginSuites(unittest.TestCase):
    def test_every_plugin_suite_passes(self):
        for suite in find_suites(PLUGINS):
            where = str(suite.relative_to(REPO))
            with self.subTest(suite=where):
                problems = check_suite(where, suite)
                if problems:
                    self.fail("\n".join(problems))

    def test_no_plugin_test_file_outside_a_suite(self):
        problems = check_orphans(PLUGINS, find_suites(PLUGINS), REPO)
        self.assertEqual(problems, [], "\n".join(problems))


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

    def test_suite_stdin_is_devnull(self):
        # The check's own stdin holds data; a suite that reads stdin must see none of it.
        with tempfile.TemporaryDirectory() as tmp:
            suite = write_suite(Path(tmp), "a",
                                "import sys; self.assertEqual(sys.stdin.read(), '')")
            r, w = os.pipe()
            os.write(w, b"from the check's stdin\n")
            os.close(w)
            saved = os.dup(0)
            try:
                os.dup2(r, 0)
                problems = check_suite("a", suite, timeout=30)
            finally:
                os.dup2(saved, 0)
                os.close(saved)
                os.close(r)
            self.assertEqual(problems, [], "\n".join(problems))

    def test_orphan_test_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = write_suite(root, "a", "self.assertTrue(True)")
            (good / "test_in_suite.py").write_text("")
            pkg = good / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("")
            (pkg / "test_in_package.py").write_text("")
            (good / "loose").mkdir()
            (good / "loose" / "test_unreached.py").write_text("")
            (root / "d" / "tests").mkdir(parents=True)
            (root / "d" / "tests" / "test_y.py").write_text("")
            (root / "a" / "test_beside.py").write_text("")
            problems = check_orphans(root, find_suites(root), root)
            self.assertEqual(len(problems), 3, "\n".join(problems))
            for name in ("a/skills/a/scripts/tests/loose/test_unreached.py",
                         "d/tests/test_y.py", "a/test_beside.py"):
                self.assertTrue(any(p.startswith(name) and SUITE_CONVENTION in p
                                    for p in problems), name)

    def test_timeout_reports_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = write_suite(
                Path(tmp), "a",
                "import time; print('partial output', flush=True); time.sleep(60)")
            problems = check_suite("a", suite, timeout=3)
            self.assertEqual(len(problems), 1)
            self.assertIn("timed out after 3 s", problems[0])
            self.assertIn("partial output", problems[0])

    def test_failure_output_is_trimmed_to_a_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = write_suite(
                Path(tmp), "a",
                "print('\\n'.join(f'line {i:03d}' for i in range(500))); self.fail()")
            problems = check_suite("a", suite)
            self.assertEqual(len(problems), 1)
            self.assertIn("output trimmed", problems[0])
            self.assertIn("line 499", problems[0])
            self.assertNotIn("line 000", problems[0])
            self.assertLessEqual(len(problems[0].splitlines()), TAIL_LINES + 2)


if __name__ == "__main__":
    unittest.main()
