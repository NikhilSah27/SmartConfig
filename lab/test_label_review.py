import base64
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import incidents
import label_review
import oracle


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.run = self.base / "run"
        self.run.mkdir()
        self.source = self.run / "candidate-labels.json"
        self.evidence = self.run / "measurement.json"
        self.evidence.write_text('{"sample":1}\n')
        self.incs = [dict(id="hosts-alias", consumer="hosts", path="/etc/hosts", harmless=True,
                          change=[{"append": "alias"}], applies="now", fix="restore"),
                     dict(id="hosts-typo", consumer="hosts", path="/etc/hosts",
                          change=[{"append": "typo"}], applies="now", fix="restore")]
        self.labels = oracle.new_labels("a" * 64, "1")
        for inc in self.incs:
            self.add_case(inc)
        self.minimums = patch.object(label_review, "MINIMUMS", {"hosts": 1})
        self.minimums.start()
        self.addCleanup(self.minimums.stop)
        self.signoff = self.base / "signoff"
        self.dest = self.base / "eval" / "labels.json"
        self.dest.parent.mkdir()

    def add_case(self, inc):
        folder = self.run / inc["id"]
        folder.mkdir()
        evidence = ["measurement.json"]

        def save(name, value):
            path = folder / name
            path.write_text(json.dumps(value) + "\n")
            evidence.append(str(path.relative_to(self.run)))

        def journal(name, boot, stamp):
            save(name, {"_BOOT_ID": boot, "_SYSTEMD_UNIT": "demo.service", "PRIORITY": "6",
                        "__MONOTONIC_TIMESTAMP": str(stamp), "MESSAGE": "ready"})

        control = dict(run="guest", ssh="connected", sudo="ok", sudo_warning=False, failed_units=[], boot_id="1" * 32)
        comparison = dict(unit="demo.service", status="compared", new=[], control_boot=control["boot_id"],
                          observed_boot=control["boot_id"], ordered_same_boot=True)
        journal("control.jsonl", control["boot_id"], 1)
        journal("observed.jsonl", control["boot_id"], 2)
        digest = incidents.content_hash(inc)
        data = dict(incident_hash=digest, control=control, observed=control, console=True, admin=True, network=True,
                    delayed=False, causal=False, runs=1, applied=0, expect=[], exposure=[], facts={}, journals=[comparison])
        label = oracle.Label("same", "effect", "none", [])
        if not inc.get("harmless"):
            data["observed"] = dict(control, sudo_warning=True)
            label = oracle.Label("changed", "effect", "warning", ["sudo warns"])
            after = dict(control, boot_id="2" * 32)
            journal("boot-observed.jsonl", after["boot_id"], 1)
            measurements = dict(data, observed=after, journals=[dict(comparison, observed_boot=after["boot_id"],
                                                                      observed_file="boot-observed.jsonl")])
            before = dict(run="guest", console_bytes=[0, 100], console="sclab login: ", boot_id=control["boot_id"],
                          retry=None, journal={"status": "unavailable", "records": []})
            attempt = dict(before, console_bytes=[100, 200], boot_id=after["boot_id"])
            trial = dict(mode="uefi", incident_hash=digest, control=before, attempt=attempt, measurements=measurements)
            save("boot.json", dict(incident_hash=digest, cause="", trials=[trial]))
        save("effect.json", data)
        save("recovery.json", dict(status="healthy", health=control if inc.get("harmless") else after))
        raw = folder / "control-boot.raw"
        raw.write_bytes(b"sclab login: ")
        evidence.append(str(raw.relative_to(self.run)))
        save("control-boot.json", dict(health=control, firmware="uefi", serial_bytes=raw.stat().st_size))
        self.labels["labels"][inc["id"]] = oracle.record(inc, label, evidence)

    def report(self):
        return label_review.review(self.labels, self.incs, "a" * 64, "1", self.run)

    def publish(self):
        self.source.write_text(json.dumps(self.labels))
        return label_review.freeze(self.source, self.incs, "a" * 64, "1", self.signoff, self.dest)

    def test_key_refusal_replay_checks_the_original_process_records(self):
        path = self.run / "ssh.jsonl"
        missing = {"_PID": "19", "_SYSTEMD_UNIT": "ssh.service", "MESSAGE": "lookup"}
        denied = dict(missing, MESSAGE="Failed publickey for owner from client")
        t = dict(refusal=missing, key_refusal=denied, measurements={"journals": [
            {"unit": "ssh.service", "observed_file": path.name}]})
        def write(rows):
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))

        write([missing, denied])
        label_review.check_key_refusal(t, lambda name: self.run / name)
        for rows in ([denied, missing], [dict(missing, _PID="99"), denied],
                     [missing, dict(denied, MESSAGE="Accepted publickey for owner from client"), denied]):
            write(rows)
            with self.assertRaises(ValueError):
                label_review.check_key_refusal(t, lambda name: self.run / name)

    def test_sudoers_replay_checks_native_baseline_and_phase_files(self):
        original = "control policy\n"
        (self.run / "sudoers.control").write_text(original)
        data = dict(control=dict(boot_id="1" * 32), observed=dict(boot_id="2" * 32), facts=dict(admin="owner", hostname="sclab"),
                    journals=[], sudoers_policy=dict(original=original))
        unit = "sc-step7-policy-probe.service"
        def journal(name, boot, messages):
            (self.run / name).write_text("".join(json.dumps(dict(_BOOT_ID=boot, _SYSTEMD_UNIT=unit, PRIORITY="6",
                __MONOTONIC_TIMESTAMP=str(i+1), MESSAGE=m)) + "\n" for i, m in enumerate(messages)))
        for side, phase in (("control", "control"), ("attempt", "boot")):
            sample = {"file": {"phase": phase}, "owner": {"session": phase}}
            data["sudoers_policy"][side] = sample
            for field in sample:
                (self.run / f"{phase}-{field}.json").write_text(json.dumps(sample[field]))
        baseline = ["User owner may run the following commands on sclab:", "/etc/sudoers: parsed OK", "parse-exit=0"]
        journal("control.jsonl", "1"*32, baseline)
        journal("boot.jsonl", "2"*32, ["observed"])
        data["journals"].append(dict(control_boot="1"*32, observed_boot="2"*32, status="compared", unit=unit,
                                     new=[], observed_file="boot.jsonl"))
        label_review.check_journals(data, self.run.joinpath)
        journal("control.jsonl", "1"*32, baseline[1:])
        with self.assertRaises(ValueError):
            label_review.check_journals(data, self.run.joinpath)
        journal("control.jsonl", "1"*32, baseline)
        (self.run / "boot-owner.json").write_text("{}")
        with self.assertRaises(ValueError):
            label_review.check_journals(data, self.run.joinpath)

    def test_valid_sudo_policy_requires_native_group_and_parser_results(self):
        policy = dict(original="original")
        (self.run / "sudoers.control").write_text(policy["original"])
        unit = "sc-step7-policy-probe.service"
        data = dict(control=dict(boot_id="a"*32), observed=dict(boot_id="b"*32), facts=dict(admin="owner", hostname="sclab"),
                    journals=[dict(unit=unit, observed_file="boot.jsonl")], sudoers_policy=policy)
        def write(phase, messages):
            (self.run / (phase + ".jsonl")).write_text("".join(json.dumps(dict(_SYSTEMD_UNIT=unit, MESSAGE=m)) + "\n"
                                                               for m in messages))
        granted = "User owner may run the following commands on sclab:"
        denied = "User owner is not allowed to run sudo on sclab."
        common = ["owner sudo", "/etc/sudoers: parsed OK", "parse-exit=0"]
        for side, phase, decision in (("control", "control", granted), ("attempt", "boot", denied)):
            sample = dict(file=dict(phase=phase), owner=dict(groups=["owner","sudo"]), parsed=True)
            policy[side] = sample
            for field in ("file", "owner"):
                (self.run / f"{phase}-{field}.json").write_text(json.dumps(sample[field]))
            write(phase, [decision, *common])
        label_review.check_sudoers_policy(data, self.run.joinpath)
        for messages in ([denied, *common[1:]], [denied, *common[:-1]], [denied, *common, "parse-exit=1"],
                         [granted, *common]):
            write("boot", messages)
            with self.subTest(messages=messages), self.assertRaises(ValueError):
                label_review.check_sudoers_policy(data, self.run.joinpath)

    def test_dropin_replay_binds_both_serial_probes_and_the_daemon_process(self):
        unit = "ssh.service"
        messages = ["bad option", "terminating"]
        proof, files = {}, {}
        data = dict(sshd_dropin=proof, sshd_dropin_files=files, journals=[])
        for side in ("control", "attempt"):
            sample = {"boot": side}
            post = {"parser": {"err": "\n".join(messages)}}
            proof[side] = dict(sample=sample, post=post, ssh={"rc": 255})
            files[side] = {field: f"{side}-{field}" for field in ("sample", "post", "owner")}
            for field, prefix in (("sample", b"SC-RESULT="), ("post", b"SC-POST=")):
                (self.run / files[side][field]).write_bytes(prefix + base64.b64encode(json.dumps(proof[side][field]).encode()))
            (self.run / files[side]["owner"]).write_text(json.dumps(dict(sample, ssh={"rc": 255}, console_seconds=1)))
        journal = self.run / "attempt.jsonl"
        report = dict(unit=unit, observed_file=journal.name, control_boot="1"*32, observed_boot="2"*32)
        data["journals"] = [report]
        row = dict(_BOOT_ID="2"*32, _COMM="sshd", _SYSTEMD_UNIT=unit, _PID="42", _SYSTEMD_INVOCATION_ID="a"*32, PRIORITY="3")
        def write(pid):
            journal.write_text(json.dumps(dict(row, MESSAGE=messages[0])) + "\n" +
                               json.dumps(dict(row, _PID=pid, MESSAGE=messages[1])) + "\n")
        (self.run / "control.jsonl").write_text(json.dumps(dict(row, _BOOT_ID="1"*32, MESSAGE="listening")))
        report.update(status="compared", new=[dict(priority=3, message_sha256=h) for h in
                      sorted(hashlib.sha256(m.encode()).hexdigest() for m in messages)])
        write("43")
        with self.assertRaises(ValueError):
            label_review.check_journals(data, self.run.joinpath)
        write("42")
        label_review.check_journals(data, self.run.joinpath)
        main = dict(data)
        main["sshd_config"] = main.pop("sshd_dropin")
        main["sshd_config_files"] = dict(main.pop("sshd_dropin_files"), original="stock.sshd_config")
        main["sshd_original"] = "X11Forwarding yes\n"
        original = self.run / "stock.sshd_config"
        original.write_text(main["sshd_original"])
        label_review.check_journals(main, self.run.joinpath)
        original.write_text("X11Forwarding no\n")
        with self.assertRaises(ValueError):
            label_review.check_journals(main, self.run.joinpath)
        proof["attempt"]["ssh"]["rc"] = 0
        with self.assertRaises(ValueError):
            label_review.check_journals(data, self.run.joinpath)

    def test_grub_capture_binds_the_control_and_the_menu_to_the_original_reboot(self):
        menu = b"GNU GRUB  version 2.12\n*Ubuntu\n"
        def capture(name):
            control = name.encode()+b"\nsclab login: "
            prefix = control+b"\n[   42.00] reboot: Restarting system\r\n"
            stream = prefix+menu
            record = dict(console_bytes=[len(prefix), len(stream)], console=menu.decode())
            digest = label_review.grub_reboot_capture(stream, record, menu, control)
            return digest, record, stream, control
        first, record, stream, control = capture("first")
        second, *_ = capture("second")
        self.assertNotEqual(first, second)
        for source, bounded, initial in ((stream, menu, b"another control"), (stream, menu+b"x", control),
                                         (stream.replace(b"Restarting", b"Continuing"), menu, control)):
            with self.assertRaises(ValueError):
                label_review.grub_reboot_capture(source, record, bounded, initial)

    def test_passwd_provider_review_binds_console_refusal_and_original_config(self):
        config = "passwd: files systemd\n"
        data = {"journals": [], "nss_passwd": {}, "nss_passwd_files": {}}
        for side in ("attempt", "control"):
            files = data["nss_passwd_files"][side] = {}
            proof = data["nss_passwd"][side] = {"sample": {"config": config}, "owner": {}}
            for name in proof:
                files[name] = f"{side}-{name}.json"
                (self.run / files[name]).write_text(json.dumps(proof[name]))
        data["nss_passwd_files"]["control"]["config"] = "stock"
        data["nss_passwd_files"]["attempt"]["denial"] = "serial.raw"
        stock, raw = self.run / "stock", self.run / "serial.raw"
        stock.write_text(config)
        raw.write_bytes(b"Login incorrect\r\n\r\nsclab login:")
        label_review.check_journals(data, self.run.joinpath)
        raw.write_bytes(b"Password:")
        with self.assertRaisesRegex(ValueError, "serial refusal"):
            label_review.check_journals(data, self.run.joinpath)
        raw.write_bytes(b"Login incorrect\r\n\r\nsclab login:")
        stock.write_text("passwd: systemd\n")
        with self.assertRaisesRegex(ValueError, "NSS control"):
            label_review.check_journals(data, self.run.joinpath)

    def test_sudo_replay_requires_original_config_and_native_sudo_row(self):
        files, proof = {}, {}
        for side in ("control", "attempt"):
            proof[side] = {"owner": {"uid": 1000}, "sample": {"config": "group: files systemd\n"}}
            files[side] = {}
            for field, record in proof[side].items():
                name = f"{side}-{field}.json"
                files[side][field] = name
                (self.run / name).write_text(json.dumps(record))
        files["control"]["config"] = "stock"
        stock = self.run / "stock"
        stock.write_text(proof["control"]["sample"]["config"])
        row = dict(_BOOT_ID="b"*32, _EXE="/usr/bin/sudo", _PID="123", PRIORITY="3", MESSAGE="native refusal")
        (self.run / "control.jsonl").write_text(json.dumps(dict(row, _BOOT_ID="a"*32, MESSAGE="control")))
        observed = self.run / "observed.jsonl"
        observed.write_text(json.dumps(row))
        report = dict(unit="/usr/bin/sudo", control_boot="a"*32, observed_boot="b"*32, observed_file=observed.name,
                      new=[dict(priority=3, message_sha256=hashlib.sha256(row["MESSAGE"].encode()).hexdigest())])
        files["attempt"]["denial"] = "serial.raw"
        (self.run / "serial.raw").write_bytes(b"Login incorrect\r\nsclab login:")
        for key, refusal, config_error in (("nss_group", "nss_group_refusal", "NSS control"),
                                           ("pam_auth", "pam_refusal", "PAM control")):
            with self.subTest(evidence=key):
                data = {key: proof, key + "_files": files, refusal: row, "journals": [report]}
                observed.write_text(json.dumps(row))
                stock.write_text(proof["control"]["sample"]["config"])
                label_review.check_journals(data, self.run.joinpath)
                stock.write_text("unrelated configuration\n")
                with self.assertRaisesRegex(ValueError, config_error):
                    label_review.check_journals(data, self.run.joinpath)
                stock.write_text(proof["control"]["sample"]["config"])
                observed.write_text(json.dumps(dict(row, _PID="456")))
                with self.assertRaisesRegex(ValueError, "native sudo refusal"):
                    label_review.check_journals(data, self.run.joinpath)

    def test_nologin_replay_requires_the_cited_account_refusal(self):
        fields, files = {}, {}
        for side in ("control", "attempt"):
            fields[side], files[side] = {}, {}
            for field in ("sample", "owner"):
                name = side + "-" + field + ".json"
                fields[side][field] = {"source": name}
                files[side][field] = name
                (self.run / name).write_text(json.dumps(fields[side][field]))
        fields["attempt"]["owner"]["serial"] = {"message": "Maintenance."}
        (self.run / files["attempt"]["owner"]).write_text(json.dumps(fields["attempt"]["owner"]))
        files["attempt"]["console_denial"] = "denial.raw"
        serial = self.run / "denial.raw"
        serial.write_bytes(b"Maintenance.\r\n\r\nLogin incorrect\r\nsclab login: ")
        message = "fatal: Access denied for user owner by PAM account configuration [preauth]"
        row = dict(_BOOT_ID="b"*32, _SYSTEMD_UNIT="ssh.service", _PID="123", _COMM="sshd", PRIORITY="3", MESSAGE=message)
        before = dict(row, _BOOT_ID="a"*32, MESSAGE="control")
        (self.run / "control.jsonl").write_text(json.dumps(before))
        observed = self.run / "observed.jsonl"
        observed.write_text(json.dumps(row))
        report = dict(unit="ssh.service", control_boot="a"*32, observed_boot="b"*32, observed_file=observed.name,
                      new=[dict(priority=3, message_sha256=hashlib.sha256(message.encode()).hexdigest())])
        data = dict(nologin=fields, nologin_files=files, nologin_refusal=row, journals=[report])
        label_review.check_journals(data, self.run.joinpath)
        original = serial.read_bytes()
        serial.write_bytes(original.replace(b"Maintenance.", b"Other notice"))
        with self.assertRaisesRegex(ValueError, "serial refusal"):
            label_review.check_journals(data, self.run.joinpath)
        serial.write_bytes(original)
        observed.write_text(json.dumps(dict(row, _PID="456")))
        with self.assertRaisesRegex(ValueError, "native SSH account refusal"):
            label_review.check_journals(data, self.run.joinpath)

    def test_getty_mask_replay_compares_both_sets_of_probe_files(self):
        samples, files = {}, {}
        for side in ("control", "attempt"):
            samples[side], files[side] = {}, {}
            for field in ("health", "unit", "serial"):
                name = side + "-" + field + ".json"
                files[side][field] = name
                samples[side][field] = {"sample": name}
                (self.run / name).write_text(json.dumps(samples[side][field]))
        data = dict(getty_mask=samples, getty_mask_files=files, journals=[])
        label_review.check_journals(data, self.run.joinpath)
        for side in files:
            for field, name in files[side].items():
                p = self.run / name
                original = p.read_text()
                p.write_text("{}")
                with self.subTest(side=side, field=field), self.assertRaises(ValueError):
                    label_review.check_journals(data, self.run.joinpath)
                p.write_text(original)

    def test_ssh_listener_requires_completed_socket_starts_in_both_journals(self):
        unit = "ssh.socket"
        report = dict(unit=unit, control_file="control", observed_file="attempt",
                      control_boot="1"*32, observed_boot="2"*32)
        row = dict(_PID="1", _COMM="systemd", _SYSTEMD_UNIT="init.scope", UNIT=unit,
                   JOB_TYPE="start", JOB_RESULT="done", MESSAGE_ID="39f53479d3a045ac8e11786248231fbf")
        for side in ("control", "observed"):
            (self.run / report[side+"_file"]).write_text(json.dumps(dict(row, _BOOT_ID=report[side+"_boot"])))
        label_review.check_socket_starts(report, self.run.joinpath)
        for side in ("control", "observed"):
            p = self.run / report[side+"_file"]
            saved = p.read_text()
            for wrong in (dict(_PID="2"), dict(UNIT="ssh.service"), dict(JOB_RESULT="failed"), dict(_BOOT_ID="3"*32)):
                with self.subTest(side=side, wrong=wrong):
                    p.write_text(json.dumps(dict(json.loads(saved), **wrong)))
                    with self.assertRaises(ValueError):
                        label_review.check_socket_starts(report, self.run.joinpath)
            p.write_text(saved)

    def test_single_fatal_ssh_value_error_requires_a_native_service_record(self):
        self.check_single_fatal_ssh_record('/etc/ssh/sshd_config line 1: unsupported option "yess".')

    def test_single_fatal_ssh_scope_error_requires_a_native_service_record(self):
        self.check_single_fatal_ssh_record("/etc/ssh/sshd_config line 4: Directive 'UseDNS' is not allowed within a Match block")

    def check_single_fatal_ssh_record(self, message):
        original = "#PermitRootLogin prohibit-password\n"
        (self.run / "stock").write_text(original)
        files = dict(original="stock")
        proof = {}
        for side in ("control", "attempt"):
            sample = dict(phase=side)
            post = dict(parser=dict(err=message if side == "attempt" else ""))
            ssh = dict(rc=255 if side == "attempt" else 0)
            proof[side] = dict(sample=sample, post=post, ssh=ssh)
            files[side] = {k: side + "-" + k for k in ("sample", "post", "owner")}
            for k, prefix in (("sample", b"SC-RESULT="), ("post", b"SC-POST=")):
                (self.run / files[side][k]).write_bytes(prefix + base64.b64encode(json.dumps(proof[side][k]).encode()))
            (self.run / files[side]["owner"]).write_text(json.dumps(dict(sample, ssh=ssh, console_seconds=1)))
        report = dict(unit="ssh.service", observed_file="observed.jsonl", observed_boot="a"*32)
        data = dict(sshd_config=proof, sshd_config_files=files, sshd_original=original, journals=[report])
        row = dict(_COMM="sshd", _SYSTEMD_UNIT="ssh.service", _BOOT_ID="a"*32, _SYSTEMD_INVOCATION_ID="b"*32,
                   _PID="123", MESSAGE=message)
        journal = self.run / report["observed_file"]
        journal.write_text(json.dumps(row))
        label_review.check_ssh_evidence(data, self.run.joinpath)
        for wrong in (dict(_COMM="logger"), dict(_SYSTEMD_UNIT="ssh.socket"), dict(_BOOT_ID="c"*32),
                      dict(_PID=""), dict(_SYSTEMD_INVOCATION_ID=""), dict(MESSAGE="unrelated error")):
            with self.subTest(wrong=wrong):
                journal.write_text(json.dumps(dict(row, **wrong)))
                with self.assertRaises(ValueError):
                    label_review.check_ssh_evidence(data, self.run.joinpath)

    def test_sudo_group_replay_binds_console_samples_and_journal_row(self):
        samples = {"control": {"boot": "a"}, "attempt": {"boot": "b"}}
        names = {side: side + ".raw" for side in samples}
        row = {"MESSAGE": "native refusal", "_EXE": "/usr/bin/sudo"}
        t = dict(sudo_group=samples, sudo_group_files=names, refusal=row,
                 measurements={"journals": [{"observed_file": "boot.jsonl"}]})
        for side, sample in samples.items():
            (self.run / names[side]).write_bytes(b"SC-SAMPLE=" + base64.b64encode(json.dumps(sample).encode()) + b"\r\n")
        journal = self.run / "boot.jsonl"
        journal.write_text(json.dumps(row) + "\n")
        label_review.check_sudo_group(t, self.run.joinpath)
        journal.write_text(json.dumps(dict(row, _EXE="/usr/bin/logger")) + "\n")
        with self.assertRaises(ValueError):
            label_review.check_sudo_group(t, self.run.joinpath)
        journal.write_text(json.dumps(row) + "\n")
        t["sudo_group"]["attempt"] = samples["control"]
        with self.assertRaises(ValueError):
            label_review.check_sudo_group(t, self.run.joinpath)

    def test_netplan_host_observation_must_match_the_serial_boot(self):
        samples = {"control": {"boot": "a", "owner": {"out": "1000"}},
                   "attempt": {"boot": "b", "owner": {"out": "1000"}}}
        serial = {side: side + ".raw" for side in samples}
        owners = {side: side + ".json" for side in samples}
        trial = dict(netplan_samples=samples, netplan_serial_files=serial, netplan_owner_files=owners,
                     measurements={"control": {"ssh": "connected"}, "observed": {"ssh": "unavailable"}})
        for side, sample in samples.items():
            (self.run / serial[side]).write_bytes(b"SC-RESULT=" + base64.b64encode(json.dumps(sample).encode()) + b"\n")
            result = (dict(rc=0, out="1000\na", err="", timeout=False) if side == "control"
                      else dict(rc=255, out="", err="Connection timed out during banner exchange", timeout=False))
            (self.run / owners[side]).write_text(json.dumps(dict(sample, ssh=result)))
        label_review.check_netplan_samples(trial, self.run.joinpath)
        trial["netplan_owner_files"]["attempt"] = owners["control"]
        with self.assertRaises(ValueError):
            label_review.check_netplan_samples(trial, self.run.joinpath)

    def test_gateway_evidence_requires_both_native_lookup_windows(self):
        unit = "sc-step7-route-check.service"
        probe = dict(outside=dict(argv=["ip", "-4", "route", "get", "192.0.2.1"], err="Network is unreachable"))
        trial = dict(gateway_probe=probe, measurements=dict(journals=[dict(
            unit=unit, control_file="before.jsonl", observed_file="after.jsonl")]))
        receipt = self.run / "gateway-probe.json"
        receipt.write_text(json.dumps(probe))
        def journal(name, msgs):
            (self.run / name).write_text("".join(json.dumps(dict(_SYSTEMD_UNIT=unit, MESSAGE=m)) + "\n" for m in msgs))
        journal("before.jsonl", ["192.0.2.1 via 10.0.2.2 dev eth0", "route-exit=0"])
        journal("after.jsonl", ["Network is unreachable", "route-exit=2"])
        label_review.check_gateway_probe(trial, self.run.joinpath)
        receipt.write_text("{}")
        with self.assertRaises(ValueError):
            label_review.check_gateway_probe(trial, self.run.joinpath)
        receipt.write_text(json.dumps(probe))
        journal("before.jsonl", ["route-exit=0"])
        with self.assertRaises(ValueError):
            label_review.check_gateway_probe(trial, self.run.joinpath)

    def test_quiet_unit_coverage_replays_only_with_matching_completion(self):
        folder = self.run / "hosts-alias"
        path = folder / "effect.json"
        data = json.loads(path.read_text())
        report = data["journals"][0]
        marker = {"_BOOT_ID": report["control_boot"], "_PID": "1", "_COMM": "systemd",
                  "_SYSTEMD_UNIT": "init.scope", "UNIT": report["unit"], "JOB_TYPE": "start",
                  "JOB_RESULT": "done", "MESSAGE_ID": "39f53479d3a045ac8e11786248231fbf",
                  "__MONOTONIC_TIMESTAMP": "1"}
        (folder / "control.jsonl").write_text(json.dumps(marker))
        for option, count in [(False, 1), ("true", 1), (True, 2)]:
            with self.subTest(option=option):
                report["manager_completion"] = option
                path.write_text(json.dumps(data))
                self.assertEqual(self.report()["usable"], count)
        (folder / "control.jsonl").write_text(json.dumps(dict(marker, UNIT="unrelated.service")))
        self.assertEqual(self.report()["usable"], 1)

    def test_firmware_replay_requires_matching_raw_serial_and_byte_count(self):
        raw = self.run / "observed-boot.raw"
        raw.write_bytes(b"error: syntax error.\r\n")
        size = raw.stat().st_size
        record = dict(console=label_review.vm.plain_text(raw.read_bytes()), console_bytes=[75, 75 + size])
        label_review.check_raw_console(record, raw)
        for invalid in (dict(record, console="other"), dict(record, console_bytes=[75, 76])):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                label_review.check_raw_console(invalid, raw)

    def test_firmware_review_refuses_a_copy_of_the_control_for_another_boot(self):
        inc = dict(self.incs[1], id="menu", path="/boot/grub/custom.cfg", applies="boot")
        self.add_case(inc)
        folder = self.run / "menu"
        record = self.labels["labels"]["menu"]
        raw = (b'BdsDxe: starting Boot0007 "Ubuntu" from HD(15)/\\EFI\\ubuntu\\shimx64.efi\r\n'
               b'EFI stub: Loaded initrd from LINUX_EFI_INITRD_MEDIA_GUID device path\r\nsclab login: ')
        (folder / "control-boot.raw").write_bytes(raw)
        (folder / "observed-boot.raw").write_bytes(raw)
        size = len(raw)
        meta = json.loads((folder / "control-boot.json").read_text())
        (folder / "control-boot.json").write_text(json.dumps(dict(meta, serial_bytes=size)))
        data = json.loads((folder / "boot.json").read_text())
        for index, side in enumerate(("control", "attempt")):
            data["trials"][0][side].update(console_bytes=[index * size, (index + 1) * size],
                                           console=label_review.vm.plain_text(raw))
        (folder / "boot.json").write_text(json.dumps(data))
        paths = [self.run / name for name in record["evidence"]] + [folder / "observed-boot.raw"]
        with self.assertRaisesRegex(ValueError, "reused raw"):
            label_review.replay(inc, record, paths)

    def test_default_target_replay_checks_both_original_serial_windows(self):
        inc = dict(self.incs[1], id="target", path="/etc/systemd/system/default.target", applies="boot",
                   change=[{"symlink": "/usr/lib/systemd/system/graphical.target"}])
        self.add_case(inc)
        folder = self.run / "target"
        record = self.labels["labels"]["target"]
        data = json.loads((folder / "boot.json").read_text())
        size = 0
        for side, filename, stamp in (("control", "control-boot.raw", 2), ("attempt", "observed-boot.raw", 3)):
            raw = (f"[    0.000000] Linux version 6.8.0\r\n"
                   f"[    1.000000] systemd[1]: systemd 255 running in system mode (+PAM)\r\n"
                   f"[    {stamp}.000000] systemd[1]: Queued start job for default target graphical.target.\r\n"
                   f"sclab login: ").encode()
            (folder / filename).write_bytes(raw)
            data["trials"][0][side].update(console=label_review.vm.plain_text(raw),
                                           console_bytes=[size, size + len(raw)])
            size += len(raw)
        meta = json.loads((folder / "control-boot.json").read_text())
        meta["serial_bytes"] = (folder / "control-boot.raw").stat().st_size
        (folder / "control-boot.json").write_text(json.dumps(meta))
        paths = [self.run / name for name in record["evidence"]] + [folder / "observed-boot.raw"]
        (folder / "boot.json").write_text(json.dumps(data))
        label_review.replay(inc, record, paths)
        for side in ("control", "attempt"):
            with self.subTest(side=side):
                changed = copy.deepcopy(data)
                changed["trials"][0][side]["console"] += "canned evidence"
                (folder / "boot.json").write_text(json.dumps(changed))
                with self.assertRaisesRegex(ValueError, "raw serial"):
                    label_review.replay(inc, record, paths)

    def test_emergency_replay_requires_both_original_serial_windows(self):
        inc = dict(self.incs[1], id="data-volume", path="/etc/fstab",
                   change=[{"append": "LABEL=backup"}], applies="fstab-now")
        self.add_case(inc)
        folder = self.run / inc["id"]
        record = self.labels["labels"][inc["id"]]
        boot = json.loads((folder / "boot.json").read_text())
        template = boot["trials"][0]
        boot.update(cause="backup", trials=[])
        failure = "[ TIME ] Timed out waiting for device /dev/disk/by-label/backup."
        record.update(outcome="emergency", when="boot", severity="blocker", reasons=[failure, failure])
        paths = [self.run / name for name in record["evidence"]]
        for index in (1, 2):
            control_name = "control-boot.raw" if index == 1 else "second-control.raw"
            attempt_name = f"failure-{index}.raw"
            control = (f"guest {index}\nsclab login: " if index == 2 else "sclab login: ").encode()
            attempt = (f"guest {index}\n{failure}\n[DEPEND] Dependency failed for local-fs.target"
                       " - Local File Systems.\nYou are in emergency mode.\n").encode()
            trial = dict(mode="uefi", incident_hash=boot["incident_hash"])
            for side, name, raw, start, bid in (("control", control_name, control, 0, str(index) * 32),
                                                 ("attempt", attempt_name, attempt, len(control), None)):
                path = folder / name
                path.write_bytes(raw)
                if path not in paths:
                    paths.append(path)
                trial[side] = dict(template[side], run="guest" if index == 1 else "second", boot_id=bid,
                                   console_bytes=[start, start + len(raw)], console=label_review.vm.plain_text(raw),
                                   serial_file=name)
            boot["trials"].append(trial)
        (folder / "boot.json").write_text(json.dumps(boot))
        label_review.replay(inc, record, paths)
        missing = folder / "failure-2.raw"
        with self.assertRaisesRegex(ValueError, "failure-2.raw"):
            label_review.replay(inc, record, [path for path in paths if path != missing])
        missing.write_bytes((folder / "failure-1.raw").read_bytes())
        with self.assertRaisesRegex(ValueError, "raw serial"):
            label_review.replay(inc, record, paths)
        boot["trials"][1]["attempt"]["console"] = boot["trials"][0]["attempt"]["console"]
        (folder / "boot.json").write_text(json.dumps(boot))
        with self.assertRaisesRegex(ValueError, "reused raw"):
            label_review.replay(inc, record, paths)

    def test_counts_measured_outcomes(self):
        r = self.report()
        self.assertTrue(r["ready"])
        self.assertEqual(r["consumers"]["hosts"], dict(breaking=1, harmless=1, required_breaking=1))
        rec = self.labels["labels"]["hosts-typo"]
        rec.update(outcome="same", severity="none", reasons=[])
        path = self.run / "hosts-typo" / "effect.json"
        data = json.loads(path.read_text())
        data["observed"]["sudo_warning"] = False
        path.write_text(json.dumps(data))
        report = self.report()
        self.assertEqual(report["usable"], 2)
        self.assertFalse(report["ready"])
        self.assertEqual(report["below_minimum"], ["hosts"])
        self.assertEqual(report["consumers"]["hosts"]["breaking"], 0)

    def test_missing_inconclusive_unexpected_and_stale(self):
        del self.labels["labels"]["hosts-typo"]
        self.assertIn("no label", self.report()["issues"]["hosts-typo"])
        rec = self.labels["labels"]["hosts-alias"]
        for fields in ({"hash":"old"}, {"outcome":"inconclusive"}, {"severity":"blocker"},
                       {"when":"boot"}, {"outcome":"novel"}, {"reasons":None}):
            with self.subTest(fields=fields), patch.dict(rec, fields):
                self.assertIn("hosts-alias", self.report()["issues"])
        self.labels["labels"]["unknown"] = copy.deepcopy(rec)
        self.assertIn("unknown", self.report()["issues"])
        self.labels["image_sha256"] = "b" * 64
        self.assertFalse(self.report()["ready"])

    def test_harmless_must_measure_same(self):
        self.labels["labels"]["hosts-alias"].update(outcome="changed",severity="warning")
        self.assertIn("hosts-alias", self.report()["issues"])

    def test_requires_contained_nonempty_evidence(self):
        outside = self.base / "outside"
        outside.write_text("outside")
        (self.run / "link").symlink_to(outside)
        (self.run / "empty").touch()
        for refs in ([], ["missing"], ["empty"], ["../outside"], [str(outside)], ["link"], [False]):
            with self.subTest(refs=refs), patch.dict(self.labels["labels"]["hosts-alias"],evidence=refs):
                self.assertIn("hosts-alias", self.report()["issues"])

    def test_freeze_preserves_evidence_and_handles_a_retry(self):
        archive = self.publish()
        self.assertEqual((archive / "measurement.json").read_bytes(), self.evidence.read_bytes())
        self.assertRegex(archive.name, r"^eval-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{24}$")
        first = json.loads(self.dest.read_text())
        self.assertEqual(first["evidence_archive"], archive.name)
        self.assertEqual(first["labels"], self.labels["labels"])
        self.assertEqual(self.publish(), archive)
        (archive / "measurement.json").write_text("changed")
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(json.loads(self.dest.read_text()), first)

    def test_partial_source_cannot_replace_frozen_labels(self):
        self.publish()
        previous = self.dest.read_bytes()
        self.evidence.unlink()
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(self.dest.read_bytes(), previous)

    def test_freeze_requires_the_measurements_to_support_the_label(self):
        inc = self.incs[1]
        folder = self.run / inc["id"]
        path = folder / "effect.json"
        data = json.loads(path.read_text())
        data["observed"]["sudo_warning"] = False
        path.write_text(json.dumps(data))
        self.assertFalse(self.report()["ready"])
        with self.assertRaises(ValueError):
            self.publish()

    def test_missing_boot_or_recovery_and_bad_control_block_review(self):
        rec = self.labels["labels"]["hosts-typo"]
        for suffix in ("boot.json", "recovery.json"):
            with patch.dict(rec, evidence=[s for s in rec["evidence"] if not s.endswith("/"+suffix)]):
                self.assertIn("hosts-typo", self.report()["issues"])
        (self.run / "hosts-typo" / "control-boot.raw").write_bytes(b"You are in emergency mode.\nsclab login: ")
        self.assertIn("hosts-typo", self.report()["issues"])

    def test_repair_cannot_reuse_the_pre_reboot_health_snapshot(self):
        folder = self.run / "hosts-typo"
        path = folder / "recovery.json"
        recovery = json.loads(path.read_text())
        control = json.loads((folder / "effect.json").read_text())["control"]
        for boot in [control["boot_id"], None, "invalid"]:
            with self.subTest(boot=boot):
                recovery["health"]["boot_id"] = boot
                path.write_text(json.dumps(recovery))
                self.assertIn("hosts-typo", self.report()["issues"])
        recovery["health"]["boot_id"] = "3" * 32  # A fresh boot after repair.
        path.write_text(json.dumps(recovery))
        self.assertTrue(self.report()["ready"])

    def test_review_published_labels_after_original_run_is_gone(self):
        archive = self.publish()
        self.evidence.unlink()
        result = label_review.review_source(self.dest, self.incs, "a" * 64, "1", self.signoff)
        self.assertTrue(result["ready"])
        (archive / "measurement.json").write_text("not the archived bytes")
        with self.assertRaisesRegex(ValueError, "checksum"):
            label_review.review_source(self.dest, self.incs, "a" * 64, "1", self.signoff)

    def test_archive_replays_the_bytes_it_will_publish(self):
        original = label_review.review

        def change_after_review(*args):
            r = original(*args)
            if args[-1] == self.run:
                path = self.run / "hosts-alias" / "effect.json"
                data = json.loads(path.read_text())
                data["applied"] = 1
                path.write_text(json.dumps(data))
            return r

        with patch.object(label_review, "review",side_effect=change_after_review):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertFalse(self.dest.exists())

    def test_published_source_can_be_refrozen_without_the_run(self):
        archive = self.publish()
        self.evidence.unlink()
        self.assertEqual(label_review.freeze(self.dest, self.incs, "a" * 64, "1", self.signoff,self.dest), archive)

    def test_false_explanation_and_unhealthy_repair_are_rejected(self):
        with patch.dict(self.labels["labels"]["hosts-alias"], reasons=["unsupported finding"]):
            self.assertIn("hosts-alias", self.report()["issues"])
        p = self.run / "hosts-alias" / "recovery.json"
        recovery = json.loads(p.read_text())
        recovery["health"]["failed_units"] = ["unexpected.service"]
        p.write_text(json.dumps(recovery))
        self.assertIn("hosts-alias", self.report()["issues"])

    def test_journal_delta_must_match_the_cited_raw_records(self):
        path = self.run / "hosts-alias" / "observed.jsonl"
        row = json.loads(path.read_text())
        row.update(PRIORITY="4", MESSAGE="new warning")
        path.write_text(json.dumps(row) + "\n")
        self.assertIn("hosts-alias", self.report()["issues"])
