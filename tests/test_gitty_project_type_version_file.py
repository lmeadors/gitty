import os
import tempfile

from gitty.gitty_project_type_version_file import GittyVersionFile
from tests.test_gitty_project_type_base_test import ProjectTypeTestCase, FakeGitApi


class TestGittyVersionFile(ProjectTypeTestCase):

    def __init__(self, test_method_name):
        super().__init__(test_method_name)
        self.sample_dir = 'sample_files/version'

    def expected(self, **overrides):
        # what every branch shape shares for the sample VERSION file (1.2.0-dev)
        expected = {
            'project_type_name': 'version',
            'project_file': os.path.join(os.getcwd(), 'VERSION'),

            'git_ref': 'HEAD',
            'git_hash': 'git_hash_here',
            'git_remote': 'git_remote_here',

            'current_version': '1.2.0-dev',
            'release_version': '1.2.0',
            'next_stable_version': '1.2.1-dev',
            'next_master_version': '1.3.0-dev',

            'new_release_branch': None,
            'new_stabilization_branch': None,
            'new_stabilization_version': None,
            'current_release_branch': None,

            'the_master': False,
            'a_master': False,
            'a_task': False,
            'a_release': False,
            'is_stable': False,
            'hotfix': False,
            'tags_on_commit': [],
        }
        expected.update(overrides)
        return expected

    def test_is_not_in_use(self):
        cwd = self.go_to_temp_dir()
        context = {'git_api': FakeGitApi()}
        self.assertFalse(GittyVersionFile().is_in_use(context))
        self.assertNotIn('project_type_name', context)
        os.chdir(cwd)

    def test_is_in_use_and_get_name(self):
        cwd = self.go_to_sample_dir()
        project = GittyVersionFile()
        context = {'git_api': FakeGitApi()}
        self.assertTrue(project.is_in_use(context))
        self.assertEqual(project.get_name(), context['project_type_name'])
        os.chdir(cwd)

    def test_get_version_info_from_the_master(self):
        cwd = self.go_to_sample_dir()
        expected = self.expected(
            branch_parts=['master'],
            current_branch='master',
            task_prefix='tasks/',
            new_release_branch='1.2/releases',
            new_stabilization_branch='1.2/master',
            new_stabilization_version='1.2.0-dev',
            the_master=True,
            a_master=True,
        )
        self.check_project_type_version_info(expected, GittyVersionFile(), 'master')
        os.chdir(cwd)

    def test_get_version_info_on_stable(self):
        cwd = self.go_to_sample_dir()
        expected = self.expected(
            branch_parts=['1.2', 'master'],
            current_branch='1.2/master',
            task_prefix='1.2/tasks/',
            current_release_branch='1.2/releases',
            a_master=True,
            is_stable=True,
        )
        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/master')
        os.chdir(cwd)

    def test_get_version_info_from_master_task(self):
        cwd = self.go_to_sample_dir()
        expected = self.expected(
            branch_parts=['tasks', '123_snapped_the_frame'],
            current_branch='tasks/123_snapped_the_frame',
            task_prefix=None,
            a_task=True,
        )
        self.check_project_type_version_info(expected, GittyVersionFile(), 'tasks/123_snapped_the_frame')
        os.chdir(cwd)

    def test_get_version_info_from_stable_task(self):
        cwd = self.go_to_sample_dir()
        expected = self.expected(
            branch_parts=['1.2', 'tasks', '123_snapped_the_frame'],
            current_branch='1.2/tasks/123_snapped_the_frame',
            task_prefix=None,
            current_release_branch='1.2/releases',
            a_task=True,
            is_stable=True,
        )
        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/tasks/123_snapped_the_frame')
        os.chdir(cwd)

    def test_get_version_info_from_release_for_hotfix(self):
        cwd = self.go_to_sample_dir()
        tags = ['1.2.0-dev']
        expected = self.expected(
            branch_parts=['1.2', 'releases'],
            current_branch='1.2/releases',
            task_prefix=None,
            current_release_branch='1.2/releases',
            a_release=True,
            is_stable=True,
            hotfix=True,
            tags_on_commit=tags,
        )
        self.check_project_type_version_info(expected, GittyVersionFile(), '1.2/releases', tags)
        os.chdir(cwd)

    def test_release_version_on_stable_patch_line(self):
        # after a release, x.y/<trunk> carries x.y.(z+1)-dev; the next release from there is x.y.(z+1)
        cwd = self.go_to_temp_dir()
        temp_dir = tempfile.mkdtemp()
        with open(os.path.join(temp_dir, 'VERSION'), 'w') as f:
            f.write('1.2.3-dev\n')
        context = {
            'project_file': os.path.join(temp_dir, 'VERSION'),
            'trunk': 'main', 'release_prefix': 'releases',
            'the_master': False, 'is_stable': True, 'branch_parts': ['1.2', 'main'],
            'tags_on_commit': [],
        }
        GittyVersionFile().get_version_info(context)
        self.assertEqual('1.2.3', context['release_version'])
        self.assertEqual('1.2.4-dev', context['next_stable_version'])
        self.assertEqual('1.2/releases', context['current_release_branch'])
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
        self.assertEqual('1.2.0-dev', context['current_version'])

        project.bump_version_to(context, '1.3.0-dev')
        with open(destination) as f:
            self.assertEqual('1.3.0-dev\n', f.read())

        os.chdir(cwd)

    def test_do_not_bump_version_if_dry_run(self):
        cwd = self.go_to_sample_dir()
        destination = self.copy_sample_to_temp_dir('VERSION')

        GittyVersionFile().bump_version_to(self.bump_context(dry_run=True), '1.3.0-dev')
        with open(destination) as f:
            self.assertEqual('1.2.0-dev\n', f.read())

        os.chdir(cwd)

    def test_accepts_dev_and_release_versions(self):
        for content in ['1.0.0-dev\n', '1.0.0\n', '10.20.30-dev']:
            with tempfile.NamedTemporaryFile('w', delete=False) as f:
                f.write(content)
            self.assertEqual(content.strip(), GittyVersionFile.read_version(f.name))
            os.remove(f.name)

    def test_rejects_bad_versions(self):
        for content in ['', '\n', '1.0.0-dev\n2.0.0-dev\n', '1.0.0.dev0', '1.0', '1.0.0-SNAPSHOT', 'v1.0.0']:
            with tempfile.NamedTemporaryFile('w', delete=False) as f:
                f.write(content)
            with self.assertRaises(ValueError, msg=repr(content)):
                GittyVersionFile.read_version(f.name)
            os.remove(f.name)
