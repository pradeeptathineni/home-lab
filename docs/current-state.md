# Current state

Last live check: 2026-10-04, on the Intel MacBook Pro and its Debian 13 Lima VM.
This is a laptop lab, not an always-on household service.

## Working now

- The VM has 4 vCPU, 8 GiB RAM, a 40 GiB disk, a read-only repository mount,
  and one Caddy forward to Mac loopback. `labctl audit` verified both boundaries.
- Core and full observability restarted after a planned VM reboot. The start
  page and Grafana returned HTTP 200; all four Prometheus targets were up.
- The 15-minute systemd audit timer is active. Its guest report and Prometheus
  textfile metric were written with the expected permissions. Docker recovered
  Caddy after its actual process was killed; a manually stopped Caddy was
  correctly reported as a failed core check. A Docker manual stop is not an
  unexpected crash and needs `labctl deploy core` to bring it back.
- Debian's unattended-upgrade timer is active. The earlier reboot-required
  marker cleared after the VM restart.
- Network-lab, knowledge, and AI were started and checked after the edge
  network split, then stopped. Pi-hole and its client were healthy and the DNS
  benchmark passed. Paperless found the synthetic fixture by marker. Open
  WebUI reached Granite through only the private bridge and completed a test
  prompt; the native server listened on `127.0.0.1:18080`.
- The Compose model and live containers have no privileged service, host PID
  namespace, Docker socket mount, or non-loopback published port. Homarr,
  socket proxy, and cAdvisor containers were removed. Their old data was
  preserved for now.

## Still open

- A **local** restic repository has a complete cold snapshot of service data
  and runtime secrets. `restic check` and a full scratch restore passed. The
  first attempt exposed unreadable service-owned files and left an incomplete
  snapshot; the successful run used guest root and recorded a separate receipt.
  Neither snapshot protects against loss of this Mac. An independent target
  and application-level restore rehearsal are still required.
- GitHub vulnerability alerts and Dependabot security updates were enabled
  and verified during this review. A native dependency version-update config
  is prepared in this checkout; its weekly proposals start after publication.
- Tailscale is not enrolled, router and Mac DNS were not changed, and there is
  no public ingress. Syncthing has no paired device. Open WebUI's RAG path is
  still unproven for personal documents.
- The disposable VM was previously verified for controlled faults. It is
  not a hostile-code boundary because explicitly addressed Mac services can
  remain reachable through Lima user networking.

The measured AI, retrieval, DNS, and fault results remain in
[benchmarks](benchmarks.md). Optional services stay off when I am not using
them so the laptop remains pleasant to use.
