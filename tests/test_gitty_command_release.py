from unittest import TestCase

from gitty import GittyCommand
from gitty.gitty_command_release import GittyRelease
from tests.test_gitty_project_type_base_test import CONFIG_DEFAULTS, FakeGitApi


def release_context(branch, project_type_name='pip'):
    context = dict(CONFIG_DEFAULTS, git_api=FakeGitApi(), project_type_name=project_type_name)
    GittyCommand.add_branch_info_to_context(context, branch)
    return context


class TestGittyReleaseIsAvailable(TestCase):

    def test_available_on_trunk(self):
        self.assertTrue(GittyRelease().is_available(release_context('master')))

    def test_available_on_stabilization_branch(self):
        self.assertTrue(GittyRelease().is_available(release_context('1.2/master')))

    def test_not_available_on_tasks(self):
        self.assertFalse(GittyRelease().is_available(release_context('tasks/foo')))
        self.assertFalse(GittyRelease().is_available(release_context('1.2/tasks/foo')))

    def test_not_available_on_release_branch(self):
        # releasing from x.y/releases would merge the branch into itself and re-tag (or, for
        # pip, check out a wrong branch like 1/releases)
        self.assertFalse(GittyRelease().is_available(release_context('1.2/releases')))

    def test_not_available_for_unknown_project_type(self):
        self.assertFalse(GittyRelease().is_available(release_context('master', 'unknown')))

    def test_not_available_outside_git(self):
        context = release_context('master')
        context['current_branch'] = None
        self.assertFalse(GittyRelease().is_available(context))
