# 0007 - a start page without Docker control

status: accepted
date: 2026-10-04
supersedes: 0004

## Context

Homarr still needed its first administrator and links. It also required a
Docker socket proxy so a browser session could start and stop containers. I
already have `labctl` for that job. The web control surface added more power
and upkeep than the empty dashboard gave back.

## Decision

Caddy serves a small static start page and private links. Container control
stays in the terminal. Remove Homarr, its socket proxy, and the privileged
cAdvisor container. A periodic guest audit publishes active-service health
through node exporter's textfile collector.

## Consequences

The page is immediately useful and has no state or admin account to lose. I
give up browser buttons and fine-grained container CPU charts. I can restore
those only when a real use justifies the extra security boundary.
