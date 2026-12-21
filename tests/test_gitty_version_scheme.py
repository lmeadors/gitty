from unittest import TestCase

from gitty import GittyCommand
from gitty.gitty_project_type import GittyUnknownProjectType
from gitty.gitty_project_type_gradle_kotlin import GittyGradleKotlin
from gitty.gitty_project_type_maven import GittyMaven
from gitty.gitty_project_type_node import GittyNode
from gitty.gitty_project_type_pip import GittyPip
from gitty.gitty_project_type_version_file import GittyVersionFile
from gitty.gitty_project_type_xcode import GittyXCode
from gitty.gitty_version_scheme import (
    VERSION_KEYS, VersionScheme, UnknownVersionScheme, MavenSnapshotScheme, GradleSnapshotScheme,
    PipDevScheme, NodePlainScheme, XcodeBundleScheme, SemverDevScheme,
)
from tests.test_gitty_project_type_base_test import CONFIG_DEFAULTS, FakeGitApi

# the schemes are pure: these tests use no sample files and never chdir. the expected
# values pin each scheme's current maths, quirks included - the schemes disagree with
# each other on purpose until a later change makes them agree.


def branch_context(branch, tags=(), trunk='master'):
    context = dict(CONFIG_DEFAULTS, trunk=trunk, git_api=FakeGitApi(list(tags)))
    GittyCommand.add_branch_info_to_context(context, branch)
    return context


class SchemeTestCase(TestCase):
    scheme = None

    def check(self, version, branch, expected, tags=(), trunk='master'):
        context = branch_context(branch, tags, trunk)
        before = dict(context)
        result = self.scheme.compute(version, context)
        self.assertEqual(before, context, 'compute must not change the context')
        self.assertEqual(expected, result)
        return result


class TestVersionSchemeBase(TestCase):

    def test_compute_is_abstract(self):
        with self.assertRaises(NotImplementedError):
            VersionScheme().compute('1.0.0', {})

    def test_apply_merges_into_context(self):
        context = branch_context('master')
        context['current_release_branch'] = 'preset'
        returned = NodePlainScheme().apply('1.2.0', context)
        self.assertIs(context, returned)
        self.assertEqual('1.2.0', context['current_version'])
        self.assertIsNone(context['current_release_branch'])

    def test_every_project_type_has_a_scheme(self):
        for project_type, scheme_class in [
            (GittyMaven(), MavenSnapshotScheme),
            (GittyNode(), NodePlainScheme),
            (GittyPip(), PipDevScheme),
            (GittyGradleKotlin(), GradleSnapshotScheme),
            (GittyXCode(), XcodeBundleScheme),
            (GittyVersionFile(), SemverDevScheme),
            (GittyUnknownProjectType(), UnknownVersionScheme),
        ]:
            self.assertIsInstance(project_type.version_scheme, scheme_class, project_type.get_name())


class TestUnknownVersionScheme(SchemeTestCase):
    scheme = UnknownVersionScheme()

    def test_everything_is_none(self):
        self.check(None, 'master', {key: None for key in VERSION_KEYS})


class TestMavenSnapshotScheme(SchemeTestCase):
    scheme = MavenSnapshotScheme()

    def test_trunk(self):
        self.check('1.2.0-SNAPSHOT', 'master', {
            'current_version': '1.2.0-SNAPSHOT',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0-SNAPSHOT',
            'current_release_branch': None,
            'next_master_version': '1.3.0-SNAPSHOT',
            'next_stable_version': '1.2.1-SNAPSHOT',
        })

    def test_trunk_named_main(self):
        result = self.check('1.2.0-SNAPSHOT', 'main', {
            'current_version': '1.2.0-SNAPSHOT',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/main',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0-SNAPSHOT',
            'current_release_branch': None,
            'next_master_version': '1.3.0-SNAPSHOT',
            'next_stable_version': '1.2.1-SNAPSHOT',
        }, trunk='main')
        self.assertEqual('1.2/main', result['new_stabilization_branch'])

    def test_stabilization_branch_uses_full_version_for_new_branches(self):
        self.check('1.2.3-SNAPSHOT', '1.2/master', {
            'current_version': '1.2.3-SNAPSHOT',
            'hotfix': False,
            'release_version': '1.2.3',
            'new_stabilization_branch': '1.2.3/master',
            'new_release_branch': '1.2.3/releases',
            'new_stabilization_version': '1.2.3.0-SNAPSHOT',
            # from the branch name, not the version
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0-SNAPSHOT',
            'next_stable_version': '1.2.4-SNAPSHOT',
        })

    def test_trunk_task(self):
        self.check('1.2.0-SNAPSHOT', 'tasks/foo', {
            'current_version': '1.2.0-SNAPSHOT',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': None,
            'new_release_branch': None,
            'new_stabilization_version': None,
            'current_release_branch': None,
            'next_master_version': '1.3.0-SNAPSHOT',
            'next_stable_version': '1.2.1-SNAPSHOT',
        })

    def test_release_version_is_a_hotfix_base(self):
        self.check('1.2.3', '1.2/releases', {
            'current_version': '1.2.3',
            'hotfix': True,
            'release_version': '1.2.3',
            'new_stabilization_branch': '1.2.3/master',
            'new_release_branch': '1.2.3/releases',
            'new_stabilization_version': '1.2.3.0-SNAPSHOT',
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0-SNAPSHOT',
            'next_stable_version': '1.2.4-SNAPSHOT',
        }, tags=['1.2.3'])

    def test_four_part_version_bumps_the_last_number(self):
        result = self.scheme.compute('1.2.3.4-SNAPSHOT', branch_context('1.2.3/master'))
        self.assertEqual('1.2.3.5-SNAPSHOT', result['next_stable_version'])
        self.assertEqual('1.3.0-SNAPSHOT', result['next_master_version'])

    def test_two_part_version_raises(self):
        with self.assertRaises(IndexError):
            self.scheme.compute('1.2-SNAPSHOT', branch_context('master'))


class TestGradleSnapshotScheme(SchemeTestCase):
    scheme = GradleSnapshotScheme()

    def test_new_values_ignore_the_branch(self):
        expected = {
            'current_version': '1.2.3-SNAPSHOT',
            'hotfix': False,
            'release_version': '1.2.3',
            'new_stabilization_version': '1.2',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            # keeps the patch and the suffix
            'next_master_version': '1.3.3-SNAPSHOT',
            'next_stable_version': '1.2.4-SNAPSHOT',
        }
        for branch, current_release_branch in [
            ('master', None),
            ('tasks/foo', None),
            ('1.2/master', '1.2/releases'),
            ('1.2/tasks/foo', '1.2/releases'),
            ('1.2/releases', '1.2/releases'),
        ]:
            self.check('1.2.3-SNAPSHOT', branch, dict(expected, current_release_branch=current_release_branch))

    def test_current_release_branch_comes_from_the_branch_name(self):
        # gitty help/release used to crash on x.y/<trunk> with a KeyError: gradle never set this
        result = self.scheme.compute('1.4.7-SNAPSHOT', branch_context('1.2/main', trunk='main'))
        self.assertEqual('1.2/releases', result['current_release_branch'])

    def test_hotfix_means_no_snapshot_suffix(self):
        self.assertTrue(self.scheme.compute('1.2.3', branch_context('1.2/releases'))['hotfix'])
        self.assertFalse(self.scheme.compute('1.2.3-SNAPSHOT', branch_context('1.2/releases', tags=['1.2.3-SNAPSHOT']))['hotfix'])


class TestPipDevScheme(SchemeTestCase):
    scheme = PipDevScheme()

    def test_trunk(self):
        self.check('1.2.0.dev0', 'master', {
            'current_version': '1.2.0.dev0',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0.dev0',
            'current_release_branch': None,
            'next_master_version': '1.3.0.dev0',
            'next_stable_version': '1.2.1.dev0',
        })

    def test_stabilization_branch(self):
        self.check('1.2.0.dev0', '1.2/master', {
            'current_version': '1.2.0.dev0',
            'hotfix': False,
            'release_version': '1.2.0',
            # X.Y.Z, not X.Y: 1.2.0/master and 1.2.0.0.dev0
            'new_stabilization_branch': '1.2.0/master',
            'new_release_branch': '1.2.0/releases',
            'new_stabilization_version': '1.2.0.0.dev0',
            # from the version, not the branch name
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0.dev0',
            'next_stable_version': '1.2.1.dev0',
        })

    def test_trunk_task(self):
        # pip sets the new_* branches on tasks too (add_branch_info_to_context's None
        # presets get overwritten), and a current_release_branch for any 2-part branch name
        self.check('1.2.0.dev0', 'tasks/foo', {
            'current_version': '1.2.0.dev0',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': None,
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0.dev0',
            'next_stable_version': '1.2.1.dev0',
        })

    def test_tagged_release_drops_the_patch(self):
        # release_version always drops the last part, so a plain 1.2.3 gives 1.2
        self.check('1.2.3', '1.2/releases', {
            'current_version': '1.2.3',
            'hotfix': True,
            'release_version': '1.2',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0.dev0',
            'current_release_branch': '1/releases',
            'next_master_version': '1.3.0.dev0',
            'next_stable_version': '1.2.4.dev0',
        }, tags=['1.2.3'])


class TestNodePlainScheme(SchemeTestCase):
    scheme = NodePlainScheme()

    def test_trunk(self):
        self.check('1.2.0', 'master', {
            'current_version': '1.2.0',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0',
            'current_release_branch': None,
            'next_master_version': '1.3.0',
            'next_stable_version': '1.2.1',
        })

    def test_stabilization_branch(self):
        self.check('1.2.3', '1.2/master', {
            'current_version': '1.2.3',
            'hotfix': False,
            'release_version': '1.2.3',
            'new_stabilization_branch': '1.2.3/master',
            'new_release_branch': '1.2.3/releases',
            'new_stabilization_version': '1.2.3.0',
            # from the version, not the branch name
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0',
            'next_stable_version': '1.2.4',
        })

    def test_stable_task(self):
        self.check('1.2.3', '1.2/tasks/foo', {
            'current_version': '1.2.3',
            'hotfix': False,
            'release_version': '1.2.3',
            'new_stabilization_branch': None,
            'new_release_branch': None,
            'new_stabilization_version': None,
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0',
            'next_stable_version': '1.2.4',
        })

    def test_tagged_is_hotfix(self):
        self.assertTrue(self.scheme.compute('1.2.3', branch_context('1.2/releases', tags=['1.2.3']))['hotfix'])


class TestXcodeBundleScheme(SchemeTestCase):
    scheme = XcodeBundleScheme()

    expected_dev = {
        'current_version': '1.2.3.dev',
        'hotfix': False,
        'release_version': '1.2.3',
        'new_stabilization_branch': '1.2/master',
        'new_release_branch': '1.2/releases',
        'new_stabilization_version': '1.2.4.dev',
        'current_release_branch': '1.2/releases',
        'next_master_version': '1.3.0.dev',
        'next_stable_version': '1.2.4.dev',
    }

    def test_ignores_the_branch(self):
        for branch in ['master', 'tasks/foo', '1.2/master', '1.2/releases']:
            self.assertEqual(self.expected_dev, self.scheme.compute_from_parts('1.2', '3.dev', branch_context(branch)))

    def test_compute_splits_after_major_minor(self):
        self.check('1.2.3.dev', 'master', self.expected_dev)

    def test_hotfix_means_no_dev_part(self):
        self.assertTrue(self.scheme.compute_from_parts('1.2', '3', branch_context('1.2/releases'))['hotfix'])


class TestSemverDevScheme(SchemeTestCase):
    scheme = SemverDevScheme()

    def test_trunk(self):
        self.check('1.2.0-dev', 'master', {
            'current_version': '1.2.0-dev',
            'hotfix': False,
            'release_version': '1.2.0',
            'new_stabilization_branch': '1.2/master',
            'new_release_branch': '1.2/releases',
            'new_stabilization_version': '1.2.0-dev',
            'current_release_branch': None,
            'next_master_version': '1.3.0-dev',
            'next_stable_version': '1.2.1-dev',
        })

    def test_stabilization_branch(self):
        self.check('1.2.3-dev', '1.2/master', {
            'current_version': '1.2.3-dev',
            'hotfix': False,
            'release_version': '1.2.3',
            'new_stabilization_branch': None,
            'new_release_branch': None,
            'new_stabilization_version': None,
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0-dev',
            'next_stable_version': '1.2.4-dev',
        })

    def test_tagged_release(self):
        self.check('1.2.3', '1.2/releases', {
            'current_version': '1.2.3',
            'hotfix': True,
            'release_version': '1.2.3',
            'new_stabilization_branch': None,
            'new_release_branch': None,
            'new_stabilization_version': None,
            'current_release_branch': '1.2/releases',
            'next_master_version': '1.3.0-dev',
            'next_stable_version': '1.2.4-dev',
        }, tags=['1.2.3'])

