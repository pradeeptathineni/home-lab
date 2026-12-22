# My home lab

I turn my MacBook into a small, private Linux lab. It is where I run useful
tools, try an idea, break it, measure what happened, and learn how to recover.
The lab sleeps when the laptop sleeps. That is fine for now.

## Why I keep it

| I want to… | So I built… |
| --- | --- |
| Find my way around | A tiny start page with links that work on day one. |
| See trouble early | Grafana, logs, and a scheduled audit of health, exposure, updates, disk, and backups. |
| Chat privately | A small measured model on the Mac, with a private route to Open WebUI. No cloud model is needed. |
| Try personal tools | On-demand Paperless and Syncthing, with no personal folders connected by default. |
| Learn safely | Isolated DNS tests and a throwaway Linux VM for fault experiments. |
| Practice recovery | Restic fixture tests and a stopped-service backup and restore test for real lab data. |

The start page has no login because it has no controls. I manage containers from
the terminal. Every web route stays on Mac loopback; I do not change router or
household DNS. Real secrets, documents, models, and measurements stay out of Git.

## Start it

On my Mac, with Python 3.12+ and [Lima](https://lima-vm.io/) installed:

```console
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./bin/labctl doctor
./bin/labctl node up
./bin/labctl node converge
./bin/labctl secrets init
./bin/labctl deploy core
```

Open [my start page](http://dashboard.lab.localhost:8080). Then add only what I
want today:

```console
./bin/labctl deploy observability
./bin/labctl status
./bin/labctl audit
```

`audit` tells the truth: it fails while my only backup is local. A remote
destination still needs a physical independence check. It also reports a
pending VM reboot after security updates. The VM checks itself every 15
minutes while awake; it does not silently restart an
unhealthy app or replace a container image.

Other optional profiles are `observability-full` (logs), `network-lab` (Pi-hole
tests), `ai` (private chat and experiment tracking), and `knowledge` (documents
and sync). The [operations guide](docs/operations.md) has the short commands for
AI, backups, and the disposable VM.

## What still needs care

This laptop is not always on. The local backup proof does not protect against
losing the Mac. My optional apps need real data, a separate backup destination,
and a restore test before I trust them with anything irreplaceable. Container
updates are prepared as reviewable dependency proposals once this checkout is
published; Debian security updates are automatic, with reboots left for a
planned time.

I keep the [current evidence](docs/current-state.md), [security boundaries](docs/security.md),
[recovery steps](docs/recovery.md), and [next ideas](docs/roadmap.md) close to
the code. The lab should earn each new service.
