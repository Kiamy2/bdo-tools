"""Shared helpers for the test files (tests/test_*.py): run a tool, record a check, print the result.

A test file's own options: --quick (skip the slow checks: runs with --optimize; see test_horses.py).
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUICK = "--quick" in sys.argv[1:]
_state = {"failures": 0, "skipped": 0, "skip_next": False}


def run(*args):
    """Run `python3 -I *args` from the repo root; returns (exit code, stdout + stderr).
    With --quick, a run with --optimize is skipped (the next check() prints 'skip')."""
    if QUICK and "--optimize" in args:  # the slow part of the suite
        _state["skip_next"] = True
        return None, ""
    p = subprocess.run([sys.executable, "-I", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       timeout=600)
    return p.returncode, p.stdout + p.stderr


def check(name, cond, out=""):
    if _state["skip_next"]:
        _state["skip_next"] = False
        _state["skipped"] += 1
        print("skip " + name + " (--quick)")
        return
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        _state["failures"] += 1
        print("     output:", out[:800].replace("\n", "\n     "))


def finish():
    """Print the summary line and exit: 0 if every check passed, 1 otherwise."""
    n = _state["failures"]
    if QUICK and _state["skipped"]:
        print(f"quick mode: {_state['skipped']} optimizer check(s) skipped")
    print("ALL OK" if not n else f"{n} CHECK(S) FAILED")
    sys.exit(1 if n else 0)
