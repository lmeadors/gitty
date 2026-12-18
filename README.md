# gitty - a simple alternative to git flow with less rigidity

This project provides an easy way to deal with git branches in an environment with multiple parallel development streams.

The short version of why you might want it:

- **every version line looks the same** - `master` is the leading edge, and each `x.y` version gets an `x.y/master` 
  branch (ongoing work) and an `x.y/releases` branch (tagged release candidates). Same names, same commands, same 
  release process for 1.0, 1.1, and whatever is on `master`.
- **no special cases** - there is no `develop` branch and no "hotfix" concept: every version line can be patched, so 
  a hotfix is just another release from that line.
- **no setup** - `master` is trunk, so `git init` is all the configuration you need.
- **fixes flow forward** - changes merge from older lines to newer ones (`1.0/master` to `1.1/master` to `master`), so 
  a fix made on an old version doesn't get lost in a newer one.

View download stats here: https://pypistats.org/packages/gitty

<img alt="PyPI - Downloads" src="https://img.shields.io/pypi/dm/gitty">

> It is worth noting that (like git flow), this is a tool to simplify the implementation of a workflow - you can do 
> everything manually if you want to, so don't get too hung up on the tooling.

# Is this the right workflow for your project?

The key question is not "library or service?" but **who decides when to upgrade?**

- **You decide** - you deploy it, and users get whatever is live (most web services). There is only one version in
  production, so you fix forward on trunk and redeploy. A trunk-based workflow (short-lived branches into `master`,
  one build artifact promoted through environments, feature flags, rollback by redeploying) fits better, and gitty's
  release branches are mostly overhead.
- **Someone else decides** - consumers pin a library version, users skip app updates, customers run on-prem installs.
  Several versions stay in use at once, so you need to patch older release lines while new development continues,
  and version numbers have to mean something. This is what gitty is built for: `x.y/master` stabilization branches,
  `x.y/releases` tags, and semantic versions.

Many projects are mixed. A service with a versioned public API deploys one build, but clients choose when to move
from `/v1` to `/v2`. The deployment can be trunk-based while the API contract needs many-version thinking.

# Some sample work flows...

To get started, we'll make a new empty project using node. 

### But first, some assumptions!

- the `master` branch is the cutting edge of new development (we will see how to change that later)
- release stabilization branches are created for each major and minor release
- semantic versioning will be used to track where we are
- projects are using a supported project type:
  - maven - solid support
  - python (`setup.py` - not `pyproject.toml`) - I use it for this project, so it is probably adequate
  - nodejs - experimental - try it and let me know
  - gradle (kotlin DSL, `settings.gradle.kts`) - experimental - I am using it, but still with dev builds

Next, we'll walk through some common scenarios and see how to use this thing.

```shell script
% mkdir test-project
% cd test-project
% npm init --yes
% git init
% git add package.json
% git commit -m "initial commit"
```

Now, we have a blank project with a package.json file in it and nothing else.

# current state of affairs (and some help)

To see some useful info about your project, you can just run the gitty command.

> I'm assuming that you installed gitty using pip from [https://pypi.org/project/gitty/](https://pypi.org/project/gitty/)

```shell script
-> % gitty
$ git rev-parse --abbrev-ref HEAD
current branch:  master
project type:    node
current version: 1.0.0
command name:              head
for help, try "gitty help"
```

This is telling you what gitty thinks the state of your project is, if you want more information, try `gitty help`.

# new release stabilization branch

Let's say that we're ready to snap a 1.0.0 release of our project. From the output above, you can see the "release" 
command and it can be run using either `gitty release` or just `gitty r`:

```shell script
-> % gitty r
$ git rev-parse --abbrev-ref HEAD
current branch:  master
project type:    node
current version: 1.0.0
command name:    r
$ git checkout -b 1.0/master
Switched to a new branch '1.0/master'
$ git checkout -b 1.0/releases
Switched to a new branch '1.0/releases'
bump version to 1.0.0
$ git add package.json
$ git commit -m "bumped version to 1.0.0"
$ git tag 1.0.0
$ git checkout 1.0/master
Switched to branch '1.0/master'
$ git merge --strategy=ours 1.0/releases
bump version to 1.0.1
$ git add package.json
$ git commit -m "bumped version to 1.0.1"
$ git checkout master
Switched to branch 'master'
$ git merge --strategy=ours 1.0/master
bump version to 1.1.0
$ git add package.json
$ git commit -m "bumped version to 1.1.0"
```

Wow, that's a lot of crap.

That's showing you what's happening when you create a release - why all that stuff?

- the release candidate is built from a tagged commit on `1.0/releases`, so ongoing stabilization work on 
  `1.0/master` never moves a released build
- after the tag, each branch gets bumped to the version it is working toward next: `1.0/master` to 1.0.1, `master` 
  to 1.1.0
- the `--strategy=ours` merges record the newer branch as containing the older one's history *without* taking its 
  version bump - so later merges only bring real changes, and `git branch --no-merged` shows exactly what hasn't been 
  merged forward yet

At the end of that, you'll be back on `master` and there will be 2 new branches:

```shell script
-> % git branch
  1.0/master
  1.0/releases
* master
```

Those branches have purpose.

The `1.0/master` branch is used to stabilize the 1.0 release; The `1.0/releases` branch is used to give us a stable 
point of reference in the future for things like hot fixes, etc.

There's also a new tag:

```shell script
-> % git tag
1.0.0
```

That is on the releases branch, and specifically, on the commit where the release candidate should be built from.

# new task for forward development

This is a common thing - so it's pretty simple:

```shell script
-> % gitty t some_new_thing_here
$ git rev-parse --abbrev-ref HEAD
current branch:  master
project type:    node
current version: 1.1.0
command name:    t
$ git checkout -b tasks/some_new_thing_here
Switched to a new branch 'tasks/some_new_thing_here'
```

Chuck some code here and commit it and push it - eventually, you'll merge it back to `master` and it'll be real code. Yay.

# new task for release stabilization branch

Yeah, this doesn't sound like a great idea, but sometimes, it's needed.

```shell script
-> % git checkout 1.0/master
Switched to branch '1.0/master'
-> % gitty t some_new_task_for_10
$ git rev-parse --abbrev-ref HEAD
current branch:  1.0/master
project type:    node
current version: 1.0.1
command name:    t
$ git checkout -b 1.0/tasks/some_new_task_for_10
Switched to a new branch '1.0/tasks/some_new_task_for_10'
```

Now, you've created a branch from the `1.0/master` branch named `1.0/tasks/some_new_task_for_10` - the naming indicates 
where it will end up (although eventually, you'll most likely want to merge it to `master` too, for now, we'll just work on 1.0).

# new release candidate for 1.0

To make a new RC for the stabilization branch, do this:

```shell script
% git checkout 1.0/master
-> % gitty r
$ git rev-parse --abbrev-ref HEAD
current branch:  1.0/master
project type:    node
current version: 1.0.1
command name:    r
$ git checkout 1.0/releases
Switched to branch '1.0/releases'
$ git merge 1.0/master
bump version to 1.0.1
$ git add package.json
$ git commit -m "bumped version to 1.0.1"
$ git tag 1.0.1
$ git checkout 1.0/master
Switched to branch '1.0/master'
$ git merge 1.0/releases
bump version to 1.0.2
$ git add package.json
$ git commit -m "bumped version to 1.0.2"
```

Again, that's a lot of output...but it's what's happening.

Now, the `1.0/master` branch got merged to `1.0/releases`, we have a new tag for the release candidate (`1.0.1`), and 
the `1.0/master` project file reflects that we're now working toward `1.0.2` for the next release candidate.

> NOTE: Because we merge back to `1.0/master`, we have a single place to look for changes to be merged to version 1.1 (on `master`).

# wrapping up a release to prepare for the next one

Once release 1.0 has been released and we're ready to start on the road to 1.1 (and 1.2), we'll want to get all of the 1.0 changes merged back to `master` (where 1.1 lives). There's not much to do there, so we just use git:

> You don't have to wait until the end - merging `1.0/master` to `master` after each 1.0 release candidate keeps 
> the merges small. Either way, 1.0 changes always flow forward to `master`, never the other way.

```shell script
% git merge 1.0/master
Auto-merging package.json
CONFLICT (content): Merge conflict in package.json
Automatic merge failed; fix conflicts and then commit the result.
% (do what you need to do to merge the conflicts here)
% git add package.json
% git commit
```

The usual conflict is the version line in the project file - `master` should keep its own version 
(`git checkout --ours package.json` does that, if it is the only change in that file).

Creating the next release is exactly the same as before:

```shell script
% git checkout master
% gitty r
```

You'll see a pile of output again, and at the end, there will be `1.1/master` and `1.1/releases` branches and a new `1.1.0` tag for the release candidate.

# Versioning for python projects (i.e., eating my own dog food)

I'm using this tool to manage the git repository for this tool, so its versioning approach is the one that it supports.

The versioning scheme is based on [semver 2.0.0](https://semver.org/spec/v2.0.0.html), and will use a suffix of "dev0" 
to indicate that a version is not a release (and partly because of how setuptools behaves).

For this project, non-release builds will not be deployed to pypi - only actual releases will be deployed (see 
CONTRIB.md for how releases get published).

# plugins

You can now make plugins for gitty - there are samples in the oh so cleverly named "plugin_samples" directory.

I'll be documenting them more in the future, unless I die or win the lottery or get busy with other things.

# EXPERIMENTAL: tab completion plugin (zsh)

I'm working on making this easier, but for now, to enable tab completion:

1. install gitty 1.5 or later 
2. download https://raw.githubusercontent.com/lmeadors/gitty/master/plugin_samples/zsh_complete.py to ~/.gitty/
3. create a symlink to `/usr/local/bin/gitty_completion.zsh` in your zsh custom directory

This is a new feature starting with the 1.4 release. It seems to be working for me, but your mileage may vary - if 
it's broken, let me know, and I'll try to make it better.

> UPDATE: I have been using this for a few months - it seems to work fine.

# How can I use different branch names? I do not have a "master" branch...

I have a few projects like this, too - 

If your trunk is `main`, you probably don't need to do anything: when no `.gittyrc` sets a trunk, gitty works it out 
from the repository:

1. the remote's default branch (`origin/HEAD`), if git knows it - `git remote set-head origin --auto` sets it
2. otherwise `main` or `master`, if only one of them exists
3. otherwise `master`

Your working (trunk) branch(es) would be named "main" (`main`, `1.0/main`, ...); tasks would be named "tasks/...", 
and releases would live on "releases" branches.

> NOTE: version lines are named after the trunk, so if you rename `master` to `main` in an existing project, rename 
> the version lines too (`1.0/master` to `1.0/main`) - otherwise gitty won't recognize them.

To pick the names yourself, create a file named `.gittyrc` in your project directory (or your home directory if you 
want this to be a global default) - a trunk set there always wins over detection:

```
trunk=main
```

If you really miss git flow, you can even do this:

```
trunk=develop
task_prefix=features
release_prefix=master
```

This will give you a hybrid of gitflow and gitty:

- your "working branches" will be either `develop` or `x.y/develop`
- releases will live on `x.y/master`
- task branches will live on either `features/...` or `x.y/features/...`

Because the gitty process has no concept of a "hotfix" (every release can be a hotfix; every version can be patched), 
there is no need for those extra branch names.
