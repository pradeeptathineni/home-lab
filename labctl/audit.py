"""check the host-to-VM boundary and explain the guest audit"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from labctl.lima import NODE_NAME


def _node() -> dict[str, object]:
    result = subprocess.run(
        ["limactl", "list", "--json"], capture_output=True, text=True, check=False, timeout=15
    )
    if result.returncode:
        raise RuntimeError("cannot inspect Lima configuration")
    for line in result.stdout.splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if item.get("name") == NODE_NAME:
            return item
    raise RuntimeError("home-lab VM is absent")


def boundary(node: dict[str, object]) -> list[tuple[str, str, str]]:
    config = node.get("config") or {}
    if not isinstance(config, dict):
        return [("fail", "Lima boundary", "configuration is unavailable")]
    mounts = config.get("mounts") or []
    mounts_ok = bool(mounts) and all(not mount.get("writable", True) for mount in mounts)
    forwards = config.get("portForwards") or []
    public = [
        entry
        for entry in forwards
        if not entry.get("ignore")
        and not (
            entry.get("hostIP") == "127.0.0.1"
            and entry.get("hostPort") == 8080
            and entry.get("guestPort") == 8080
        )
    ]
    catch_all = any(entry.get("ignore") and entry.get("guestIP") == "0.0.0.0" for entry in forwards)
    return [
        (
            "pass" if mounts_ok else "fail",
            "repository mount",
            "read-only" if mounts_ok else "missing or writable",
        ),
        (
            "pass" if not public and catch_all else "fail",
            "Lima forwarding",
            "only Caddy on Mac loopback"
            if not public and catch_all
            else "unexpected forward or no catch-all block",
        ),
    ]


def run(repo: Path) -> int:
    node = _node()
    if str(node.get("status", "")).lower() != "running":
        print("home-lab VM is stopped; start it before a live audit")
        return 2
    checks = boundary(node)
    result = subprocess.run(
        ["limactl", "shell", NODE_NAME, "--", "python3", str(repo / "scripts" / "audit_guest.py")],
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    if result.returncode not in {0, 1}:
        raise RuntimeError(result.stderr.strip() or "guest audit could not finish")
    report = json.loads(result.stdout)
    checks.extend((item["status"], item["name"], item["detail"]) for item in report["checks"])
    for status, name, detail in checks:
        print(f"{status:4}  {name}: {detail}")
    failures = sum(status == "fail" for status, _, _ in checks)
    warnings = sum(status == "warn" for status, _, _ in checks)
    print(f"{failures} failed, {warnings} need attention")
    return int(failures > 0)
