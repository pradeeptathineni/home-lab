# Security

The main things I protect are my Mac, home network, credentials, and personal
data. The lab is for trusted applications and controlled experiments. It is not
a hostile-code sandbox or a public service.

## Boundaries I check

- Lima mounts this repository read-only. Mutable data and secrets live in the
  guest under `/srv/home-lab`; private files use owner-only permissions.
- Lima forwards only Caddy's port 8080 to Mac loopback and blocks its automatic
  forwarding fallback. Compose's few published ports also bind loopback.
- Caddy serves a static start page. It has no Docker socket or container
  control. Optional web groups have separate edge networks; Pi-hole has its
  own DNS and egress networks.
- No container is privileged, uses the host PID namespace, or mounts the Docker
  socket. The CI Compose policy fails if one of these or a public port returns.
- Open WebUI has authentication and offline mode enabled. Ollama access is
  disabled; the only configured generation route is the private llama.cpp
  bridge. Models have exact source revisions, sizes, and SHA-256 digests.
- I do not install Tailscale, alter router DNS, open router ports, or attach
  Syncthing peers automatically.

`./bin/labctl audit` checks the running VM mount, forwarding, containers,
ports, secret permissions, security-update timer, reboot marker, disk, and
backup evidence. The guest runs its part every 15 minutes and publishes the
result to `logs/audit.json` and Prometheus. A failed check stays visible. It
does not silently restart an unhealthy application.

Debian's unattended-upgrades timer installs OS security updates. A reboot can
still be required; I plan that reboot after checking services. Container images
are version tagged and changed only after review. Dependabot is configured to
propose image, Python, and GitHub Actions updates once this config reaches
GitHub's default branch. I enabled GitHub vulnerability alerts and Dependabot
security updates during the 2026-10-04 review and verified both settings.

## Remaining risks

- The VM operator belongs to the Docker group and has passwordless sudo, as
  Lima normally provides. Docker access is root-level access inside the guest.
  Keep the Mac and Lima SSH credentials private.
- The disposable VM has no host mount or primary data, but Lima user networking
  can reach deliberately addressed Mac services. Do not run hostile code there.
- An off-host backup has not been configured. A local restic restore test proves
  mechanics, not survival of Mac loss. Real data needs an independent target,
  routine restore tests, and a recovery key stored away from this machine.
- `*.lab.localhost` uses plain HTTP on loopback. If I ever add remote access,
  I must design authentication and transport security for each app first;
  simply rebinding Caddy to the LAN would be unsafe.
- Image version tags can be republished by a registry. Digest pinning and a
  repeatable image review are worthwhile before this becomes always on.
