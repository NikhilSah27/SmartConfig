"""Collect the console slice and persisted system-manager journal for one stopped lab boot."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

import vm


def output(*argv, cwd=None):
    return subprocess.run(argv, cwd=cwd, timeout=300, check=True, capture_output=True).stdout


def system_files(listing):
    """Parse debugfs ls -p. Include recovered system journals alongside rotated ones."""
    files = []
    for entry in listing.splitlines():
        fields = entry.split("/")
        if len(fields) != 8 or not fields[2].startswith("100"):
            continue
        name, size = fields[5:7]
        if re.fullmatch(r"system(?:@[0-9a-f-]+)?\.journal~?", name) and size.isdecimal() and int(size):
            files.append((name, int(size)))
    return files


def copy_system_journals(disk, work):
    # convert takes the standard qemu image lock and opens the input read-only.
    # debugfs reads the private raw copy, without a host mount or journal replay.
    raw = work / "guest.raw"
    output("qemu-img", "convert", "-f", "qcow2", "-O", "raw", disk, raw)
    raw.chmod(0o400)
    table = json.loads(output("sfdisk", "--json", raw))["partitiontable"]
    linux_fs = "0fc63daf-8483-4772-8e79-3d69d8477de4"
    roots = [p for p in table["partitions"] if p["type"].lower() == linux_fs]
    if table["unit"] != "sectors" or len(roots) != 1:
        raise ValueError("unrecognised guest partition layout")
    device = f"{raw}?offset={roots[0]['start'] * table['sectorsize']}"
    machine = output("debugfs", "-R", "cat /etc/machine-id", device).decode().strip()
    if not re.fullmatch(r"[0-9a-f]{32}", machine):
        raise ValueError("guest machine-id unavailable")
    journal_dir = "/var/log/journal/" + machine
    listing = output("debugfs", "-R", "ls -p " + journal_dir, device).decode()
    copies = []
    for index, (name, size) in enumerate(system_files(listing)):
        dest = work / f"system-{index}.journal"
        output("debugfs", "-R", f"dump {journal_dir}/{name} {dest.name}", device, cwd=work)
        if dest.stat().st_size != size:
            raise ValueError("incomplete guest journal copy")
        copies.append(dest)
    return copies


def manager_records(journals, boot):
    if not journals:
        return []
    boot_id = uuid.UUID(boot).hex
    args = ["journalctl", "--quiet", "--no-pager", "--output=json",
            "--output-fields=_BOOT_ID,UNIT,MESSAGE"]
    for journal in journals:
        args.extend(["--file", str(journal)])
    data = output(*args, "_BOOT_ID=" + boot_id, "_PID=1")
    rows = [json.loads(line) for line in data.splitlines()]
    if any(row.get("_BOOT_ID") != boot_id for row in rows):
        raise ValueError("journal returned a different boot")
    return rows


def collect(run, start, end, boot_id):
    """Call under the lab lock, after QEMU has stopped. Offsets are half-open."""
    serial = run / "serial.raw"
    if not 0 <= start <= end <= serial.stat().st_size:
        raise ValueError("console interval exceeds recording or is reversed")
    with serial.open("rb") as stream:
        stream.seek(start)
        chunk = stream.read(end - start)
    if len(chunk) != end - start:
        raise ValueError("console recording truncated")
    result = {"run": run.name, "console_bytes": [start, end], "console": vm.plain_text(chunk),
              "boot_id": boot_id, "journal": {"status": "boot-id-unavailable", "records": []}}
    if boot_id is None:
        return result
    uuid.UUID(boot_id)  # reject a malformed ID before converting a disk
    try:
        disk = (run / "disk.qcow2").resolve(strict=True)
        if disk != run.resolve() / "disk.qcow2" or not disk.is_file():
            raise ValueError("expected a guest disk in the run directory")
        with tempfile.TemporaryDirectory(prefix="sc-boot-evidence-") as tmp:
            copies = copy_system_journals(disk, Path(tmp))
            if not copies:
                raise ValueError("no readable persistent system journal")
            rows = manager_records(copies, boot_id)
        result["journal"] = {"status": "present" if rows else "no-matching-records", "records": rows}
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
        result["journal"] = {"status": "unavailable", "reason": str(err), "records": []}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="stopped run in the lab cache")
    parser.add_argument("start", type=int, help="first serial.raw byte of the attempt")
    parser.add_argument("end", type=int, help="exclusive end of the attempt in serial.raw")
    parser.add_argument("--boot-id", help="independently recorded guest boot ID, if available")
    args = parser.parse_args()
    cache = vm.cache_dir()
    try:
        with vm.lab_lock(cache):
            run = args.run.resolve(strict=True)
            if run.parent != (Path(cache) / "runs").resolve() or not run.is_dir():
                raise ValueError("expected a run directory in the configured lab cache")
            if (run / "serial.raw").is_symlink():
                raise ValueError("expected the run's own console recording")
            result = collect(run, args.start, args.end, args.boot_id)
        json.dump(result, sys.stdout)
        print()
    except (OSError, ValueError, vm.LabError) as err:
        parser.exit(1, f"boot evidence: {err}\n")


if __name__ == "__main__":
    main()
