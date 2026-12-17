from unittest import TestCase
from unittest.mock import patch

from gitty.gitty_command import installed_gitty_version
from gitty.gitty_command_version import GittyVersion


class TestInstalledGittyVersion(TestCase):
    @patch('importlib.metadata.version', side_effect=lambda dist: {'gitty-lmeadors': '1.2.3'}[dist])
    @patch('importlib.metadata.packages_distributions', return_value={'gitty': ['gitty-lmeadors']})
    def test_uses_distribution_that_provides_the_gitty_module(self, _pd, _version):
        self.assertEqual('1.2.3', installed_gitty_version())

    @patch('importlib.metadata.version', side_effect=lambda dist: {'gitty': '4.5.6'}[dist])
    @patch('importlib.metadata.packages_distributions', return_value={})
    def test_falls_back_to_gitty_when_module_not_mapped(self, _pd, _version):
        self.assertEqual('4.5.6', installed_gitty_version())


class TestGittyVersion(TestCase):
    def test_get_description(self):
        cmd = GittyVersion()
        description = cmd.get_description({'gitty_version': 'foo'})
        self.assertEqual("show current gitty version (foo)", description[0])
        self.assertEqual(1, len(description))

    def test_is_always_available(self):
        cmd = GittyVersion()
        self.assertTrue(cmd.is_available({}))

    def test_should_do_it(self):
        cmd = GittyVersion()
        cmd.do_it({'gitty_version': 'foo'})
