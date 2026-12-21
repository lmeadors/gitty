import re
from os import path

from gitty import GittyProjectType

DEV_SUFFIX = '-dev'
VERSION_PATTERN = re.compile(r'^(\d+)\.(\d+)\.(\d+)(' + re.escape(DEV_SUFFIX) + r')?$')


class GittyVersionFile(GittyProjectType):
    # a plain VERSION file at the repo root holding one semver line - for repos with no
    # build tool. development versions are X.Y.Z-dev (a semver pre-release, so it sorts
    # before X.Y.Z); releases are plain X.Y.Z.

    def get_name(self):
        return 'version'

    def is_in_use(self, context):
        git_api = context['git_api']
        project_file = '/'.join([(git_api.get_root_path(context)), 'VERSION'])
        is_version_file = path.isfile(project_file)
        if is_version_file:
            context['project_type_name'] = self.get_name()
            context['project_file'] = project_file
        return is_version_file

    def get_version_info(self, context):
        current_version = self.read_version(context['project_file'])
        major, minor, patch = (int(part) for part in VERSION_PATTERN.match(current_version).groups()[:3])
        context['current_version'] = current_version

        # is this commit tagged? if so, someone may want to do a hotfix
        context['hotfix'] = current_version in context['tags_on_commit']

        context['release_version'] = '{}.{}.{}'.format(major, minor, patch)
        context['next_stable_version'] = '{}.{}.{}{}'.format(major, minor, patch + 1, DEV_SUFFIX)
        context['next_master_version'] = '{}.{}.0{}'.format(major, minor + 1, DEV_SUFFIX)

        # a new stabilization ecosystem (x.y/<trunk> + x.y/<release_prefix>) is only cut from trunk
        if context['the_master']:
            stable_line = '{}.{}'.format(major, minor)
            context['new_stabilization_branch'] = stable_line + '/' + context['trunk']
            context['new_release_branch'] = stable_line + '/' + context['release_prefix']
            context['new_stabilization_version'] = current_version
        else:
            context['new_stabilization_branch'] = None
            context['new_release_branch'] = None
            context['new_stabilization_version'] = None

        # inside a stabilization ecosystem, releases go to that line's release branch
        if context['is_stable']:
            context['current_release_branch'] = context['branch_parts'][0] + '/' + context['release_prefix']
        else:
            context['current_release_branch'] = None

    @staticmethod
    def read_version(project_file):
        with open(project_file) as f:
            version = f.read().strip()
        if not VERSION_PATTERN.match(version):
            raise ValueError('{} must hold one version, like 1.0.0{} or 1.0.0 - got "{}"'.format(
                project_file, DEV_SUFFIX, version))
        return version

    def bump_version_to(self, context, new_version):
        print('set version to {} in {}'.format(new_version, context['project_file']))
        if not context['dry_run']:
            with open(context['project_file'], 'w') as f:
                f.write(new_version + '\n')
