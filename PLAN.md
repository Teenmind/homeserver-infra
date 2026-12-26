# Project status

## Running

- The Acer owns collection, outage tracking and Shelly automation. Windows
  can stay off. Keep its old automation stopped to avoid competing owners.
- nginx serves the redesigned dashboard. LAN access by IP and local mDNS
  name has been verified. The backend, nginx, Avahi and update timer are
  enabled at boot. A deliberate reboot test is pending.
- The Windows history transfer preserved completed sessions and the active
  outage. Manual estimates can fill recorded gaps. The raw journal rolls
  at 256 MiB. Short gaps during maintenance are acceptable.
- Dashboard #20 and backend #24 deployed through the timer. Dashboard-only
  publication left the backend running. The backend promotion included
  #23's history-copy optimization. Initial gaps around saves improved;
  relay behavior on actual timer expiry still needs observation.

## Remaining work

1. Observe ordinary relay renewals and history saves under load.
2. Verify boot recovery during an approved maintenance window.
3. Provide off-server storage and test restoration before scheduling backups.
4. Consider authenticated private remote access separately. The dashboard
   currently targets trusted LAN users.
