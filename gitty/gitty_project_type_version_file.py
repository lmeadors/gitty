from os import path

from .gitty_project_type_pip import GittyPip


class GittyVersionFile(GittyPip):
    # a plain VERSION file at the repo root holding one line, e.g. 1.2.0.dev0 - for
    # repos with no build tool. versions follow the pip scheme (X.Y.Z.dev0 -> X.Y.Z),
    # so the version math is inherited from GittyPip; only the file handling differs.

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

    @staticmethod
    def read_version(project_file):
        with open(project_file) as f:
            version = f.read().strip()
        if not version or '\n' in version:
            raise ValueError('{} must hold exactly one version, like 1.0.0.dev0'.format(project_file))
        return version

    def bump_version_to(self, context, new_version):
        print('set version to {} in {}'.format(new_version, context['project_file']))
        if not context['dry_run']:
            with open(context['project_file'], 'w') as f:
                f.write(new_version + '\n')
