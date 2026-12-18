# working on the project...

This document has 2 purposes - it explains how to work with the project (in case you want to extend it), and it is a 
place for me to add notes so i remember how to do stuff. :|

### building and installing a local test build

You'll want to use `main` (or one of the `x.y/main` branches) for development work - from the project root, you can do this to install 
a development snapshot from your sources:

    git checkout main
    pip3 uninstall gitty
    pip3 install --editable .
   
This is a "live" version - as you make changes to the project, running it will be reflected immediately.

For more info on this: https://setuptools.readthedocs.io/en/latest/userguide/quickstart.html#development-mode

> NOTE #1: If you update your python after installing a local version, then remove the old version, things may 
> break - to fix the problem, run `pip3 install --editable .` again.

> NOTE #2: If you modify anything in the `bin` directory, you have to re-run that command, too.

### running the tests

    python3 -m unittest discover

The tests need the editable install above (gitty looks up its own installed version).

### making a release

Releases are published by GitHub Actions (`.github/workflows/release.yml`) when a version tag is pushed. Start on a 
main branch (i.e., `1.10/main`, or `main` for a new version line), then use gitty to snap a release:

    gitty r

Then push the branches and the new tag together (add `main` too when the release was snapped from `main`):

    git push --atomic origin 1.10/main 1.10/releases 1.10.1

> NOTE: `--atomic` means all of those refs update or none do - and it avoids `git push --all`, which pushes every 
> local branch you have lying around.

Pushing the tag kicks off the workflow:

1. run the tests on every supported python version
2. check that the tag matches the version in `setup.py`, then build the dist
3. publish to [TestPyPI](https://test.pypi.org/project/gitty-lmeadors/) - the `gitty` name there belongs to someone 
   else, so the TestPyPI copy is renamed `gitty-lmeadors`
4. wait for approval (the `pypi` environment), then publish to [PyPI](https://pypi.org/project/gitty/)

To try the TestPyPI build before approving:

    pip3 install --index-url https://test.pypi.org/simple/ gitty-lmeadors==1.10.1

Once it's live, merge the version line back to `main` (keep `main`'s version in `setup.py`).

> If you use Claude Code, `/release` walks through all of this.

## uninstall and install from pypi

    pip3 uninstall gitty
    pip3 install gitty --no-cache-dir

To install a specific version:

    pip3 install gitty==1.0.3 --no-cache-dir
