import os
import tempfile

from gitty.gitty_project_type_version_file import GittyVersionFile
from tests.test_gitty_project_type_base_test import ProjectTypeTestCase, FakeGitApi


class TestGittyVersionFile(ProjectTypeTestCase):

    def __init__(self, test_method_name):
        super().__init__(test_method_name)
        self.sample_dir = 'sample_files/version'

    def test_is_not_in_use(self):
        cwd = self.go_to_temp_dir()
        context = {'git_api': FakeGitApi()}
        project = GittyVersionFile()
        self.assertFalse(project.is_in_use(context))
        self.assertEqual('lol, nope', context.get('project_type_name', 'lol, nope'))
        os.chdir(cwd)

    def test_is_in_use_and_get_name(self):
        cwd = self.go_to_sample_dir()

        project = GittyVersionFile()
        context = {'git_api': FakeGitApi()}
        self.assertTrue(project.is_in_use(context))
        self.assertEqual(project.get_name(), context['project_type_name'])

        # go back where we started
        os.chdir(cwd)

    def test_get_version_info_from_the_master(self):
        # go to the sample directory
        cwd = self.go_to_sample_dir()

        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',

            'current_version': '1.2.0.dev0',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1.dev0',
            'next_master_version': '1.3.0.dev0',

            'branch_parts': ['master'],
            'current_branch': 'master',
            'current_release_branch': None,
            'task_prefix': 'tasks/',

            'new_release_branch': '1.2/releases',
            'new_stabilization_branch': '1.2/master',
            'new_stabilization_version': '1.2.0.dev0',

            'the_master': True,
            'a_master': True,
            'a_task': False,
            'a_release': False,
            'is_stable': False,
            'hotfix': False,
            'tags_on_commit': [],

        }

        # create the project and verify it is setting the context up as expected
        self.check_project_type_version_info(expected, GittyVersionFile(), 'master')

        # go back where we started
        os.chdir(cwd)

    def test_get_version_info_on_stable(self):
        # go to the sample directory
        cwd = self.go_to_sample_dir()

        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',

            'current_version': '1.2.0.dev0',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1.dev0',
            'next_master_version': '1.3.0.dev0',

            'branch_parts': ['1.2', 'master'],
            'current_branch': '1.2/master',
            'current_release_branch': '1.2/releases',
            'task_prefix': '1.2/tasks/',

            'new_release_branch': '1.2.0/releases',
            'new_stabilization_version': '1.2.0.0.dev0',
            'new_stabilization_branch': '1.2.0/master',

            'the_master': False,
            'a_master': True,
            'a_task': False,
            'a_release': False,
            'is_stable': True,
            'hotfix': False,
            'tags_on_commit': [],

        }

        # create the project and verify it is setting the context up as expected
        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/master')

        # go back where we started
        os.chdir(cwd)

    def test_get_version_info_from_master_task(self):
        # save our location and go to the sample dir we need
        cwd = self.go_to_sample_dir()

        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',
            'current_version': '1.2.0.dev0',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1.dev0',
            'next_master_version': '1.3.0.dev0',

            'branch_parts': ['tasks', '123_snapped_the_frame'],
            'current_branch': 'tasks/123_snapped_the_frame',
            'current_release_branch': '1.2/releases',
            'task_prefix': None,

            'new_release_branch': '1.2/releases',
            'new_stabilization_version': None,
            'new_stabilization_branch': '1.2/master',

            'the_master': False,
            'a_master': False,
            'a_task': True,
            'a_release': False,
            'is_stable': False,
            'hotfix': False,
            'tags_on_commit': [],

        }

        self.check_project_type_version_info(expected, GittyVersionFile(), 'tasks/123_snapped_the_frame')

        # go back where we started
        os.chdir(cwd)

    def test_get_version_info_from_stable_task(self):

        # save our location and go to the sample dir we need
        cwd = self.go_to_sample_dir()

        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',

            'current_version': '1.2.0.dev0',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1.dev0',
            'next_master_version': '1.3.0.dev0',

            'branch_parts': ['1.2', 'tasks', '123_snapped_the_frame'],
            'current_branch': '1.2/tasks/123_snapped_the_frame',
            'current_release_branch': '1.2/releases',
            'task_prefix': None,

            'new_release_branch': '1.2.0/releases',
            'new_stabilization_version': '1.2.0.0.dev0',
            'new_stabilization_branch': '1.2.0/master',

            'the_master': False,
            'a_master': False,
            'a_task': True,
            'a_release': False,
            'is_stable': True,
            'hotfix': False,
            'tags_on_commit': [],

        }

        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/tasks/123_snapped_the_frame')

        # go back where we started
        os.chdir(cwd)

    def test_get_version_info_from_release_for_hotfix(self):
        # save our location and go to the sample dir we need
        cwd = self.go_to_sample_dir()

        tags = ['1.2.0.dev0']
        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',

            'current_version': '1.2.0.dev0',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1.dev0',
            'next_master_version': '1.3.0.dev0',

            'branch_parts': ['1.2', 'releases'],
            'current_branch': '1.2/releases',
            'current_release_branch': '1.2/releases',
            'task_prefix': None,

            'new_release_branch': '1.2.0/releases',
            'new_stabilization_version': '1.2.0.0.dev0',
            'new_stabilization_branch': '1.2.0/master',

            'the_master': False,
            'a_master': False,
            'a_task': False,
            'a_release': True,
            'is_stable': True,
            'hotfix': True,
            'tags_on_commit': tags

        }

        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/releases', tags)

        # go back where we started
        os.chdir(cwd)

    def bump_context(self, dry_run):
        return {
            'project_file': 'VERSION',
            'dry_run': dry_run,
            'trunk': 'master',
            'release_prefix': 'releases',
            'branch_parts': ['master'],
            'a_task': False,
            'is_stable': False,
            'the_master': True,
            'tags_on_commit': [],
        }

    def test_bump_version(self):
        cwd = self.go_to_sample_dir()
        destination = self.copy_sample_to_temp_dir('VERSION')

        context = self.bump_context(dry_run=False)
        project = GittyVersionFile()
        project.get_version_info(context)
        self.assertEqual('1.2.0.dev0', context['current_version'])

        project.bump_version_to(context, '1.3.0.dev0')
        with open(destination) as f:
            self.assertEqual('1.3.0.dev0\n', f.read())

        os.chdir(cwd)

    def test_do_not_bump_version_if_dry_run(self):
        cwd = self.go_to_sample_dir()
        destination = self.copy_sample_to_temp_dir('VERSION')

        context = self.bump_context(dry_run=True)
        GittyVersionFile().bump_version_to(context, '1.3.0.dev0')
        with open(destination) as f:
            self.assertEqual('1.2.0.dev0\n', f.read())

        os.chdir(cwd)

    def test_rejects_empty_or_multi_line_file(self):
        for content in ['', '\n', '1.0.0.dev0\n2.0.0.dev0\n']:
            with tempfile.NamedTemporaryFile('w', suffix='VERSION', delete=False) as f:
                f.write(content)
            with self.assertRaises(ValueError):
                GittyVersionFile.read_version(f.name)
            os.remove(f.name)
