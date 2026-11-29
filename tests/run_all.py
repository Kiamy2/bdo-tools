#!/usr/bin/env python3
"""Run the test files (tests/test_*.py): all of them, or the ones a change needs.

    python3 -I tests/run_all.py                  # every test file (before merging, or when unsure)
    python3 -I tests/run_all.py --changed        # only the test files the changes since the last push need
    python3 -I tests/run_all.py --changed REF    # ... the changes since REF (a branch, tag or commit)
    python3 -I tests/run_all.py --only horses    # named test files (development); comma-separated
    python3 -I tests/run_all.py --quick          # skip the slow checks (to check that a setup works)
    python3 -I tests/run_all.py --changed --dry-run   # say which test files would run, and why; run nothing

--changed compares the working tree (committed or not, new files included) with the branch's upstream (the last
push) or REF, then picks test files by their COVERS lists:
- nothing for docs (*.md), LICENSE, .gitignore, wip/ (analysis scripts no tool imports), and .py files whose code
  is unchanged once comments and docstrings are ignored;
- a test file itself when it changed; every test file when tests/_harness.py or this runner changed;
- every test file for a changed file no COVERS list names (better too many tests than a missed dependency).

Test files of one GROUP run one after the other, the groups in parallel; each file's output is printed in a fixed
order. The last line is ALL OK only if every test file that ran printed ALL OK. A test file can also be run alone.
"""
import ast
import fnmatch
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NO_TESTS = ["*.md", "LICENSE", ".gitignore", "wip/*"]
RUN_EVERYTHING = ["tests/_harness.py", "tests/run_all.py"]


def test_files():
    """{name: {'path', 'covers', 'group'}} from each tests/test_*.py, read without running it."""
    out = {}
    for f in sorted(os.listdir(HERE)):
        if f.startswith("test_") and f.endswith(".py"):
            path = os.path.join(HERE, f)
            meta = {"COVERS": [], "GROUP": f}
            for node in ast.parse(open(path, encoding="utf-8").read()).body:
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") in meta:
                    meta[node.targets[0].id] = ast.literal_eval(node.value)
            out[f[5:-3]] = {"path": path, "covers": meta["COVERS"], "group": meta["GROUP"]}
    return out


def git(*args):
    p = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout


def _code_only(text):
    """The module's AST without docstrings (comments are already gone); None if it doesn't parse."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body
                and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant)
                and isinstance(body[0].value.value, str)):
            node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree)


def comments_only(path, ref):
    """True if a .py file differs from REF only in comments, docstrings or layout."""
    try:
        old = git("show", f"{ref}:{path}")
    except RuntimeError:
        return False                        # a new file
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return False                        # a deleted file
    new = open(full, encoding="utf-8").read()
    a, b = _code_only(old), _code_only(new)
    return a is not None and a == b


def select_changed(files, ref):
    """(names to run, one line per changed file saying why)."""
    if ref is None:
        try:
            ref = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}").strip()
        except RuntimeError:
            sys.exit("run_all.py --changed: this branch has no upstream; give a reference, e.g. "
                     "--changed origin/horse-skills-wip")
    changed = set(git("diff", "--name-only", ref).split()) | set(git("ls-files", "--others", "--exclude-standard").split())
    pick, why = set(), []
    for path in sorted(changed):
        if any(fnmatch.fnmatch(path, p) for p in NO_TESTS):
            why.append(f"{path}: no tests (docs or not used by the tools)")
        elif path.endswith(".py") and comments_only(path, ref):
            why.append(f"{path}: no tests (only comments, docstrings or layout changed)")
        elif path in RUN_EVERYTHING:
            pick |= set(files); why.append(f"{path}: every test file (the test machinery changed)")
        elif path.startswith("tests/test_") and path[11:-3] in files:
            pick.add(path[11:-3]); why.append(f"{path}: that test file")
        else:
            hit = [n for n, f in files.items() if any(path == c or (c.endswith("/") and path.startswith(c))
                                                       for c in f["covers"])]
            if hit:
                pick |= set(hit); why.append(f"{path}: {', '.join(hit)}")
            else:
                pick |= set(files); why.append(f"{path}: every test file (no COVERS list names it)")
    return [n for n in files if n in pick], ref, why


def main():
    args = sys.argv[1:]
    files = test_files()
    quick = "--quick" in args
    names, header = list(files), "# every test file"
    if "--only" in args:
        i = args.index("--only")
        names = args[i + 1].split(",") if i + 1 < len(args) else []
        bad = [n for n in names if n not in files]
        if bad or not names:
            sys.exit(f"run_all.py --only: unknown test file(s) {', '.join(bad) or '(none given)'}; known: {', '.join(files)}")
        header = "# --only " + ",".join(names)
    elif "--changed" in args:
        i = args.index("--changed")
        ref = args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else None
        names, ref, why = select_changed(files, ref)
        header = f"# --changed (since {ref}):\n" + "\n".join("#   " + w for w in why or ["no changes"])
    print(header + ("\n# --quick: slow checks skipped" if quick else ""))
    print("# test files: " + (", ".join(names) if names else "none"), flush=True)
    if "--dry-run" in args:
        return 0
    if not names:
        print("ALL OK (nothing to test)")
        return 0

    results = {}

    def run_group(group):
        for n in group:
            t = time.time()
            p = subprocess.run([sys.executable, "-I", files[n]["path"]] + (["--quick"] if quick else []), cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8")
            results[n] = (p.returncode, p.stdout + p.stderr, time.time() - t)

    groups = {}
    for n in names:
        groups.setdefault(files[n]["group"], []).append(n)
    threads = [threading.Thread(target=run_group, args=(g,)) for g in groups.values()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    failed = []
    for n in names:
        code, out, secs = results[n]
        print(f"\n## {n} ({secs:.0f} s)\n" + out.rstrip())
        if code != 0 or not out.rstrip().endswith("ALL OK"):
            failed.append(n)
    print("\nALL OK" if not failed else f"\nFAILED: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
