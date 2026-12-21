from os import path
from xml.etree import ElementTree

from gitty import GittyProjectType
from gitty.gitty_version_scheme import MavenSnapshotScheme


# this is to make the xml in the pom retain comments...
from gitty.gitty_xml_tree_builder import CommentedTreeBuilder


class GittyMaven(GittyProjectType):

    pom_ns = 'http://maven.apache.org/POM/4.0.0'
    ns = {'pom': pom_ns}

    version_scheme = MavenSnapshotScheme()

    def get_name(self):
        return 'maven'

    def is_in_use(self, context):
        is_maven = path.exists('pom.xml')
        if is_maven:
            context['project_type_name'] = self.get_name()
            context['project_file'] = 'pom.xml'
        return is_maven

    def read_current_version(self, context):
        pom, pom_doc = self.read_pom()
        return pom.find('pom:version', self.ns).text

    def bump_version_to(self, context, new_version):
        print('# setting pom version to "{}"'.format(new_version))

        if not context['dry_run']:

            pom, pom_doc = self.read_pom()

            version_tag = pom.find('pom:version', self.ns)
            version_tag.text = new_version
            pom_doc.write("pom.xml")

            # read the pom back in...
            f = open("pom.xml", "r")
            contents = f.readlines()
            f.close()

            # insert xml declaration
            contents.insert(0, '<?xml version="1.0" encoding="UTF-8"?>\n')
            # append a blank line
            contents.append('\n')

            f = open("pom.xml", "w")
            contents = "".join(contents)
            f.write(contents)
            f.close()

    def read_pom(self):
        # a pom has a namespace
        ElementTree.register_namespace('', self.pom_ns)
        # we use this so we preserve comments in the pom
        parser = ElementTree.XMLParser(target=CommentedTreeBuilder())
        pom_doc = ElementTree.parse('pom.xml', parser)
        pom = pom_doc.getroot()
        return pom, pom_doc
