import os
from unittest import TestCase

from gitty import command_setup, setup
import tempfile

from gitty.gitty_support import read_gittyrc, resolve_trunk


class MockGitApi:
    def get_root_path(self, context):
        return os.getcwd()

    def get_current_branch(self, context):
        return 'master'

    def get_tags_on_commit(self, context):
        return []

    def git_hash(self, context, quiet):
        return 'hash-goes-here'

    def git_remote(self, context, quiet=False):
        return 'remote'


class TestCommand(TestCase):

    def test_setup(self):
        expected = {
            'current_branch': 'master',
            'project_type_name': 'unknown',
            'current_release_branch': None,
            'new_stabilization_version': None,
            'the_master': True,
            'branch_parts': ['master'],
            'a_master': True,
            'a_task': False,
            'a_release': False,
            'task_prefix': 'tasks/',
            'is_stable': False,
            'project_file': None,
            'current_version': 'unknown',
            'current_version_parts': ['unknown'],
            'parent_version_branch': 'master',
            'gitty_version': '1.1.2'
        }

        context = {
            'current_branch': 'master',
            'trunk': 'master',
            'task_prefix': 'tasks',
            'release_prefix': 'releases',
            'git_api': MockGitApi()
        }
        command_setup(context)
        # print(context)

    def test_setup_exits_cleanly_outside_a_git_work_tree(self):
        class NotARepoGitApi(MockGitApi):
            def is_inside_work_tree(self, context):
                return False

        with self.assertRaises(SystemExit) as cm:
            setup({'git_api': NotARepoGitApi()})
        self.assertIn('not inside a git working tree', str(cm.exception.code))

    def test_setup_exits_cleanly_in_a_repo_with_no_commits(self):
        # this used to crash with KeyError: 'tags_on_commit'
        class EmptyRepoGitApi(MockGitApi):
            def is_inside_work_tree(self, context):
                return True

            def has_commits(self, context):
                return False

        with self.assertRaises(SystemExit) as cm:
            setup({'git_api': EmptyRepoGitApi()})
        self.assertIn('no commits yet', str(cm.exception.code))


class TestResolveTrunk(TestCase):

    class DetectingGitApi:
        def __init__(self, default_branch):
            self.default_branch = default_branch

        def get_default_branch(self, context):
            return self.default_branch

    def test_gittyrc_trunk_wins_over_detection(self):
        config = resolve_trunk({'trunk': 'develop'}, self.DetectingGitApi('main'), {})
        self.assertEqual('develop', config['trunk'])

    def test_detected_branch_used_without_gittyrc_trunk(self):
        config = resolve_trunk({}, self.DetectingGitApi('main'), {})
        self.assertEqual('main', config['trunk'])

    def test_falls_back_to_master_when_nothing_detected(self):
        config = resolve_trunk({}, self.DetectingGitApi(None), {})
        self.assertEqual('master', config['trunk'])


class TestReadGittyrc(TestCase):

    def write_rc(self, text):
        handle, path = tempfile.mkstemp(suffix='.gittyrc')
        with os.fdopen(handle, 'w') as f:
            f.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_reads_keys_and_skips_blank_lines_and_comments(self):
        path = self.write_rc('# my settings\n\ntrunk = main\n\n  # indented comment\ntask_prefix=features\n')
        config = read_gittyrc(path, {'release_prefix': 'releases'})
        self.assertEqual({'trunk': 'main', 'task_prefix': 'features', 'release_prefix': 'releases'}, config)

    def test_value_may_contain_equals(self):
        config = read_gittyrc(self.write_rc('trunk=a=b\n'), {})
        self.assertEqual('a=b', config['trunk'])

    def test_missing_file_changes_nothing(self):
        self.assertEqual({'trunk': 'main'}, read_gittyrc('/no/such/.gittyrc', {'trunk': 'main'}))

    def test_line_without_equals_exits_with_a_clear_message(self):
        path = self.write_rc('trunk=main\nnonsense\n')
        with self.assertRaises(SystemExit) as cm:
            read_gittyrc(path, {})
        self.assertIn('line 2: expected key=value', str(cm.exception.code))
