---
name: add-project-type
description: Add support for a new project type to gitty (e.g. cargo, poetry/pyproject, go, cmake) — the GittyProjectType subclass, its version scheme, detection-order registration, sample project file, tests, and README. Use when the user asks gitty to support a new build tool or project file format.
argument-hint: <type name, e.g. cargo>
---

# Add a gitty project type

A project type tells gitty how to find a project's version file, read the version and rewrite it. It hands the version it read to a **version scheme** (`gitty/gitty_version_scheme.py`), which computes the versions and branch names for the release flow. Commands never touch project files directly: they read keys from `context` that the scheme set.

Reference implementations:
- `gitty/gitty_project_type_version_file.py` / `gitty_project_type_pip.py`: find their file from the git root, so they work from subdirectories. Copy this pattern.
- `gitty/gitty_project_type_node.py`: smallest file handling, but it's CWD-relative (older code). Don't copy its file lookup.

## Steps

### 1. Pin down the format with the user

Before writing code, confirm:
- **The project file and detection rule.** For example, `Cargo.toml` exists at the git root. If two types could match the same repo (e.g. `pyproject.toml` vs `setup.py`), decide which wins.
- **The version scheme for dev and release versions.** Maven uses `1.2.0-SNAPSHOT` → `1.2.0`, pip uses `1.2.0.dev0` → `1.2.0`, the VERSION file uses `1.2.0-dev` → `1.2.0`, node uses the plain `1.2.0`. Prefer reusing an existing scheme (step 2) over writing a new one.
- **How to read and rewrite the version without executing project code.** Parse the file (`json`, `tomllib`, `ast`, `xml.etree`) and rewrite only the version, preserving the rest of the file.

### 2. Choose or write a version scheme

The schemes in `gitty/gitty_version_scheme.py` each keep the maths their original project type had, and they disagree in places (read the comment on each class). For a new type, pick by dev-version format:

| dev → release | scheme | notes |
|---|---|---|
| `X.Y.Z-dev` → `X.Y.Z` | `SemverDevScheme` | the cleanest: new ecosystems only from trunk, `current_release_branch` from the branch name, `hotfix` = version tagged. Default choice for a new type. |
| `X.Y.Z-SNAPSHOT` → `X.Y.Z` | `MavenSnapshotScheme` | branch-aware; `GradleSnapshotScheme` is the gradle variant whose `new_*` ignore the branch; don't pick it for new types |
| `X.Y.Z.dev0` → `X.Y.Z` | `PipDevScheme` | PEP 440 |
| plain `X.Y.Z` | `NodePlainScheme` | no dev suffix |

If none fits (a different suffix), write a new `VersionScheme` subclass in `gitty/gitty_version_scheme.py`:
- implement `compute(current_version, context)`: return a dict of the keys below and **don't change `context`**. `apply()` (inherited) merges it.
- inputs already in the context:
  - branch facts from `GittyCommand.add_branch_info_to_context`: `the_master`, `a_task`, `a_release`, `is_stable`, `branch_parts`, `tags_on_commit`.
  - config: `trunk` and `release_prefix`. Never hardcode `master`, `tasks` or `releases`.
- return every key below. On paths where a key doesn't apply, return `None` rather than leaving it out: the release command's step descriptions read them all.

  | key | meaning |
  |---|---|
  | `current_version` | version in the file right now |
  | `release_version` | version to tag for the release being snapped |
  | `next_stable_version` | version on `x.y/<trunk>` after the release |
  | `next_master_version` | version on `<trunk>` after a new ecosystem is created (minor + 1) |
  | `new_stabilization_branch` | `x.y/<trunk>` on trunk, else `None` |
  | `new_release_branch` | `x.y/<release_prefix>` on trunk, else `None` |
  | `new_stabilization_version` | starting version of a new stabilization branch on trunk, else `None` |
  | `current_release_branch` | `x.y/<release_prefix>` when on a stabilization branch, else `None` |
  | `hotfix` | `current_version in context['tags_on_commit']` |

  `new_*` matter only on trunk (see `gitty/gitty_command_release.py`). Don't return `parent_version_branch`: `GittyCommand.get_version_info` derives it after the scheme runs.
- model it on `SemverDevScheme`, and add tests for it in `tests/test_gitty_version_scheme.py` (step 5).

### 3. Create `gitty/gitty_project_type_<name>.py`

Subclass `GittyProjectType` (`from gitty import GittyProjectType`). The type does file handling only:

- **`version_scheme`:** a class attribute holding the scheme instance, e.g. `version_scheme = SemverDevScheme()`.
- **`get_name()`:** the short name shown in `gitty` output (`'cargo'`).
- **`is_in_use(context)`:**
  - build the path from `context['git_api'].get_root_path(context)`, not the CWD.
  - on a match, set `context['project_type_name']` and `context['project_file']` (the full path), then return `True`.
  - set nothing on a miss.
- **`read_current_version(context)`:** read and return the version string from `context['project_file']`, without executing project code. Raise a clear `ValueError` if it's malformed. Don't override `get_version_info`: the base class passes this version to `version_scheme`. (gradle and xcode override it only because they read the version in unusual ways.)
- **`bump_version_to(context, new_version)`:**
  - print what it's doing.
  - write to `context['project_file']`, not a hardcoded filename.
  - write nothing when `context['dry_run']` is true.

### 4. Register it in `command_setup()` (`gitty/gitty_command.py`)

- Import it next to the other project-type imports, then add an instance to the detection list.
- The first match wins: place it before any type that could also match the same repo, and always before `GittyUnknownProjectType()`, which must stay last.

### 5. Add a sample project and tests

- `tests/sample_files/<name>/<project file>`: a minimal real file at a dev version (e.g. `1.0.0` plus whatever dev suffix the scheme uses).
- `tests/test_gitty_project_type_<name>.py` extending `ProjectTypeTestCase` (`tests/test_gitty_project_type_base_test.py`). Mirror `tests/test_gitty_project_type_pip.py`, which covers:
  - `test_is_not_in_use` (temp dir) and `test_is_in_use_and_get_name`. Pass `{'git_api': FakeGitApi()}` as the context.
  - `get_version_info` on each branch shape, via `check_project_type_version_info(expected, Type(), '<branch>')`:
    - the-master (`master`)
    - stable-master (`1.0/master`)
    - master-task (`tasks/foo`)
    - stable-task (`1.0/tasks/foo`)
    - release hotfix (`1.0/releases` with `tags=[current_version]`)
  - `test_bump_version` and `test_do_not_bump_version_if_dry_run`:
    - copy the sample to a temp dir with `copy_sample_to_temp_dir`.
    - include `'trunk'` and `'release_prefix'` in the hand-built context.
- a new scheme gets pure tests in `tests/test_gitty_version_scheme.py`: a `SchemeTestCase` subclass calling `self.check(version, branch, expected)` for each branch shape above. No sample files, no `chdir`. A reused scheme is already covered there.
- `check_project_type_version_info` compares the whole context, so `expected` must list every key the type and `add_branch_info_to_context` set. Read a failing assertion's key name to find what's missing.
- Use `os.path.join(os.getcwd(), '<file>')` for an expected `project_file`, because `FakeGitApi.get_root_path` returns the CWD.

### 6. Verify

- `python3 -m unittest discover` must pass. The project's PostToolUse hook also runs it after each `.py` edit.
- Smoke test in a throwaway repo (in the scratchpad, never this repo):
  - `git init -b master`, add the sample file, commit.
  - run `gitty` and check the reported type and version.
  - run `gitty help` and check the release step descriptions show sensible branch and version names.

### 7. Document it

Add the type to the supported project types list near the top of `README.md`, marked experimental, the way node and gradle are.
