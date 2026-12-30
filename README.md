# sos, reduced for Systems Reliability Engineering

A cut-down copy of [sosreport/sos](https://github.com/sosreport/sos) (version
4.12.2, commit `f3d83ff`), keeping only what relates to a Systems Reliability
Engineer role: Linux, networking, hardware, storage, virtualization, cluster
health and support tooling.

sos collects logs, configuration and command output from a Linux system into
one archive, so that a support engineer can find the root cause of a problem
without logging in to the machine.

This is not original work. sos was written by the people listed in `AUTHORS`
and is licensed under GPLv2 (`LICENSE`). Files changed on 2026-12-30 say so in
their header; everything else is as upstream, or removed.

## How it maps to the role

| Job description | Where to look |
|---|---|
| Troubleshoot and diagnose customer issues | `sos/report/` (`sos report`) |
| Linux and operating systems | plugins: `boot` `grub2` `dracut` `kernel` `kdump` `coredump` `systemd` `services` `process` `cgroups` `logs` `cron` `udev` `selinux` `sar` `system` `host` `release` `date` `chrony` `login` `rpm` `dpkg` |
| Networking | plugins: `networking` `networkmanager` `firewall_tables` `firewalld` `conntrack` `openvswitch` `ssh` |
| Hardware | plugins: `hardware` `processor` `memory` `numa` `pci` `devices` `ipmitool` `rasdaemon` `ata` `scsi` `nvme` |
| Storage (the other half of hyperconverged) | plugins: `block` `filesys` `devicemapper` `lvm2` `md` `multipath` `iscsi` `nfs` `xfs` |
| Virtualization | plugins: `kvm` `libvirt` `virsh` |
| Partners: VMware, Microsoft, Citrix | plugins: `vmware`, `hyperv`, `xen` |
| Cluster health | plugins: `pacemaker` `corosync`; `sos/collector/` (`sos collect` runs a report on many nodes over SSH) |
| Auto-support infrastructure | `sos/upload/` (`sos upload` over HTTPS, SFTP, FTP or S3) |
| Protecting customer data | `sos/cleaner/` (`sos clean` masks IPs, MACs, hostnames, usernames) |
| Developing support tools | `docs/writing_a_plugin.rst`, `docs/plugin_options.rst` |
| Testing | `tests/unittests/` |

All plugins are in `sos/report/plugins/`.

## Running it

Needs Linux and Python 3.9 or later. `report` needs root.

```
pip install -r requirements.txt
sudo ./bin/sos report -l                          # list plugins
sudo ./bin/sos report --batch -o networking,kernel
sudo ./bin/sos report --batch -p virt             # one profile
sudo ./bin/sos clean /var/tmp/sosreport-*.tar.xz
./bin/sos help report.plugins.networking
```

Messages about the `magic` module or a missing `/etc/sos/sos.conf` are harmless.

HTTPS uploads also need `requests`, and S3 uploads need `boto3`.

Run the unit tests from this directory:

```
python3 -m unittest discover -s tests/unittests -p '*_tests.py' -t .
```

## Differences from upstream

- 58 of 419 plugins remain. OpenStack, OpenShift, Ceph, Ansible, databases,
  web servers, containers, vendor RAID tools and others are gone.
- Distributions: RHEL, CentOS, Fedora, Rocky, Debian and Ubuntu. RPM and dpkg
  only; Snap and Flatpak packages are not detected.
- `sos collect` supports SSH and local nodes, with Pacemaker or a plain node list.
  As upstream, every node needs sos installed from a package (`sos` or `sosreport`).
- `sos upload` has no default vendor destination. Pass `--upload-url`, or the
  `--upload-s3-*` options.
- Packaging, CI, translations, man pages, shell completion and the
  avocado-based integration tests are removed.
- `tests/test_data/` holds a 10 MB sample report that the unit tests need.
