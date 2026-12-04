"""Replay Step 8 measurements of saved content edits from installed-server transcripts."""
import argparse
import base64
from collections import Counter
import difflib
import hashlib
import json
from pathlib import Path
import re

import e2e
import health
import incidents
import vm


def finding(rule, severity, line):
    if severity not in ("warning", "error", "blocker") or not re.fullmatch(r"[a-z0-9-]+", rule):
        raise ValueError("invalid finding rule or severity")
    if line is not None and line != "-" and not re.fullmatch(r"[1-9][0-9]*", line):
        raise ValueError("invalid finding line")
    return dict(rule=rule, severity=severity, line=None if line in (None, "-") else int(line))


def check_rows(path, record):
    """Retain the TSV text and key verbatim for check.Added identity."""
    files = []
    rows = []
    for line in record["out"].splitlines():
        fields = line.split("\t")
        if len(fields) == 4 and fields[0] == "file":
            files.append(fields[1:3])
        elif len(fields) == 7 and fields[0] == "finding" and fields[3] == path:
            _, rule, severity, _, number, key, text = fields
            rows.append(((rule, severity, text, key), finding(rule, severity, number)))
        elif len(fields) != 3 or fields[:2] != ["note", path]:
            raise ValueError("unexpected sc check TSV record")
    rc = 2 if any(f["severity"] in ("blocker", "error") for _, f in rows) else 0
    if files != [[path, "checked"]] or record["rc"] != rc:
        raise ValueError("missing complete check or inconsistent checker exit")
    return rows


def check_delta(path, before, after):
    counts = Counter(identity for identity, _ in check_rows(path, before))
    added = []
    for identity, row in check_rows(path, after):
        if counts[identity]:
            counts[identity] -= 1
        else:
            added.append(row)
    return added


def watcher_findings(path, row, messages, *, event="changed"):
    prefix = r"T[0-9]+ " + re.escape(path)
    if not any(re.fullmatch(prefix + ": " + re.escape(event) + r" \(" + re.escape(row) + r"\)", m) for m in messages):
        raise ValueError("missing watcher journal entry for the automatic row")
    added = []
    for message in messages:
        if message.startswith("check: " + path + ":"):
            raise ValueError("watcher could not complete its check")
        m = re.fullmatch(prefix + ": check: (.+)", message)
        if not m:
            continue
        body = m[1]
        if re.fullmatch(r"ok again \([0-9a-f]{6}\)", body):
            continue
        item = re.fullmatch(r"(warning|error|blocker) ([a-z0-9-]+)(?:, line ([0-9]+))?: .+ \(([0-9a-f]{6})\)", body)
        if item is None:
            raise ValueError("unrecognized or truncated watcher diagnostics")
        if item[4] == row:
            added.append(finding(item[2], item[1], item[3]))
    return added


def saved_edit(path, before_id, text):
    """Decode the findings table and save receipt for a completed sc edit."""
    match = re.search(r"^saved " + re.escape(path) + r" as ([0-9a-f]{6}) \(before: " + before_id + r"\)$", text, re.M)
    if not match:
        raise ValueError("missing save receipt for the stock row")
    added = []
    table = False
    for line in text[:match.start()].splitlines():
        if line.split() == ["SEVERITY", "FILE", "LINE", "RULE", "PROBLEM"]:
            table = True
        elif table and (m := re.fullmatch(r"(warning|error|blocker)\s+" + re.escape(path) +
                                          r"\s+(\S+)\s+(\S+)\s+.+", line)):
            added.append(finding(m[3], m[1], m[2]))
        else:
            raise ValueError("unrecognized editor output preceding save")
    if table and not added:
        raise ValueError("empty editor findings table")
    return match[1], added


def replay(folder, inc):
    """Replay the captured saved-edit workflow. Fail closed on missing observations."""
    def read(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    def output(name):
        data = read(name)
        if data["rc"] != 0:
            raise ValueError(f"{name} failed with exit {data['rc']}")
        return data["out"]

    def log(name):
        return e2e.log_rows(output(name))

    path = inc["path"]
    if folder.parent.name != inc["id"] or incidents.change_kind(inc["change"]) != "content":
        raise ValueError("incident does not match content transcript")
    if (folder/"incident.json").exists() and read("incident") != {"id":inc["id"], "hash":incidents.content_hash(inc)}:
        raise ValueError("incident revision mismatch")
    if not re.search(r"^scd:\s+running\b", output("status"), re.M) or int(output("space")) < 256 * 1024**2:
        raise ValueError("daemon or storage unavailable")
    stock = base64.b64decode(output("stock"), validate=True)
    candidate = incidents.plan_change(inc["change"], stock, {}).content
    if stock == candidate:
        raise ValueError("catalogue edit left stock bytes unchanged")
    for data, names in ((stock, ("stock-snapshot", "before-external", "restored")),
                        (candidate, ("after-edit", "after-external", "external-snapshot"))):
        digest = hashlib.sha256(data).hexdigest()
        if any(output(n).split()[0] != digest for n in names):
            raise ValueError("file or stored bytes disagree")
    initial = log("stock-log")
    if not initial or initial[0][3] != path:
        raise ValueError("missing stock snapshot")
    before_id = initial[0][0]
    edit_id, edit_findings = saved_edit(path, before_id, output("edit"))
    previous = log("pre-external-log")
    if not any(row[0] == edit_id and row[2:4] == ("edit", path) for row in previous):
        raise ValueError("editor receipt not present in store")
    known = {row[0] for row in previous}
    auto, = [r for r in log("external-log") if r[0] not in known and r[2:4] == ("auto", path)]
    baseline = read("health-before")
    recovery = read("recovery")
    final = recovery["health"]
    if (recovery["status"] != "healthy" or health.compare(baseline, final)["status"] != "healthy" or
            final["boot_id"] != baseline["boot_id"] or final["failed_units"] or final["sudo_warning"] is not False):
        raise ValueError("missing healthy recovery on the measured boot")
    prefix = "restored " + path + " from " + before_id + " "
    if not all(output(n).startswith(prefix) for n in ("undo-edit", "restore")):
        raise ValueError("restore did not use the stock version")
    journal = [json.loads(line) for line in output("watch").splitlines()]
    messages = [e["MESSAGE"] for e in journal if e.get("_BOOT_ID") == final["boot_id"].replace("-", "")
                and e.get("_SYSTEMD_UNIT") == "scd.service" and e.get("_EXE") == "/usr/sbin/sc"]
    added = check_delta(path, read("stock-check"), read("check"))
    changes = difflib.SequenceMatcher(None, stock.splitlines(), candidate.splitlines(), autojunk=False)
    changed_lines = [line for tag, _, _, start, stop in changes.get_opcodes()
                     if tag != "equal" for line in range(start+1, stop+1)]
    return dict(id=inc["id"], changed_lines=changed_lines, surfaces=dict(
        edit=dict(decision="saved", added=edit_findings),
        scd=dict(recorded=True, added=watcher_findings(path, auto[0], messages)),
        check=dict(added=added), restore=dict(asked=False, healthy=True)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("attempt", type=Path, nargs="+", help="CASE-ID/attempt directory")
    args = parser.parse_args()
    catalogue = {i["id"]: i for i in incidents.load_all(str(Path(vm.REPO)/"eval"))}
    try:
        results = [replay(folder, catalogue[folder.parent.name]) for folder in args.attempt]
        if len({r["id"] for r in results}) != len(results):
            raise ValueError("duplicate incident")
        print(json.dumps(results, indent=2))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.exit(2, f"step 8 replay: {exc}\n")


if __name__ == "__main__":
    main()
