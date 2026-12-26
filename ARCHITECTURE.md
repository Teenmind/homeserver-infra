# How the services fit together

## Live readings and control

One Node process owns the logger connection, outage accounting, HTTP API
and relay renewals. Starting a second collector changes the logger callback.
The server reads sequential blocks on a ten-second polling schedule. Browsers
read cached measurements, so another open tab does not increase logger traffic.

| Path | Purpose |
| --- | --- |
| LAN → nginx on TCP 80 | Static dashboard and same-origin API. The example restricts both the Host header and source subnet. |
| nginx → 127.0.0.1:8080 | Readings, health, history, edits and relay commands share one backend. |
| Collector → logger via UDP, logger → server via TCP | Register the callback and accept the configured peer. |
| Backend → Shelly HTTP RPC | Read relay output and renew a local ten-second timer about every two seconds when permitted. |

Auto starts with the output off and requires fresh, advancing grid readings.
Manual On can run on battery while telemetry stays healthy. Off requests
shutdown immediately. Missing renewals leave the plug's own timer to expire.
A restart selects Auto. The browser plays no part in keeping the relay on.

The API permits writes, including relay mode changes. Every allowed LAN
client can issue them. Keep the site on a trusted network. Avahi publishes
a local IPv4 name on one interface. No public listener for deployment is needed.

## Files and ownership

- nginx reads the static dashboard from `/opt/homeserver/current/dashboard`.
  The backend runs as the `inverter` account. Only one instance should run.
- Releases are named with the first twelve characters of each app revision.
  Each REVISIONS file contains both full commit IDs. The current and previous
  links select versions independently of the writable history.
- The checkpoint stores completed and active outages, estimates and state.
  Newer journal samples replay during startup. A 256 MiB rolling cap removes
  old hourly files. The checkpoint grows separately. Serialization and disk
  sync can delay the same process that renews the plug timer.
- The systemd timer invokes [update](deploy/update). The disposable
  [build user](deploy/run-build) checks public Git refs and runs
  [the selected tests and build](deploy/build-main) with resource limits.
  The publisher validates files and checks advancing timestamps and the LAN
  dashboard. A failed activation restores the previous code pair. Live
  history remains separate so rollback does not erase newer readings.
