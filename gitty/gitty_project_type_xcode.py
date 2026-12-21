from os import path
import plistlib
from gitty import GittyProjectType
from gitty.gitty_version_scheme import XcodeBundleScheme


class GittyXCode(GittyProjectType):

    version_scheme = XcodeBundleScheme()

    def get_name(self):
        return 'xcode'

    def is_in_use(self, context):
        is_xcode = path.exists('gitty-test/Info.plist')
        if is_xcode:
            context['project_type_name'] = self.get_name()
            context['project_file'] = 'gitty-test/Info.plist'
        return is_xcode

    def get_version_info(self, context):
        with open(context['project_file'], 'rb') as f:
            plist_data = plistlib.load(f)
            major_minor = plist_data['CFBundleShortVersionString']
            patch = plist_data['CFBundleVersion']

        context.update(self.version_scheme.compute_from_parts(major_minor, patch, context))

    def bump_version_to(self, context, new_version):
        # print('todo: set version to {} in {}'.format(new_version, context['project_file']))

        hotfix = context['hotfix']
        new_version_split = new_version.split('.')
        short_version_string = '.'.join(new_version_split[0:2])
        bundle_version = '.'.join(new_version_split[2:])
        # print(
        #     'set version to {} / {} in {}'.format(
        #         short_version_string, bundle_version, context['project_file']))
        with open(context['project_file'], 'rb') as f:
            plist_data = plistlib.load(f)
            plist_data['CFBundleShortVersionString'] = short_version_string
            plist_data['CFBundleVersion'] = bundle_version

        if not context['dry_run']:
            with open(context['project_file'], 'wb') as output_file:
                plistlib.dump(plist_data, output_file)
