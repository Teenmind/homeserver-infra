# Preparing a host

This reference installation runs on a Wi-Fi-only Atom netbook with 1 GB RAM,
a mechanical disk and Debian 13 (DietPi). Node 24 LTS, Git, Python 3, systemd
with cgroup v2, Bash, GNU tar, rsync, nginx and optionally Avahi are used.
Build one component at a time. Keep the current Node binary accessible at the
unit's ExecStart path. Verify native npm dependencies on the target CPU.

## Files to personalize

Work on private copies outside this checkout. The example IP is reserved
for documentation. Replace it before installation.

| Source | Installed location and values to change |
| --- | --- |
| [monitor.env.example](deploy/monitor.env.example) | `/etc/inverter/monitor.env` (root, 0600). Set the host callback address, logger address and ports, plug address and local overrides. |
| [inverter.nginx](deploy/inverter.nginx) | `/etc/nginx/sites-available/inverter`. Set the allowed subnet, both host names and escaped host pattern. |
| [avahi-daemon.conf](deploy/avahi-daemon.conf) | `/etc/avahi/avahi-daemon.conf`. Select the LAN interface and hostname without the .local suffix. |
| [update](deploy/update) | Match the LAN health URL to the nginx IP. Keep it accessible from the server itself. |
| [inverter-readings.service](deploy/inverter-readings.service) | Check Node, working directory and state paths. Configure the restricted system account first. |

The example uses `/opt/homeserver` for production. Keep this repository in a
separate checkout. Preserve SSH access and existing sites. Reserve a stable
address, verify the boiler's power recovery setting and use a trusted LAN.
Keep ports for the backend local and restrict the logger callback to its peer.
See [the runbook](RUNBOOK.md) before starting any service.
