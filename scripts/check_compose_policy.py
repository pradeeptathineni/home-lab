#!/usr/bin/env python3
"""stop an unsafe Compose change before it reaches the VM"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("core", "observability", "observability-full", "network-lab", "ai", "knowledge")
ALLOWED_PORTS = {
    ("caddy", 8080, "8080", "tcp"),
    ("pihole", 53, "1053", "tcp"),
    ("pihole", 53, "1053", "udp"),
    ("syncthing", 22000, "22000", "tcp"),
    ("syncthing", 22000, "22000", "udp"),
}


def violations(model: dict[str, object]) -> list[str]:
    issues: list[str] = []
    services = model.get("services", {})
    for name, service in services.items():
        if service.get("privileged"):
            issues.append(f"{name}: privileged containers are disallowed")
        if service.get("network_mode") == "host" or service.get("pid") == "host":
            issues.append(f"{name}: host networking or PID namespace is disallowed")
        if "no-new-privileges:true" not in service.get("security_opt", []):
            issues.append(f"{name}: no-new-privileges is required")
        for mount in service.get("volumes", []):
            source = mount.get("source", "")
            if source == "/var/run/docker.sock" or source == "/var/run":
                issues.append(f"{name}: direct Docker runtime access is disallowed")
        for port in service.get("ports", []):
            allowed = (name, port.get("target"), str(port.get("published")), port.get("protocol"))
            if port.get("host_ip") != "127.0.0.1" or allowed not in ALLOWED_PORTS:
                issues.append(f"{name}: unexpected published port {port}")
    return issues


def main() -> int:
    profile_args = [part for profile in PROFILES for part in ("--profile", profile)]
    command = [
        "docker",
        "compose",
        "--env-file",
        str(ROOT / "config" / "example.env"),
        "-f",
        str(ROOT / "compose.yaml"),
        *profile_args,
        "config",
        "--format",
        "json",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        return result.returncode
    issues = violations(json.loads(result.stdout))
    for issue in issues:
        print(f"policy violation: {issue}", file=sys.stderr)
    if issues:
        return 1
    print("Compose exposure policy passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
