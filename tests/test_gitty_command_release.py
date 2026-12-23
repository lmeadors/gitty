import os
import subprocess
import sys
import tempfile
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

    def test_not_available_on_other_branches(self):
        # main is not a trunk here: CONFIG_DEFAULTS says it is master
        for branch in ['foo', 'feature/foo', 'main', '1.2/main', '1.2/feature/foo']:
            with self.subTest(branch=branch):
                self.assertFalse(GittyRelease().is_available(release_context(branch)))

    def test_not_available_for_unknown_project_type(self):
        self.assertFalse(GittyRelease().is_available(release_context('master', 'unknown')))

    def test_not_available_outside_git(self):
        context = release_context('master')
        context['current_branch'] = None
        self.assertFalse(GittyRelease().is_available(context))


class TestGittyReleaseInARepo(TestCase):
    # runs bin/gitty in a throwaway repo, because what matters is what git ends up with

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = os.path.join(temp.name, 'repo')
        os.mkdir(self.repo)
        self.root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # an empty HOME keeps the developer's .gittyrc, plugins, and git config out of it
        self.env = dict(os.environ, HOME=temp.name, PYTHONPATH=self.root, GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'test')
        self.git('config', 'user.email', 'test@example.com')

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def gitty(self, *args):
        return subprocess.run([sys.executable, os.path.join(self.root, 'bin', 'gitty'), *args],
                              cwd=self.repo, env=self.env, capture_output=True, text=True)

    def commit(self, name, content):
        with open(os.path.join(self.repo, name), 'w') as f:
            f.write(content)
        self.git('add', name)
        self.git('commit', '-q', '-m', 'changed ' + name)

    def test_releases_from_trunk_then_from_the_version_line(self):
        self.commit('VERSION', '1.0.0-dev\n')
        self.assertEqual(0, self.gitty('r').returncode)
        self.git('checkout', '-q', '1.0/main')
        self.assertEqual(0, self.gitty('r').returncode)
        self.assertEqual('1.0.0\n1.0.1', self.git('tag'))
        self.assertEqual('1.0.1', self.git('show', '1.0/releases:VERSION'))

    def test_stops_when_a_command_fails(self):
        self.commit('VERSION', '1.0.0-dev\n')
        self.gitty('r')
        # make the merge into 1.0/releases conflict
        self.git('checkout', '-q', '1.0/releases')
        self.commit('file', 'one\n')
        self.git('checkout', '-q', '1.0/main')
        self.commit('file', 'two\n')

        result = self.gitty('r')

        self.assertEqual(1, result.returncode)
        self.assertIn('stopped', result.stdout)
        self.assertEqual('1.0.0', self.git('tag'))

    def test_releases_when_the_version_does_not_change(self):
        # node versions have no development suffix, so there may be nothing to commit
        self.commit('package.json', '{\n  "version": "1.0.0"\n}')
        self.assertEqual(0, self.gitty('r').returncode)
        self.assertEqual(0, self.gitty('r').returncode)
        self.assertEqual('1.0.0\n1.1.0', self.git('tag'))
