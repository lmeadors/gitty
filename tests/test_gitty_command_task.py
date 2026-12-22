import sys
from unittest import TestCase

from gitty import DescribeExecutor, GittyCommand
from gitty.gitty_command_task import GittyTask
from gitty.gitty_git_api import GitAPI
from tests.test_gitty_project_type_base_test import CONFIG_DEFAULTS, FakeGitApi


def branch_context(branch):
    # a context built the way gitty builds it, so a_task/a_release/task_prefix are real
    context = dict(CONFIG_DEFAULTS, git_api=FakeGitApi())
    GittyCommand.add_branch_info_to_context(context, branch)
    return context


class TestGittyTask(TestCase):
    def test_get_description(self):
        expected = [
            '# start a new task branch (name is required)',
            '# for example: if you said "gitty task 123234_sample_task_here", then you would get this:',
            '$ git checkout -b blah/123234_sample_task_here',
        ]
        cmd = GittyTask()
        context = {
            'task_prefix': 'blah/',
            'task_name': '123_foo',
            'git_api': GitAPI(DescribeExecutor()),
        }
        self.assertEqual(expected, cmd.get_description(context))

    def test_get_description_uses_the_line_prefix(self):
        description = GittyTask().get_description(dict(branch_context('1.2/master'), git_api=GitAPI(DescribeExecutor())))
        self.assertEqual('$ git checkout -b 1.2/tasks/123234_sample_task_here', description[-1])

    def test_should_not_make_a_task_outside_of_a_git_repo(self):
        cmd = GittyTask()
        context = {'current_branch': None}
        self.assertFalse(cmd.is_available(context))

    def test_should_not_make_a_task_in_a_git_repo_on_a_task(self):
        cmd = GittyTask()
        self.assertFalse(cmd.is_available(branch_context('tasks/foo')))
        self.assertFalse(cmd.is_available(branch_context('1.2/tasks/foo')))

    def test_should_not_make_a_task_on_a_release_branch(self):
        # task_prefix is None there, so the branch would have been named "None<task name>"
        self.assertFalse(GittyTask().is_available(branch_context('1.2/releases')))

    def test_should_make_a_task_in_a_git_repo_not_on_a_task(self):
        cmd = GittyTask()
        self.assertTrue(cmd.is_available(branch_context('master')))
        self.assertTrue(cmd.is_available(branch_context('1.2/master')))

    def test_should_really_do_it(self):
        sys.argv = ['gitty', 't', 'task_name']
        context = {
            'task_prefix': 'blah/',
            'task_name': '123_foo',
            'git_api': GitAPI(DescribeExecutor()),
        }
        cmd = GittyTask()
        cmd.do_it(context)
