---
name: release
description: Cut a gitty release from main or an x.y/main branch, push it, watch the release workflow to the PyPI approval gate, and merge the x.y line back to main
disable-model-invocation: true
argument-hint: "[main | x.y/main]"
---

# Release gitty

Cuts a release with `gitty r`, publishes it through `.github/workflows/release.yml`, and does the follow-up. Each step below exists because it went wrong or needed doing by hand during the 1.9.0–1.9.2 releases.

How publishing works:
- Pushing a version tag runs the workflow: tests on 3.11–3.14, then the build, then an upload to TestPyPI as `gitty-lmeadors`, then the `pypi` job.
- The `pypi` job waits for the user's approval in the GitHub `pypi` environment.
- **Never approve the `pypi` job yourself.** That approval is the user's decision.

Shell note: the user's `rm` and `cp` ask for confirmation, so use `/bin/rm -f` and `/bin/cp -f`. Put throwaway venvs and repos in the scratchpad.

## 1. Preflight

1. **Which line?**
   - `main` starts a new `x.y` line: it creates `x.y/main` and `x.y/releases`, tags `x.y.0`, and bumps `main` to the next minor.
   - `x.y/main` releases the next patch on an existing line: it tags `x.y.z`, and `main` is untouched.
   - Lines before 1.10 are named `x.y/master` and are no longer maintained: with `main` as trunk, gitty doesn't treat them as version lines. Don't release from them.

   Confirm the choice with the user if they didn't pass one.
2. **Clean and current:**
   - `git status --short` must be empty.
   - run `git fetch origin --tags`.
   - the local branch must equal `origin/<branch>` (compare `git rev-parse` of both). If it doesn't, stop and ask.
3. **Is everything intended actually on this line?** (x.y releases only.) Run `git log --oneline --no-merges x.y/main..main` to list commits on `main` that this line doesn't have.
   - Show the list and ask which commits, if any, to cherry-pick (`git cherry-pick <sha>`) before releasing.
   - If nothing on the line has changed since the last tag (`git log --oneline <last tag>..x.y/main` shows only version bumps and merges), tell the user plainly that the release would contain no changes. 1.9.1 was exactly that.
4. **Tests:** `python3 -m unittest discover` must pass on this branch.

## 2. Snap

Run `gitty r` on the branch. Report:
- the new tag (`git tag --points-at x.y/releases`).
- the version now on the working branch (`grep version= setup.py`).

Don't edit the `version=` line in `setup.py` yourself. `gitty r` owns it, and a PreToolUse hook blocks hand edits.

## 3. Push (confirm first: this publishes to TestPyPI)

Push the branches and the tag by name, in one atomic push:

```sh
# from x.y/main
git push --atomic origin x.y/main x.y/releases <tag>
# from main (new line): main changed too
git push --atomic origin main x.y/main x.y/releases <tag>
```

`main` requires the `ci-ok` check, so a direct push there goes through the user's admin bypass, which is expected.

## 4. Watch the run

- Find it with `gh run list --workflow release.yml --limit 1`. Follow it with `gh run watch <id> --exit-status`, and on failure read `gh run view <id> --log-failed`.
- The run should stop with status `waiting` at `publish-pypi`.

Known failures:
- **`invalid-publisher`:** the trusted publisher settings on test.pypi.org (project `gitty-lmeadors`, environment `testpypi`) or pypi.org (project `gitty`, environment `pypi`) don't match this repo, workflow `release.yml` and environment. The user fixes the settings, then rerun with `gh run rerun <id> --failed`. The same tag works.
- **`403 ... not valid for project`:** the uploaded package's name doesn't match the project the publisher is attached to.
- **Tests or build fail:** fix it on the line, then release the next patch with `gitty r`. Don't move a published tag. Moving a tag is only acceptable when nothing was uploaded under it anywhere.

## 5. Check before approval

Install what's about to ship into a throwaway venv and run it in a scratch git repo:
- **1.10 and later:** install from TestPyPI.
  ```sh
  uv venv <scratch>/rel-check && uv pip install -p <scratch>/rel-check --no-deps \
    --index-url https://test.pypi.org/simple/ gitty-lmeadors==<tag>
  ```
- **1.9.x:** the renamed copy crashes on startup (that line lacks the version-lookup fix from PR #5). Test the real wheel instead: `gh run download <id> -n dist -D <scratch>/dist`, then install `gitty-<tag>-py3-none-any.whl`.

Then run `gitty version --no_color` in a scratch repo. It must print `current gitty version: <tag>`.

## 6. Hand off approval

Tell the user the run is waiting and that the check passed (or what failed). Point them at `gh run view <id> --web` to approve the `pypi` job. Wait for them to say it's approved.

## 7. Confirm it's live

- Run `gh run watch <id> --exit-status` until it finishes.
- Then query the per-version URL `https://pypi.org/pypi/gitty/<tag>/json`. The project-level page can lag behind.
- If the user's pip still doesn't see the new version, it's pip's index cache: `pip install --upgrade --no-cache-dir gitty`.

## 8. Merge the line back (x.y releases only, confirm first)

```sh
git checkout main && git merge x.y/main
```

- Expect a conflict on the `setup.py` `version=` line. Keep `main`'s `.devN` version with `git checkout --ours setup.py` (the hook blocks resolving it by hand). That takes `main`'s whole file, so first check with `git diff <main before merge> x.y/main -- setup.py` that the line changed nothing else in `setup.py`. If it did, stop and have the user resolve it. Resolve conflicts in other files normally.
- Run the tests, commit, and push `main`. That's a direct push through the admin bypass.
- Afterwards, check that the merge brought in only the line's real changes: `git diff --stat <main before merge> main`.

## 9. Report

Report:
- the tag and the run id.
- whether it's live on PyPI.
- what was cherry-picked or merged back.
- where every branch now stands compared with `origin`.
