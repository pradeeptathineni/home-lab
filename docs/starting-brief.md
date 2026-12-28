# Starting brief: Raspberry Pi phase

Recorded: 2026-12-28

This is the starting point for moving the lab from the MacBook onto always-on
hardware. It records what is owned, what the lab is for, and what has been
suggested. Nothing here has been built or verified on the devices, and accepted
decisions stay in [decisions](decisions/).

## Hardware on hand

| Item | Detail |
| --- | --- |
| Compute | Three Raspberry Pi 4 Model B, reported as running Debian Trixie |
| Memory | Two reportedly 4 GB, third unverified |
| Case | One Pi is in an Argon ONE M.2 case (SATA only, no SSD yet) |
| Network | T-Mobile gateway downstairs, Netgear R7000 as a wireless bridge upstairs |
| Printer | Brother, USB |
| Main server | None yet |

| microSD card | Quantity | Capacity |
| --- | --- | --- |
| SanDisk Extreme | 1 | 128 GB |
| Samsung EVO Plus | 1 | 128 GB |
| Samsung EVO Select | 2 | 128 GB |
| Amazon Basics | 2 | 128 GB |
| SanDisk Ultra | 1 | 128 GB |
| SanDisk Ultra Plus | 1 | 32 GB |

## Aims

- Services deploy into this lab, ideally on Kubernetes. The neon1 repositories
  hold application logic.
- Follow best practices well enough for the lab to showcase engineering skills.
- The first use is searchable logs and dashboards for Tally, which records work
  timings, in the style of an ELK stack.
- The Pi on Wi-Fi does much more than printing.

neon1 keeps the Tally feed and its admin page.

## Recommended, not decided

- Raspberry Pi OS Lite 64-bit on the Pis, configured with Ansible (k3s-ansible).
- k3s control plane and databases on the two wired Pis. The Wi-Fi Pi joins as a
  tainted edge node for work that survives connection drops.
- GitOps with Flux or Argo CD.
- An SSD before any database, then one small OpenSearch node plus Dashboards.
- LAN access only, and no secrets in the repository.
- No Ethernet switch or UPS for now.

## Suggested layout, not decided

These come from ChatGPT screenshots supplied with the brief.

```mermaid
flowchart TD
  gateway["T-Mobile gateway: internet, DHCP, Wi-Fi"]
  bridge["Netgear R7000: wireless bridge"]
  pi1["Pi 01, Argon case: infrastructure"]
  pi2["Pi 02: lab and AI edge"]
  pi3["Pi 03: edge"]
  server["Future main server: compute"]
  mac["MacBook: optional management"]
  printer["Brother printer"]
  gateway -. Wi-Fi .-> bridge
  gateway -. Wi-Fi .-> pi3
  bridge -- Ethernet --> pi1
  bridge -- Ethernet --> pi2
  bridge -- Ethernet --> server
  bridge -- Ethernet --> mac
  pi3 -- USB --> printer
```

The screenshot draws an Ethernet switch below the R7000 but calls it optional,
because the R7000's four LAN ports cover this layout.

| Use | Suggested storage |
| --- | --- |
| Pi 01 (Argon) | 1 TB SATA SSD, with an EVO Select until then |
| Pi 02 (wired) | The EVO Plus it already uses |
| Pi 03 (Wi-Fi) | SanDisk Extreme |
| Recovery | SanDisk Ultra Plus 32 GB |
| Experiments | Amazon Basics cards |
| Spares | EVO Select and SanDisk Ultra |

## To settle

- **Installed systems:** the brief says the Pis run Trixie. A screenshot says it
  was not yet installed on the SanDisk Ultra 128 GB, apparently the card first
  meant for the Wi-Fi Pi. Check each Pi.
- **Memory:** confirm all three Pis on the devices.
- **Kubernetes:** [decision 0002](decisions/0002-compose-before-kubernetes.md)
  still defers k3s and GitOps. Adopting them needs a new decision that replaces it.
- **Logs:** the current stack already searches logs with Loki and Grafana. Compare
  that with OpenSearch for Tally before adding a second log store.
- **Main server:** the [roadmap](roadmap.md) assumes Proxmox on a dedicated
  server and does not cover the Pis.
