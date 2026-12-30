# Incident Snap

Incident Snap is a support data collection tool for Linux, focused on Systems Reliability Engineering. It is a reduced version of [sos](https://github.com/sosreport/sos) that keeps the parts covering Linux, networking, hardware, storage, virtualization, cluster health and support tooling.

It collects logs, configuration and command output from a Linux system into one archive, so that a support engineer can find the root cause of a problem without logging in to the machine.

This project is hosted at:

* https://github.com/gitcohub/Incident_Snap

It is based on sos 4.12.2 (commit `f3d83ff`), and the command is still called `sos`. **This is not original work:** sos was written by the people listed in [AUTHORS](https://github.com/gitcohub/Incident_Snap/blob/main/sos-sre/AUTHORS). For the full version, please use the [upstream project](https://github.com/sosreport/sos).

To clone the current main branch run:

```
git clone https://github.com/gitcohub/Incident_Snap.git
cd Incident_Snap/sos-sre
```

All commands below are run from the `sos-sre` directory.

## Features

| Command | Purpose | Source |
| --- | --- | --- |
| `sos report` | Collect diagnostic data from one system | `sos/report/` |
| `sos collect` | Run a report on many nodes over SSH | `sos/collector/` |
| `sos clean` | Mask IP addresses, MAC addresses, hostnames and usernames in a report | `sos/cleaner/` |
| `sos upload` | Send an archive over HTTPS, SFTP, FTP or S3 | `sos/upload/` |

### Plugins

There are 58 plugins, all in `sos/report/plugins/`. sos enables the ones that apply to the system it runs on.

| Area | Plugins |
| --- | --- |
| Linux and operating system | `boot` `grub2` `dracut` `kernel` `kdump` `coredump` `systemd` `services` `process` `cgroups` `logs` `cron` `udev` `selinux` `sar` `system` `host` `release` `date` `chrony` `login` `rpm` `dpkg` |
| Networking | `networking` `networkmanager` `firewall_tables` `firewalld` `conntrack` `openvswitch` `ssh` |
| Hardware | `hardware` `processor` `memory` `numa` `pci` `devices` `ipmitool` `rasdaemon` `ata` `scsi` `nvme` |
| Storage | `block` `filesys` `devicemapper` `lvm2` `md` `multipath` `iscsi` `nfs` `xfs` |
| Virtualization | `kvm` `libvirt` `virsh` |
| VMware, Microsoft and Citrix platforms | `vmware` `hyperv` `xen` |
| Cluster health | `pacemaker` `corosync` |

## Reporting bugs

Please report bugs by opening an issue in the [GitHub Issue Tracker](https://github.com/gitcohub/Incident_Snap/issues).

If the problem also occurs in the full version of sos, please report it to the [upstream issue tracker](https://github.com/sosreport/sos/issues?state=open) instead.

## Patches and pull requests

Patches can be submitted as GitHub pull requests. Please make sure your branch applies to the current main branch as a 'fast forward' merge (i.e. without creating a merge commit). Use the `git rebase` command to update your branch to the current main if necessary.

Before sending a pull request, please run the unit tests:

```
# from within the sos-sre directory
$ python3 -m unittest discover -s tests/unittests -p '*_tests.py' -t .
```

The tests use a 10 MB sample report in `tests/test_data/`.

## Documentation

These guides are included in this repository:

* [How to write a plugin](https://github.com/gitcohub/Incident_Snap/blob/main/sos-sre/docs/writing_a_plugin.rst)
* [Plugin options](https://github.com/gitcohub/Incident_Snap/blob/main/sos-sre/docs/plugin_options.rst)

For more in-depth information, please see the [upstream documentation](https://sos.readthedocs.io/en/main/). It describes the full version of sos, so some of it does not apply here.

## Installation

### Requirements

* RHEL, CentOS, Fedora, Rocky, Debian or Ubuntu
* Python 3.9 or later
* Root access for `sos report`

Fedora/RHEL users install the Python modules via dnf:

```
# dnf install python3-pexpect python3-pyyaml python3-packaging python3-magic
```

Debian and Ubuntu users install them via apt:

```
# apt install python3-pexpect python3-yaml python3-packaging python3-magic
```

HTTPS uploads also need `python3-requests`, and S3 uploads need `python3-boto3`.

### Manual Installation

You can simply run from the git checkout:

```
$ sudo python3 bin/sos report
```

To see a list of all available plugins and plugin options, run

```
$ sudo python3 bin/sos report -l
```

To install into a virtual environment instead:

```
$ python3 -m venv venv
$ ./venv/bin/pip install .
$ sudo ./venv/bin/sos report
```

A warning about a missing `/etc/sos/sos.conf` is harmless.

### Distribution-Official Packaging

Incident Snap has no RPM, DEB or snap packages. The full upstream sos is packaged by the distributions, as `sos` on Fedora/RHEL and `sosreport` on Debian and Ubuntu.

## Usage

Run only selected plugins:

```
$ sudo python3 bin/sos report --batch -o networking,kernel
```

Run one profile, such as virtualization:

```
$ sudo python3 bin/sos report --batch -p virt
```

Show the help for one plugin:

```
$ python3 bin/sos help report.plugins.networking
```

Mask sensitive data in a report before sharing it. Replace `REPORT` with the path that `sos report` prints when it finishes, normally in `/var/tmp`:

```
$ sudo python3 bin/sos clean REPORT
```

This writes a new `-obfuscated` archive and a `-private_map` file. Share only the obfuscated archive: the map links the masked values back to the real ones.

Upload a report. There is no default destination, so pass `--upload-url` or the `--upload-s3-*` options:

```
$ sudo python3 bin/sos upload REPORT --upload-url URL
```

`sos collect` supports SSH and local nodes, using either Pacemaker or a plain node list. As upstream, every node needs sos installed from a package (`sos` or `sosreport`).

## Differences from upstream

* 58 of the 419 upstream plugins remain. OpenStack, OpenShift, Ceph, Ansible, databases, web servers, containers, vendor RAID tools and others are removed.
* Only RPM and dpkg packages are detected; Snap and Flatpak packages are not.
* Packaging, CI, translations, man pages, shell completion and the avocado-based integration tests are removed.
* Files changed on 2026-12-30 say so in their header. Everything else is as upstream, or removed.

## License

Like sos itself, this project is licensed under GPLv2. See [LICENSE](https://github.com/gitcohub/Incident_Snap/blob/main/sos-sre/LICENSE) for the full text.
