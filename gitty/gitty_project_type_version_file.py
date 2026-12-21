from os import path

from gitty import GittyProjectType
from gitty.gitty_version_scheme import SemverDevScheme

DEV_SUFFIX = SemverDevScheme.DEV_SUFFIX
VERSION_PATTERN = SemverDevScheme.PATTERN


class GittyVersionFile(GittyProjectType):
    # a plain VERSION file at the repo root holding one semver line - for repos with no
    # build tool. development versions are X.Y.Z-dev (a semver pre-release, so it sorts
    # before X.Y.Z); releases are plain X.Y.Z.

    version_scheme = SemverDevScheme()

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

    def read_current_version(self, context):
        return self.read_version(context['project_file'])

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
