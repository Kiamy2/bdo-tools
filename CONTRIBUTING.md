# Contributing

These tools are mostly run by AI agents and read in chat, so **compact, reliable output** matters as much as correctness.

## Structure

- `bdo/`: the shared library. `net.py` handles HTTP and retries, `items.py` name ↔ ID, `market.py` Arsha and the price rule. Put logic here.
- `*.py` at the root: thin command-line tools on top of `bdo/`. Don't duplicate library logic in a tool.
- `docs/<tool>.md`: usage for each tool. `docs/data-sources.md`: APIs, quirks, research.
- `tests/test_<sub-project>.py`: the regression tests of one sub-project (`COVERS`: the files they test; `GROUP`: files of one group run one after the other, groups in parallel). `tests/_harness.py`: shared helpers. `tests/run_all.py` runs them (rule 1).

## Branches

- **`main`:** finished, presentable tools: what users get by default. A tool goes into it only when the repo owner says it is ready, by merging its `<tool>-test` (a pull request). Merges into `main` can need conflict resolution; tests before and after (rule 1).
- **`<tool>-test`:** the latest validated version of a tool in development, for early testing and feedback. It only moves forward (fast-forward) to commits of `<tool>-wip`, after the tests (rule 1): after each passing run, or when someone needs the latest version for a test.
- **`<tool>-wip`:** work in progress, pushed any time to keep it; it may be broken.
- A tool gets its pair from `main` when its development starts; the pair is deleted once the tool is in `main` and finished. Tools not in development have none. `<tool>` is its test file's name (`tests/test_<tool>.py`), e.g. `horses-wip`, `horses-test`.
- **Keeping up with `main`:** when `main` has moved, whoever works on a tool merges `main` into its `<tool>-wip` at a convenient point (not in the middle of a change). If it merges with no conflicts and the tests pass, keep it. Otherwise run `git merge --abort` (the branch is back as it was), agree with the repo owner when to do it, and note it. It must be done before the tool's merge into `main`. Don't merge into a branch someone else is pushing to.
- Never force-push or rewrite a pushed branch. Before deleting a branch, check that its commits are in another branch (`git merge-base --is-ancestor`).

## Rules

1. **Tests, by branch** (see Branches; `tests/run_all.py --dry-run` with the same options says which test files would run, and why; any run takes a few minutes at most, under 10):
   - `<tool>-wip`: none needed. Push any time, to keep the work.
   - `<tool>-test`: before moving it forward, `python3 -I tests/run_all.py --changed origin/<tool>-test` must end with `ALL OK`. That tests every change since the last validated version: none for docs, or for `.py` changes that leave the code unchanged once comments and docstrings are ignored.
   - `main`: before merging a tool into it, and again on `main` after the merge, `python3 -I tests/run_all.py` (every test file) must end with `ALL OK`: the merged code was never tested together.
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
