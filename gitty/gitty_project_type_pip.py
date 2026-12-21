import ast
from os import path

from gitty import GittyProjectType
from gitty.gitty_version_scheme import PipDevScheme


class GittyPip(GittyProjectType):

    version_scheme = PipDevScheme()

    def get_name(self):
        return 'pip'

    def is_in_use(self, context):
        git_api = context['git_api']
        project_file = '/'.join([(git_api.get_root_path(context)), 'setup.py'])
        is_pip = path.exists(project_file)
        if is_pip:
            context['project_type_name'] = self.get_name()
            context['project_file'] = project_file
        return is_pip

    def read_current_version(self, context):
        return self.read_version(context['project_file'])

    @staticmethod
    def read_version(project_file):
        # find the literal version= keyword in the setup(...) call without executing setup.py
        # (bump_version_to only handles a literal version= line too)
        with open(project_file) as f:
            tree = ast.parse(f.read(), project_file)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == 'version' and isinstance(kw.value, ast.Constant):
                        return str(kw.value.value)
        raise ValueError('no literal version= found in {}'.format(project_file))

    def bump_version_to(self, context, new_version):
        # we need to read in the setup.py file and replace the
        print('set version to {} in {}'.format(new_version, context['project_file']))

        if not context['dry_run']:

            with open(context['project_file'], 'r') as setup_file:
                lines = setup_file.readlines()

            new_lines = []
            for line in lines:
                if line.strip().startswith('version='):
                    new_lines.append('    version="{}",'.format(new_version))
                else:
                    new_lines.append(line.rstrip())

            with open(context['project_file'], 'w') as setup_file:
                for line in new_lines:
                    setup_file.write(line + "\n")
