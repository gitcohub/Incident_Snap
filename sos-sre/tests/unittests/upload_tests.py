# This file is part of the sos project: https://github.com/sosreport/sos
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# version 2 of the GNU General Public License.
#
# See the LICENSE file in the source distribution for further information.
#
# Modified 2026-12-30: reduced from upstream sos, see README.md.
import os
import unittest
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

from sos.policies.distros.redhat import RHELPolicy
from sos.upload import SoSUpload
from sos.upload.targets import UploadTarget


# Mirrors SoSUpload.arg_defaults. A bare MagicMock() would make every
# option attribute truthy, which quietly sends the code down the wrong
# branch in get_upload_url() and _determine_upload_type().
UPLOAD_ARG_DEFAULTS = {
    'batch': True,
    'case_id': '',
    'low_priority': False,
    'quiet': False,
    'upload_directory': None,
    'upload_file': '',
    'upload_method': 'auto',
    'upload_no_ssl_verify': False,
    'upload_pass': None,
    'upload_protocol': 'auto',
    'upload_s3_access_key': None,
    'upload_s3_bucket': None,
    'upload_s3_endpoint': None,
    'upload_s3_object_prefix': None,
    'upload_s3_region': None,
    'upload_s3_secret_key': None,
    'upload_target': None,
    'upload_threads': 4,
    'upload_url': None,
    'upload_user': None,
}

ARCHIVE = '/var/tmp/sosreport-testhost-2026-09-17.tar.xz'
ARCHIVE_NAME = 'sosreport-testhost-2026-09-17.tar.xz'


# The only environment variables the get_upload_*() helpers consult.
# Tests scope just these so that everything else in os.environ stays
# available to the code under test.
SOS_UPLOAD_ENV_VARS = (
    'SOSUPLOADUSER',
    'SOSUPLOADPASSWORD',
    'SOSUPLOADS3ACCESSKEY',
    'SOSUPLOADS3SECRETKEY',
)


@contextmanager
def upload_env(**overrides):
    """Scope the upload credential variables without clearing os.environ.

    Removes only the variables listed in SOS_UPLOAD_ENV_VARS so a
    developer's shell cannot influence a result, applies any overrides,
    and restores the previous environment on exit.
    """
    with patch.dict(os.environ):
        for name in SOS_UPLOAD_ENV_VARS:
            os.environ.pop(name, None)
        os.environ.update(overrides)
        yield


def make_opts(**overrides):
    """Build a stand-in for the parsed cmdline options."""
    opts = MagicMock()
    for name, value in {**UPLOAD_ARG_DEFAULTS, **overrides}.items():
        setattr(opts, name, value)
    return opts


def make_target(cls, opts=None, **attrs):
    """Build an upload target without running __init__.

    Follows the RedHatCoreOSArchiveNameTests precedent: the instance is
    created via __new__, and the attributes that pre_work() would
    normally populate are set by hand.
    """
    target = cls.__new__(cls)
    target.ui_log = MagicMock()
    target.commons = {
        'cmdlineopts': opts if opts is not None else make_opts(),
        'policy': MagicMock(),
    }
    target.upload_url = None
    target.upload_user = None
    target.upload_password = None
    target.upload_directory = None
    target.upload_archive_name = ''
    target.upload_s3_access_key = None
    target.upload_s3_bucket = None
    target.upload_s3_endpoint = None
    target.upload_s3_object_prefix = None
    target.upload_s3_region = None
    target.upload_s3_secret_key = None
    for name, value in attrs.items():
        setattr(target, name, value)
    return target


def make_upload_component(**attrs):
    """Build a SoSUpload component without running __init__."""
    comp = SoSUpload.__new__(SoSUpload)
    comp.args = None
    comp.cmdline = None
    comp.parser = None
    comp.opts = make_opts()
    comp.policy = MagicMock()
    comp.ui_log = MagicMock()
    comp.upload_target = None
    for name, value in attrs.items():
        setattr(comp, name, value)
    return comp


class UT01ObfuscatedUploadUrlTests(unittest.TestCase):
    """UT01 - URL password obfuscation."""

    def setUp(self):
        self.target = make_target(UploadTarget)

    def test_https_password_is_masked(self):
        self.assertEqual(
            self.target._get_obfuscated_upload_url(
                'https://user:sup3rs3cret@example.com/upload'),
            'https://user:********@example.com/upload')

    def test_ftp_password_is_masked(self):
        self.assertEqual(
            self.target._get_obfuscated_upload_url(
                'ftp://anon:pass123@ftp.example.com/incoming'),
            'ftp://anon:********@ftp.example.com/incoming')

    def test_url_without_credentials_is_unchanged(self):
        url = 'https://example.com/upload'
        self.assertEqual(self.target._get_obfuscated_upload_url(url), url)

    def test_port_is_not_mistaken_for_credentials(self):
        url = 'https://example.com:8080/upload'
        self.assertEqual(self.target._get_obfuscated_upload_url(url), url)

    def test_sftp_host_is_unchanged(self):
        url = 'sftp://sftp.example.com'
        self.assertEqual(self.target._get_obfuscated_upload_url(url), url)


class UT02DetermineUploadTypeTests(unittest.TestCase):
    """UT02 - Upload protocol dispatch, override and error paths."""

    def test_https_url_selects_https(self):
        target = make_target(UploadTarget,
                             upload_url='https://example.com/api')
        self.assertEqual(target._determine_upload_type(),
                         target.upload_https)

    def test_ftp_url_selects_ftp(self):
        target = make_target(UploadTarget,
                             upload_url='ftp://ftp.example.com')
        self.assertEqual(target._determine_upload_type(), target.upload_ftp)

    def test_sftp_url_selects_sftp(self):
        target = make_target(UploadTarget,
                             upload_url='sftp://sftp.example.com')
        self.assertEqual(target._determine_upload_type(), target.upload_sftp)

    def test_s3_url_selects_s3(self):
        target = make_target(UploadTarget,
                             upload_url='s3://mybucket/prefix')
        self.assertEqual(target._determine_upload_type(), target.upload_s3)

    def test_protocol_option_overrides_url_scheme(self):
        target = make_target(UploadTarget,
                             opts=make_opts(upload_protocol='sftp'),
                             upload_url='https://example.com/api')
        self.assertEqual(target._determine_upload_type(), target.upload_sftp)

    def test_url_without_protocol_raises(self):
        target = make_target(UploadTarget, upload_url='example.com/api')
        with self.assertRaisesRegex(Exception,
                                    'Must provide protocol in upload URL'):
            target._determine_upload_type()

    def test_unsupported_protocol_raises(self):
        target = make_target(UploadTarget,
                             upload_url='gopher://example.com')
        with self.assertRaisesRegex(
                Exception, 'Unsupported or unrecognized protocol: gopher'):
            target._determine_upload_type()


class UT03CredentialPrecedenceTests(unittest.TestCase):
    """UT03 - Credential precedence: env > cmdline > target default."""

    def test_user_env_beats_cmdline_and_default(self):
        target = make_target(UploadTarget, upload_user='cmdline-user')
        target._upload_user = 'target-default'
        with upload_env(SOSUPLOADUSER='env-user'):
            self.assertEqual(target.get_upload_user(), 'env-user')

    def test_user_cmdline_beats_default(self):
        target = make_target(UploadTarget, upload_user='cmdline-user')
        target._upload_user = 'target-default'
        with upload_env():
            self.assertEqual(target.get_upload_user(), 'cmdline-user')

    def test_user_falls_back_to_default(self):
        target = make_target(UploadTarget)
        target._upload_user = 'target-default'
        with upload_env():
            self.assertEqual(target.get_upload_user(), 'target-default')

    def test_password_env_beats_cmdline_and_default(self):
        target = make_target(UploadTarget, upload_password='cmdline-pass')
        target._upload_password = 'target-default'
        with upload_env(SOSUPLOADPASSWORD='env-pass'):
            self.assertEqual(target.get_upload_password(), 'env-pass')

    def test_password_cmdline_beats_default(self):
        target = make_target(UploadTarget, upload_password='cmdline-pass')
        target._upload_password = 'target-default'
        with upload_env():
            self.assertEqual(target.get_upload_password(), 'cmdline-pass')

    def test_password_falls_back_to_default(self):
        target = make_target(UploadTarget)
        target._upload_password = 'target-default'
        with upload_env():
            self.assertEqual(target.get_upload_password(), 'target-default')


class UT04S3UrlAndBucketTests(unittest.TestCase):
    """UT04 - S3 URL synthesis and bucket/prefix parsing."""

    def test_bucket_and_prefix_parsed_from_url(self):
        target = make_target(UploadTarget,
                             upload_url='s3://mybucket/some/prefix')
        self.assertEqual(target.get_upload_s3_bucket(), 'mybucket')
        self.assertEqual(target.upload_s3_object_prefix, 'some/prefix')

    def test_bucket_only_url_leaves_prefix_unset(self):
        target = make_target(UploadTarget, upload_url='s3://mybucket')
        self.assertEqual(target.get_upload_s3_bucket(), 'mybucket')
        self.assertIsNone(target.upload_s3_object_prefix)

    def test_explicit_bucket_is_returned(self):
        target = make_target(UploadTarget, upload_s3_bucket='mybucket')
        self.assertEqual(target.get_upload_s3_bucket(), 'mybucket')

    def test_url_synthesised_from_bucket_and_prefix(self):
        target = make_target(UploadTarget,
                             upload_s3_bucket='mybucket',
                             upload_s3_access_key='access',
                             upload_s3_secret_key='secret',
                             upload_s3_object_prefix='reports')
        self.assertEqual(target.get_upload_url(), 's3://mybucket/reports')

    def test_url_synthesised_with_empty_prefix(self):
        target = make_target(UploadTarget,
                             upload_s3_bucket='mybucket',
                             upload_s3_access_key='access',
                             upload_s3_secret_key='secret')
        self.assertEqual(target.get_upload_url(), 's3://mybucket/')

    def test_existing_url_is_not_replaced(self):
        target = make_target(UploadTarget,
                             upload_url='https://example.com/api',
                             upload_s3_bucket='mybucket',
                             upload_s3_access_key='access',
                             upload_s3_secret_key='secret')
        self.assertEqual(target.get_upload_url(), 'https://example.com/api')

    def test_url_not_synthesised_without_keys(self):
        target = make_target(UploadTarget, upload_s3_bucket='mybucket')
        self.assertIsNone(target.get_upload_url())


class UT05BaseSftpUploadNameTests(unittest.TestCase):
    """UT05 - Base SFTP upload filename."""

    def test_basename_is_used(self):
        target = make_target(UploadTarget, upload_archive_name=ARCHIVE)
        self.assertEqual(target._get_sftp_upload_name(), ARCHIVE_NAME)

    def test_upload_directory_is_prepended(self):
        target = make_target(UploadTarget, upload_archive_name=ARCHIVE,
                             upload_directory='/incoming')
        self.assertEqual(target._get_sftp_upload_name(),
                         f'/incoming/{ARCHIVE_NAME}')

    def test_name_without_path_is_unchanged(self):
        target = make_target(UploadTarget, upload_archive_name=ARCHIVE_NAME)
        self.assertEqual(target._get_sftp_upload_name(), ARCHIVE_NAME)


class UT06MissingOptionalDepsTests(unittest.TestCase):
    """UT06 - Missing optional dependencies raise."""

    def test_upload_https_without_requests_raises(self):
        target = make_target(UploadTarget, upload_archive_name=ARCHIVE)
        with patch('sos.upload.targets.REQUESTS_LOADED', False):
            with self.assertRaisesRegex(
                    Exception, 'missing python requests library'):
                target.upload_https()

    def test_upload_s3_without_boto3_raises(self):
        target = make_target(UploadTarget, upload_archive_name=ARCHIVE)
        with patch('sos.upload.targets.BOTO3_LOADED', False):
            with self.assertRaisesRegex(
                    Exception, 'missing python boto3 library'):
                target.upload_s3()


class UT12TargetDiscoveryTests(unittest.TestCase):
    """UT12 - Target discovery and selection."""

    def test_load_upload_targets_finds_known_targets(self):
        comp = make_upload_component()
        targets = comp.load_upload_targets()
        self.assertIn('generic', targets)

    def test_loaded_targets_are_keyed_by_target_id(self):
        comp = make_upload_component()
        targets = comp.load_upload_targets()
        self.assertIsInstance(targets['generic'], UploadTarget)

    def test_matching_target_is_selected(self):
        generic = MagicMock()
        generic.check_distribution.return_value = False
        redhat = MagicMock()
        redhat.check_distribution.return_value = True
        redhat.name.return_value = 'Red Hat Upload Target'
        comp = make_upload_component(
            upload_targets={'generic': generic, 'redhat': redhat})
        comp.determine_upload_target()
        self.assertIs(comp.upload_target, redhat)
        self.assertEqual(comp.upload_name, 'Red Hat Upload Target')

    def test_no_match_falls_back_to_generic(self):
        generic = MagicMock()
        generic.check_distribution.return_value = False
        generic.name.return_value = 'Generic Upload'
        redhat = MagicMock()
        redhat.check_distribution.return_value = False
        comp = make_upload_component(
            upload_targets={'generic': generic, 'redhat': redhat})
        comp.determine_upload_target()
        self.assertIs(comp.upload_target, generic)
        self.assertEqual(comp.upload_name, 'Generic Upload')


class UT13CheckDistributionTests(unittest.TestCase):
    """UT13 - Distribution detection per target."""

    @staticmethod
    def _target_with_policy(target_cls, policy_cls):
        target = make_target(target_cls)
        target.commons['policy'] = policy_cls.__new__(policy_cls)
        return target

    def test_base_target_never_matches(self):
        target = self._target_with_policy(UploadTarget, RHELPolicy)
        self.assertFalse(target.check_distribution())


if __name__ == '__main__':
    unittest.main()

# vim: set et ts=4 sw=4 :
