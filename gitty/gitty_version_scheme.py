import re

# A version scheme does the version and branch maths for a project type: given the
# version string in the project file and the branch facts already in the context, it
# works out the versions and branch names the release flow needs.
#
# Project types do the file handling (finding, reading and rewriting the project file)
# and hand the version they read to their scheme.
#
# compute() is pure: it reads the context and returns a dict of the keys it sets; it
# never changes the context. apply() merges that dict into the context.
#
# Each scheme keeps the maths its project type had before schemes existed, quirks
# included - they do not all agree (see the notes on each class). A scheme only
# returns the keys its project type used to set: add_branch_info_to_context presets
# some of them to None on trunk and task branches, and a scheme that leaves a key out
# keeps that preset.

VERSION_KEYS = [
    'current_release_branch',
    'current_version',
    'hotfix',
    'new_release_branch',
    'new_stabilization_branch',
    'new_stabilization_version',
    'next_master_version',
    'next_stable_version',
    'release_version',
]


class VersionScheme:

    def get_name(self):
        return 'None'

    def compute(self, current_version, context):
        # return a dict of version keys (see VERSION_KEYS) for current_version, using the
        # branch facts in context: the_master, a_task, a_release, is_stable, branch_parts,
        # tags_on_commit, and the config keys trunk and release_prefix
        raise NotImplementedError()

    def apply(self, current_version, context):
        context.update(self.compute(current_version, context))
        return context


class UnknownVersionScheme(VersionScheme):
    # for a project type with no version: every key is None

    def get_name(self):
        return 'unknown'

    def compute(self, current_version, context):
        return {key: None for key in VERSION_KEYS}


class MavenSnapshotScheme(VersionScheme):
    # maven: development versions are X.Y.Z-SNAPSHOT, releases X.Y.Z.
    # - current_release_branch comes from the branch name (branch_parts[0]).
    # - a version without -SNAPSHOT (a release tag) is treated as a hotfix base: new
    #   branches use the full version (1.2.3/<trunk>, start 1.2.3.0-SNAPSHOT).
    # - hotfix is "the version is tagged on this commit".

    SUFFIX = '-SNAPSHOT'

    def get_name(self):
        return 'maven -SNAPSHOT'

    def compute(self, current_version, context):
        result = {
            'current_version': current_version,
            'hotfix': current_version in context['tags_on_commit'],
        }

        if current_version.endswith(self.SUFFIX):

            # we're not on a release branch
            result['release_version'] = current_version[: -len(self.SUFFIX)]
            release_version_split = result['release_version'].split('.')

            if context['a_task']:
                # we're on a task, so no release or stabilization is needed
                result['new_stabilization_branch'] = None
                result['new_release_branch'] = None
                result['new_stabilization_version'] = None
            elif context['is_stable']:
                # we're already on a stabilization branch, so this includes the full version
                result['new_stabilization_branch'] = '.'.join(release_version_split) + '/' + context['trunk']
                result['new_release_branch'] = '.'.join(release_version_split) + '/' + context['release_prefix']
                result['new_stabilization_version'] = '.'.join(release_version_split) + '.0' + self.SUFFIX
            else:
                # we're not in a stabilization ecosystem - this will make one...
                result['new_stabilization_branch'] = '.'.join(release_version_split[:-1]) + '/' + context['trunk']
                result['new_release_branch'] = '.'.join(release_version_split[:-1]) + '/' + context['release_prefix']
                result['new_stabilization_version'] = '.'.join(release_version_split) + self.SUFFIX

            if context['is_stable']:
                result['current_release_branch'] = context['branch_parts'][0] + '/' + context['release_prefix']
            else:
                # we're on THE master branch - so there is not a current release branch
                result['current_release_branch'] = None

        else:
            # this can happen when making a hotfix: make a stabilization ecosystem from this commit
            result['release_version'] = current_version
            release_version_split = result['release_version'].split('.')

            # we're on an actual release branch, so this includes the full version
            result['new_release_branch'] = '.'.join(release_version_split) + '/' + context['release_prefix']
            result['new_stabilization_branch'] = '.'.join(release_version_split) + '/' + context['trunk']
            result['new_stabilization_version'] = '.'.join(release_version_split) + '.0' + self.SUFFIX
            result['current_release_branch'] = context['branch_parts'][0] + '/' + context['release_prefix']

        result.update(self.next_versions(release_version_split))
        return result

    def next_versions(self, release_version_split):
        # versions need at least 3 numbers: this raised IndexError on X.Y before schemes
        # existed, and still does
        int(release_version_split[2])
        next_min = str(int(release_version_split[1]) + 1)
        # we want to increment the last number, regardless of how many there are...
        next_stable_version = release_version_split.copy()
        next_stable_version[-1] = str(int(next_stable_version[-1]) + 1)
        return {
            'next_master_version': '.'.join([release_version_split[0], next_min, '0']) + self.SUFFIX,
            'next_stable_version': '.'.join(next_stable_version) + self.SUFFIX,
        }


class GradleSnapshotScheme(VersionScheme):
    # gradle (kotlin): development versions are X.Y.Z-SNAPSHOT, releases X.Y.Z.
    # - ignores the branch for new_*: always sets them from X.Y.
    # - current_release_branch comes from the branch name when is_stable, like maven.
    # - hotfix is "the version has no SNAPSHOT suffix", not "the version is tagged".
    # - next_master_version keeps the patch and suffix (1.2.3-SNAPSHOT -> 1.3.3-SNAPSHOT).

    def get_name(self):
        return 'gradle -SNAPSHOT'

    def compute(self, current_version, context):
        current_version_parts = current_version.split('.')
        current_version_number_parts = current_version.split('-')[0].split('.')
        new_stabilization_version = '.'.join(current_version_number_parts[:-1])
        if context['is_stable']:
            current_release_branch = context['branch_parts'][0] + '/' + context['release_prefix']
        else:
            current_release_branch = None
        return {
            'current_version': current_version,
            'current_release_branch': current_release_branch,
            'hotfix': not current_version.endswith('SNAPSHOT'),
            'new_stabilization_version': new_stabilization_version,
            'new_release_branch': new_stabilization_version + '/' + context['release_prefix'],
            'new_stabilization_branch': new_stabilization_version + '/' + context['trunk'],
            'next_master_version': '.'.join([
                current_version_parts[0],
                str(int(current_version_parts[1]) + 1),
                current_version_parts[2],
            ]),
            'next_stable_version': '.'.join([
                current_version_number_parts[0],
                current_version_number_parts[1],
                str(int(current_version_number_parts[2]) + 1) + '-SNAPSHOT',
            ]),
            'release_version': '.'.join(current_version_number_parts[:3]),
        }


class PipDevScheme(VersionScheme):
    # pip: PEP 440 development versions X.Y.Z.dev0; release_version drops the last part.
    # - current_release_branch comes from the version (X.Y of a 4-part version), set
    #   whenever the branch name has more than one part - task branches included.
    # - on a stabilization branch the new_* values use X.Y.Z, so they come out as
    #   1.2.0/<trunk> and 1.2.0.0.dev0.
    # - hotfix is "the version is tagged on this commit".

    def get_name(self):
        return 'pip .dev0'

    def compute(self, current_version, context):
        current_version_split = current_version.split('.')
        result = {
            'current_version': current_version,
            # is this commit tagged? if so, someone may want to do a hotfix
            'hotfix': current_version in context['tags_on_commit'],
        }

        release_version = '.'.join(current_version_split[:-1])
        stable_branch_version = '.'.join(current_version_split[:-2])
        if context['is_stable']:
            # this means we're NOT on THE master branch or a task branch
            result['release_version'] = release_version
            result['new_stabilization_branch'] = release_version + '/' + context['trunk']
            result['new_release_branch'] = release_version + '/' + context['release_prefix']
            result['new_stabilization_version'] = release_version + '.0.dev0'
        else:
            # this means we're on trunk or a trunk task
            result['new_stabilization_branch'] = stable_branch_version + '/' + context['trunk']
            result['new_release_branch'] = stable_branch_version + '/' + context['release_prefix']
            result['release_version'] = stable_branch_version + '.0'
            if context['the_master']:
                result['new_stabilization_version'] = current_version
            else:
                result['new_stabilization_version'] = None

        result['next_master_version'] = '.'.join([
            current_version_split[0],
            str(int(current_version_split[1]) + 1),
            '0.dev0'
        ])
        result['next_stable_version'] = '.'.join([
            current_version_split[0],
            current_version_split[1],
            str(int(current_version_split[2]) + 1)
        ]) + '.dev0'

        if len(context['branch_parts']) > 1:
            result['current_release_branch'] = stable_branch_version + '/' + context['release_prefix']
        else:
            result['current_release_branch'] = None

        return result


class NodePlainScheme(VersionScheme):
    # node: plain X.Y.Z with no development suffix; release_version is the current version.
    # - current_release_branch comes from the version (all but the last number).
    # - on a stabilization branch the new_* values use X.Y.Z (1.2.0/<trunk>, start 1.2.0.0).
    # - hotfix is "the version is tagged on this commit".

    def get_name(self):
        return 'node plain'

    def compute(self, current_version, context):
        release_version_split = current_version.split('.')
        result = {
            'current_version': current_version,
            'hotfix': current_version in context['tags_on_commit'],
            'release_version': current_version,
        }

        if context['is_stable']:
            result['current_release_branch'] = '.'.join(release_version_split[:-1]) + '/' + context['release_prefix']
        else:
            result['current_release_branch'] = None

        if context['a_task']:
            result['new_release_branch'] = None
            result['new_stabilization_branch'] = None
            result['new_stabilization_version'] = None
        elif context['is_stable']:
            result['new_release_branch'] = '.'.join(release_version_split) + '/' + context['release_prefix']
            result['new_stabilization_branch'] = '.'.join(release_version_split) + '/' + context['trunk']
            result['new_stabilization_version'] = '.'.join(release_version_split) + '.0'
        else:
            result['new_release_branch'] = '.'.join(release_version_split[:-1]) + '/' + context['release_prefix']
            result['new_stabilization_branch'] = '.'.join(release_version_split[:-1]) + '/' + context['trunk']
            result['new_stabilization_version'] = '.'.join(release_version_split)

        result['next_master_version'] = '.'.join([
            release_version_split[0],
            str(int(release_version_split[1]) + 1),
            '0'
        ])
        # we want to increment the last number, regardless of how many there are...
        next_stable_version = release_version_split.copy()
        next_stable_version[-1] = str(int(next_stable_version[-1]) + 1)
        result['next_stable_version'] = '.'.join(next_stable_version)
        return result


class XcodeBundleScheme(VersionScheme):
    # xcode: the version lives in two plist fields, CFBundleShortVersionString (X.Y) and
    # CFBundleVersion (the patch, Z.dev while developing). Use compute_from_parts with the
    # two fields; compute() splits a joined X.Y.rest version at the second dot.
    # - ignores the branch entirely: new_* and current_release_branch are always X.Y,
    #   even on task branches, and new_stabilization_version is next_stable_version.
    # - hotfix is "the patch has no .dev part", not "the version is tagged".
    # - development versions end in a bare .dev (X.Y.Z.dev), not .dev0.

    def get_name(self):
        return 'xcode .dev'

    def compute(self, current_version, context):
        parts = current_version.split('.')
        return self.compute_from_parts('.'.join(parts[:2]), '.'.join(parts[2:]), context)

    def compute_from_parts(self, major_minor, patch, context):
        patch_split = patch.split('.')
        major = int(major_minor.split('.')[0])
        minor = int(major_minor.split('.')[1])
        new_release_branch = major_minor + '/' + context['release_prefix']
        next_stable_version = '.'.join([str(major), str(minor), str(int(patch_split[0]) + 1), 'dev'])
        return {
            'hotfix': len(patch_split) <= 1,
            'current_version': major_minor + '.' + patch,
            'release_version': major_minor + '.' + patch_split[0],
            'new_release_branch': new_release_branch,
            'new_stabilization_branch': major_minor + '/' + context['trunk'],
            'next_master_version': '.'.join([str(major), str(minor + 1), '0', 'dev']),
            'next_stable_version': next_stable_version,
            # todo - this is sketchy at best...
            'new_stabilization_version': next_stable_version,
            'current_release_branch': new_release_branch,
        }


class SemverDevScheme(VersionScheme):
    # semver with a pre-release suffix: development versions are X.Y.Z-dev, releases X.Y.Z
    # (used by the plain VERSION file type).
    # - new_* are set only on trunk (a new ecosystem is only cut from trunk), else None.
    # - current_release_branch comes from the branch name when is_stable.
    # - hotfix is "the version is tagged on this commit".

    DEV_SUFFIX = '-dev'
    PATTERN = re.compile(r'^(\d+)\.(\d+)\.(\d+)(' + re.escape(DEV_SUFFIX) + r')?$')

    def get_name(self):
        return 'semver -dev'

    def compute(self, current_version, context):
        major, minor, patch = (int(part) for part in self.PATTERN.match(current_version).groups()[:3])
        result = {
            'current_version': current_version,
            # is this commit tagged? if so, someone may want to do a hotfix
            'hotfix': current_version in context['tags_on_commit'],
            'release_version': '{}.{}.{}'.format(major, minor, patch),
            'next_stable_version': '{}.{}.{}{}'.format(major, minor, patch + 1, self.DEV_SUFFIX),
            'next_master_version': '{}.{}.0{}'.format(major, minor + 1, self.DEV_SUFFIX),
        }

        # a new stabilization ecosystem (x.y/<trunk> + x.y/<release_prefix>) is only cut from trunk
        if context['the_master']:
            stable_line = '{}.{}'.format(major, minor)
            result['new_stabilization_branch'] = stable_line + '/' + context['trunk']
            result['new_release_branch'] = stable_line + '/' + context['release_prefix']
            result['new_stabilization_version'] = current_version
        else:
            result['new_stabilization_branch'] = None
            result['new_release_branch'] = None
            result['new_stabilization_version'] = None

        # inside a stabilization ecosystem, releases go to that line's release branch
        if context['is_stable']:
            result['current_release_branch'] = context['branch_parts'][0] + '/' + context['release_prefix']
        else:
            result['current_release_branch'] = None

        return result
