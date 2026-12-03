"""Compare a service's diagnostics in two single-boot journalctl JSON exports."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid


def manager_start_job(row, unit):
    # PID 1 uses the same start job fields for a started unit and a condition skip.
    return (row.get("_PID") == "1" and row.get("_COMM") == "systemd" and row.get("_SYSTEMD_UNIT") == "init.scope"
            and row.get("UNIT") == unit and row.get("JOB_TYPE") == "start" and row.get("JOB_RESULT") == "done"
            and row.get("MESSAGE_ID") == "39f53479d3a045ac8e11786248231fbf")


def manager_finished(row, unit):
    return manager_start_job(row, unit) and "was skipped because of an unmet condition check" not in str(row.get("MESSAGE", ""))


def read_export(stream, boot, unit, include=None, *, manager_completion=False):
    """Read service fingerprints and their monotonic time bounds in one pass."""
    expected = uuid.UUID(boot).hex
    field = "_EXE" if unit.startswith("/") else "_SYSTEMD_UNIT"
    seen_unit = False
    found = set()
    first = last = None
    complete_times = True
    for line in stream:
        row = json.loads(line)
        if not isinstance(row, dict) or row.get("_BOOT_ID") != expected:
            raise ValueError("journal row is missing its expected boot ID")
        completion = manager_completion and manager_finished(row, unit)
        if row.get(field) != unit and not completion:
            continue
        seen_unit = True
        stamp = row.get("__MONOTONIC_TIMESTAMP")
        if isinstance(stamp, str) and re.fullmatch(r"[0-9]{1,20}", stamp):
            micros = int(stamp)
            first = micros if first is None else min(first, micros)
            last = micros if last is None else max(last, micros)
        else:
            complete_times = False
        if completion:
            continue
        priority = row.get("PRIORITY")
        if not isinstance(priority, str) or len(priority) != 1 or priority not in "01234567":
            return None, None
        if int(priority) > 4 and include is None:
            continue
        message = row.get("MESSAGE")
        if isinstance(message, str):
            data = message.encode()
        elif isinstance(message, list) and all(type(x) is int and 0 <= x <= 255 for x in message):
            data = bytes(message)
        else:
            return None, None
        if int(priority) > 4 and not include.search(data.decode(errors="replace")):
            continue
        found.add((int(priority), hashlib.sha256(data).hexdigest()))
    bounds = (first, last) if seen_unit and complete_times else None
    return (found if seen_unit else None), bounds


def diagnostics(stream, boot, unit, include=None):
    """Return priority and message fingerprints, or None for missing coverage."""
    return read_export(stream, boot, unit, include)[0]


def compare(control, observed):
    if control is None or observed is None:
        return {"status": "inconclusive", "new": None}
    return {"status": "compared", "new": [{"priority": priority, "message_sha256": fingerprint}
                                           for priority, fingerprint in sorted(observed - control)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unit", help="systemd unit name or absolute executable path")
    parser.add_argument("control", type=Path)
    parser.add_argument("observed", type=Path)
    parser.add_argument("--control-boot", required=True)
    parser.add_argument("--observed-boot", required=True)
    parser.add_argument("--manager-completion", action="store_true",
                        help="accept a successful PID 1 start-job record for a quiet service in a full unit export")
    parser.add_argument("--include-message", help="also include lower-priority messages matching this regex")
    args = parser.parse_args()
    try:
        include = re.compile(args.include_message) if args.include_message else None
        with args.control.open(encoding="utf-8") as before, args.observed.open(encoding="utf-8") as after:
            control, before_times = read_export(
                before, args.control_boot, args.unit, include, manager_completion=args.manager_completion)
            observed, after_times = read_export(
                after, args.observed_boot, args.unit, include, manager_completion=args.manager_completion)
        diff = compare(control, observed)
        if uuid.UUID(args.control_boot) == uuid.UUID(args.observed_boot):
            diff["ordered_same_boot"] = (before_times is not None and after_times is not None
                                         and before_times[1] < after_times[0])
        if args.manager_completion:
            diff["manager_completion"] = True
        if args.include_message:
            diff["include_message"] = args.include_message
        print(json.dumps(dict(diff, unit=args.unit, control_boot=args.control_boot, observed_boot=args.observed_boot)))
        return 2 if diff["status"] == "inconclusive" else 0
    except (OSError, ValueError, re.error) as err:
        parser.exit(2, f"consumer journal: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
