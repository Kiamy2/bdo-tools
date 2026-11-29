# Contributing

These tools are mostly run by AI agents and read in chat, so **compact, reliable output** matters as much as correctness.

## Structure

- `bdo/`: the shared library. `net.py` handles HTTP and retries, `items.py` name ↔ ID, `market.py` Arsha and the price rule. Put logic here.
- `*.py` at the root: thin command-line tools on top of `bdo/`. Don't duplicate library logic in a tool.
- `docs/<tool>.md`: usage for each tool. `docs/data-sources.md`: APIs, quirks, research.
- `tests/test_<sub-project>.py`: the regression tests of one sub-project (`COVERS`: the files they test; `GROUP`: files of one group run one after the other, groups in parallel). `tests/_harness.py`: shared helpers. `tests/run_all.py` runs them (rule 1).

## Rules

1. **Test before every push, and only then:** `python3 -I tests/run_all.py --changed` must end with `ALL OK`. It runs only the test files the changes since the branch's last push need (`--dry-run`: which ones and why): none for docs, or for `.py` changes that leave the code unchanged once comments and docstrings are ignored. Before merging a branch into `main`, or when unsure, run every test file (no option). Either takes a few minutes at most (under 10).
   - To check that the tools work on a new setup: `--quick` (about a minute; skips the slow checks), not a full run.
   - Add a check for every new tool or option, in its sub-project's test file. A new sub-project gets its own `tests/test_<name>.py` with `COVERS` and `GROUP` (a file no `COVERS` list names makes `--changed` run everything).
   - Keep each check's runs as small as what it reads allows: tiny counts (`--precision`) for checks that read only the output's format; enough simulated horses for checks that compare numbers, sized to their tolerance.
   - The simulations use fixed seeds, so a check gives the same result until the code changes. If a check that compares simulated numbers fails after a change to how random numbers are drawn, it may be a new sample rather than a bug: rerun that command with another `--seed` or a higher `--precision`. If it passes there, resize the check (more horses, or a tolerance sized to the noise) and say so in the commit. Never widen a tolerance without that rerun.
2. **Keep `bdo/` backwards compatible.** Tools import it. If an interface must change, update every caller in the same commit.
3. **Compact default output:** only what most users need, and extra data behind options (`--details`). Tab-separated tables, one row per item.
4. **Clear failure modes:** never fail silently or count unknown data as 0. Flag it in a `note` column and use non-zero exit codes.
5. **Never print large data** (the item list, raw API dumps) to stdout. Cache it to files.
6. **Be gentle with free APIs:** batch requests, cache, and retry with backoff.
7. **Standard library only,** unless a dependency clearly pays off. If you add one, pin its exact version.
8. **Licenses:** this repo is MIT. Only port code from projects under MIT-compatible permissive licenses (MIT, BSD, Apache-2.0, ISC...), and keep their copyright notice. **Never copy code from GPL/AGPL/LGPL projects (e.g. `bdomarket`) or from projects with no license**: re-implement from the maths or a description instead. Game mechanics and formulas are fine to re-implement.
9. **Docs and changelog:** update `docs/` and `CHANGELOG.md` in the same commit as any change to behaviour or options. Commit messages say what changed and why.

## Running

Python 3.8+. Run tools from the repo root, e.g. `python3 -I prices.py --help`. (The tools add their own directory to the import path, so they work with `-I`.)
