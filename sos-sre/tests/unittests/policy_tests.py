# This file is part of the sos project: https://github.com/sosreport/sos
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# version 2 of the GNU General Public License.
#
# See the LICENSE file in the source distribution for further information.
#
# Modified 2026-12-30: reduced from upstream sos, see README.md.
import unittest
from unittest.mock import patch, mock_open

from sos.policies import Policy, import_policy, load
from sos.policies.distros import (LinuxPolicy, ENV_CONTAINER,
                                  ENV_HOST_SYSROOT, OS_RELEASE)
from sos.policies.distros.redhat import FedoraPolicy, RHELPolicy
from sos.policies.package_managers import PackageManager
from sos.policies.package_managers.rpm import RpmPackageManager
from sos.policies.package_managers.dpkg import DpkgPackageManager
from sos.report.plugins import (Plugin, IndependentPlugin,
                                RedHatPlugin, DebianPlugin)
from sos.utilities import is_executable


class FauxPolicy(Policy):
    distro = "Faux"

    @classmethod
    def check(cls, remote=''):
        return False


class FauxLinuxPolicy(LinuxPolicy):
    distro = "FauxLinux"

    @classmethod
    def check(cls, remote=''):
        return False

    @classmethod
    def set_forbidden_paths(cls):
        return ['/etc/secret']


class FauxContainerPolicy(FauxLinuxPolicy):
    _tmp_dir = '/var/tmp'


class FauxPlugin(Plugin, IndependentPlugin):
    pass


class FauxRedHatPlugin(Plugin, RedHatPlugin):
    pass


class FauxDebianPlugin(Plugin, DebianPlugin):
    pass


class PolicyTests(unittest.TestCase):

    def test_independent_only(self):
        p = FauxPolicy()
        p.valid_subclasses = []

        self.assertTrue(p.validate_plugin(FauxPlugin))

    def test_forbidden_paths_building(self):
        p = FauxLinuxPolicy(probe_runtime=False)
        self.assertTrue('*.pyc' in p.forbidden_paths)
        self.assertTrue('/etc/passwd' in p.forbidden_paths)
        self.assertTrue('/etc/secret' in p.forbidden_paths)

    def test_redhat(self):
        p = FauxPolicy()
        p.valid_subclasses = [RedHatPlugin]

        self.assertTrue(p.validate_plugin(FauxRedHatPlugin))

    def test_debian(self):
        p = FauxPolicy()
        p.valid_subclasses = [DebianPlugin]

        self.assertTrue(p.validate_plugin(FauxDebianPlugin))

    def test_fails(self):
        p = FauxPolicy()
        p.valid_subclasses = []

        self.assertFalse(p.validate_plugin(FauxDebianPlugin))

    def test_can_import(self):
        self.assertTrue(import_policy('redhat') is not None)

    def test_cant_import(self):
        self.assertTrue(import_policy('notreal') is None)


class CheckPrimaryTests(unittest.TestCase):

    RHEL_RELEASE = 'NAME="Red Hat Enterprise Linux"\nID="rhel"\n'
    ALMA_RELEASE = 'NAME="AlmaLinux"\nID="almalinux"\nID_LIKE="rhel"\n'
    # Cover the RHEL 8/9 case where FedoraPolicy tied with RHELPolicy on
    # MRO depth, letting the wrong policy win the tie
    RHEL_FEDORA_LIKE_RELEASE = ('NAME="Red Hat Enterprise Linux"\n'
                                'ID="rhel"\nID_LIKE="fedora"\n')

    def test_check_primary_matches_name(self):
        self.assertTrue(RHELPolicy.check_primary(remote=self.RHEL_RELEASE))

    def test_check_primary_rejects_id_like(self):
        self.assertFalse(RHELPolicy.check_primary(remote=self.ALMA_RELEASE))

    def test_check_primary_rejects_fedora_id_like(self):
        self.assertFalse(
            FedoraPolicy.check_primary(remote=self.RHEL_FEDORA_LIKE_RELEASE)
        )

    def test_check_primary_base_policy_returns_false(self):
        self.assertFalse(FauxPolicy.check_primary())

    def test_check_still_matches_id_like(self):
        self.assertTrue(RHELPolicy.check(remote=self.ALMA_RELEASE))

    def test_sort_prefers_check_primary_match_any_order(self):
        for matches in ([FedoraPolicy, RHELPolicy],
                        [RHELPolicy, FedoraPolicy]):
            matches.sort(
                key=lambda p: (
                    p.check_primary(remote=self.RHEL_FEDORA_LIKE_RELEASE),
                    len(p.__mro__)),
                reverse=True
            )
            self.assertIs(matches[0], RHELPolicy)

    def test_load_prefers_check_primary_match_any_order(self):
        """load() must resolve a check_primary()/MRO tie in favor of the
        direct identity match, regardless of discovery order."""
        for order in ([FedoraPolicy, RHELPolicy],
                      [RHELPolicy, FedoraPolicy]):
            with patch.object(RHELPolicy, '__init__',
                              return_value=None), \
                    patch.object(FedoraPolicy, '__init__',
                                 return_value=None), \
                    patch('sos.policies.import_policy',
                          side_effect=lambda _, order=order: order), \
                    patch('sos.policies.ImporterHelper') as helper:
                helper.return_value.get_modules.return_value = ['redhat']
                policy = load(remote_check=self.RHEL_FEDORA_LIKE_RELEASE)
            self.assertIsInstance(policy, RHELPolicy)

    def test_check_primary_local_file(self):
        with patch('builtins.open',
                   mock_open(read_data=self.RHEL_RELEASE)) as m:
            self.assertTrue(RHELPolicy.check_primary())
        m.assert_called_once_with(OS_RELEASE, 'r', encoding='utf-8')

    def test_check_primary_local_file_missing(self):
        with patch('builtins.open', side_effect=IOError):
            self.assertFalse(RHELPolicy.check_primary())


class LinuxPolicySysrootTests(unittest.TestCase):
    """The sysroot that a policy uses when it is given one and is also
    running in a container that names one
    """

    def test_given_sysroot_used_over_the_one_of_the_container(self):
        # the environment of a container that has the host mounted at /host
        mainframe = {ENV_CONTAINER: 'oci', ENV_HOST_SYSROOT: '/host'}
        with patch.dict('os.environ', mainframe):
            policy = FauxContainerPolicy(sysroot='/', probe_runtime=False)
        self.assertEqual(policy.sysroot, '/')
        # the sysroot that was given does not hide the container
        self.assertTrue(policy.in_container())


class PackageManagerTests(unittest.TestCase):

    def setUp(self):
        self.pm = PackageManager()

    def test_default_all_pkgs(self):
        self.assertEqual(self.pm.packages, {})

    def test_default_all_pkgs_by_name(self):
        self.assertEqual(self.pm.all_pkgs_by_name('doesntmatter'), [])

    def test_default_all_pkgs_by_name_regex(self):
        self.assertEqual(
            self.pm.all_pkgs_by_name_regex('.*doesntmatter$'), [])

    def test_default_pkg_by_name(self):
        self.assertEqual(self.pm.pkg_by_name('foo'), None)


class RpmPackageManagerTests(unittest.TestCase):

    def setUp(self):
        if not is_executable('rpm') or is_executable('dpkg'):
            self.skipTest('Not running on an RPM distribution')
        self.pm = RpmPackageManager()

    def test_load_all_packages(self):
        self.assertNotEqual(self.pm.packages, {})

    def test_pkg_is_formatted(self):
        kpkg = self.pm.pkg_by_name('grep')
        self.assertIsInstance(kpkg, dict)
        self.assertIsInstance(kpkg['version'], list)
        self.assertEqual(kpkg['pkg_manager'], 'rpm')


class DpkgPackageManagerTests(unittest.TestCase):

    def setUp(self):
        if not is_executable('dpkg'):
            self.skipTest('Not running on a dpkg distribution')
        self.pm = DpkgPackageManager()

    def test_load_all_packages(self):
        self.assertNotEqual(self.pm.packages, {})

    def test_pkg_is_formatted(self):
        kpkg = self.pm.pkg_by_name('grep')
        self.assertIsInstance(kpkg, dict)
        self.assertIsInstance(kpkg['version'], list)
        self.assertEqual(kpkg['pkg_manager'], 'dpkg')


if __name__ == "__main__":
    unittest.main()

# vim: set et ts=4 sw=4 :
