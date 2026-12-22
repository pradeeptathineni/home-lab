# Service catalog

| Service | Profile | Purpose | State path |
| --- | --- | --- | --- |
| Caddy and start page | core | private links and one HTTP entry point | none |
| Prometheus | observability | metrics and rule evaluation | `data/prometheus` |
| Grafana | observability | provisioned visualization | `data/grafana` |
| node exporter | observability | Linux host metrics | none |
| scheduled audit | VM | health, exposure, update, disk, and backup checks | `logs/audit.json`, `metrics/home_lab_audit.prom` |
| blackbox exporter | observability | HTTP and DNS probes | none |
| Loki | observability-full | bounded log storage | `data/loki` |
| Alloy | observability-full | Docker log collection | none |
| Pi-hole | network-lab | isolated DNS filtering experiment | `data/pihole` |
| Open WebUI | ai | offline local-model UI and knowledge surface | `data/open-webui` |
| AI loopback bridge | ai | internal TCP adapter for the host-forwarded Unix socket | none |
| MLflow | ai | experiment and artifact tracking | `data/mlflow` |
| Syncthing | knowledge | approved-folder synchronization | `data/syncthing` |
| Paperless-ngx | knowledge | OCR document archive | `data/paperless` |

Image versions are pinned in Compose. `.github/dependabot.yml` proposes image,
Python, and GitHub Actions updates for review after it reaches the default
branch. There is no runtime container auto-updater.

The native llama.cpp process is not a Compose service. Its verified model cache
and build live outside Git under `~/Library/Application Support/home-lab`; its
owned process state and logs live under ignored `.runtime/` paths.
