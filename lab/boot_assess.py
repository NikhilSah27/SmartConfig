"""Assess bounded lab boot recordings and request a normal reboot of the owner's lab guest."""
import argparse
import configparser
import dataclasses
import fnmatch
import getpass
import hashlib
import ipaddress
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
ROOT_ERROR = re.compile(r"^ALERT! +(.+?) does not exist\. +Dropping to a shell!", re.M)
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


def changes_default_target_link(incident):
    return (incident["path"] == "/etc/systemd/system/default.target" and incident["applies"] == "boot"
            and incidents.change_kind(incident["change"]) == "symlink")


PID1_START = re.compile(r"^\[ *([0-9]+\.[0-9]+)\] systemd\[1\]: systemd \S+ running in system mode\b", re.M)
PID1_DEFAULT = re.compile(r"^\[ *([0-9]+\.[0-9]+)\] systemd\[1\]: "
                          r"((?:default\.target points to |Queued start job for default target ).*)$", re.M)
DEFAULT_QUEUED = re.compile(r"Queued start job for default target ([-a-zA-Z0-9:_.@\\]+\.target)\.")
DEFAULT_INVALID = re.compile(r'default\.target points to "([^"/]+)" which is not a valid unit name: Invalid cross-device link')


def ssh_duplicate_start_at_boot(text):
    for boundary in (LOGIN, TARGET, MAINTENANCE, INIT, GRUB):
        match = boundary.search(text)
        if match:
            text = text[:match.start()]
    start = PID1_START.search(text)
    if not start:
        raise ValueError("missing systemd startup before the SSH unit check")
    diagnostic = r"^\[ *[0-9]+\.[0-9]+\] systemd\[1\]: " + re.escape(effect.SSHD_DUPLICATE_START) + "$"
    return bool(re.search(diagnostic, text[start.end():], re.M))


def pid1_default_target(text):
    """Read the system manager's original startup decision before reaching userspace login."""
    for boundary in (LOGIN, TARGET, MAINTENANCE, INIT, GRUB):
        match = boundary.search(text)
        if match:
            text = text[:match.start()]
    kernels = list(KERNEL_START.finditer(text))
    starts = list(PID1_START.finditer(text))
    lines = list(PID1_DEFAULT.finditer(text))
    if (len(kernels) != 1 or len(starts) != 1 or not 1 <= len(lines) <= 2
            or not kernels[0].end() < starts[0].start() < lines[0].start()):
        raise ValueError("incomplete systemd default target startup window")
    times = [float(m[1]) for m in [starts[0], *lines]]
    queued = DEFAULT_QUEUED.fullmatch(lines[-1][2])
    if not queued or times != sorted(times):
        raise ValueError("ambiguous systemd default target decision")
    if len(lines) == 1:
        return None, queued[1]
    rejection = DEFAULT_INVALID.fullmatch(lines[0][2])
    if not rejection:
        raise ValueError("unrecognized systemd default target diagnostic")
    return rejection[1], queued[1]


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


def grub_firmware_window(record, *, booted):
    """Read GRUB output from one Ubuntu firmware launch, before any Linux output."""
    text = record["console"]
    starts = list(UEFI_SHIM_START.finditer(text))
    kernels = list(KERNEL_START.finditer(text))
    stubs = list(EFI_INITRD.finditer(text))
    if (len(starts) != 1 or len(kernels) != int(booted) or len(stubs) != int(booted)
            or record["retry"] is not None or GRUB.search(text) or INIT.search(text) or MAINTENANCE.search(text)):
        raise ValueError("ambiguous GRUB timeout recording")
    if booted:
        if not starts[0].end() < stubs[0].start() < kernels[0].start() or not LOGIN.search(text, kernels[0].end()):
            raise ValueError("missing unattended Linux boot after GRUB")
        return text[starts[0].end():stubs[0].start()]
    if record["boot_id"] is not None or LOGIN.search(text) or TARGET.search(text) or journal_target(record):
        raise ValueError("inconsistent GRUB menu endpoint")
    return text[starts[0].end():]


def grub_timeout_endpoint(incident, trial, cause):
    """Corroborate an unattended menu with a separate paired timeout measurement."""
    if (incident is None or incident["path"] != "/boot/grub/grub.cfg" or incident["applies"] != "boot"
            or trial["mode"] != "uefi" or cause != "grub.cfg"):
        raise ValueError("missing matching boot-time grub.cfg edit")
    proof = trial["grub_timeout"]
    original = proof["original"]
    edit = incidents.plan_change(incident["change"], original.encode(), {})
    boundary = "  fi\nfi\n### END /etc/grub.d/00_header ###"
    if (edit.kind != "content" or edit.content != proof["edited"].encode() or original.count(boundary) != 1
            or proof["edited"] != original.replace(boundary, boundary[5:])):
        raise ValueError("GRUB timeout evidence belongs to a different edit")
    probes = proof["recordings"]
    control, edited, timed = (probes[k] for k in ("control", "edited", "short-timeout"))
    cid, eid, tid = map(identity, (control, edited, timed))
    if (not cid[0] == eid[0] == tid[0] or not cid[2] <= eid[1] < eid[2] <= tid[1] or not cid[3] or not tid[3]
            or cid[3] == tid[3] or not edited["from_boot"] == timed["from_boot"] == control["boot_id"]):
        raise ValueError("inconsistent paired GRUB probe boots")
    for r in (control, timed):
        h = r["health"]
        if (h["run"] != r["run"] or h["boot_id"] != r["boot_id"] or h["failed_units"] or h["sudo_warning"] is not False
                or health.compare(h, h)["status"] != "healthy"):
            raise ValueError("incomplete GRUB timeout probe health")

    primary = grub_firmware_window(trial["attempt"], booted=False)
    baseline = grub_firmware_window(control, booted=True)
    observed = grub_firmware_window(edited, booted=False)
    restored = grub_firmware_window(timed, booted=True)
    normal = "SC-GRUB-TIMER timeout=[0] style=[hidden] default=[0]"
    missing = "SC-GRUB-TIMER timeout=[] style=[] default=[0]"
    three = "SC-GRUB-TEST timeout=[3]"
    for text, expected in ((primary, []), (baseline, [normal]), (observed, [missing]), (restored, [missing, three])):
        markers = [line.strip() for line in text.splitlines() if "SC-GRUB-" in line]
        if markers != expected:
            raise ValueError("GRUB timeout probe disagrees with its control or intervention")
    if GRUB_ERROR.search(grub_firmware_window(trial["control"], booted=True)) or GRUB_ERROR.search(baseline):
        raise ValueError("unchanged firmware already had a GRUB diagnostic")
    reference = None
    for text, marker in ((primary, None), (observed, missing), (restored, three)):
        header = console.HEADER.search(text)
        if header is None or "syntax error." not in GRUB_ERROR.findall(text[:header.start()]):
            raise ValueError("missing GRUB parser error before the menu")
        if marker and text.index(marker) > header.start():
            raise ValueError("timeout was sampled after the menu opened")
        menu = console.parse_menu(text)
        if menu is None or menu.selected is None or menu.entries[menu.selected] != "Ubuntu" or menu.grub_prompt:
            raise ValueError("missing selected Ubuntu menu entry")
        layout = (menu.version, menu.entries, menu.selected)
        if reference is not None and layout != reference:
            raise ValueError("different GRUB menu in timeout probe")
        reference = layout
        if marker == three:
            if menu.countdown != 3:
                raise ValueError("missing restored GRUB countdown")
        elif menu.countdown is not None or menu.gone:
            raise ValueError("GRUB menu continued or had a countdown")
    return "grub-error", "grub.cfg syntax error left the Ubuntu menu without a boot timeout"


def assess(path, cause, trials, *, incident=None):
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
        if any("grub_timeout" in t for t in trials):
            runs = [t["grub_timeout"]["recordings"]["control"]["run"] for t in trials]
            if len(runs) != len(set(runs)) or set(runs).intersection(t["control"]["run"] for t in trials):
                raise ValueError("GRUB timeout corroboration needs independent runs")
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
            if "grub_timeout" in trial:
                end, reason = grub_timeout_endpoint(incident, trial, cause)
            else:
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


def missing_key_refusal(trial, cause):
    """Match sshd's missing key file and its ensuing public-key decision for this owner."""
    lookup, denied = trial["refusal"], trial["key_refusal"]
    data = trial["measurements"]
    owner = data["facts"].get("admin")
    if not isinstance(denied, dict) or not isinstance(owner, str) or not owner:
        return False
    expected = {"_BOOT_ID": effect.boot_id(trial["attempt"]["boot_id"]),
                "_EXE": "/usr/sbin/sshd", "_SYSTEMD_UNIT": "ssh.service"}
    if any(row.get(k) != v for row in (lookup, denied) for k, v in expected.items()):
        return False
    for field, pattern in (("_PID", r"[1-9][0-9]*"), ("_SYSTEMD_INVOCATION_ID", r"[0-9a-f]{32}")):
        value = lookup.get(field)
        if not isinstance(value, str) or not re.fullmatch(pattern, value) or value != denied.get(field):
            return False
    stamps = [row.get("__MONOTONIC_TIMESTAMP") for row in (lookup, denied)]
    if not all(isinstance(t, str) and re.fullmatch(r"[0-9]{1,20}", t) for t in stamps):
        return False
    if not 0 < int(stamps[1]) - int(stamps[0]) <= 1_000_000:
        return False
    home = "/" + cause.lstrip("/")
    message = f"debug1: Could not open user '{owner}' authorized keys '{home}/.ssh/authorized_keys': No such file or directory"
    observed = data["observed"]
    if (lookup.get("MESSAGE") != message or not isinstance(denied.get("MESSAGE"), str)
            or not denied["MESSAGE"].startswith(f"Failed publickey for {owner} from ")
            or observed["ssh"] != "refused" or observed["sudo"] != "ok"
            or not all(data[field] is True for field in ("console", "admin", "network"))):
        return False
    hashes = {hashlib.sha256(row["MESSAGE"].encode()).hexdigest() for row in (lookup, denied)}
    return any(report["unit"] == "ssh.service" and hashes <= {entry["message_sha256"] for entry in report["new"]}
               for report in data["journals"])


def sudo_group_refusal(incident, trial, cause):
    """Verify an authenticated sudo denial against the catalogue edit and group lookups."""
    data = trial["measurements"]
    owner = data["facts"]["admin"]
    observed = data["observed"]
    if (incident["path"] != "/etc/group" or cause != "sudo" or observed["sudo"] != "failed"
            or observed["ssh"] != "connected" or not all(data[k] is True for k in ("console", "network", "admin"))):
        return False
    before, after = (trial["sudo_group"][key] for key in ("control", "attempt"))
    for side, sample in (("control", before), ("attempt", after)):
        if sample["boot"] != trial[side]["boot_id"] or any(sample[k]["rc"] != 0 for k in ("admin", "groups", "group")):
            return False
    uid = before["admin"]["out"]
    if not re.fullmatch(r"[1-9][0-9]*", uid) or after["admin"]["out"] != uid:
        return False
    members = before["group"]["out"].split(":")
    if len(members) != 4 or members[0] != cause or owner not in members[3].split(","):
        return False
    removed = [name for name in members[3].split(",") if name != owner]
    expected = ":".join([*members[:3], ",".join(removed)])
    edit = incidents.plan_change(incident["change"], (before["group"]["out"] + "\n").encode(), data["facts"])
    if after["group"]["out"] != expected or edit.content != (expected + "\n").encode():
        return False
    groups = set(before["groups"]["out"].split())
    if cause not in groups or set(after["groups"]["out"].split()) != groups - {cause}:
        return False
    if (before["root_id"] != dict(rc=0, out="0", err="")
            or after["root_id"] != dict(rc=1, out="", err=f"{owner} is not in the sudoers file.")):
        return False
    row = trial["refusal"]
    message = row["MESSAGE"].strip()
    stamp = row["__MONOTONIC_TIMESTAMP"]
    return (row["_BOOT_ID"] == effect.boot_id(after["boot"]) and row["_EXE"] == "/usr/bin/sudo"
            and row["_AUDIT_LOGINUID"] == uid and re.fullmatch(r"session-[0-9]+\.scope", row["_SYSTEMD_UNIT"]) is not None
            and re.fullmatch(r"[0-9]{1,20}", stamp) is not None and after["start"] <= int(stamp) <= after["stop"]
            and re.fullmatch(re.escape(owner) + r" : user NOT in sudoers ; TTY=ttyS0 ; PWD=[^;\n]+ ; USER=root ; COMMAND=/usr/bin/id -u",
                             message) is not None)


def netplan_rejected_line(path, original, edited, message):
    """Match Netplan's marked line to the bytes introduced by the catalogue edit."""
    match = re.fullmatch(r"Command failed: " + re.escape(path)
                         + r":([1-9][0-9]*):([1-9][0-9]*): ([^\n]+)\n([^\n]+)\n( *)\^", message)
    if not match:
        return False
    number, column, reason, line, marker = match.groups()
    lines = edited.decode().splitlines()
    index = int(number) - 1
    if (index >= len(lines) or lines[index] != line or line in original.decode().splitlines()
            or len(marker) + 1 != int(column)):
        return False
    if reason == "Invalid YAML: tabs are not allowed for indent:":
        return not marker and line.startswith("\t")
    key = re.fullmatch(r"Error in network definition: unknown key '([A-Za-z][A-Za-z0-9_-]*)'", reason)
    return bool(key and line.startswith(marker + key[1] + ":"))


def netplan_lost_ipv4_backend(before, after):
    if after["backend"] == []:
        return after.get("network_config") is None
    # The console probe reads this specific generated networkd file.
    name = "10-netplan-enp0s1.network"
    if after["backend"] != [name] or name not in before["backend"]:
        return False
    configs = []
    for sample in (before, after):
        text = sample.get("network_config")
        if not isinstance(text, str):
            return False
        config = configparser.ConfigParser(interpolation=None, delimiters=("=",))
        config.optionxform = str
        try:
            config.read_string(text)
        except configparser.Error:
            return False
        if config.defaults() or not {"Match", "Network"} <= set(config.sections()):
            return False
        configs.append(config)
    control, observed = configs
    mac = control["Match"].get("PermanentMACAddress", "")
    return (bool(re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", mac))
            and control["Network"].get("DHCP") in ("yes", "ipv4")
            and set(observed.sections()) == {"Match", "Network"}
            and dict(observed["Match"]) == {"PermanentMACAddress": mac}
            and dict(observed["Network"]) == {"LinkLocalAddressing": "ipv6"})


def netplan_parse_outage(incident, trial, cause):
    """Attribute an IPv4 outage using a working control and a post-boot serial login."""
    data = trial["measurements"]
    if cause != incident["path"]:
        return False
    before, after = (trial["netplan_samples"][side] for side in ("control", "attempt"))
    edit = effect.netplan_outage_edit(incident, data, before, after)
    return bool(edit and after["model"]["rc"] == 1 and netplan_lost_ipv4_backend(before, after)
                and netplan_rejected_line(cause, *edit, after["model"]["err"]))


def unreachable_gateway(incident, trial, cause):
    """Check a local SSH session's route evidence for the edited IPv4 default gateway."""
    data, probe = trial["measurements"], trial["gateway_probe"]
    if (incident["applies"] != "netplan" or not cause or probe["boot"] != trial["attempt"]["boot_id"]
            or data["network"] or data["observed"]["ssh"] != "connected" or data["observed"]["sudo"] != "ok"
            or not data["console"] or not data["admin"]):
        return False
    gateway = ipaddress.IPv4Address(cause)
    route = r"(?m)^ *- to: default\n +via: " + re.escape(str(gateway)) + r"$"
    if not any(re.search(route, v) for v in changed_values(incident, data["facts"])):
        return False
    if len(probe["outside"]["argv"]) != 5:
        return False
    target = ipaddress.IPv4Address(probe["outside"]["argv"][-1])
    if not any(p.get("run") == f"ip route get {target}" and p.get("exit") == 0 and result["rc"] == 2 and not result["out"]
               for p, result in zip(incident["expect"], data["expect"], strict=True)):
        return False
    error = "RTNETLINK answers: Network is unreachable"
    for key, address in (("gateway", gateway), ("outside", target)):
        if probe[key] != dict(argv=["ip", "-4", "route", "get", str(address)], rc=2, out="", err=error):
            return False
    if target == gateway or probe["default"] != dict(argv=["ip", "-j", "-4", "route", "show", "default"],
                                                     rc=0, out="[]", err=""):
        return False
    addr, local = probe["address"], probe["local"]
    iface, = json.loads(addr["out"])
    if (addr["argv"] != ["ip", "-j", "-4", "address", "show", "dev", iface["ifname"]] or addr["rc"] != 0
            or local["argv"][:4] != ["ip", "-4", "route", "get"] or len(local["argv"]) != 5 or local["rc"] != 0):
        return False
    peer = ipaddress.IPv4Address(local["argv"][-1])
    on_link = False
    for a in iface["addr_info"]:
        if a["family"] == "inet":
            subnet = ipaddress.IPv4Interface(f"{a['local']}/{a['prefixlen']}").network
            if gateway in subnet or target in subnet:
                return False
            if peer in subnet and local["out"].split()[:5] == [str(peer), "dev", iface["ifname"], "src", a["local"]]:
                on_link = True
    fingerprint = hashlib.sha256(error.encode()).hexdigest()
    return on_link and any(r["unit"] == "sc-step7-route-check.service"
                           and any(e["message_sha256"] == fingerprint for e in r["new"]) for r in data["journals"])


def attributed_refusal(trial, cause):
    row = trial.get("refusal")
    if not cause or not isinstance(row, dict):
        return False
    if "key_refusal" in trial:
        return missing_key_refusal(trial, cause)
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
        report = assess(incident["path"], cause, trials, incident=incident)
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
            parse_outage = "netplan_samples" in trial and netplan_parse_outage(incident, trial, cause)
            seen = effect.observation(incident, dict(measurements, causal=False, runs=1),
                                      network_loss_verified=parse_outage)
            if "netplan_samples" in trial:
                causal = parse_outage
            elif "getty_mask" in measurements:
                causal = (seen.causal and cause == incident["path"] and LOGIN.search(trial["control"]["console"]) is not None
                          and TARGET.search(trial["attempt"]["console"]) is not None and not LOGIN.search(trial["attempt"]["console"]))
            elif "sshd_unit" in measurements:
                causal = (seen.causal and cause == incident["path"]
                          and not ssh_duplicate_start_at_boot(trial["control"]["console"])
                          and ssh_duplicate_start_at_boot(trial["attempt"]["console"]))
            elif any(k in measurements for k in ("netplan_samples", "sudoers_policy", "nologin", "nss_group", "nss_passwd", "pam_auth", *effect.SSHD_EVIDENCE)):
                causal = seen.causal and cause == incident["path"]
            elif "gateway_probe" in trial:
                causal = unreachable_gateway(incident, trial, cause)
            elif "sudo_group" in trial:
                causal = sudo_group_refusal(incident, trial, cause)
            else:
                causal = attributed_refusal(trial, cause)
            seen = dataclasses.replace(seen, phase="boot", causal=causal, runs=len(trials))
            if reads_grub_config_at_boot(incident, trial):
                before = grub_console_errors(trial["control"]["console"])
                after = grub_console_errors(trial["attempt"]["console"])
                new_errors = after - before
                if "syntax error." in new_errors:
                    seen = dataclasses.replace(seen, messages=(*seen.messages, "GRUB: syntax error."))
                elif new_errors:
                    raise ValueError("unclassified new GRUB diagnostic")
            if changes_default_target_link(incident):
                original_rejection, _ = pid1_default_target(trial["control"]["console"])
                rejected, queued = pid1_default_target(trial["attempt"]["console"])
                requested = incidents.plan_change(incident["change"], None, measurements["facts"]).target
                requested = Path(requested).name
                if original_rejection:
                    raise ValueError(f"unchanged control rejected default.target link {original_rejection}")
                if rejected is None:
                    if queued != requested:
                        raise ValueError(f"systemd queued {queued} without recording why it skipped {requested}")
                else:
                    if rejected != requested:
                        raise ValueError(f"systemd rejected {rejected} instead of the edited link {requested}")
                    if queued == requested:
                        raise ValueError(f"systemd also queued the rejected default target {rejected}")
                    message = f"systemd[1]: default.target rejected {rejected} and queued {queued}"
                    seen = dataclasses.replace(seen, messages=(*seen.messages, message))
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
