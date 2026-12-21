import json
from os import path

from gitty import GittyProjectType
from gitty.gitty_version_scheme import NodePlainScheme


class GittyNode(GittyProjectType):

    version_scheme = NodePlainScheme()

    def get_name(self):
        return 'node'

    def is_in_use(self, context):
        is_node = path.exists('package.json')
        if is_node:
            context['project_type_name'] = self.get_name()
            context['project_file'] = 'package.json'
        return is_node

    def read_current_version(self, context):
        with open(context['project_file']) as package_json:
            return json.load(package_json)['version']

    def bump_version_to(self, context, new_version):
        print('bump version to {}'.format(new_version))

        if not context['dry_run']:
            with open('package.json') as package_json:
                data = json.load(package_json)
                data['version'] = new_version
            with open('package.json', 'w') as outfile:
                json.dump(data, outfile, indent=4)