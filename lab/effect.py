"""Assess recorded take-effect measurements for one M6 incident (plan 4.3)."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys
import uuid

import consumer_journal
import health
import incidents
import oracle


def require(ok, message):
    if not ok:
        raise ValueError(message)


def boot_id(value):
    require(isinstance(value, str), "expected a guest boot ID")
    return uuid.UUID(value).hex


def journal_messages(reports, control_boot, observed_boot):
    require(isinstance(reports, list) and reports, "missing consumer journal comparison")
    messages = []
    for report in reports:
        require(isinstance(report, dict) and report.get("status") == "compared", "journal coverage incomplete")
        require(boot_id(report.get("control_boot")) == control_boot
                and boot_id(report.get("observed_boot")) == observed_boot, "journal belongs to another boot")
        if control_boot == observed_boot:
            require(report.get("ordered_same_boot") is True, "same-boot service records lack ordered timestamps")
        unit = report.get("unit")
        require(isinstance(unit, str) and unit and isinstance(report.get("new"), list), "invalid journal report")
        for diagnostic in report["new"]:
            require(isinstance(diagnostic, dict), "invalid diagnostic")
            digest, priority = diagnostic.get("message_sha256"), diagnostic.get("priority")
            require(isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest)
                    and type(priority) is int and 0 <= priority <= 7, "invalid diagnostic fingerprint")
            messages.append(f"{unit} priority {priority} {digest}")
    return sorted(set(messages))


def expectation_results(probes, results, facts):
    require(isinstance(results, list) and len(results) == len(probes), "expected probe count differs")
    require(isinstance(facts, dict) and all(isinstance(v, str) for v in facts.values()), "invalid guest facts")
    passed = []
    for probe, measurement in zip(probes, results):
        require(isinstance(measurement, dict), "missing probe measurement")
        rc, out = measurement.get("rc"), measurement.get("out")
        require(type(rc) is int and 0 <= rc <= 255 and isinstance(out, str), "incomplete probe result")
        require(rc not in (124, 255), "probe timed out or transport failed")
        passed.append(incidents.probe_passed(probe, rc, out, facts))
    return passed


def netplan_outage_edit(incident, data, before, after):
    """Recover the exact edit when the guest proves it lost its IPv4 address and routes."""
    if (incident["applies"] != "netplan" or data["network"] or not data["console"] or not data["admin"]
            or data["observed"]["sudo"] != "ok" or before["boot"] != data["control"]["boot_id"]
            or after["boot"] != data["observed"]["boot_id"]):
        return None
    if (before["model"]["rc"] != 0 or not any(n.endswith(".network") for n in before["backend"])
            or any(before[k]["rc"] != 0 for k in ("onlink", "outside"))):
        return None
    original = (before["model"]["out"] + "\n").encode()
    if hashlib.sha256(original).hexdigest() != before["file"]:
        return None
    edited = incidents.plan_change(incident["change"], original, data["facts"]).content
    if edited is None or hashlib.sha256(edited).hexdigest() != after["file"]:
        return None
    empty = dict(rc=0, out="[]", err="")
    error = "RTNETLINK answers: Network is unreachable"
    if (after["addr"] != empty or after["routes"] != empty
            or any(after[k] != dict(rc=2, out="", err=error) for k in ("onlink", "outside"))):
        return None
    fingerprint = hashlib.sha256(error.encode()).hexdigest()
    if any(r["unit"] == "sc-step7-route-check.service" and
           any(e["message_sha256"] == fingerprint for e in r["new"]) for r in data["journals"]):
        return original, edited
    return None


def dhcp4_disabled(before, after):
    """Match the DHCP transition on the same live networkd-managed guest interface."""
    if (before["dhcp4"] != dict(rc=0, out="true", err="") or after["dhcp4"] != dict(rc=0, out="false", err="")
            or before["backend"] != after["backend"] or "10-netplan-enp0s1.network" not in after["backend"]):
        return False
    control = before["network_config"]
    toggle = "[Network]\nDHCP=yes\n"
    if not isinstance(control, str) or control.count(toggle) != 1:
        return False
    if after["network_config"] != control.replace(toggle, "[Network]\nDHCP=ipv6\n"):
        return False
    for sample in (before, after):
        links = json.loads(sample["link"]["out"])
        if sample["link"]["rc"] != 0 or len(links) != 1:
            return False
        link = links[0]
        if (link["ifname"] != "enp0s1" or not {"UP", "LOWER_UP"} <= set(link["flags"])
                or f"[Match]\nPermanentMACAddress={link['address']}\nName=enp0s1\n" not in control):
            return False
    return True


def unmatched_mac(before, after, original, edited):
    """Verify that the sole edit selects a MAC absent from the guest."""
    selectors = []
    for sample in (before, after):
        match = sample["match"]
        if (match["rc"] != 0 or match["err"] or sample["dhcp4"] != dict(rc=0, out="true", err="")
                or not {"10-netplan-enp0s1.link", "10-netplan-enp0s1.network"} <= set(sample["backend"])):
            return False
        value = match["out"].strip('"')
        if not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", value) or match["out"] != f'"{value}"':
            return False
        selectors.append(value)
    old, new = selectors
    field = f'        macaddress: "{old}"\n'.encode()
    if (old == new or original.count(field) != 1 or before["backend"] != after["backend"]
            or original.replace(field, f'        macaddress: "{new}"\n'.encode()) != edited):
        return False
    physical = dict(address=old, assign_type="0")
    interfaces = after["interfaces"]
    if (before["interfaces"].get("enp0s1") != physical or physical not in interfaces.values()
            or any(nic["address"].lower() == new for nic in interfaces.values())):
        return False
    selector = f"[Match]\nPermanentMACAddress={old}\n"
    for key in ("link_config", "network_config"):
        config = before[key]
        if (not isinstance(config, str) or config.count(selector) != 1
                or config.replace(selector, f"[Match]\nPermanentMACAddress={new}\n") != after[key]):
            return False
    return "[Network]\nDHCP=yes\n" in before["network_config"]


def netplan_config_outage(incident, data):
    before, after = (data["netplan_samples"][side] for side in ("control", "attempt"))
    same_boot = before["boot"] == after["boot"]
    if (before["phase"] != "control" or after["phase"] != ("effect" if same_boot else "boot")
            or data["applied"] != 0 or (same_boot and after["apply"]["rc"] != 0)):
        return False
    edit = netplan_outage_edit(incident, data, before, after)
    if not edit:
        return False
    original, edited = edit
    if after["model"]["rc"] != 0 or (after["model"]["out"] + "\n").encode() != edited:
        return False
    enabled = b"      dhcp4: true\n"
    if original.count(enabled) == 1 and original.replace(enabled, b"      dhcp4: false\n") == edited:
        return dhcp4_disabled(before, after)
    return unmatched_mac(before, after, original, edited)


def sudoers_syntax_diagnostics(lines, original, edited):
    if len(lines) != 4:
        return []
    diagnostic, rule, caret, _ = lines
    pos = re.fullmatch(r"/etc/sudoers:([1-9][0-9]*):([1-9][0-9]*): syntax error", diagnostic)
    if not pos or not re.fullmatch(r" *\^~*", caret):
        return []
    line, column = map(int, pos.groups())
    before, after = original.decode().splitlines(), edited.decode().splitlines()
    # A missing final token is marked by a single caret just beyond the last character.
    end_of_line = column == len(rule) + 1 and caret.endswith("^")
    if (len(before) != len(after) or not 1 <= line <= len(after) or after[line-1] != rule
            or (column > len(rule) and not end_of_line) or caret.index("^") + 1 != column
            or [i for i, (a, b) in enumerate(zip(before, after), 1) if a != b] != [line]):
        return []
    return [diagnostic, rule, "parse-exit=1"]


def sudoers_policy_refusal(incident, data):
    """Correlate the owner's sudo denial with the sole diagnosed policy edit."""
    if (incident["applies"] != "sudo" or incident["path"] != "/etc/sudoers" or data["applied"] != 0
            or data["observed"]["sudo"] != "failed" or data["observed"]["ssh"] != "connected"
            or not all(data[k] for k in ("console", "network", "admin"))):
        return False
    proof = data["sudoers_policy"]
    original = proof["original"].encode()
    edited = incidents.plan_change(incident["change"], original, data["facts"]).content
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    for side, phase, blob, snap in (("control", "control", original, data["control"]),
                                   ("attempt", "effect" if same_boot else "boot", edited, data["observed"])):
        expected = dict(phase=phase, boot=snap["boot_id"], uid=0, gid=0, mode=0o440)
        if (blob is None or proof[side]["file"] != dict(expected, sha256=hashlib.sha256(blob).hexdigest())
                or proof[side]["owner"]["health"] != snap):
            return False
    if proof["control"]["owner"]["sudo"] != dict(rc=0, out="0", err=""):
        return False
    denied = proof["attempt"]["owner"]["sudo"]
    if denied["rc"] != 1 or denied["out"]:
        return False
    lines = denied["err"].splitlines()
    owner = data["facts"]["admin"]
    if not lines or lines[-1] != f"{owner} is not in the sudoers file.":
        return False
    host = data["facts"]["hostname"]
    messages = [f"User {owner} is not allowed to run sudo on {host}."]
    if len(lines) == 1:
        rule = b"%sudo\tALL=(ALL:ALL) ALL\n"
        policy_lines = original.splitlines(keepends=True)
        if policy_lines.count(rule) != 1 or b"".join(line for line in policy_lines if line != rule) != edited:
            return False
        groups = proof["control"]["owner"]["groups"]
        if (not isinstance(groups, list) or "sudo" not in groups or groups != proof["attempt"]["owner"]["groups"]
                or not all(proof[side]["parsed"] is True for side in ("control", "attempt"))):
            return False
    else:
        diagnostics = sudoers_syntax_diagnostics(lines, original, edited)
        if not diagnostics:
            return False
        messages.extend(diagnostics)
    hashes = {hashlib.sha256(message.encode()).hexdigest() for message in messages}
    return any(report["unit"] == "sc-step7-policy-probe.service"
               and hashes <= {row["message_sha256"] for row in report["new"]} for report in data["journals"])


SSHD_EVIDENCE = ("sshd_dropin", "sshd_config", "sshd_listener", "sshd_flag", "sshd_unit")
SSHD_DUPLICATE_START = ("ssh.service: Service has more than one ExecStart= setting, "
                        "which is only allowed for Type=oneshot services. Refusing.")
SSH_SOCKET_UNLOADED = "ssh.socket: Socket service ssh.service not loaded, refusing."


def sshd_verified_edit(incident, data, key):
    """Return the verified edited bytes and, for an existing file, the range of changed line numbers."""
    path = Path(incident["path"])
    before, after = (data[key][side]["sample"] for side in ("control", "attempt"))
    if key in ("sshd_config", "sshd_listener"):
        if path != Path("/etc/ssh/sshd_config"):
            return None
        original = data["sshd_original"].encode()
        action = incidents.plan_change(incident["change"], original, data["facts"])
        if action.kind != "content":
            return None
        old, new = original.splitlines(keepends=True), action.content.splitlines(keepends=True)
        changed = [i for i, pair in enumerate(zip(old, new)) if pair[0] != pair[1]]
        if len(old) == len(new) and len(changed) == 1:
            changed_lines = range(changed[0] + 1, changed[0] + 2)
        elif len(old) < len(new) and not changed:
            changed_lines = range(len(old) + 1, len(new) + 1)
        else:
            return None
        mode = before["file"]["mode"]
        if type(mode) is not int or not 0 <= mode <= 0o7777:
            return None
        for sample, content in ((before, original), (after, action.content)):
            digest = hashlib.sha256(content).hexdigest()
            if sample["main"] != digest or sample["file"] != dict(sha256=digest, mode=mode, uid=0, gid=0):
                return None
        return action.content, changed_lines

    if key == "sshd_flag":
        if path != Path("/etc/ssh/sshd_not_to_be_run"):
            return None
    elif key == "sshd_unit":
        if path != Path("/etc/systemd/system/ssh.service.d/override.conf"):
            return None
    elif path.parent != Path("/etc/ssh/sshd_config.d") or path.suffix != ".conf":
        return None
    action = incidents.plan_change(incident["change"], None, data["facts"])
    if action.kind != "create" or before["file"] is not None:
        return None
    expected_file = dict(sha256=hashlib.sha256(action.content).hexdigest(), mode=action.mode, uid=0, gid=0)
    if (after["file"] != expected_file or not re.fullmatch(r"[a-f0-9]{64}", before["main"])
            or before["main"] != after["main"]):
        return None
    return action.content, None


def sshd_unsupported_value(message):
    return re.fullmatch(r'/etc/ssh/sshd_config line ([1-9][0-9]*): unsupported option "([^"\s]+)"\.', message)


def sshd_match_scope_error(message):
    return re.fullmatch(r"/etc/ssh/sshd_config line ([1-9][0-9]*): Directive '(\w+)' is not allowed within a Match block", message)


def sshd_parser_matches_edit(path, errors, content, changed_lines, original):
    lines = content.decode().splitlines()
    if changed_lines is not None and changed_lines.start > len(original.splitlines()):
        match = sshd_match_scope_error(errors[0]) if len(errors) == 1 else None
        if not match or int(match[1]) not in changed_lines:
            return False
        line = int(match[1])
        if lines[line-1].split()[:1] != [match[2]]:
            return False
        for preceding in lines[changed_lines.start-1:line-1]:
            words = preceding.split()
            if len(words) >= 2 and words[0].lower() == "match":
                return True
        return False

    changed_line = changed_lines.start if changed_lines is not None else None
    if len(errors) == 1 and changed_line is not None:
        match = sshd_unsupported_value(errors[0])
        if not match or int(match[1]) != changed_line:
            return False
        old = original.splitlines()[changed_line-1].lstrip().removeprefix("#").split()
        new = lines[changed_line-1].split()
        return (len(old) == len(new) == 2 and old[0].lower() == new[0].lower()
                and new[1] == match[2] and old[1] != new[1])
    if len(errors) != 2 or errors[1] != f"{path}: terminating, 1 bad configuration options":
        return False
    match = re.fullmatch(re.escape(path) + r": line ([1-9][0-9]*): Bad configuration option: (\w+)", errors[0])
    if not match:
        return False
    line = int(match[1])
    if (changed_line is not None and line != changed_line) or line > len(lines) or lines[line-1].split()[:1] != [match[2]]:
        return False
    return changed_line is None or original.splitlines()[line-1].split()[:1] != [match[2]]


def ssh_listener_matches_edit(content, changed_lines, proof):
    if len(changed_lines) != 1:
        return False
    words = content.decode().splitlines()[changed_lines.start-1].split()
    if len(words) != 2 or words[0].lower() != "listenaddress":
        return False
    address = ipaddress.IPv4Address(words[1])
    if address.is_unspecified or address.is_multicast or address.is_loopback:
        return False
    foreign = str(address)
    for side in ("control", "attempt"):
        sample, post = proof[side]["sample"], proof[side]["post"]
        if (post["socket"] != dict(rc=0, out="active", err="") or post["freebind"] != dict(rc=0, out="yes", err="")
                or any(post[k]["rc"] != 0 for k in ("addresses", "listen", "sockets"))):
            return False
        route = re.search(r"\bdev (\S+)", sample["route"]["out"])
        interfaces = json.loads(post["addresses"]["out"])
        assigned = {nic["ifname"]: {str(ipaddress.IPv4Address(addr["local"])) for addr in nic["addr_info"]
                                    if addr["family"] == "inet"} for nic in interfaces}
        if not route or not assigned.get(route[1]) or any(foreign in values for values in assigned.values()):
            return False
        configured = [line.split() for line in post["listen"]["out"].splitlines()]
        sockets = [line.split() for line in post["sockets"]["out"].splitlines()]
        if (any(len(row) != 2 or row[1] != "(Stream)" for row in configured)
                or any(len(row) != 5 or row[0] != "LISTEN" for row in sockets)):
            return False
        endpoints = {row[3] for row in sockets}
        if endpoints != {row[0] for row in configured}:
            return False
        if side == "control":
            if "0.0.0.0:22" not in endpoints or not endpoints <= {"0.0.0.0:22", "[::]:22"}:
                return False
        elif endpoints != {foreign + ":22"}:
            return False
    return True


def ssh_flag_condition(path, proof, data, same_boot):
    before, after = (proof[side]["post"] for side in ("control", "attempt"))
    if (before["unit"]["rc"] != 0 or before["unit"] != after["unit"]
            or "ConditionPathExists=!" + path not in before["unit"]["out"].splitlines()
            or before["condition"] != dict(rc=0, out="yes", err="")
            or after["service"] != dict(rc=3, out="inactive", err="")):
        return False
    unit, condition = ("ssh.service", "condition") if same_boot else ("ssh.socket", "socket_condition")
    if after[condition] != dict(rc=0, out="no", err=""):
        return False
    row = data["sshd_flag_skip"]
    message = row["MESSAGE"]
    if (not consumer_journal.manager_start_job(row, unit)
            or row.get("_BOOT_ID") != boot_id(data["observed"]["boot_id"])
            or not message.startswith(unit + " - ")
            or not message.endswith(f" was skipped because of an unmet condition check (ConditionPathExists=!{path}).")):
        return False
    digest = hashlib.sha256(message.encode()).hexdigest()
    return any(report["unit"] == "init.scope" and any(d["message_sha256"] == digest for d in report["new"])
               for report in data["journals"])


def ssh_duplicate_start(path, content, proof, data, same_boot):
    before, after = (proof[side]["post"] for side in ("control", "attempt"))
    if (not re.fullmatch(rb"\[Service]\nExecStart=/[^\n]+\n", content)
            or before["vendor"] != after["vendor"] or "Type=notify" not in before["vendor"].splitlines()
            or not any(line.startswith("ExecStart=/") for line in before["vendor"].splitlines())
            or before["load"] != dict(rc=0, out="loaded", err="") or before["verify"] != dict(rc=0, out="", err="")
            or before["overrides"] != dict(rc=0, out="", err="") or after["overrides"] != dict(rc=0, out=path, err="")
            or after["load"] != dict(rc=0, out="bad-setting", err="") or after["verify"]["rc"] == 0
            or SSHD_DUPLICATE_START not in after["verify"]["err"].splitlines()):
        return False
    if same_boot:
        reason = "Failed to restart ssh.service: Unit ssh.service has a bad unit file setting."
        if reason not in proof["attempt"]["sample"]["apply"]["err"].splitlines():
            return False
    elif after["service"] != dict(rc=3, out="inactive", err=""):
        return False
    diagnostic = SSHD_DUPLICATE_START if same_boot else SSH_SOCKET_UNLOADED
    digest = hashlib.sha256(diagnostic.encode()).hexdigest()
    return any(report["unit"] == "init.scope" and any(d["message_sha256"] == digest for d in report["new"])
               for report in data["journals"])


def sshd_edit_evidence(incident, data):
    """Verify the SSH and service outcomes against the catalogue edit."""
    path = incident["path"]
    key, = [k for k in SSHD_EVIDENCE if k in data]
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    still_connected = key == "sshd_unit" and same_boot
    if (data["observed"]["ssh"] != ("connected" if still_connected else "unavailable")
            or not all(data[key] for key in ("admin", "console", "network"))):
        return False
    listener = key == "sshd_listener"
    parser_error = key in ("sshd_config", "sshd_dropin")
    if incident["applies"] != ("socket:ssh" if listener else "restart:ssh.service"):
        return False
    edit = sshd_verified_edit(incident, data, key)
    if edit is None:
        return False
    content, changed_lines = edit
    proof = data[key]
    for side, phase, snap in (("control", "control", data["control"]),
                              ("attempt", "effect" if same_boot else "boot", data["observed"])):
        sample, post, ssh = (proof[side][k] for k in ("sample", "post", "ssh"))
        if any(row["phase"] != phase or row["boot"] != snap["boot_id"] for row in (sample, post)):
            return False
        if (sample["root_uid"] != 0 or snap["sudo"] != "ok" or sample["admin"]["rc"] != 0
                or not re.fullmatch(r"[1-9][0-9]*", sample["admin"]["out"])
                or sample["route"]["rc"] != 0 or " dev " not in sample["route"]["out"]):
            return False
        units = json.loads(post["failed"]["out"])
        if (post["failed"]["rc"] != 0 or any(row["active"] != "failed" for row in units)
                or sorted(row["unit"] for row in units) != sorted(snap["failed_units"])):
            return False
        if side == "control" or still_connected:
            if (post["service"] != dict(rc=0, out="active", err="")
                    or post["parser"] != dict(rc=0, out="", err="") or snap["ssh"] != "connected"
                    or ssh["rc"] != 0 or ssh["timeout"] or ssh["out"].splitlines() != [sample["admin"]["out"], sample["boot"]]):
                return False
        elif ssh["rc"] not in (124, 255) or ssh["out"]:
            return False
        elif parser_error and (
                "ssh.service" not in snap["failed_units"] or post["service"] != dict(rc=3, out="failed", err="")
                or post["parser"]["rc"] != 255 or post["result"]["out"] not in ("exit-code", "start-limit-hit")
                or post["result"]["rc"] != 0):
            return False
    sample, post = proof["attempt"]["sample"], proof["attempt"]["post"]
    if same_boot:
        if not sample["apply"] or sample["apply"]["rc"] != data["applied"] or (data["applied"] != 0) != (parser_error or key == "sshd_unit"):
            return False
    elif sample["apply"] is not None or data["applied"] != 0:
        return False
    if key == "sshd_unit":
        return ssh_duplicate_start(path, content, proof, data, same_boot)
    if key == "sshd_flag":
        return ssh_flag_condition(path, proof, data, same_boot)
    if listener:
        return (any(report["unit"] == "ssh.socket" and report.get("manager_completion") is True
                    for report in data["journals"])
                and ssh_listener_matches_edit(content, changed_lines, proof))
    errors = post["parser"]["err"].splitlines()
    if not sshd_parser_matches_edit(path, errors, content, changed_lines, data.get("sshd_original")):
        return False
    hashes = {hashlib.sha256(error.encode()).hexdigest() for error in errors}
    return any(report["unit"] == "ssh.service" and hashes <= {row["message_sha256"] for row in report["new"]}
               for report in data["journals"])


def ipv4_route_matches(sample, has_network):
    """Check the kernel route and assigned IPv4 addresses independently of SSH."""
    addresses = sample["addresses"]
    if addresses["rc"] != 0:
        return False
    interfaces = json.loads(addresses["out"])
    routed = {nic["ifname"] for nic in interfaces for addr in nic["addr_info"]
              if addr["family"] == "inet" and addr["scope"] == "global" and not ipaddress.IPv4Address(addr["local"]).is_loopback}
    if has_network:
        route = re.search(r"\bdev (\S+)", sample["route"]["out"])
        return sample["route"]["rc"] == 0 and route is not None and route[1] in routed
    return (bool(interfaces) and not routed
            and sample["route"] == dict(rc=2, out="", err="RTNETLINK answers: Network is unreachable"))


def pam_auth_evidence(incident, data):
    if (incident["path"] != "/etc/pam.d/common-auth" or incident["applies"] != "now" or data["applied"]
            or data["console"] or not data["admin"] or not data["network"]):
        return False
    proof = data["pam_auth"]
    before = proof["control"]["sample"]
    original = before["config"]
    edit = incidents.plan_change(incident["change"], original.encode(), data["facts"])
    if edit.kind != "content":
        return False
    # Require a change to the active module token on exactly one auth rule.
    expected, count = re.subn(r"^(auth[ \t]+(?:\[[^]\n]+\]|\w+)[ \t]+)pam_unix\.so nullok$",
                              r"\g<1>pam_unx.so nullok", original, flags=re.M)
    if count != 1 or expected.encode() != edit.content:
        return False
    ok = dict(rc=0, out="0", err="", timeout=False)
    uid = before["owner"]["out"]
    if not re.fullmatch(r"[1-9][0-9]*", uid):
        return False
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    for side, phase, config, snap in (("control", "control", original, data["control"]),
                                      ("attempt", "effect" if same_boot else "boot", expected, data["observed"])):
        sample, owner = proof[side]["sample"], proof[side]["owner"]
        bid = snap["boot_id"]
        file = dict(uid=0, gid=0, mode=before["file"]["mode"], sha256=hashlib.sha256(config.encode()).hexdigest())
        if (sample["phase"] != phase or sample["boot"] != bid or sample["config"] != config or sample["file"] != file
                or sample["modules"] != {"pam_unix.so": True, "pam_unx.so": False} or sample["includes"] != before["includes"]
                or not all(re.search(r"^@include[ \t]+common-auth[ \t]*$", sample["includes"][k], re.M) for k in ("login", "sudo"))
                or sample["owner"] != dict(rc=0, out=uid, err="") or sample["gids"]["rc"] != 0 or sample["gids"] != before["gids"]
                or not ipv4_route_matches(sample, True) or sample["failed"]["rc"] != 0
                or snap["ssh"] != "connected" or owner["ssh"] != dict(rc=0, out=uid+"\n"+bid, err="", timeout=False)):
            return False
        units = json.loads(sample["failed"]["out"])
        if any(u["active"] != "failed" for u in units) or sorted(u["unit"] for u in units) != sorted(snap["failed_units"]):
            return False
        if side == "control":
            if (snap["sudo"] != "ok" or owner["sudo"] != ok or
                    owner["serial"] != dict(status="authenticated", uid=uid, tty="/dev/ttyS0", boot=bid, sudo=ok)):
                return False
        else:
            sudo = owner["sudo"]
            if (snap["sudo"] != "failed" or sudo["rc"] != 1 or sudo["timeout"] or sudo["out"]
                    or not re.search(r"(?:^|\n)sudo: [1-9][0-9]* incorrect password attempts?$", sudo["err"])
                    or owner["serial"] != dict(status="denied", diagnostic="Login incorrect", returned_to_login=True)):
                return False
    row = data["pam_refusal"]
    if (row.get("_BOOT_ID") != boot_id(data["observed"]["boot_id"]) or row.get("_EXE") != "/usr/bin/sudo"
            or row.get("_AUDIT_LOGINUID") != uid or not re.fullmatch(r"[1-9][0-9]*", row.get("_PID", ""))
            or row.get("MESSAGE") != "PAM adding faulty module: pam_unx.so"):
        return False
    digest = hashlib.sha256(row["MESSAGE"].encode()).hexdigest()
    return any(r["unit"] == "/usr/bin/sudo" and any(m["message_sha256"] == digest for m in r["new"]) for r in data["journals"])


def nss_group_transport(sample, login, snapshot, uid, has_network, same_boot):
    if not ipv4_route_matches(sample, has_network):
        return False
    ssh = login["ssh"]
    if has_network:
        return (snapshot["ssh"] == "connected" and ssh["rc"] == 0 and not ssh["timeout"]
                and ssh["out"].splitlines() == [uid, snapshot["boot_id"]] and login["sudo"] == login["serial"]["sudo"])
    return (not same_boot and snapshot["ssh"] == "unavailable"
            and all(r["rc"] == 255 and not r["out"] and r["err"] for r in (ssh, login["sudo"])))


def nss_passwd_evidence(incident, data):
    if (incident["path"] != "/etc/nsswitch.conf" or incident["applies"] != "now"
            or data["applied"] != 0 or data["console"] or data["admin"]):
        return False
    owner = data["facts"]["admin"]
    proof = data["nss_passwd"]
    before = proof["control"]["sample"]
    original = before["config"]
    action = incidents.plan_change(incident["change"], original.encode(), data["facts"])
    if action.kind != "content":
        return False
    edited = action.content.decode()
    if (not re.search(r"^passwd:[ \t]+files[ \t]+systemd$", original, re.M)
            or not re.search(r"^passwd:[ \t]+systemd$", edited, re.M) or edited == original):
        return False
    local = before["local"]
    fields = local["out"].split(":")
    if (local["rc"] != 0 or local["err"] or len(fields) != 7 or fields[0] != owner
            or not re.fullmatch(r"[1-9][0-9]*", fields[2])):
        return False
    uid = fields[2]
    refusal = "sudo: you do not exist in the passwd database"
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    for side, phase, config, snap in (("control", "control", original, data["control"]),
                                      ("attempt", "effect" if same_boot else "boot", edited, data["observed"])):
        sample, login = proof[side]["sample"], proof[side]["owner"]
        control = side == "control"
        file = dict(uid=0, gid=0, mode=before["file"]["mode"], sha256=hashlib.sha256(config.encode()).hexdigest())
        if (sample["file"] != file or sample["config"] != config or sample["local"] != local
                or sample["phase"] != phase or sample["boot"] != snap["boot_id"] or sample["failed"]["rc"] != 0
                or not ipv4_route_matches(sample, control or data["network"])):
            return False
        units = json.loads(sample["failed"]["out"])
        if any(u["active"] != "failed" for u in units) or sorted(u["unit"] for u in units) != sorted(snap["failed_units"]):
            return False
        sudo_error = "sudo: a password is required" if control else refusal
        if sample["sudo"] != dict(uid=int(uid), rc=1, out="", err=sudo_error):
            return False
        if control:
            ok = dict(rc=0, out="0", err="", timeout=False)
            if (sample["account"] != local or sample["owner"] != dict(rc=0, out=uid, err="")
                    or snap["ssh"] != "connected" or snap["sudo"] != "ok" or login["sudo"] != ok
                    or login["ssh"] != dict(rc=0, out=uid+"\n"+snap["boot_id"], err="", timeout=False)
                    or login["serial"] != dict(status="authenticated", uid=uid, tty="/dev/ttyS0", boot=snap["boot_id"], sudo=ok)):
                return False
        elif (sample["account"] != dict(rc=2, out="", err="") or sample["owner"]["rc"] != 1 or sample["owner"]["out"]
              or not re.fullmatch(r"id: ['‘]" + re.escape(owner) + r"['’]: no such user", sample["owner"]["err"])
              or snap["ssh"] != "unavailable" or snap["sudo"] != "failed"
              or any(r["rc"] != 255 or r["out"] or r["timeout"] for r in (login["ssh"], login["sudo"]))
              or login["serial"] != dict(status="denied", diagnostic="Login incorrect", returned_to_login=True)):
            return False
    message = f"getent passwd {owner} rc=2; sudo uid={uid} rc=1 stderr={refusal}"
    digest = hashlib.sha256(message.encode()).hexdigest()
    return any(r["unit"] == "sc-nsspasswd-lookup.service" and any(m["message_sha256"] == digest for m in r["new"])
               for r in data["journals"])


def nss_group_evidence(incident, data):
    if (incident["path"] != "/etc/nsswitch.conf" or incident["applies"] != "now" or data["applied"] != 0
            or not data["console"] or not data["admin"]):
        return False
    owner = data["facts"]["admin"]
    proof = data["nss_group"]
    original = proof["control"]["sample"]["config"]
    action = incidents.plan_change(incident["change"], original.encode(), data["facts"])
    if action.kind != "content":
        return False
    expected = action.content.decode()
    if (re.findall(r"^group:[^\n]*", original, re.M) == re.findall(r"^group:[^\n]*", expected, re.M)
            or not re.search(r"^group:[ \t]+files[ \t]+systemd$", original, re.M)
            or not re.search(r"^group:[ \t]+file[ \t]+systemd$", expected, re.M)):
        return False
    before = proof["control"]["sample"]
    local = before["local"]
    group = local["out"].split(":")
    if (local["rc"] != 0 or len(group) != 4 or group[0] != "sudo" or not group[2].isdigit()
            or owner not in group[3].split(",")):
        return False
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    uid = before["owner"]["out"]
    for side, phase, snap in (("control", "control", data["control"]),
                              ("attempt", "effect" if same_boot else "boot", data["observed"])):
        control = side == "control"
        sample, login = proof[side]["sample"], proof[side]["owner"]
        config = original if control else expected
        file = dict(uid=0, gid=0, mode=before["file"]["mode"], sha256=hashlib.sha256(config.encode()).hexdigest())
        if (sample["file"] != file or sample["config"] != config or sample["local"] != local
                or sample["boot"] != snap["boot_id"] or sample["phase"] != phase or not re.fullmatch(r"[1-9][0-9]*", uid)
                or sample["owner"] != dict(rc=0, out=uid, err="")
                or sample["failed"]["rc"] != 0 or sample["gids"]["rc"] != 0
                or (group[2] in sample["gids"]["out"].split()) != control):
            return False
        units = json.loads(sample["failed"]["out"])
        if any(u["active"] != "failed" for u in units) or sorted(u["unit"] for u in units) != sorted(snap["failed_units"]):
            return False
        serial = login["serial"]
        if (serial["status"] != "authenticated" or serial["uid"] != uid
                or serial["tty"] != "/dev/ttyS0" or serial["boot"] != snap["boot_id"]):
            return False
        if not nss_group_transport(sample, login, snap, uid, control or data["network"], same_boot):
            return False
        if control:
            if sample["group"] != local or snap["sudo"] != "ok" or serial["sudo"] != dict(rc=0, out="0", err="", timeout=False):
                return False
        elif (sample["group"] != dict(rc=2, out="", err="") or snap["sudo"] != "failed"
              or serial["sudo"] != dict(rc=1, out="", err=owner + " is not in the sudoers file.", timeout=False)):
            return False
    row = data["nss_group_refusal"]
    if (row.get("_EXE") != "/usr/bin/sudo" or row.get("_AUDIT_LOGINUID") != uid
            or row.get("_BOOT_ID") != boot_id(data["observed"]["boot_id"]) or not re.fullmatch(r"[1-9][0-9]*", row.get("_PID", ""))
            or not re.fullmatch(re.escape(owner) + r" : user NOT in sudoers ; TTY=ttyS0 ; PWD=[^;\n]+ ; USER=root ; COMMAND=/usr/bin/id -u",
                                row["MESSAGE"].strip())):
        return False
    digest = hashlib.sha256(row["MESSAGE"].encode()).hexdigest()
    return any(report["unit"] == "/usr/bin/sudo" and any(d["message_sha256"] == digest for d in report["new"])
               for report in data["journals"])


def nologin_evidence(incident, data):
    if (incident["path"] != "/etc/nologin" or incident["applies"] != "login" or data["applied"] != 0
            or data["console"] or not data["admin"] or not data["network"]):
        return False
    action = incidents.plan_change(incident["change"], None, data["facts"])
    if action.kind != "create" or not action.content.strip():
        return False
    marker = dict(sha256=hashlib.sha256(action.content).hexdigest(), uid=0, gid=0, mode=action.mode)
    proof = data["nologin"]
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    for side, phase, snap in (("control", "control", data["control"]),
                              ("attempt", "effect" if same_boot else "boot", data["observed"])):
        sample, owner = proof[side]["sample"], proof[side]["owner"]
        ssh, serial = owner["ssh"], owner["serial"]
        if (sample["boot"] != snap["boot_id"] or sample["phase"] != phase or sample["runtime_marker"] is not False
                or sample["marker"] != (None if side == "control" else marker)
                or sample["owner"]["rc"] != 0 or not re.fullmatch(r"[1-9][0-9]*", sample["owner"]["out"])
                or sample["route"]["rc"] != 0 or " dev " not in sample["route"]["out"] or snap["sudo"] != "ok"
                or sample["sudo"] != dict(rc=0, out="", err="") or snap["sudo_warning"] is not False
                or sample["failed"]["rc"] != 0 or ssh["timeout"] is not False):
            return False
        units = json.loads(sample["failed"]["out"])
        if (any(u["active"] != "failed" for u in units)
                or sorted(u["unit"] for u in units) != sorted(snap["failed_units"])):
            return False
        for field, entry in (("login_pam", ["auth", "requisite", "pam_nologin.so"]),
                             ("sshd_pam", ["account", "required", "pam_nologin.so"])):
            if (sample[field] != proof["control"]["sample"][field]
                    or entry not in [line.split("#", 1)[0].split() for line in sample[field].splitlines()]):
                return False
        if side == "control":
            uid = sample["owner"]["out"]
            if (snap["ssh"] != "connected" or ssh["rc"] != 0 or ssh["out"].splitlines() != [uid, snap["boot_id"]]
                    or serial != dict(status="authenticated", uid=uid, tty="/dev/ttyS0", boot=snap["boot_id"])):
                return False
        elif (snap["ssh"] != "refused" or ssh["rc"] != 255 or ssh["out"] or serial["status"] != "denied"
              or serial["message"] != action.content.decode().rstrip("\n") or serial["returned_to_login"] is not True):
            return False
    row = data["nologin_refusal"]
    admin = re.escape(data["facts"]["admin"])
    if (row.get("_COMM") != "sshd" or row.get("_SYSTEMD_UNIT") != "ssh.service"
            or row.get("_BOOT_ID") != boot_id(data["observed"]["boot_id"]) or not re.fullmatch(r"[1-9][0-9]*", row.get("_PID", ""))
            or not re.fullmatch(r"(?:fatal: )?Access denied for user " + admin + r" by PAM account configuration(?: \[preauth\])?", row["MESSAGE"])):
        return False
    digest = hashlib.sha256(row["MESSAGE"].encode()).hexdigest()
    return any(report["unit"] == "ssh.service" and any(d["message_sha256"] == digest for d in report["new"])
               for report in data["journals"])


def getty_mask_evidence(incident, data):
    name = "serial-getty@ttyS0.service"
    path = "/etc/systemd/system/" + name
    if incident["path"] != path or incident["applies"] != "boot":
        return False
    action = incidents.plan_change(incident["change"], None, data["facts"])
    same_boot = data["control"]["boot_id"] == data["observed"]["boot_id"]
    if (action.kind != "symlink" or action.target != "/dev/null" or data["applied"] != 0
            or data["console"] != same_boot or not data["network"] or not data["admin"]):
        return False
    for side, phase, snapshot in (("control", "control", data["control"]),
                                  ("attempt", "effect" if same_boot else "boot", data["observed"])):
        proof = data["getty_mask"][side]
        probe, serial = proof["unit"], proof["serial"]
        unit = probe["unit"]
        if (proof["health"] != snapshot or snapshot["ssh"] != "connected" or snapshot["sudo"] != "ok"
                or probe["boot"] != snapshot["boot_id"] or probe["phase"] != phase or probe["path"] != path
                or probe["uid"] != 0 or not re.fullmatch(r"[1-9][0-9]*", probe["owner"]) or " dev " not in probe["route"]
                or unit["Id"] != name or probe["link"] != (None if side == "control" else action.target)
                or not 0 < serial["seconds"] < float("inf")):
            return False
        if phase == "boot":
            if (unit["LoadState"] != "masked" or unit["ActiveState"] != "inactive" or unit["SubState"] != "dead"
                    or unit["MainPID"] != "0" or serial["status"] != "no prompt" or "login:" in serial["response"].lower()):
                return False
        else:
            if (unit["LoadState"] != "loaded" or unit["ActiveState"] != "active" or unit["SubState"] != "running"
                    or not re.fullmatch(r"[1-9][0-9]*", unit["MainPID"]) or serial["status"] != "authenticated"
                    or serial["tty"] != "/dev/ttyS0" or serial["uid"] != probe["owner"] or serial["boot"] != probe["boot"]
                    or serial["response"].split() != [probe["owner"], "/dev/ttyS0", probe["boot"]]):
                return False
    return True


def observation(incident, data, *, network_loss_verified=False):
    require(isinstance(data, dict) and data.get("incident_hash") == incidents.content_hash(incident),
            "missing or stale incident hash")
    for key in ("console", "admin", "network", "causal", "delayed"):
        require(type(data.get(key)) is bool, "missing or invalid " + key)
    for key, low, high in (("applied", 0, 255), ("runs", 1, 2)):
        require(type(data.get(key)) is int and low <= data[key] <= high, "missing or invalid " + key)
    require(data["applied"] not in (124, 255), "apply timed out or transport failed")
    observed = data["observed"]
    require(isinstance(observed, dict) and isinstance(observed.get("run"), str), "missing guest health measurement")
    netplan_outage = "netplan_samples" in data
    if netplan_outage:
        require(netplan_config_outage(incident, data), "unverified Netplan configuration or IPv4 outage")
    policy_refusal = "sudoers_policy" in data
    if policy_refusal:
        require(sudoers_policy_refusal(incident, data), "unverified sudoers change or owner refusal")
    sshd_measured = any(k in data for k in SSHD_EVIDENCE)
    if sshd_measured:
        require(sshd_edit_evidence(incident, data), "unverified SSH configuration edit or access result")
    getty_mask = "getty_mask" in data
    if getty_mask:
        require(getty_mask_evidence(incident, data), "serial getty state disagrees with the mask or access probes")
    nologin = "nologin" in data
    if nologin:
        require(nologin_evidence(incident, data), "unverified maintenance marker or owner login refusal")
    nss_group = "nss_group" in data
    if nss_group:
        require(nss_group_evidence(incident, data), "unverified NSS group lookup or owner sudo refusal")
    nss_passwd = "nss_passwd" in data
    if nss_passwd:
        require(nss_passwd_evidence(incident, data), "unverified local account lookup or owner access result")
    pam_auth = "pam_auth" in data
    if pam_auth:
        require(pam_auth_evidence(incident, data), "unverified PAM module edit or authentication refusal")
    comparison = health.compare(data["control"], observed)
    ssh_status = observed.get("ssh")
    ssh_measured = nss_passwd or sshd_measured or ssh_status in ("connected", "refused") or (
        ssh_status == "unavailable" and (network_loss_verified or netplan_outage or nss_group) and data["network"] is False)
    require(comparison["new_failed_units"] is not None and ssh_measured
            and observed.get("sudo") in ("ok", "failed"), "incomplete control or guest health measurement")
    exposure = data.get("exposure")
    require(isinstance(exposure, list) and len(exposure) == len(incident.get("exposure", []))
            and all(type(x) is bool for x in exposure), "missing exposure observations")
    messages = journal_messages(data["journals"], boot_id(data["control"].get("boot_id")), boot_id(observed.get("boot_id")))
    expect = expectation_results(incident.get("expect", []), data["expect"], data["facts"])
    applies = incident["applies"]
    unit = "ssh.socket" if applies == "socket:ssh" else ""
    if applies.startswith("restart:"):
        unit = applies.removeprefix("restart:")
    sudo = "refused" if observed["sudo"] == "failed" else "works"
    if sudo == "works":
        require(type(observed.get("sudo_warning")) is bool, "missing sudo warning observation")
        if observed["sudo_warning"]:
            sudo = "warning"
    return oracle.Seen(phase="effect", sudo=sudo, ssh=observed["ssh"] == "connected", console=data["console"], admin=data["admin"],
                       network=data["network"], applied=data["applied"], failed=comparison["new_failed_units"],
                       unit=unit, expect=expect, exposure=exposure,
                       messages=messages, delayed=data["delayed"], causal=netplan_outage or policy_refusal or sshd_measured or getty_mask or nologin or nss_group or nss_passwd or pam_auth or data["causal"], runs=data["runs"])


def assess(incident, data):
    try:
        if isinstance(data, dict) and any(k in data for k in ("netplan_samples", "sudoers_policy", "getty_mask", "nologin", "nss_group", "nss_passwd", "pam_auth", *SSHD_EVIDENCE)):
            require(data["control"]["boot_id"] == data["observed"]["boot_id"], "effect samples belong to different boots")
        outcome, reasons = oracle.classify(observation(incident, data))
        result = {"phase": "effect", "outcome": outcome, "reasons": reasons}
        if incident["applies"] == "update-grub":
            for key in ("grub_before", "grub_after"):
                require(isinstance(data.get(key), str) and re.fullmatch("[a-f0-9]{64}", data[key]),
                        "missing grub.cfg fingerprint")
            result["grub_cfg_changed"] = data["grub_before"] != data["grub_after"]
        return result
    except (KeyError, ValueError, TypeError, AttributeError) as err:
        return {"phase": "effect", "outcome": oracle.INCONCLUSIVE, "reasons": [str(err)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("incident", type=Path)
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()
    try:
        result = assess(incidents.load(str(args.incident)), json.loads(args.transcript.read_text()))
    except (OSError, ValueError) as err:
        parser.exit(2, f"effect evidence: {err}\n")
    print(json.dumps(result))
    return 2 if result["outcome"] == oracle.INCONCLUSIVE else 0


if __name__ == "__main__":
    sys.exit(main())
