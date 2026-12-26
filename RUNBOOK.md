# Operator runbook

Use an administrative SSH session on the server. Keep a second session
available for recovery. The commands below assume Bash. The app updater
runs as root and executes the installed scripts. Review their diff and
protect both app main branches before enabling it.

## Offline checks

From this checkout, run without a production environment file:

```bash
set -e
for script in deploy/{build-main,run-build,backup,stage-release}; do bash -n "$script"; done
node --check deploy/check-history.cjs
python3 -I deploy/test-update.py
```

The tests mock service commands and use temporary trees. Live logger and relay
connections are reserved for the one production owner.

## Bootstrap a replacement

1. Prepare the account, LAN and private copies described in [SERVER.md](SERVER.md).
   Back up any existing configuration. Create the unprivileged system user
   and group `inverter` with no interactive login. Install Node 24 and check
   its executable path against the readings unit. Use a verified upstream
   checksum for manual Node updates and retain the previous binary.
2. Place clean, independent application checkouts in `/opt/homeserver`
   using the repository names in [build-main](deploy/build-main). Fast-forward
   each clean main branch. In the backend run `npm test` and `node tests/transport-safety.test.cjs`. Never use automatic test discovery.
3. Export the dashboard main commit to a disposable directory with
   `git archive`. As an unprivileged user with an empty API base URL run
   `npm ci --ignore-scripts`, `npm run typecheck`, `npm test -- --maxWorkers=1 --testTimeout=20000`
   and `npm run build` in order. From this infra checkout run
   `bash deploy/stage-release DASHBOARD_SHA /absolute/path/to/dist`.
   Record the printed release path. Staging leaves production untouched.
4. Install the reviewed readings unit in /etc/systemd/system and the
   personalized environment in /etc/inverter. Use a private, empty
   /var/lib/inverter owned by inverter (0700). Install the personalized
   nginx site and verify it with `nginx -t`. Check for default site conflicts
   and restrict the callback to the logger under your existing LAN policy.
   Keep the backend stopped while another machine owns either device.
5. Stop the previous relay automation, then its collector. Keep originals
   for rollback. Transfer the stopped checkpoint and snapshots together,
   compare SHA-256 on both hosts and extract privately. Run
   `node deploy/check-history.cjs RELEASE/backend EXPORTED_DATA` with the
   intended retention and grid settings. It replays a scratch copy twice.
   Import the originals with directories 0700 and files 0600, owned by inverter.
6. Link /opt/homeserver/current to the chosen release. Confirm the relay
   can safely start in Auto. Start inverter-readings, check advancing readings
   and actual relay output, then start nginx. Verify from a LAN browser.
   After acceptance enable inverter-readings and nginx at boot.

## Updating infrastructure over SSH

Pause the timer and wait for any existing release job to finish. Compare the
reviewed main checkout to the installed files. Keep the previous scripts and
private configuration for rollback. In a private copy set the updater's LAN
URL as described in SERVER.md. Run these commands from that prepared copy:

```bash
set -e
install -d -m 0755 /usr/local/libexec/inverter-deploy
install -d -m 0700 /var/lib/inverter-deploy
install -m 0755 deploy/{build-main,run-build,update} /usr/local/libexec/inverter-deploy/
install -m 0644 deploy/inverter-deploy.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemd-analyze verify inverter-deploy.service inverter-deploy.timer
/usr/local/libexec/inverter-deploy/update --verify
systemctl enable --now inverter-deploy.timer
```

The verification build leaves the release links alone. Review nginx and
systemd changes separately. Check nginx configuration before reloading.
Changing a backend unit requires a planned restart to take effect.

## Monitoring and rollback

```bash
systemctl list-timers inverter-deploy.timer
journalctl -u inverter-deploy -u inverter-build -n 30 --no-pager
cat /opt/homeserver/current/REVISIONS
curl -fsS http://127.0.0.1:8080/api/health
```

To pause, run `systemctl stop inverter-deploy.timer` and wait for any
running check to finish. Use `disable --now` for a pause across reboots.
Resume with `systemctl enable --now inverter-deploy.timer`.
Starting inverter-deploy.service manually can publish a release immediately.

Failed downloads or builds leave the live pair running. The next check
tries again. A backend switch requests Off on shutdown and saves a stopped
checkpoint under /var/lib/inverter-deploy. The new backend starts in Auto.
A failed activation restores the prior code and holds the failed pair for
review. Check current/REVISIONS, the service journal and fresh readings.
A newer commit can proceed. To retry the same pair after correcting a host
problem, remove only the failed marker in /var/lib/inverter-deploy and run
the deployment service. An interrupted switch leaves a pending marker for
the next run to recover.

For manual rollback, pause updates, inspect both manifests and confirm state
compatibility. Stop inverter-readings only if the backend revision changes.
With /opt/homeserver as the working directory, link the verified prior
release to a fresh current.next path and use `mv -T current.next current`.
Restart the backend if stopped. Verify health, advancing timestamps, relay
mode, history and the page. Leave the timer paused until the bad main revision
is superseded. Never overwrite newer history during a code rollback.

## Backup and recovery

[backup](deploy/backup) requires a mounted private volume at
`/mnt/inverter-backup`. It archives the checkpoint and snapshots and retains
seven dated archives. Copying a live journal can capture a partial tail.
Extract to an empty private directory and use check-history.cjs before
restoring. Install as a daily job only after testing a real restore. Archive
the existing data before any stopped-state replacement. Keep only one
writable copy in service. Never include the history in a release or PR.
