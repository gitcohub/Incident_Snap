# This file is part of the sos project: https://github.com/sosreport/sos
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# version 2 of the GNU General Public License.
#
# See the LICENSE file in the source distribution for further information.

# Added 2026-12-30: upstream only loads the generic target through its vendor
# targets, which this reduced tree does not ship.

from sos.upload.targets import UploadTarget


class GenericUploadTarget(UploadTarget):
    """Upload to a user supplied HTTPS, SFTP, FTP or S3 location."""

# vim: set et ts=4 sw=4 :
