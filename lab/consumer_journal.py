"""Compare a service's diagnostics in two single-boot journalctl JSON exports."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid


def diagnostics(stream, boot, unit, include=None):
    """Return priority and message fingerprints, or None for missing coverage."""
    expected = uuid.UUID(boot).hex
    seen_unit = False
    found = set()
    for line in stream:
        row = json.loads(line)
        if not isinstance(row, dict) or row.get("_BOOT_ID") != expected:
            raise ValueError("journal row is missing its expected boot ID")
        if row.get("_SYSTEMD_UNIT") != unit:
            continue
        seen_unit = True
        priority = row.get("PRIORITY")
        if not isinstance(priority, str) or len(priority) != 1 or priority not in "01234567":
            return None
        if int(priority) > 4 and include is None:
            continue
        message = row.get("MESSAGE")
        if isinstance(message, str):
            data = message.encode()
        elif isinstance(message, list) and all(type(x) is int and 0 <= x <= 255 for x in message):
            data = bytes(message)
        else:
            return None
        if int(priority) > 4 and not include.search(data.decode(errors="replace")):
            continue
        found.add((int(priority), hashlib.sha256(data).hexdigest()))
    return found if seen_unit else None


def compare(control, observed):
    if control is None or observed is None:
        return {"status": "inconclusive", "new": None}
    return {"status": "compared", "new": [{"priority": priority, "message_sha256": fingerprint}
                                           for priority, fingerprint in sorted(observed - control)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unit")
    parser.add_argument("control", type=Path)
    parser.add_argument("observed", type=Path)
    parser.add_argument("--control-boot", required=True)
    parser.add_argument("--observed-boot", required=True)
    parser.add_argument("--include-message", help="also include lower-priority messages matching this regex")
    args = parser.parse_args()
    try:
        include = re.compile(args.include_message) if args.include_message else None
        with args.control.open(encoding="utf-8") as before, args.observed.open(encoding="utf-8") as after:
            diff = compare(diagnostics(before, args.control_boot, args.unit, include),
                           diagnostics(after, args.observed_boot, args.unit, include))
        print(json.dumps(dict(diff, unit=args.unit, control_boot=args.control_boot, observed_boot=args.observed_boot)))
        return 2 if diff["status"] == "inconclusive" else 0
    except (OSError, ValueError, re.error) as err:
        parser.exit(2, f"consumer journal: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
