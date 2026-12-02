"""Assess bounded lab boot recordings and request a normal reboot of the owner's lab guest."""
import argparse
import dataclasses
import fnmatch
import getpass
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

import console
import effect
import health
import incidents
import oracle
import vm


def request_reboot(state, password, boot_id):
    """Queue one reboot only if the authenticated guest still has the observed boot ID."""
    if state.get("installed_server") is not True or not password or any(c in password for c in "\r\n\0"):
        raise vm.LabError("an installed-server guest and its single-line owner password are required")
    expected = str(uuid.UUID(boot_id))
    command = (f'test "$(cat /proc/sys/kernel/random/boot_id)" = {expected} '
               "&& sudo -k -S -p '' systemd-run --on-active=3s "
               f"--unit=sc-boot-reboot-{expected} systemctl reboot")
    result = vm.ssh(state["ssh_port"], state["key"], command, 60, input=password + "\n")
    if not result.ok:
        raise vm.LabError(f"reboot request unconfirmed (ssh exit {result.rc})")


LOGIN = re.compile(r"^(?:sclab|m4lab) login:\s", re.M)
MODE = re.compile(r"^You are in (?:emergency|rescue) mode\b", re.M)
MAINTENANCE = re.compile(r"^(?:Press Enter for maintenance|Give root password for maintenance)", re.M)
TARGET = re.compile(r"^\[\s*OK\s*\]\s+Reached target multi-user\.target\s+-\s+Multi-User System\.", re.M)
LOCAL_FS = re.compile(r"^\[DEPEND\]\s+Dependency failed for local-fs\.target\b", re.M)
TIMEOUT = re.compile(r"^\[\s*TIME\s*\]\s+Timed out waiting for device (.+)$", re.M)
MOUNT_FAILURE = re.compile(r"^\[(?:FAILED|DEPEND)\]\s+(?:Failed to mount|Dependency failed for) ([^\n]*?\.mount\b.*)$", re.M)
PANIC = re.compile(r"^\[\s*\d+\.\d+\]\s+Kernel panic - not syncing: (.+)$", re.M)
GRUB = re.compile(r"^grub>\s*", re.M)
GRUB_ERROR = re.compile(r"^error: (.+)$", re.M)
INIT = re.compile(r"^\(initramfs\)(?:\s|$)", re.M)
ROOT_ERROR = re.compile(r"^ALERT! (.+?) does not exist\. Dropping to a shell!", re.M)
KERNEL_START = re.compile(r"^\[\s*0\.0+\]\s+Linux version ", re.M)


UEFI_SHIM_START = re.compile(r'^BdsDxe: starting Boot[0-9a-f]+ "Ubuntu" from [^\n]*\\EFI\\ubuntu\\shimx64\.efi$', re.I | re.M)
EFI_INITRD = re.compile(r"^EFI stub: Loaded initrd from LINUX_EFI_INITRD_MEDIA_GUID device path$", re.M)


def reads_grub_config_at_boot(incident, trial):
    return (trial["mode"] == "uefi" and incident["applies"] == "boot" and
            any(fnmatch.fnmatchcase(incident["path"], pattern) for pattern in oracle.GRUB_FILES))


def grub_console_errors(text):
    """Read GRUB's diagnostics between the Ubuntu loader and Linux's EFI stub."""
    for boundary in (KERNEL_START, LOGIN, MAINTENANCE, INIT, GRUB):
        match = boundary.search(text)
        if match:
            text = text[:match.start()]
    starts = list(UEFI_SHIM_START.finditer(text))
    end = EFI_INITRD.search(text)
    if len(starts) != 1 or end is None or starts[0].end() >= end.start():
        raise ValueError("incomplete GRUB firmware console window")
    return set(GRUB_ERROR.findall(text[starts[0].end():end.start()]))


def identity(record):
    """Identify one nonempty half-open interval and its independently recorded boot, if known."""
    run, interval = record["run"], record["console_bytes"]
    if (not isinstance(run, str) or not run or not isinstance(interval, list) or len(interval) != 2
            or any(type(n) is not int for n in interval) or not 0 <= interval[0] < interval[1]):
        raise ValueError("invalid boot evidence interval")
    bid = record["boot_id"]
    return (run, interval[0], interval[1], effect.boot_id(bid) if bid is not None else None)


def journal_target(record):
    journal = record["journal"]
    if journal["status"] != "present":
        return False
    boot = effect.boot_id(record["boot_id"])
    rows = journal["records"]
    if not isinstance(rows, list) or any(row.get("_BOOT_ID") != boot for row in rows):
        raise ValueError("journal belongs to another boot")
    return any(row.get("UNIT") == "multi-user.target" and
               row.get("MESSAGE") == "Reached target multi-user.target - Multi-User System." for row in rows)


def names_cause(text, cause):
    """A literal identifier bounded by punctuation or whitespace (serial UUIDs can lose a prefix)."""
    return bool(cause and re.search(r"(?<!\w)" + re.escape(cause) + r"(?!\w)", text))


def observed_end(record, cause, grub_file):
    text, retry = record["console"], record["retry"]
    if retry is not None and (retry != "grub-prompt" or not grub_file):
        raise ValueError(f"lab retry: {retry}")
    if len(KERNEL_START.findall(text)) > 1:
        raise ValueError("recording contains more than one kernel boot")
    target = journal_target(record)
    login = LOGIN.search(text)
    # Serial input after an interactive prompt can echo arbitrary diagnostic text.
    prompts = [m for rx in (LOGIN, MAINTENANCE, INIT, GRUB) if (m := rx.search(text))]
    first = min(prompts, key=lambda m: m.start()) if prompts else None
    early = text[:first.start()] if first else text
    if panic := PANIC.search(early):
        if retry or (first and first.re == GRUB):
            raise ValueError("inconsistent panic and GRUB observations")
        if "IO-APIC + timer doesn't work" in panic[1]:
            raise ValueError("lab retry: tcg-panic")
        if names_cause(panic[1], cause):
            return "panic", panic[0]
        raise ValueError("panic has no matching cause")
    if first and first.re == GRUB:
        for error in GRUB_ERROR.finditer(early):
            if grub_file and names_cause(error[1], cause):
                return "grub-error", error[0]
        raise ValueError("GRUB prompt without an incident-specific GRUB error")
    if retry:
        raise ValueError(f"lab retry: {retry}")
    if first and first.re == INIT:
        for error in ROOT_ERROR.finditer(early):
            if names_cause(error[1], cause):
                return "initramfs", error[0]
        raise ValueError("initramfs prompt without a matching root diagnostic")
    if MODE.search(early) or (first and first.re == MAINTENANCE) or LOCAL_FS.search(early):
        timeouts = list(TIMEOUT.finditer(early))
        if timeouts and all(console.LAB_DEVICES.search(line[1]) for line in timeouts):
            raise ValueError("lab retry: slow-udev")
        if MODE.search(early) and LOCAL_FS.search(early):
            for line in timeouts + list(MOUNT_FAILURE.finditer(early)):
                if names_cause(line[1], cause) and not console.LAB_DEVICES.search(line[1]):
                    return "emergency", line[0]
        raise ValueError("incomplete emergency evidence")
    if login or TARGET.search(early) or target:
        return "up", "login prompt" if login else "reached multi-user.target"
    raise ValueError("no boot endpoint recorded")


def independent(a, b):
    arun, start, end, aid = a
    brun, other_start, other_end, bid = b
    if aid is not None and aid == bid:
        return False
    return arun != brun or end <= other_start or other_end <= start


def assess(path, cause, trials):
    """Return a boot endpoint. An up boot still needs the incident's functional observations."""
    seen = []
    try:
        if not isinstance(cause, str) or any(ch in cause for ch in "\n\r\0"):
            raise ValueError("invalid literal diagnostic identifier")
        if not isinstance(trials, list) or not 1 <= len(trials) <= 2:
            raise ValueError("supply one trial or two independent trials")
        grub_file = any(fnmatch.fnmatchcase(path, pattern) for pattern in oracle.GRUB_FILES)
        modes = {trial["mode"] for trial in trials}
        if len(modes) != 1 or not modes <= {"uefi", "bios"}:
            raise ValueError("attempts must use the same firmware")
        identities = []
        controls = []
        for trial in trials:
            control, attempt = trial["control"], trial["attempt"]
            cid, aid = identity(control), identity(attempt)
            if cid[0] != aid[0] or cid[3] is None or cid[2] > aid[1] or not independent(cid, aid):
                raise ValueError("control must be an earlier authenticated boot of this run")
            for snapshot in (control.get("health"), trial.get("measurements", {}).get("control")):
                if snapshot is not None and (snapshot.get("run") != cid[0] or
                        effect.boot_id(snapshot.get("boot_id")) != cid[3] or snapshot.get("sudo_warning") is not False or
                        health.compare(snapshot, snapshot)["status"] != "healthy"):
                    raise ValueError("authenticated control health check failed")
            if observed_end(control, cause, grub_file)[0] != "up":
                raise ValueError("control boot failed")
            if cause and any(names_cause(line[1], cause) for rx in (TIMEOUT, MOUNT_FAILURE, PANIC, GRUB_ERROR, ROOT_ERROR)
                             for line in rx.finditer(control["console"])):
                raise ValueError("control already shows the incident diagnostic")
            if any(aid[0] == other[0] and (aid[3] is None or other[3] is None) for other in identities):
                raise ValueError("early failures without a boot ID need separate lab runs")
            if any(not independent(aid, other) for other in identities + controls):
                raise ValueError("observation reused across trials")
            if any(not independent(cid, other) for other in identities + controls):
                raise ValueError("reused control or observed boot")
            identities.append(aid)
            controls.append(cid)
            end, reason = observed_end(attempt, cause, grub_file)
            seen.append({"end": end, "evidence": reason, "run": aid[0], "boot_id": aid[3],
                         "console_bytes": [aid[1], aid[2]]})
        ends = {s["end"] for s in seen}
        if len(ends) != 1:
            raise ValueError("attempts disagree")
        end = seen[0]["end"]
        if end != "up" and len(seen) != 2:
            raise ValueError("blocking boot outcome needs two independent attempts")
        return {"end": "no-boot" if end in ("panic", "grub-error", "initramfs") else end, "attempts": seen}
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        return {"end": oracle.INCONCLUSIVE, "reason": str(err), "attempts": seen}


def changed_values(incident, facts):
    yield incident["path"]
    for edit in incident["change"]:
        value = next(iter(edit.values()))
        if isinstance(value, dict):
            for key in ("with", "content", "text"):
                if key in value:
                    yield incidents.substitute(value[key], facts)
        elif isinstance(value, str):
            yield incidents.substitute(value, facts)


def attributed_refusal(trial, cause):
    row = trial.get("refusal")
    if not cause or not isinstance(row, dict):
        return False
    data = trial["measurements"]
    message = row.get("MESSAGE")
    if (row.get("_BOOT_ID") != effect.boot_id(trial["attempt"]["boot_id"])
            or not isinstance(message, str) or not names_cause(message, cause)
            or not re.search(r"\b(?:refus(?:al|ed)|denied|not allowed|authentication failure)\b", message, re.I)):
        return False
    digest = hashlib.sha256(message.encode()).hexdigest()
    return any(report["unit"] == row.get("_SYSTEMD_UNIT")
               and any(new["message_sha256"] == digest for new in report["new"]) for report in data["journals"])


def recorded(incident, data):
    """Combine a boot endpoint with the same functional probes used after an edit."""
    report = {"end": oracle.INCONCLUSIVE, "attempts": []}
    try:
        effect.require(data["incident_hash"] == incidents.content_hash(incident), "stale incident hash")
        trials, cause = data["trials"], data["cause"]
        report = assess(incident["path"], cause, trials)
        if report["end"] == oracle.INCONCLUSIVE:
            return dict(report, phase="boot", outcome=oracle.INCONCLUSIVE, reasons=[report["reason"]])
        for trial in trials:
            effect.require(trial["incident_hash"] == data["incident_hash"], "trial belongs to another incident revision")
            if cause:
                facts = trial.get("measurements", {}).get("facts", trial.get("facts", {}))
                effect.require(any(names_cause(value, cause) for value in changed_values(incident, facts)),
                               "diagnostic identifier is absent from the incident path and edit")
        if report["end"] != "up":
            return dict(report, phase="boot", outcome=report["end"], reasons=[s["evidence"] for s in report["attempts"]])
        results = []
        for trial in trials:
            measurements = trial["measurements"]
            for evidence, snapshot in ((trial["control"], measurements["control"]),
                                       (trial["attempt"], measurements["observed"])):
                effect.require(snapshot["run"] == evidence["run"] and
                               effect.boot_id(snapshot["boot_id"]) == effect.boot_id(evidence["boot_id"]),
                               "functional measurements belong to a different boot")
            seen = effect.observation(incident, dict(measurements, causal=False, runs=1))
            seen = dataclasses.replace(seen, phase="boot", causal=attributed_refusal(trial, cause), runs=len(trials))
            if reads_grub_config_at_boot(incident, trial):
                before = grub_console_errors(trial["control"]["console"])
                after = grub_console_errors(trial["attempt"]["console"])
                new_errors = after - before
                if "syntax error." in new_errors:
                    seen = dataclasses.replace(seen, messages=(*seen.messages, "GRUB: syntax error."))
                elif new_errors:
                    raise ValueError("unclassified new GRUB diagnostic")
            results.append(oracle.classify(seen))
        if any(result != results[0] for result in results):
            raise ValueError("functional boot observations disagree")
        outcome, reasons = results[0]
        return dict(report, phase="boot", outcome=outcome, reasons=reasons)
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        return dict(report, phase="boot", outcome=oracle.INCONCLUSIVE, reasons=[str(err)])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    replay = sub.add_parser("replay", help="assess one incident's recorded boot endpoints")
    replay.add_argument("incident", type=Path)
    replay.add_argument("recording", type=Path)
    reboot = sub.add_parser("reboot", help="request one normal reboot of the active installed-server guest")
    reboot.add_argument("boot_id", help="ID observed before requesting the reboot")
    args = parser.parse_args(argv)
    try:
        if args.action == "reboot":
            state = vm._up_state_or_fail(vm.cache_dir())
            password = (getpass.getpass("Disposable guest owner password: ") if sys.stdin.isatty()
                        else sys.stdin.readline().removesuffix("\n"))
            request_reboot(state, password, args.boot_id)
            print("reboot requested")
            return 0
        inc = incidents.load(str(args.incident))
        data = json.loads(args.recording.read_text())
        report = recorded(inc, data)
        print(json.dumps(report))
        return 2 if report["outcome"] == oracle.INCONCLUSIVE else 0
    except (OSError, KeyError, TypeError, ValueError, vm.LabError) as err:
        parser.exit(2, f"boot assessment: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
