from xml.etree import ElementTree

from gitty.gitty_version_scheme import UnknownVersionScheme


class GittyProjectType:
    # a project type handles its project file: finding it (is_in_use), reading the
    # version (read_current_version) and rewriting it (bump_version_to). the version and
    # branch maths is delegated to its version scheme (see gitty_version_scheme.py).

    # a VersionScheme instance; subclasses set this
    version_scheme = None

    def get_name(self):
        return 'None'

    def read_current_version(self, context):
        # return the version string from context['project_file']
        raise NotImplementedError()

    def get_version_info(self, context):
        if self.version_scheme is None:
            print('put version info into context')
            return
        self.version_scheme.apply(self.read_current_version(context), context)

    def is_in_use(self, context):
        print('does this project type fit the current directory?')

    def bump_version_to(self, context, new_version):
        print('bump version in project file to {}'.format(new_version))


class GittyUnknownProjectType(GittyProjectType):

    version_scheme = UnknownVersionScheme()

    def get_name(self):
        return 'unknown'

    def is_in_use(self, context):
        context['project_type_name'] = self.get_name()
        context['project_file'] = None
        return True

    def read_current_version(self, context):
        return None

    def get_version_info(self, context):
        from gitty import Color
        print(Color.red_lt('unable to get version info for unknown project type'))
        super().get_version_info(context)

    def bump_version_to(self, context, new_version):
        from gitty import Color
        print(Color.red_lt('unable to set version for unknown project type'))

