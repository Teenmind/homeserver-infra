# Home server infrastructure

A small Debian server runs the inverter dashboard, history and boiler relay on
a trusted home network. This repository holds the service files, updater and
operating procedures. Each application has its own source and release history.

```text
Phone or laptop ── HTTP ──> nginx ──> current/dashboard (static files)
                              └── /api/ ──> Node on loopback
                                              ├── inverter logger
                                              ├── energy checkpoint and journal
                                              └── Shelly plug

GitHub main branches ──> timer ──> isolated build ──> tested release ──> current
```

## Where to look

| Task | Start here |
| --- | --- |
| Read measurements, edit outage records or control the relay | [Backend](https://github.com/Teenmind/invertor_datalogger) |
| Change the web interface | [Dashboard](https://github.com/Teenmind/invertor_dashboard) |
| Understand the data and control paths | [Architecture](ARCHITECTURE.md) |
| Prepare a host and its private settings | [Server setup](SERVER.md) |
| Deploy, pause updates, investigate a failure or restore history | [Runbook](RUNBOOK.md) |
| See what is live and what remains | [Project status](PLAN.md) |

## What triggers a deployment?

A merge or push to either application's `main` makes it eligible for release.
About five minutes after each check finishes, the server compares both commit
IDs again. It builds changed components in isolation and publishes a tested
pair by switching a single directory link. A dashboard change keeps the
collector running. A backend change restarts relay control in Auto.

**Infrastructure changes are installed manually over SSH.** A merge here
does not replace the running updater. Review the installer commands and
site-specific substitutions before applying an infrastructure update.

## Working on this repo

Branch from an updated `dev`, submit a PR to `dev`, then promote to
`main` for an operator-reviewed install. Run the [offline checks](RUNBOOK.md#offline-checks).
Keep real addresses, credentials, exports, logs, backups and local handover
notes outside Git. The example network uses documentation-only addresses.
