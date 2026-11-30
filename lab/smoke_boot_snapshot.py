"""Try a UEFI snapshot-save and snapshot-load on disposable firmware and disk copies."""
import json
from pathlib import Path
import subprocess
import tempfile
import time

import vm


def snapshot(qmp, command):
    devices = ["sc-disk", "sc-vars"]
    qmp.cmd(command, {"job-id": "sc-probe", "tag": "sc-probe", "vmstate": devices[0], "devices": devices})
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        job = next((j for j in qmp.cmd("query-jobs") if j["id"] == "sc-probe"), None)
        if job and job["status"] == "concluded":
            qmp.cmd("job-dismiss", {"id": "sc-probe"})
            if "error" in job:
                raise vm.LabError(f"{command}: {job['error']}")
            return
        time.sleep(0.1)
    raise vm.LabError(f"{command}: job did not conclude")


def main():
    conf = vm.load_conf()
    conf["MEM"] = "128"
    with vm.lab_lock(vm.ensure_cache()), tempfile.TemporaryDirectory(prefix="sc-snapshot-") as tmp:
        disk, nvram = (Path(tmp) / name for name in ("disk.qcow2", "VARS.qcow2"))
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", disk, "16M"], check=True)
        subprocess.run(["qemu-img", "convert", "-f", "raw", "-O", "qcow2", conf["OVMF_VARS"], nvram], check=True)
        machine = vm.Vm(conf, "uefi", tmp, disk, nvram)
        try:
            machine.start()
            machine.cont()
            time.sleep(1)
            for cmd in ("snapshot-save", "snapshot-load"):
                snapshot(machine.qmp, cmd)
                print(cmd, "passed", flush=True)
        finally:
            machine.stop()
        for drive in (disk, nvram):
            info = json.loads(subprocess.check_output(["qemu-img", "info", "--output=json", drive]))
            if [s["name"] for s in info.get("snapshots", [])] != ["sc-probe"]:
                raise vm.LabError(f"{drive.name}: missing snapshot")
            print(drive.name, "contains sc-probe")


if __name__ == "__main__":
    main()
