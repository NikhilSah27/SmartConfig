"""Verify the frozen labels and observe two healthy control boots on a clean checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
import uuid

import boot_assess
import health
import incidents
import label_review
import vm


def healthy_control(row):
    try:
        boot = uuid.UUID(row["boot_id"])
    except (ValueError, TypeError, KeyError, AttributeError):
        return False
    return (boot.int != 0 and str(boot) == row["boot_id"] and bool(row.get("run")) and row.get("ssh") == "connected" and row.get("sudo") == "ok"
            and row.get("sudo_warning") is False and row.get("failed_units") == [])


TARGETS = {"multi_user_target": "active", "local_fs_target": "active",
           "emergency_target": "inactive", "rescue_target": "inactive"}


def control_ok(first, second):
    return (healthy_control(first) and healthy_control(second)
            and all(row.get(k) == v for row in (first, second) for k, v in TARGETS.items())
            and first["run"] == second["run"]
            and first["boot_id"] != second["boot_id"])


def check_guest(state, child):
    if child.poll() is not None or vm._read_up(vm.cache_dir()) != state or state["pid"] != child.pid:
        raise vm.LabError("the running control guest exited or changed during verification")


def observe_control(state, child, password, conf, first=None):
    deadline = time.monotonic() + conf.int("BUDGET_KERNEL_LOGIN")
    while time.monotonic() < deadline:
        check_guest(state, child)
        observed = health.observe(state, password)
        if healthy_control(observed) and observed["run"] == Path(state["run"]).name:
            boot = observed["boot_id"]
            if first is None or first["boot_id"] != boot:
                cmd = (f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot} && '
                       'systemctl is-active multi-user.target local-fs.target emergency.target rescue.target')
                target = vm.ssh(state["ssh_port"], state["key"], cmd, 30)
                if target.ok and target.out.splitlines() == list(TARGETS.values()):
                    check_guest(state, child)
                    return dict(observed, **TARGETS)
        time.sleep(2)
    raise vm.LabError("no healthy control boot within the configured boot budget")


def measure_control(dest, mode, conf, result):
    password = secrets.token_urlsafe(32)
    with (dest / "guest.log").open("w") as log:
        child = subprocess.Popen([sys.executable, "-B", str(Path(vm.LAB) / "vm.py"), "up", mode,
                                  "--installed-server"], stdin=subprocess.PIPE, stdout=log, stderr=log)
        try:
            with child.stdin:
                child.stdin.write((password + "\n").encode())
            deadline = time.monotonic() + conf.int("BUDGET_KERNEL_LOGIN")
            while time.monotonic() < deadline:
                if child.poll() is not None:
                    raise vm.LabError("control guest startup failed; see guest.log")
                state = vm._read_up(vm.cache_dir())
                if (state and state.get("pid") == child.pid and state.get("mode") == mode
                        and state.get("ready") is True and state.get("installed_server") is True):
                    break
                time.sleep(1)
            else:
                raise vm.LabError("installed-server guest setup timed out")
            result["first"] = observe_control(state, child, password, conf)
            boot_assess.request_reboot(state, password, result["first"]["boot_id"])
            result["second"] = observe_control(state, child, password, conf, result["first"])
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=120)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise vm.LabError("control guest launcher exceeded its shutdown timeout")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["uefi", "bios"], default="uefi")
    ap.add_argument("--signoff", type=Path, default=Path.home() / "smartconfig-work/signoff")
    args = ap.parse_args(argv)
    head, _, dirty = vm.git_head()
    if dirty:
        ap.exit(2, "eval-truth requires a clean candidate checkout\n")
    args.signoff.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="eval-truth-" + head[:12] + "-", dir=args.signoff))
    record = dict(head=head, mode=args.mode, status="INCONCLUSIVE")
    try:
        conf = vm.load_conf()
        root = Path(vm.REPO) / "eval"
        labels = root / "labels.json"
        record["labels_sha256"] = hashlib.sha256(labels.read_bytes()).hexdigest()
        review = label_review.review_source(labels, incidents.load_all(str(root)),
                                            conf["IMAGE_SHA256"], conf["PROVISION_REV"], args.signoff)
        (dest / "label-review.json").write_text(json.dumps(review, indent=2) + "\n")
        if not review["ready"]:
            raise vm.LabError("frozen label review failed; see label-review.json")
        record["usable_labels"] = review["usable"]
        measure_control(dest, args.mode, conf, record)
        if not control_ok(record["first"], record["second"]):
            raise vm.LabError("control observations did not prove two healthy boots of the same guest")
        if vm.git_head() != (head, head[:7], False):
            raise vm.LabError("candidate checkout changed during the run")
        record["status"] = "PASS"
    except (KeyboardInterrupt, SystemExit) as exc:
        record["reason"] = f"interrupted (exit {exc.code})" if isinstance(exc, SystemExit) else "interrupted"
    except (OSError, ValueError, vm.LabError, subprocess.SubprocessError) as exc:
        record["reason"] = str(exc)
    finally:
        (dest / "control.json").write_text(json.dumps(record, indent=2) + "\n")
        print(f"{record['status']} {dest / 'control.json'}")
    return 0 if record["status"] == "PASS" else 2


if __name__ == "__main__":
    vm.install_signal_handlers()
    sys.exit(main())
