# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`gitty` — Python CLI (published to PyPI) implementing a git-flow alternative: `main` is trunk here (gitty detects it; the pre-1.10 lines are `x.y/master`), each `x.y` release gets a stabilization branch (`x.y/main`; `x.y/master` before 1.10) plus a release branch (`x.y/releases`) where tags live. Tasks branch off as `tasks/<name>` or `x.y/tasks/<name>`. See README.md for the workflow, CONTRIB.md for build/release notes, CONVERT.md for migrating from git flow.

This repo manages itself with gitty (pip project type, `X.Y.Z.dev0` versions in `setup.py`).

## Commands

```sh
pip3 install --editable .          # dev install; re-run after changing anything in bin/
python3 -m unittest discover       # all tests
python3 -m unittest tests.test_gitty_command_task                                    # one module
python3 -m unittest tests.test_gitty_command_task.TestGittyTask.test_get_description  # one test
./run-tests.sh                     # tests under coverage + open html report
./clean.sh                         # rm dist build htmlcov
python3 -m build                   # local build check (needs `pip install build`)
```

Releases are not built or uploaded by hand: `/release` runs `gitty r`, pushes the tag, and `.github/workflows/release.yml` builds and publishes (TestPyPI as `gitty-lmeadors`, then PyPI after approval).

No linter configured. Supports Python 3.11+ (`python_requires`); the release workflow tests 3.11–3.14. Stick to stdlib — gitty has no runtime dependencies, and `setup.py` versions are read with `ast`, never by executing it.

## Architecture

Entry point `bin/gitty` → `command_handler(setup({}))` in `gitty/gitty_support.py`.

**Context dict is the spine.** Everything flows through one mutable `context` dict:
1. `setup()` merges `.gittyrc` (home, then repo root; keys `trunk`, `task_prefix`, `release_prefix`); if no `.gittyrc` sets `trunk`, `resolve_trunk()` detects it (origin/HEAD, else whichever of `main`/`master` exists, else `master`), then parses argv (`--key value` / `--flag` go into context; first bare arg is `command`, default `head`), then calls `command_setup()`.
2. `command_setup()` (`gitty/gitty_command.py`) registers command objects, picks the first matching project type (`is_in_use`), derives branch facts (`the_master`, `a_task`, `a_release`, `is_stable`, `branch_parts`, ...) in `add_branch_info_to_context`, then has the project type read its version and hand it to its version scheme, which computes the version/branch targets (`release_version`, `next_stable_version`, `next_master_version`, `new_stabilization_branch`, `current_release_branch`, ...).
3. `command_handler()` finds the first command whose `_bindings` contains the command name and calls `is_available` → `do_it`.

**Commands** (`gitty_command_*.py`) subclass `GittyCommand`: `_title`, `_name`, `_bindings`, and usually lists of `CommandStep`s. Steps (`GitCommandStep`, `BumpVersionStep`, `CommentStep`, etc.) take `%s` templates filled from named context keys, and implement both `describe()` (used by help to show what would run) and `execute()`. Registration order in `command_setup` matters (first binding match wins).

**Project types** (`gitty_project_type_*.py`: maven, pip, node, xcode, gradle_kotlin, version_file; unknown lives in `gitty_project_type.py`) subclass `GittyProjectType`: `is_in_use`, `read_current_version` (read the version from the project file), `bump_version_to` (rewrite project file). They do file handling only: the base `get_version_info` passes the version to the type's `version_scheme`. gradle_kotlin and xcode override `get_version_info` because they read the version differently (gradle: from the app's `build.gradle.kts`; xcode: from two plist fields, via `XcodeBundleScheme.compute_from_parts`). Detection order is fixed in `command_setup`; unknown is the fallback.

**Version schemes** (`gitty/gitty_version_scheme.py`) do the version and branch maths. A `VersionScheme` subclass implements `compute(current_version, context)`, which reads the branch facts and config already in `context` and returns a dict of the version keys (`VERSION_KEYS`) without changing `context`; `apply()` merges that into `context`. One scheme per type: `MavenSnapshotScheme`, `GradleSnapshotScheme`, `PipDevScheme`, `NodePlainScheme`, `XcodeBundleScheme`, `SemverDevScheme` (version_file), `UnknownVersionScheme`. They keep each type's historical maths and deliberately disagree (e.g. where `current_release_branch` comes from, what `hotfix` means, whether tasks get `new_*` branches); a scheme leaves out a key its type never set, so `add_branch_info_to_context`'s `None` presets stand. Making them agree is a separate change.

**Git access** goes through `GitAPI` (`gitty_git_api.py`) wrapping an executor. `CommandExecutor` runs subprocesses; `DescribeExecutor` returns command strings without running — tests inject it (or a stub `git_api`) via `context['git_api']`. Not every command uses `GitAPI` yet; some steps still call `GittyCommand.execute_command` directly.

**Plugins**: `GittyPlugins.__init__` loads every `*.py` in `~/.gitty/` and `./.gitty/`; each must define `register(context)` (typically appends a command to `context["commands"]`) and `describe(context)`. Examples in `plugin_samples/` (shipped in the package).

## Tests

`tests/` uses `unittest`. Project-type tests extend `ProjectTypeTestCase` (`tests/test_gitty_project_type_base_test.py`), which `chdir`s into `tests/sample_files/<type>/` and uses a fake git API, so tests change the process CWD.

Tests need gitty installed in the active Python (`pip3 install --editable .`): `command_setup` reads the installed version via `importlib.metadata` (`installed_gitty_version()`). Scheme tests (`tests/test_gitty_version_scheme.py`) call `compute` directly with a context from `add_branch_info_to_context` and `FakeGitApi`: no sample files, no `chdir`. Project-type tests use `FakeGitApi` and `CONFIG_DEFAULTS` from the base test module; contexts passed to project types must include the `.gittyrc` keys (`trunk`, `task_prefix`, `release_prefix`).

## Hooks

`.claude/settings.json` runs two PostToolUse hooks on `.py` edits (scripts in `.claude/hooks/`): a `py_compile` syntax check and the full unittest suite. Both report back via exit 2, so a failing suite after your edit means you broke something — the suite passes on clean `main`.

A PreToolUse hook (`guard-setup-version.py`) blocks edits that change the `version=` line in the root `setup.py`: versions are set by `gitty r`, and the release workflow requires tag == version. Resolve version-line merge conflicts with `git checkout --ours/--theirs setup.py`.

A PreToolUse hook on Bash (`guard-version-tags.py`) blocks moving or deleting `X.Y.Z` tags (`git tag -f/-d`, force or delete pushes) and `git push --all/--tags`: tags are published to PyPI, so release the next patch instead. Push releases with the explicit atomic push in `/release`.

Releases: `/release` (`.claude/skills/release/`) walks a release from preflight to PyPI approval and merge-back. Docs: `/docs-check` (`.claude/skills/docs-check/`) compares the docs against the code.

## Memory & error tracking

This repo tracks its own memory and error log in-repo instead of the global `~/.claude/.../memory/` auto-memory system:
- `.claude/memory/MEMORY.md` — durable facts about the user, feedback on working style, project context, and references. Write here instead of the home-directory memory store when working in this repo.
- `.claude/memory/ERRORS.md` — defects found in skills/code and notable runtime failures, so they aren't silently rediscovered.

@.claude/memory/MEMORY.md
