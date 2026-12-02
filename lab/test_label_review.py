import copy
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
