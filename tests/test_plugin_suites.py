"""Every plugin's own test suite runs as part of the repo check (CLAUDE.md § Check).

A plugin suite is a directory matching SUITE_GLOB, under plugins/, that holds at least one
test_*.py file: plugins/<name>/skills/<skill>/scripts/tests/. Each suite runs in its own
subprocess, from its scripts directory, under the interpreter that runs this check
(sys.executable, not a bare python3 from PATH), as

    PYTHONDONTWRITEBYTECODE=1 <interpreter> -B -m unittest discover -s tests -q

so two plugins' same-named modules never share an interpreter, and no bytecode is written.
Its stdin is /dev/null, so a suite that reads stdin gets end-of-file at once instead of
blocking until the timeout. Each suite runs in its own session (process group); a suite
that runs past TIMEOUT seconds has its whole group killed, so no process it started outlives
the check; a passing or failing suite's group is killed too, once the suite has exited. A
process that starts a session of its own leaves the group and is not reached, but it
cannot hold the check up: output goes to temporary files, not pipes. A suite that exits
non-zero, or times out, fails the check, with the last TAIL_LINES lines of its output in
the failure message (a note says when lines were trimmed). The environment is passed
through, so a suite's own switches (an env variable it reads) work here as they do when the
suite is run by hand. No list of suites to keep in step: a new plugin's suite is found by
the glob.

A test_*.py anywhere under plugins/ that no found suite would run (outside every suite
directory, in a subdirectory of one that unittest discovery does not enter, or under a
name that is not a valid module name, which discovery skips without a word) fails the
check, naming the file and the path it belongs at, so a misplaced suite is never silently
skipped.

Standard library only. Run from the repo root:

    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
"""
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGINS = REPO / "plugins"

SUITE_GLOB = "*/skills/*/scripts/tests"
SUITE_CONVENTION = "plugins/<name>/skills/<skill>/scripts/tests/test_*.py"
TIMEOUT = 600
TAIL_LINES = 200
MODULE_NAME = re.compile(r"[_a-z]\w*$", re.IGNORECASE)  # unittest discovery's rule


def find_suites(plugins_root):
    """Suite directories under plugins_root that hold at least one test_*.py, sorted."""
    return sorted(d for d in plugins_root.glob(SUITE_GLOB)
                  if d.is_dir() and any(d.glob("test_*.py")))


def discovered_by(test_file, suite):
    """True when `unittest discover -s <suite>` would load test_file: it sits in the suite
    directory, or in a subdirectory whose every level is a package (has __init__.py), and
    its name is a valid module name (discovery skips test_a-b.py without a word)."""
    if not MODULE_NAME.match(test_file.stem):
        return False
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
            f"put it at {SUITE_CONVENTION}, named as a valid module name"
            for f in sorted(plugins_root.rglob("test_*.py"))
            if f.is_file() and not any(discovered_by(f, s) for s in suites)]


def tail(output, n=TAIL_LINES):
    """The last n lines of output, with a note first when lines were trimmed."""
    lines = output.splitlines()
    if len(lines) <= n:
        return output
    return (f"[output trimmed: last {n} of {len(lines)} lines shown]\n"
            + "\n".join(lines[-n:]))


def kill_group(pgid):
    """SIGKILL every process left in group pgid; an empty group is not an error."""
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_suite(suite, timeout=TIMEOUT):
    """Run one suite in its own subprocess and session, stdin from /dev/null; return (exit
    code, combined output). The exit code is None when the suite ran past timeout seconds.

    Output goes to temporary files, not pipes, so a process that left the group but still
    holds the suite's output cannot keep this waiting: every path out returns within the
    timeout plus the moment a killed process takes to die. Whether the suite passed, failed
    or timed out, every process still in its group is then killed."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", suite.name, "-q"],
            cwd=suite.parent, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
            start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Not yet reaped, so the suite's pid is still its group's id.
            kill_group(proc.pid)
            proc.wait()
            code = None
        else:
            # Reaped, but a process left in the group keeps the group id in use, so it
            # cannot have been reissued; with none left, there is nothing to kill.
            kill_group(proc.pid)
        output = b""
        for f in (out, err):
            f.seek(0)
            output += f.read()
    return code, output.decode(errors="replace")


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


def alive(pid, wait=2.0):
    """True when pid is still a live process after up to wait seconds. Where /proc exists a
    zombie counts as gone; elsewhere signal 0 says whether the pid exists at all."""
    deadline = time.monotonic() + wait
    while True:
        stat = Path(f"/proc/{pid}/stat")
        if Path("/proc/self/stat").exists():
            try:
                live = stat.read_text().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
            except (FileNotFoundError, ProcessLookupError):
                live = False
        else:
            try:
                os.kill(pid, 0)
                live = True
            except ProcessLookupError:
                live = False
            except PermissionError:
                live = True
        if not live or time.monotonic() >= deadline:
            return live
        time.sleep(0.05)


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
            (good / "test_a-b.py").write_text("")
            problems = check_orphans(root, find_suites(root), root)
            self.assertEqual(len(problems), 4, "\n".join(problems))
            for name in ("a/skills/a/scripts/tests/loose/test_unreached.py",
                         "a/skills/a/scripts/tests/test_a-b.py",
                         "d/tests/test_y.py", "a/test_beside.py"):
                self.assertTrue(any(p.startswith(name) and SUITE_CONVENTION in p
                                    for p in problems), name)

    def test_timeout_reports_partial_output_and_kills_its_processes(self):
        # The suite starts two helpers and records their pids: one in its process group,
        # one in a session of its own that still holds the suite's output. Then it prints
        # and hangs. The check must return near the timeout, with the partial output, and
        # the helper in the group must be gone; the other is out of reach by design.
        with tempfile.TemporaryDirectory() as tmp:
            pids = Path(tmp) / "helpers.pid"
            suite = write_suite(
                Path(tmp), "a",
                "import subprocess, sys; "
                "cmd = [sys.executable, '-c', 'import time; time.sleep(30)']; "
                "p = subprocess.Popen(cmd); "
                "q = subprocess.Popen(cmd, start_new_session=True); "
                f"open({str(pids)!r}, 'w').write(f'{{p.pid}} {{q.pid}}'); "
                "print('partial output', flush=True); p.wait()")
            start = time.monotonic()
            problems = check_suite("a", suite, timeout=2)
            took = time.monotonic() - start
            in_group, own_session = (int(x) for x in pids.read_text().split())
            try:
                self.assertLess(took, 2 + 3, "the check did not return near its timeout")
                self.assertEqual(len(problems), 1)
                self.assertIn("timed out after 2 s", problems[0])
                self.assertIn("partial output", problems[0])
                self.assertFalse(alive(in_group),
                                 f"helper process {in_group} outlived the check")
            finally:
                for pid in (in_group, own_session):
                    if alive(pid, wait=0):
                        os.kill(pid, signal.SIGKILL)

    def test_passing_suite_leaves_no_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / "helper.pid"
            suite = write_suite(
                Path(tmp), "a",
                "import subprocess, sys; "
                "cmd = [sys.executable, '-c', 'import time; time.sleep(30)']; "
                "p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, "
                "stderr=subprocess.DEVNULL); "
                f"open({str(pidfile)!r}, 'w').write(str(p.pid))")
            problems = check_suite("a", suite)
            pid = int(pidfile.read_text())
            try:
                self.assertEqual(problems, [])
                self.assertFalse(alive(pid), f"helper process {pid} outlived the check")
            finally:
                if alive(pid, wait=0):
                    os.kill(pid, signal.SIGKILL)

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
