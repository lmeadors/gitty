import ast
from os import path

from gitty import GittyProjectType


class GittyPip(GittyProjectType):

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

    def get_version_info(self, context):

        # load what we know from the setup file
        current_version = self.read_version(context['project_file'])
        current_version_split = current_version.split(".")
        context['current_version'] = current_version

        # is this commit tagged? if so, someone may want to do a hotfix
        context['hotfix'] = current_version in context['tags_on_commit']

        # there are 2 kinds of branches
        # - release
        # - master (includes tasks)

        # is this correct on a release branch? i don't think it is...
        release_version = '.'.join(current_version_split[:-1])
        context['release_version'] = release_version

        stable_branch_version = '.'.join(current_version_split[:-2])
        if context['is_stable']:
            # this means we're NOT on THE master branch or a task branch
            context['new_stabilization_branch'] = release_version + '/' + context['trunk']
            context['new_release_branch'] = release_version + '/' + context['release_prefix']
            context['new_stabilization_version'] = release_version + '.0.dev0'
        else:
            # this means we're on a branch like 1.0/master
            context['new_stabilization_branch'] = stable_branch_version + '/' + context['trunk']
            context['new_release_branch'] = stable_branch_version + '/' + context['release_prefix']
            context['release_version'] = stable_branch_version + '.0'

            if context['the_master']:
                context['new_stabilization_version'] = current_version
            else:
                context['new_stabilization_version'] = None

        next_master_version = '.'.join([
            current_version_split[0],
            str(int(current_version_split[1]) + 1),
            '0.dev0'
        ])
        context['next_master_version'] = next_master_version

        next_stable_version = '.'.join([
            current_version_split[0],
            current_version_split[1],
            str(int(current_version_split[2]) + 1)
        ])
        context['next_stable_version'] = next_stable_version + '.dev0'

        if len(context['branch_parts']) > 1:
            context['current_release_branch'] = stable_branch_version + '/' + context['release_prefix']
        else:
            context['current_release_branch'] = None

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
