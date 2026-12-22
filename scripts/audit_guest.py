#!/usr/bin/env python3
"""check the running Linux node without changing services or secrets"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path("/srv/home-lab")
EXPECTED_SERVICES = {
    "caddy",
    "prometheus",
    "grafana",
    "node-exporter",
    "blackbox-exporter",
    "loki",
    "loki-health",
    "alloy",
    "pihole",
    "dns-test-client",
    "ai-loopback-bridge",
    "open-webui",
    "mlflow",
    "syncthing",
    "paperless-redis",
    "paperless",
}
PUBLISHED = {("caddy", "8080", "8080"), ("pihole", "53", "1053")}
REQUIRED_SECRETS = {
    "GRAFANA_ADMIN_PASSWORD",
    "PIHOLE_PASSWORD",
    "OPEN_WEBUI_ADMIN_PASSWORD",
    "WEBUI_SECRET_KEY",
    "PAPERLESS_SECRET_KEY",
    "PAPERLESS_ADMIN_PASSWORD",
}


def check(name: str, status: str, detail: str) -> dict[str, str]:
    return {"name": name, "status": status, "detail": detail}


def command(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False, timeout=30)


def _private_file(path: Path) -> bool:
    try:
        metadata = path.stat()
    except OSError:
        return False
    return (
        stat.S_ISREG(metadata.st_mode)
        and stat.S_IMODE(metadata.st_mode) == 0o600
        and metadata.st_uid == os.getuid()
    )


def _secrets(root: Path) -> list[dict[str, str]]:
    secret_dir = root / "secrets"
    env_path = secret_dir / "runtime.env"
    if not _private_file(env_path) or stat.S_IMODE(secret_dir.stat().st_mode) != 0o700:
        return [check("secrets", "fail", "runtime.env needs owner-only 0600; secrets/ needs 0700")]
    values = {}
    for line in env_path.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            values[key] = value
    weak = sorted(
        name
        for name in REQUIRED_SECRETS
        if len(values.get(name, "")) < 20
        or values[name].lower().startswith(("replace", "changeme"))
        or len(set(values[name])) < 8
    )
    if weak:
        return [check("secrets", "fail", "missing or weak values: " + ", ".join(weak))]
    return [
        check("secrets", "pass", "private runtime values exist and have owner-only permissions")
    ]


def _containers() -> tuple[list[dict[str, str]], dict[str, tuple[int, int]]]:
    result = command(
        ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=home-lab"]
    )
    if result.returncode:
        return [check("docker", "fail", "cannot list lab containers")], {}
    ids = result.stdout.split()
    if not ids:
        return [check("core", "fail", "Caddy is absent; run labctl deploy core")], {}
    inspected = command(["docker", "inspect", *ids])
    if inspected.returncode:
        return [check("docker", "fail", "cannot inspect lab containers")], {}
    containers = json.loads(inspected.stdout)
    findings: list[dict[str, str]] = []
    states: dict[str, tuple[int, int]] = {}
    for container in containers:
        name = container["Config"]["Labels"].get("com.docker.compose.service", "unknown")
        state = container["State"]
        running = int(bool(state["Running"]))
        health = state.get("Health", {}).get("Status", "none")
        healthy = int(health in {"healthy", "none"} and running == 1)
        if running:
            states[name] = (running, healthy)
        if name not in EXPECTED_SERVICES:
            findings.append(check(f"container {name}", "fail", "unexpected or retired lab service"))
        if state["Running"] and health == "unhealthy":
            findings.append(
                check(f"container {name}", "fail", "unhealthy; inspect logs before repair")
            )
        elif state["Running"] and health == "starting":
            findings.append(check(f"container {name}", "warn", "health check is still starting"))
        if container["HostConfig"].get("Privileged"):
            findings.append(check(f"container {name}", "fail", "privileged container"))
        for mount in container.get("Mounts", []):
            if mount.get("Source") == "/var/run/docker.sock":
                findings.append(check(f"container {name}", "fail", "Docker socket mounted"))
        ports = container.get("NetworkSettings", {}).get("Ports") or {}
        for private_port, bindings in ports.items():
            for binding in bindings or []:
                host_ip = binding.get("HostIp", "")
                host_port = binding.get("HostPort", "")
                published = (name, private_port.split("/", 1)[0], host_port)
                if host_ip != "127.0.0.1" or published not in PUBLISHED:
                    findings.append(
                        check(
                            f"container {name}",
                            "fail",
                            f"unexpected published port {host_ip}:{host_port}",
                        )
                    )
        networks = set(container.get("NetworkSettings", {}).get("Networks") or {})
        if "home-lab-edge" in networks:
            findings.append(
                check(f"container {name}", "fail", "retired shared edge network remains")
            )
    if "caddy" not in states:
        findings.append(check("core", "fail", "Caddy is stopped; run labctl deploy core"))
    if not findings:
        findings.append(check("containers", "pass", f"{len(containers)} lab containers inspected"))
    return findings, states


def _patches() -> list[dict[str, str]]:
    timer = command(["systemctl", "is-enabled", "apt-daily-upgrade.timer"])
    active = command(["systemctl", "is-active", "apt-daily-upgrade.timer"])
    findings = [
        check(
            "security updates",
            "pass"
            if timer.stdout.strip() == "enabled" and active.stdout.strip() == "active"
            else "fail",
            "Debian unattended-upgrade timer is active"
            if timer.stdout.strip() == "enabled" and active.stdout.strip() == "active"
            else "Debian unattended-upgrade timer needs attention",
        )
    ]
    if Path("/var/run/reboot-required").exists():
        findings.append(check("reboot", "warn", "security updates need a planned VM reboot"))
    return findings


def _backup(root: Path, now: float) -> list[dict[str, str]]:
    config = root / "secrets" / "backup.env"
    receipt = root / "logs" / "last-data-backup.json"
    if not _private_file(config):
        return [
            check("data backup", "fail", "no private backup.env; service data has no real backup")
        ]
    try:
        saved = json.loads(receipt.read_text())
        age = now - float(saved["checked_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return [check("data backup", "fail", "no verified service-data backup receipt")]
    if not saved.get("remote_protocol"):
        findings = [
            check("data backup", "fail", "last backup used a local target; Mac loss is unprotected")
        ]
    elif age < 0 or age > 7 * 86400:
        findings = [
            check("data backup", "warn", "last checked remote backup is over seven days old")
        ]
    else:
        findings = [
            check("data backup", "pass", f"checked remote backup {int(age // 86400)} day(s) ago")
        ]
        findings.append(
            check("backup location", "warn", "verify the remote target is physically independent")
        )
    try:
        restored = json.loads((root / "logs" / "last-data-restore-test.json").read_text())
        restore_age = now - float(restored["tested_at"])
        same_snapshot = restored["snapshot_id"] == saved["snapshot_id"]
    except (OSError, ValueError, KeyError, TypeError):
        restore_age = float("inf")
        same_snapshot = False
    if same_snapshot and 0 <= restore_age <= 30 * 86400:
        findings.append(
            check("restore test", "pass", "latest service-data snapshot restored to scratch")
        )
    else:
        findings.append(
            check("restore test", "warn", "latest service-data snapshot needs a restore test")
        )
    return findings


def collect(root: Path = ROOT, now: float | None = None) -> dict[str, object]:
    now = time.time() if now is None else now
    findings: list[dict[str, str]] = []
    try:
        findings.extend(_secrets(root))
    except OSError:
        findings.append(check("secrets", "fail", "private runtime configuration is unavailable"))
    container_findings, states = _containers()
    findings.extend(container_findings)
    findings.extend(_patches())
    findings.extend(_backup(root, now))
    usage = shutil.disk_usage(root)
    available = usage.free / usage.total
    findings.append(
        check(
            "disk",
            "fail" if available < 0.15 or usage.free < 2 * 1024**3 else "pass",
            f"{available:.0%} free ({usage.free // 1024**3} GiB)",
        )
    )
    return {"checked_at": now, "checks": findings, "containers": states}


def _atomic_write(path: Path, contents: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(contents)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def publish(report: dict[str, object], root: Path = ROOT) -> None:
    checks = report["checks"]
    assert isinstance(checks, list)
    failures = sum(item["status"] == "fail" for item in checks)
    warnings = sum(item["status"] == "warn" for item in checks)
    _atomic_write(root / "logs" / "audit.json", json.dumps(report, indent=2) + "\n", 0o600)
    lines = [
        "# HELP home_lab_audit_ok One when no audited invariant fails.",
        "# TYPE home_lab_audit_ok gauge",
        f"home_lab_audit_ok {int(failures == 0)}",
        f"home_lab_audit_failures {failures}",
        f"home_lab_audit_warnings {warnings}",
        f"home_lab_audit_timestamp_seconds {report['checked_at']}",
    ]
    containers = report["containers"]
    assert isinstance(containers, dict)
    for service, (running, healthy) in sorted(containers.items()):
        lines.append(f'home_lab_container_running{{service="{service}"}} {running}')
        lines.append(f'home_lab_container_healthy{{service="{service}"}} {healthy}')
    _atomic_write(root / "metrics" / "home_lab_audit.prom", "\n".join(lines) + "\n", 0o644)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args(argv)
    report = collect()
    if args.write_report:
        publish(report)
        failures = sum(item["status"] == "fail" for item in report["checks"])
        print(f"lab audit recorded {failures} failed checks")
        return 0
    print(json.dumps(report))
    return int(any(item["status"] == "fail" for item in report["checks"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(f"audit could not finish: {error}", file=sys.stderr)
        sys.exit(2)
