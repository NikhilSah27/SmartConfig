"""Capture a healthy control or check a repaired M6 guest against its control."""
import argparse
import getpass
import json
from pathlib import Path
import sys
import uuid

import vm


def observe(state, password):
    """Observe one boot through one fresh owner SSH session."""
    if state.get("installed_server") is not True:
        raise vm.LabError("start an installed-server guest to measure its health")
    if not password or any(c in password for c in "\r\n\0"):
        raise vm.LabError("supply a single-line disposable guest password")
    port, key = state["ssh_port"], state["key"]
    command = """cat /proc/sys/kernel/random/boot_id || exit 2
sudo -k -S -p '' -v >/dev/null
printf '%s\\n' "$?"
exec systemctl list-units --all --failed --no-pager --output=json"""
    result = vm.ssh(port, key, command, 60, input=password + "\n")
    snapshot = {"run": Path(state["run"]).name, "boot_id": None, "ssh": "unavailable",
                "sudo": "unknown", "sudo_warning": None, "failed_units": None}
    if result.timed_out or result.rc == 255:
        return snapshot
    snapshot["ssh"] = "connected"
    try:
        boot, sudo_rc, units = result.out.split("\n", 2)
        snapshot["boot_id"] = str(uuid.UUID(boot))
    except ValueError:
        return snapshot
    snapshot["sudo"] = {"0": "ok", "1": "failed", "127": "failed"}.get(sudo_rc, "unknown")
    if snapshot["sudo"] == "ok":
        snapshot["sudo_warning"] = any(line.startswith("sudo:") for line in result.err.splitlines())
    if result.ok:
        try:
            rows = json.loads(units)
        except ValueError:
            return snapshot
        if isinstance(rows, list) and all(isinstance(r, dict) and r.get("active") == "failed"
                                          and isinstance(r.get("unit"), str) and r["unit"] for r in rows):
            snapshot["failed_units"] = sorted({r["unit"] for r in rows})
    return snapshot


def complete_units(snapshot):
    units = snapshot.get("failed_units")
    return isinstance(units, list) and all(isinstance(unit, str) and unit for unit in units)


def compare(control, observed):
    report = {"status": "inconclusive", "new_failed_units": None}
    if (not isinstance(control, dict) or not observed.get("run") or control.get("run") != observed["run"]
            or control.get("ssh") != "connected" or control.get("sudo") != "ok" or not complete_units(control)):
        return report
    if complete_units(observed):
        report["new_failed_units"] = sorted(set(observed["failed_units"]) - set(control["failed_units"]))
    if observed.get("sudo") == "failed" or report["new_failed_units"]:
        report["status"] = "unhealthy"
    elif (observed.get("ssh") == "connected" and observed.get("sudo") == "ok"
          and report["new_failed_units"] == []):
        report["status"] = "healthy"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, help="compare with a saved control from this overlay")
    args = parser.parse_args()
    try:
        control = json.loads(args.control.read_text()) if args.control is not None else None
        state = vm._up_state_or_fail(vm.cache_dir())
        password = (getpass.getpass("Disposable guest owner password: ") if sys.stdin.isatty()
                    else sys.stdin.readline().removesuffix("\n"))
        observed = observe(state, password)
        current = vm._up_state_or_fail(vm.cache_dir())
        if current["run"] != state["run"] or current["pid"] != state["pid"]:
            raise vm.LabError("guest changed during health check")
        if args.control is None:
            print(json.dumps(observed))
            return 0 if compare(observed, observed)["status"] == "healthy" else 2
        report = compare(control, observed)
        print(json.dumps(dict(report, observed=observed)))
        return {"healthy": 0, "unhealthy": 1, "inconclusive": 2}[report["status"]]
    except (OSError, ValueError, vm.LabError) as err:
        parser.exit(2, f"guest health: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
