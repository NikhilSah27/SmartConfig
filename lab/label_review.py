"""Review a recorded catalogue and preserve its evidence before publishing the Step 7 labels."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import boot_assess
import consumer_journal
import effect
import health
import incidents
import oracle
import vm

MINIMUMS = incidents.BREAKING_MINIMUMS
ARCHIVE_NAME = re.compile(r"eval-(\d{8}T\d{6}Z)-([0-9a-f]{24})")


def evidence_file(root, name):
    if not isinstance(name, str) or not name or any(p in ("", ".", "..") for p in name.split("/")):
        raise ValueError("expected a relative evidence filename")
    path = root / name
    if path.resolve() != path or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"missing, empty or linked evidence file: {name}")
    return path


def check_journals(data, evidence):
    for key, fields in (("getty_mask", ("health", "unit", "serial")), ("nologin", ("sample", "owner")),
                        ("nss_group", ("sample", "owner")), ("nss_passwd", ("sample", "owner")), ("pam_auth", ("sample", "owner"))):
        if key in data:
            for side in ("control", "attempt"):
                for field in fields:
                    path = evidence(data[key + "_files"][side][field])
                    if json.loads(path.read_bytes()) != data[key][side][field]:
                        raise ValueError(f"{key} evidence disagrees with its {field} probe")
    for key, kind in (("nss_group", "NSS"), ("nss_passwd", "NSS"), ("pam_auth", "PAM")):
        if key in data:
            original = evidence(data[key + "_files"]["control"]["config"]).read_bytes()
            if original != data[key]["control"]["sample"]["config"].encode():
                raise ValueError(f"{kind} control differs from the guest configuration")
    for key in ("nss_passwd", "pam_auth"):
        if key in data:
            raw = evidence(data[key + "_files"]["attempt"]["denial"]).read_bytes()
            if not re.fullmatch(rb"Login incorrect(?:\r*\n)+sclab login:", raw):
                raise ValueError("missing serial refusal and next login prompt")
    for key, refusal in (("nss_group", "nss_group_refusal"), ("pam_auth", "pam_refusal")):
        if key in data:
            report, = [r for r in data["journals"] if r["unit"] == "/usr/bin/sudo"]
            with evidence(report["observed_file"]).open() as stream:
                if not any(row == data[refusal] for row in map(json.loads, stream)):
                    raise ValueError("missing native sudo refusal for " + key)
    if "nologin" in data:
        serial = data["nologin"]["attempt"]["owner"]["serial"]
        raw = evidence(data["nologin_files"]["attempt"]["console_denial"]).read_bytes()
        pattern = re.escape(serial["message"].encode()) + rb"(?:\r*\n)+Login incorrect(?:\r*\n)+sclab login: "
        if not re.fullmatch(pattern, raw):
            raise ValueError("missing maintenance notice or serial refusal before the next login prompt")
        report, = [r for r in data["journals"] if r["unit"] == "ssh.service"]
        with evidence(report["observed_file"]).open() as stream:
            if not any(row == data["nologin_refusal"] for row in map(json.loads, stream)):
                raise ValueError("missing native SSH account refusal for the maintenance marker")
    if "netplan_samples" in data:
        check_netplan_samples(data, evidence, measurements=data)
    if any(k in data for k in effect.SSHD_EVIDENCE):
        check_ssh_evidence(data, evidence)
    if "sudoers_policy" in data:
        check_sudoers_policy(data, evidence)
    for report in data["journals"]:
        include = re.compile(report["include_message"]) if report.get("include_message") else None
        manager_completion = report.get("manager_completion", False)
        if type(manager_completion) is not bool:
            raise ValueError("invalid journal coverage option")
        before_file = evidence(report.get("control_file", "control.jsonl"))
        after_file = evidence(report.get("observed_file", "observed.jsonl"))
        with before_file.open() as stream:
            before, before_times = consumer_journal.read_export(
                stream, report["control_boot"], report["unit"], include, manager_completion=manager_completion)
        with after_file.open() as stream:
            after, after_times = consumer_journal.read_export(
                stream, report["observed_boot"], report["unit"], include, manager_completion=manager_completion)
        diff = consumer_journal.compare(before, after)
        if diff["status"] != "compared" or diff["new"] != report["new"]:
            raise ValueError("consumer journal comparison disagrees with the cited records")
        if effect.boot_id(report["control_boot"]) == effect.boot_id(report["observed_boot"]):
            if not before_times or not after_times or before_times[1] >= after_times[0]:
                raise ValueError("same-boot journal windows overlap or lack timestamps")


def check_sudoers_policy(data, evidence):
    policy = data["sudoers_policy"]
    if policy["original"].encode() != evidence("sudoers.control").read_bytes():
        raise ValueError("sudoers control disagrees with the cited policy")
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    for side, phase in (("control", "control"), ("attempt", "effect" if same_boot else "boot")):
        for field in ("file", "owner"):
            if policy[side][field] != json.loads(evidence(f"{phase}-{field}.json").read_bytes()):
                raise ValueError("sudoers measurement disagrees with its guest file or owner probe")
    report, = [r for r in data["journals"] if r["unit"] == "sc-step7-policy-probe.service"]
    def messages_from(field, default):
        with evidence(report.get(field, default)).open() as stream:
            return {row["MESSAGE"] for row in map(json.loads, stream) if row.get("_SYSTEMD_UNIT") == report["unit"]}

    control_messages = messages_from("control_file", "control.jsonl")
    owner, host = data["facts"]["admin"], data["facts"]["hostname"]
    granted = f"User {owner} may run the following commands on {host}:"
    parsed = {"/etc/sudoers: parsed OK", "parse-exit=0"}
    if not parsed | {granted} <= control_messages:
        raise ValueError("the control is missing the parsed policy or the owner's sudo listing")
    if "parsed" in policy["attempt"] or "parsed" in policy["control"]:
        observed_messages = messages_from("observed_file", "observed.jsonl")
        denied = f"User {owner} is not allowed to run sudo on {host}."
        for side, messages, decision, opposite in (("control", control_messages, granted, denied),
                                                   ("attempt", observed_messages, denied, granted)):
            groups = " ".join(policy[side]["owner"]["groups"])
            if (policy[side]["parsed"] is not True or not parsed | {groups, decision} <= messages or opposite in messages
                    or any(m.startswith("parse-exit=") and m != "parse-exit=0" for m in messages)):
                raise ValueError("sudoers parser, group membership or policy decision disagrees with its journal")


def check_key_refusal(trial, evidence):
    """Verify the lookup and the next authentication decision in sshd's raw journal."""
    reports = [r for r in trial["measurements"]["journals"] if r["unit"] == "ssh.service"]
    if len(reports) != 1:
        raise ValueError("expected one observed SSH journal")
    lookup, denied = trial["refusal"], trial["key_refusal"]
    waiting = False
    with evidence(reports[0].get("observed_file", "observed.jsonl")).open() as stream:
        for line in stream:
            row = json.loads(line)
            if row == lookup:
                waiting = True
            elif waiting and row.get("_PID") == lookup["_PID"] and row.get("_SYSTEMD_UNIT") == "ssh.service":
                if row == denied:
                    return
                if str(row.get("MESSAGE", "")).startswith(("Accepted ", "Failed ", "Connection closed", "Disconnected ")):
                    break
    raise ValueError("SSH refusal pair disagrees with the original journal")


def check_serial_samples(samples, files, prefix, evidence):
    for side in ("control", "attempt"):
        raw = evidence(files[side]).read_bytes().rstrip(b"\r\n")
        if not raw.startswith(prefix) or json.loads(base64.b64decode(raw[len(prefix):], validate=True)) != samples[side]:
            raise ValueError("observation disagrees with its serial sample")


def check_socket_starts(report, evidence):
    for side in ("control", "observed"):
        boot = effect.boot_id(report[side + "_boot"])
        with evidence(report[side + "_file"]).open() as stream:
            if not any(row.get("_BOOT_ID") == boot and consumer_journal.manager_finished(row, "ssh.socket")
                       for row in map(json.loads, stream)):
                raise ValueError("missing successful ssh.socket start in the " + side + " journal")


def check_ssh_evidence(data, evidence):
    key, = [k for k in effect.SSHD_EVIDENCE if k in data]
    proof, files = data[key], data[key + "_files"]
    if key in ("sshd_config", "sshd_listener") and data["sshd_original"].encode() != evidence(files["original"]).read_bytes():
        raise ValueError("main SSH configuration disagrees with its recorded original")
    for field, prefix in (("sample", b"SC-RESULT="), ("post", b"SC-POST=")):
        check_serial_samples({k: v[field] for k, v in proof.items()}, {side: files[side][field] for side in ("control", "attempt")},
                             prefix, evidence)
    for side in ("control", "attempt"):
        owner = json.loads(evidence(files[side]["owner"]).read_bytes())
        owner.pop("console_seconds")
        if owner != dict(proof[side]["sample"], ssh=proof[side]["ssh"]):
            raise ValueError("SSH connection result disagrees with the cited owner probe")
    if key == "sshd_unit":
        report, = [r for r in data["journals"] if r["unit"] == "init.scope"]
        same_boot = effect.boot_id(report["control_boot"]) == effect.boot_id(report["observed_boot"])
        unit, message = ("ssh.service", effect.SSHD_DUPLICATE_START) if same_boot else ("ssh.socket", effect.SSH_SOCKET_UNLOADED)
        with evidence(report["observed_file"]).open() as stream:
            if not any(row.get("_PID") == "1" and row.get("_COMM") == "systemd" and row.get("_SYSTEMD_UNIT") == "init.scope"
                       and row.get("_BOOT_ID") == effect.boot_id(report["observed_boot"])
                       and row.get("UNIT") == unit and row.get("MESSAGE") == message for row in map(json.loads, stream)):
                raise ValueError("missing SSH unit diagnostic in the PID 1 journal")
        return
    if key == "sshd_flag":
        report, = [r for r in data["journals"] if r["unit"] == "init.scope"]
        skip = data["sshd_flag_skip"]
        with evidence(report["observed_file"]).open() as stream:
            if not any(row == skip for row in map(json.loads, stream)):
                raise ValueError("SSH condition skip disagrees with the original journal")
        with evidence(report["control_file"]).open() as stream:
            if not any(consumer_journal.manager_finished(row, skip["UNIT"]) for row in map(json.loads, stream)):
                raise ValueError("missing SSH unit start in the control journal")
        return
    if key == "sshd_listener":
        report, = [r for r in data["journals"] if r["unit"] == "ssh.socket"]
        check_socket_starts(report, evidence)
        return
    report, = [r for r in data["journals"] if r["unit"] == "ssh.service"]
    errors = proof["attempt"]["post"]["parser"]["err"].splitlines()
    single_fatal = (key == "sshd_config" and len(errors) == 1
                    and (effect.sshd_unsupported_value(errors[0]) or effect.sshd_match_scope_error(errors[0])))
    if not single_fatal and len(errors) != 2:
        raise ValueError("expected an SSH parser diagnostic for the edited configuration")
    processes = set()
    with evidence(report["observed_file"]).open() as stream:
        for row in map(json.loads, stream):
            if (row.get("_COMM") != "sshd" or row.get("_SYSTEMD_UNIT") != "ssh.service"
                    or row.get("_BOOT_ID") != effect.boot_id(report["observed_boot"])):
                continue
            pid, invocation = row.get("_PID", ""), row.get("_SYSTEMD_INVOCATION_ID", "")
            if not re.fullmatch(r"[1-9][0-9]*", pid) or not re.fullmatch(r"[0-9a-f]{32}", invocation):
                continue
            if row["MESSAGE"] == errors[0]:
                if single_fatal:
                    return
                processes.add((pid, invocation))
            elif len(errors) == 2 and row["MESSAGE"] == errors[1] and (pid, invocation) in processes:
                return
    raise ValueError("the SSH service journal does not corroborate the daemon parser failure")


def check_netplan_samples(trial, evidence, *, measurements=None):
    if measurements is None:
        measurements = trial["measurements"]
    samples = trial["netplan_samples"]
    check_serial_samples(samples, trial["netplan_serial_files"], b"SC-RESULT=", evidence)
    for side, health_side in (("control", "control"), ("attempt", "observed")):
        owner = json.loads(evidence(trial["netplan_owner_files"][side]).read_bytes())
        if samples[side] != {k: v for k, v in owner.items() if k not in ("ssh", "console_seconds")}:
            raise ValueError("host SSH observation does not match the console sample")
        result = owner["ssh"]
        if result["rc"] == 0 and result["out"].splitlines() == [samples[side]["owner"]["out"], samples[side]["boot"]]:
            status = "connected"
        elif result["rc"] in (124, 255) and not result["out"] and (result["err"] or result["timeout"]):
            status = "unavailable"
        else:
            raise ValueError("incomplete guest SSH result")
        if status != measurements[health_side]["ssh"]:
            raise ValueError("recorded SSH status disagrees with the host probe")


def check_sudo_group(trial, evidence):
    """Confirm group and command results in the serial samples and sudo's original journal row."""
    check_serial_samples(trial["sudo_group"], trial["sudo_group_files"], b"SC-SAMPLE=", evidence)
    observed_files = {r.get("observed_file", "observed.jsonl") for r in trial["measurements"]["journals"]}
    for name in observed_files:
        with evidence(name).open() as stream:
            if any(json.loads(line) == trial["refusal"] for line in stream):
                return
    raise ValueError("sudo group refusal is missing from the observed boot journal")


def check_gateway_probe(trial, evidence):
    probe = trial["gateway_probe"]
    if json.loads(evidence(trial.get("gateway_probe_file", "gateway-probe.json")).read_bytes()) != probe:
        raise ValueError("gateway probe disagrees with the authenticated guest observation")
    reports = [r for r in trial["measurements"]["journals"] if r["unit"] == "sc-step7-route-check.service"]
    if len(reports) != 1:
        raise ValueError("expected one route lookup journal comparison")
    report = reports[0]
    def messages(side):
        with evidence(report[side + "_file"]).open() as f:
            return [row["MESSAGE"] for row in map(json.loads, f) if row.get("_SYSTEMD_UNIT") == report["unit"]]
    before, after = messages("control"), messages("observed")
    target = probe["outside"]["argv"][-1]
    if (not before or not before[0].startswith(target + " via ") or before[-1] != "route-exit=0"
            or after != [probe["outside"]["err"], "route-exit=2"]):
        raise ValueError("route lookup did not change from a working control to a kernel refusal")


def check_raw_console(record, path):
    raw = path.read_bytes()
    start, stop = record["console_bytes"]
    if stop - start != len(raw) or record["console"] != vm.plain_text(raw):
        raise ValueError("boot transcript disagrees with its raw serial recording")
    return hashlib.sha256(raw).digest()


def grub_reboot_capture(stream, record, raw, previous=b""):
    """Identify deterministic firmware output by its continuous recording across reset."""
    start, stop = record["console_bytes"]
    reset = b"reboot: Restarting system\r\n"
    if (not 0 <= len(previous) < start < stop <= len(stream) or not stream.startswith(previous)
            or not stream[:start].endswith(reset) or stream[start:stop] != raw or reset in raw):
        raise ValueError("GRUB serial slice disagrees with its control or reboot boundary")
    return hashlib.sha256(stream[:stop]).digest()


def check_grub_timeout(trial, evidence):
    proof = trial["grub_timeout"]
    files = proof["files"]
    def read(key):
        return evidence(files[key]).read_bytes()
    for phase in ("original", "edited"):
        if read(phase) != proof[phase].encode() or read("probe-" + phase) != read(phase):
            raise ValueError("GRUB timeout probe used a different configuration")
    probe = b'echo "SC-GRUB-TIMER timeout=[${timeout}] style=[${timeout_style}] default=[${default}]"\n'
    intervention = b'set timeout=3\necho "SC-GRUB-TEST timeout=[${timeout}]"\n'
    if read("probe") != probe or read("intervention") != probe + intervention:
        raise ValueError("unexpected content in GRUB timeout probe")
    control_syntax, edit_syntax = (json.loads(read(k + "-syntax")) for k in ("control", "edited"))
    if (control_syntax != {"rc": 0, "output": ""} or edit_syntax["rc"] != 1
            or "error: syntax error." not in edit_syntax["output"].splitlines()):
        raise ValueError("missing paired grub-script-check result")
    attempt = trial["attempt"]
    raw = evidence(attempt["serial_file"]).read_bytes()
    previous = evidence(trial["control"]["serial_file"]).read_bytes()
    if trial["control"]["console_bytes"] != [0, len(previous)]:
        raise ValueError("incomplete control serial recording")
    digest = grub_reboot_capture(read("primary-stream"), attempt, raw, previous)
    samples = [json.loads(line) for line in read("samples").splitlines()]
    sha = hashlib.sha256(raw).hexdigest()
    times = []
    for sample in samples:
        if (sample["bytes"] != len(raw) or sample["sha256"] != sha or sample["selected"] != "Ubuntu"
                or sample["countdown"] is not None or sample["kernel"] is not False):
            raise ValueError("GRUB menu samples disagree with the unattended capture")
        times.append(sample["timestamp"])
    if len(times) < 2 or not all(a < b for a, b in zip(times, times[1:])) or not times[-1] - times[0] > 3:
        raise ValueError("insufficient passive GRUB menu observations")
    stream = read("probe-stream")
    qmp = read("probe-qmp").decode().splitlines()
    commands = {json.loads(line.split(" > ", 1)[1])["execute"] for line in qmp if " > " in line}
    run = proof["recordings"]["control"]["run"]
    if (not any(" = connect " in line and line.endswith("/" + run + "/qmp.sock") for line in qmp)
            or not {"snapshot-save", "snapshot-load"} <= commands
            or commands - {"qmp_capabilities", "cont", "query-status", "snapshot-save", "snapshot-load",
                           "query-jobs", "job-dismiss", "quit"}):
        raise ValueError("unexpected monitor command or run in unattended GRUB timeout comparison")
    for name, record in proof["recordings"].items():
        path = evidence(record["serial_file"])
        check_raw_console(record, path)
        grub_reboot_capture(stream, record, path.read_bytes())
        meta = json.loads(read(name + "-meta"))
        if (any(meta[key] != record[key] for key in ("run", "from_boot", "console_bytes"))
                or meta.get("health") != record.get("health")):
            raise ValueError("GRUB probe metadata disagrees with its recording")
    return digest, hashlib.sha256(stream).digest()


def replay(inc, record, paths):
    """Independently derive the phase and outcome from the cited transcripts."""
    def one(name):
        matches = [p for p in paths if p.name == name]
        if len(matches) != 1:
            raise ValueError(f"expected one {name} in the cited evidence")
        return matches[0]

    observation = json.loads(one("effect.json").read_text())
    check_journals(observation, one)
    result = effect.assess(inc, observation)
    control = observation["control"]
    metadata = json.loads(one("control-boot.json").read_text())
    captured = metadata["health"]
    raw = one("control-boot.raw").read_bytes()
    if (metadata["firmware"] != "uefi" or metadata["serial_bytes"] != len(raw)
            or captured["run"] != control["run"] or effect.boot_id(captured["boot_id"]) != effect.boot_id(control["boot_id"])
            or captured.get("sudo_warning") is not False or health.compare(captured, control)["status"] != "healthy"):
        raise ValueError("unchanged control does not match the healthy evaluation boot")
    control_evidence = dict(console=vm.plain_text(raw), retry=metadata.get("retry"), boot_id=captured["boot_id"],
                            journal=metadata.get("journal", {"status": "unavailable"}))
    endpoint, _ = boot_assess.observed_end(control_evidence, "", False)
    if endpoint != "up":
        raise ValueError("unchanged control boot failed")
    results = [result]
    earlier_boots = set()
    if not inc.get("harmless"):
        boot = json.loads(one("boot.json").read_text())
        if any(trial["mode"] != "uefi" for trial in boot["trials"]):
            raise ValueError("catalogue boot used a different firmware")
        boot_result = boot_assess.recorded(inc, boot)
        blocking_boot = boot_result["end"] in ("emergency", "no-boot")
        serial_digests = set()
        for trial in boot["trials"]:
            if trial["control"]["run"] == control["run"]:
                earlier_boots.add(effect.boot_id(trial["control"]["boot_id"]))
            if "measurements" in trial:
                check_journals(trial["measurements"], one)
                if "netplan_samples" in trial:
                    check_netplan_samples(trial, one)
                if "gateway_probe" in trial:
                    check_gateway_probe(trial, one)
                if "sudo_group" in trial:
                    check_sudo_group(trial, one)
                if "key_refusal" in trial:
                    check_key_refusal(trial, one)
            if (blocking_boot or any(k in trial.get("measurements", {}) for k in ("sudoers_policy", "getty_mask", "nologin", "nss_group", "nss_passwd", "pam_auth", *effect.SSHD_EVIDENCE))
                    or boot_assess.changes_default_target_link(inc)
                    or ("measurements" in trial and boot_assess.reads_grub_config_at_boot(inc, trial))):
                for side, default in (("control", "control-boot.raw"), ("attempt", "observed-boot.raw")):
                    recording = trial[side]
                    digest = check_raw_console(recording, one(recording.get("serial_file", default)))
                    identities = (digest,)
                    if side == "attempt" and "grub_timeout" in trial:
                        identities = check_grub_timeout(trial, one)
                    for capture in identities:
                        if capture in serial_digests:
                            raise ValueError("reused raw serial capture across boots")
                        serial_digests.add(capture)
        results.append(boot_result)
    if any(r["outcome"] not in oracle.RANK for r in results):
        raise ValueError("a required phase replayed as inconclusive")
    worst = min(results, key=lambda r: oracle.RANK[r["outcome"]])
    if (worst["outcome"], worst["phase"], worst["reasons"]) != (record["outcome"], record["when"], record["reasons"]):
        raise ValueError("recorded label disagrees with the replay")
    recovery = json.loads(one("recovery.json").read_text())
    if effect.boot_id(recovery["health"].get("boot_id")) in earlier_boots:
        raise ValueError("repair evidence belongs to a pre-reboot control")
    if (recovery["status"] != "healthy" or recovery["health"].get("sudo_warning") is not False
            or health.compare(control, recovery["health"])["status"] != "healthy"):
        raise ValueError("repair health check failed")


def review(labels, catalogue, image, revision, root):
    root = root.resolve()
    if not isinstance(labels, dict) or not isinstance(labels.get("labels"), dict):
        raise ValueError("expected a labels object")
    records = labels["labels"]
    issues = {}
    valid = {}
    for key, rec in records.items():
        if (not isinstance(rec, dict) or not isinstance(rec.get("hash"), str)
                or not isinstance(rec.get("outcome"), str) or not isinstance(rec.get("reasons"), list)
                or not all(isinstance(s, str) for s in rec["reasons"])):
            issues[key] = "malformed label"
        else:
            valid[key] = rec
    stale = oracle.stale(dict(labels, labels=valid), catalogue, image, revision)
    issues = stale | issues
    counts = {name: dict(breaking=0, harmless=0, required_breaking=need) for name, need in MINIMUMS.items()}
    usable = 0
    for inc in catalogue:
        key = inc["id"]
        if key in issues:
            continue
        rec = records[key]
        outcome = rec["outcome"]
        harmless = inc.get("harmless", False)
        try:
            if outcome not in oracle.SEVERITY or rec.get("severity") != oracle.SEVERITY[outcome]:
                raise ValueError("outcome and severity disagree")
            if rec.get("when") not in ("effect", "boot") or (harmless and rec["when"] != "effect"):
                raise ValueError("invalid observation phase")
            if harmless and outcome != "same":
                raise ValueError("harmless control did not measure same")
            refs = rec.get("evidence")
            if not isinstance(refs, list) or not refs:
                raise ValueError("no evidence cited")
            replay(inc, rec, [evidence_file(root, ref) for ref in refs])
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, re.error) as exc:
            issues[key] = str(exc)
            continue
        usable += 1
        count = counts.get(inc["consumer"])
        if count is not None:
            if harmless:
                count["harmless"] += 1
            elif outcome != "same":
                count["breaking"] += 1
    deficits = sorted(k for k, v in counts.items() if not v["harmless"] or v["breaking"] < v["required_breaking"])
    return dict(catalogue=len(catalogue), usable=usable, issues=issues, consumers=counts, below_minimum=deficits,
                ready=not issues and not deficits and usable == len(catalogue))


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def archive_digest(labels, digests):
    payload = dict(labels)
    payload.pop("evidence_archive", None)
    key = hashlib.sha256(json.dumps([payload, digests], sort_keys=True).encode()).hexdigest()
    return key[:24]


def verify_archive(archive, frozen):
    if archive.is_symlink() or not archive.is_dir():
        raise ValueError("invalid evidence archive")
    root = archive.resolve()
    if oracle.read_labels(evidence_file(root, "labels.json")) != frozen:
        raise ValueError("archive and published labels differ")
    digests = json.loads(evidence_file(root, "evidence-sha256.json").read_text())
    names = {n for rec in frozen["labels"].values() for n in rec["evidence"]}
    if (not isinstance(digests, dict) or names != digests.keys()
            or archive_digest(frozen, digests) != archive.name.rsplit("-", 1)[-1]
            or any(checksum(evidence_file(root, n)) != digest for n, digest in digests.items())):
        raise ValueError("archive checksum mismatch")
    return root


def source_root(source, labels, signoff):
    root = source.resolve().parent
    if isinstance(labels, dict) and "evidence_archive" in labels:
        name = labels["evidence_archive"]
        if not isinstance(name, str) or not ARCHIVE_NAME.fullmatch(name):
            raise ValueError("invalid evidence archive name")
        root = verify_archive(signoff / name, labels)
    return root


def review_source(source, catalogue, image, revision, signoff):
    labels = oracle.read_labels(source)
    return review(labels, catalogue, image, revision, source_root(source, labels, signoff))


def freeze(source, catalogue, image, revision, signoff, dest):
    labels = oracle.read_labels(source)
    root = source_root(source, labels, signoff)
    report = review(labels, catalogue, image, revision, root)
    if not report["ready"]:
        raise ValueError(f"catalogue incomplete: {report['usable']}/{report['catalogue']} usable, "
                         f"{len(report['below_minimum'])} consumers below minimum; run eval-review for details")
    names = sorted({name for rec in labels["labels"].values() for name in rec["evidence"]})
    reserved = {"labels.json", "evidence-sha256.json"}
    if any(n.split("/")[0] in reserved or evidence_file(root, n) == source.resolve() for n in names):
        raise ValueError("evidence filename conflicts with the archive metadata or candidate labels")
    digests = {n: checksum(evidence_file(root, n)) for n in names}
    # The archive name binds the reviewed labels and every cited byte. A retry
    # reuses an identical archive, including after an interrupted publication.
    if "evidence_archive" in labels:
        archive = signoff / labels["evidence_archive"]
    else:
        # Use the evidence date so publishing identical input tomorrow is a retry.
        recorded_at = max(evidence_file(root, n).stat().st_mtime for n in names)
        stamp = datetime.fromtimestamp(recorded_at, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive = signoff / f"eval-{stamp}-{archive_digest(labels, digests)}"
    frozen = dict(labels, evidence_archive=archive.name)
    signoff.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=signoff) as tmp:
        stage = Path(tmp) / "archive"
        stage.mkdir(mode=0o700)
        for name in names:
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with evidence_file(root, name).open("rb") as src, target.open("xb") as copied:
                shutil.copyfileobj(src, copied)
                copied.flush()
                os.fsync(copied.fileno())
            if checksum(target) != digests[name]:
                raise ValueError(f"evidence changed while copying: {name}")
        if not review(labels, catalogue, image, revision, stage)["ready"]:
            raise ValueError("archived evidence does not support the candidate labels")
        oracle.write_labels(stage / "labels.json", frozen)
        oracle.write_labels(stage / "evidence-sha256.json", digests)
        for directory, _, _ in os.walk(stage, topdown=False):
            vm._fsync_dir(directory)
        if not archive.exists():
            try:
                stage.rename(archive)
            except OSError:
                if not archive.is_dir():
                    raise
        verify_archive(archive, frozen)
        vm._fsync_dir(signoff)
        oracle.write_labels(dest, frozen)
        vm._fsync_dir(dest.parent)
    return archive


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("review", "freeze"))
    parser.add_argument("source", type=Path)
    parser.add_argument("--eval-dir", type=Path, default=Path(vm.REPO) / "eval")
    parser.add_argument("--signoff", type=Path, default=Path.home() / "smartconfig-work" / "signoff")
    args = parser.parse_args(argv)
    try:
        conf = vm.load_conf()
        catalogue = incidents.load_all(str(args.eval_dir))
        image, revision = conf["IMAGE_SHA256"], conf["PROVISION_REV"]
        if args.action == "freeze":
            archive = freeze(args.source, catalogue, image, revision, args.signoff, args.eval_dir / "labels.json")
            print(f"Frozen {len(catalogue)} labels. Evidence in {archive}")
            return 0
        if args.source.resolve() == (args.eval_dir / "labels.json").resolve() and not args.source.exists():
            result = review(oracle.new_labels(image, revision), catalogue, image, revision, args.eval_dir)
        else:
            result = review_source(args.source, catalogue, image, revision, args.signoff)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["ready"] else 2
    except (OSError, ValueError, KeyError, TypeError, AttributeError, vm.LabError) as exc:
        parser.exit(2, f"label {args.action}: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
