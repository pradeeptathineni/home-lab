# What I want to do next

The fun test for a new service: will I use it next week, and can I restore its
data? I looked through my GitHub stars, especially
[Awesome Selfhosted](https://github.com/awesome-selfhosted/awesome-selfhosted),
and checked the projects' own docs. These are the ideas that survived that test.

## Questions I want answered before the lab grows

- Which data would hurt to lose, how many days can I lose, and how quickly must
  I get it back? Those answers set the backup schedule and restore target.
- Who else will use this, and from where? That decides identity, HTTPS, and
  whether remote access is worth the extra risk.
- What tells me the whole laptop is down? An in-VM check cannot do that; it
  needs a separate device or service and a useful alert destination.
- How much power, storage, and attention am I happy to spend? A service I never
  open is just another patch and recovery obligation.
- Would I trust the latest update and backup on a bad day? I want a tested
  rollback and a login-level restore before personal data moves in.

## First, make the useful parts dependable

1. **Give backups somewhere else to live.** Choose an independent disk or
   machine, keep the restic password off the Mac, run `backup data`, and prove a
   restore. Then decide a backup schedule and retention from actual data size.
2. **Finish the update loop.** Publish the prepared version-update config,
   review dependency PRs, test a candidate image, and plan VM reboots. A later
   always-on machine can add an out-of-band alert when this lab disappears.
3. **Practice the ugly day.** Restore Paperless, Grafana, and another real app
   into a disposable VM, log in, and prove the data is usable. A checksum alone
   is only the first step.
4. **Use the dashboard for a month.** Keep the links I click and remove the
   rest. If I truly miss browser controls, review that security trade again.

## Then add delightful things with a real job

- [Memos](https://github.com/usememos/memos), one of my stars, could become a
  one-click place for scraps, links, and lab notes. It gets an on-demand profile
  after its private access and backup/restore behavior pass. That sounds more
  useful than another admin console.
- [Uptime Kuma](https://github.com/louislam/uptime-kuma), also starred, is a
  friendly uptime view with notifications. It becomes valuable when it runs on
  a second always-on device: a monitor inside this sleeping laptop cannot tell
  me the laptop went away. Until then, the audit and Grafana are enough.
- [Immich](https://github.com/immich-app/immich) would be a lovely private photo
  home. Photos and database must be backed up together. I will wait for storage,
  an off-host copy, and a household decision before importing memories.
- [Home Assistant OS](https://www.home-assistant.io/installation/) gets its
  own VM after I have sensors or automations worth keeping awake. MQTT, a UPS,
  power and room telemetry could make the lab feel like a living machine.
- [Tailscale](https://tailscale.com/kb/) can make private remote access simple,
  but only after each app's login, HTTPS story, and recovery path are settled.
  No router port forwarding for convenience.

## Toys for a dedicated server

Try a real network fault, power loss, and restore rehearsal against disposable
copies. Add [Trivy](https://github.com/aquasecurity/trivy) for periodic image
vulnerability reviews and maybe [Diun](https://github.com/crazy-max/diun) if
reviewable GitHub update proposals miss registry rebuilds. Test a GPU model only
when hardware and a workload beat the measured CPU baseline. Build VLANs and a
second DNS resolver before Pi-hole becomes household infrastructure.

Kubernetes can wait for multiple always-on nodes or a deliberate learning
project. One small machine is more fun when I can still understand every moving
part.
