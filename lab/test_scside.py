import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import scside


PATH = "/etc/hosts"


def check(rows="", status="checked", rc=0):
    return {"rc": rc, "out": f"file\t{PATH}\t{status}\t-\n" + rows, "err": ""}


def finding(line, key="-", text="duplicate alias"):
    return f"finding\thosts-rule\twarning\t{PATH}\t{line}\t{key}\t{text}\n"


class CheckDeltaTests(unittest.TestCase):
    def test_duplicate_finding_moves_and_gains_an_occurrence(self):
        self.assertEqual(scside.check_delta(PATH, check(finding(2)), check(finding(4) + finding(8))),
                         [{"severity": "warning", "line": 8, "rule": "hosts-rule"}])

    def test_key_and_text_are_part_of_identity(self):
        for row in (finding(2, "0123456789abcdef"), finding(2, text="other")):
            with self.subTest(row=row):
                self.assertEqual(len(scside.check_delta(PATH, check(finding(2)), check(row))), 1)

    def test_incomplete_or_absent_file_record(self):
        for sample in (check(status="incomplete"), {"rc": 0, "out": "", "err": ""}):
            with self.assertRaises(ValueError):
                scside.check_delta(PATH, check(), sample)

    def test_accepts_error_exit_with_blocker(self):
        sample = check(finding("-").replace("warning", "blocker"), rc=2)
        self.assertEqual(scside.check_delta(PATH, check(), sample)[0]["line"], None)

    def test_finding_for_wrong_file_rejected(self):
        with self.assertRaises(ValueError):
            scside.check_delta(PATH, check(), check(finding(5).replace(PATH, "/other")))

    def test_unexplained_nonzero_exit(self):
        with self.assertRaises(ValueError):
            scside.check_delta(PATH, check(), check(rc=2))


class WatchTests(unittest.TestCase):
    def test_matches_findings_to_row(self):
        messages = ["T3 /etc/hosts: changed (123456)",
                    "T3 /etc/hosts: check: warning hosts-rule, line 6: details (123456)",
                    "T3 /etc/hosts: check: error earlier: details (abcdef)"]
        self.assertEqual(scside.watcher_findings(PATH,"123456",messages),
                         [{"severity":"warning", "rule":"hosts-rule", "line":6}])

    def test_creation_and_mode_events_match_the_version(self):
        for event in ("created", "mode 0640->0644"):
            with self.subTest(event=event):
                messages = [f"T3 {PATH}: {event} (123456)"]
                self.assertEqual(scside.watcher_findings(PATH, "123456", messages, event=event), [])
                with self.assertRaises(ValueError):
                    scside.watcher_findings(PATH, "123456", messages)

    def test_empty_or_truncated_is_not_clean(self):
        for messages in ([], ["T3 /etc/hosts: changed (123456)", "T3 /etc/hosts: check: 3 more (sc check /etc/hosts)"]):
            with self.assertRaises(ValueError):
                scside.watcher_findings(PATH,"123456",messages)


class SavedEditReplayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)/"hosts-gateway-name"/"attempt-1"
        self.folder.mkdir(parents=True)
        self.inc = scside.incidents.load(str(Path(scside.vm.REPO)/"eval/incidents/hosts/hosts-gateway-name.json"))
        stock = b"127.0.0.1 localhost\n"
        candidate = scside.incidents.plan_change(self.inc["change"], stock, {}).content
        snapshot = {"run": "fake", "boot_id": "ddd2c533-736e-4c69-b5ba-8180458c4792",
                    "ssh": "connected", "sudo": "ok", "sudo_warning": False, "failed_units": []}
        def row(ident, origin):
            return f"{ident}  2026-12-03 10:00  {origin}  /etc/hosts  20  changed\n"
        event = {"_BOOT_ID": snapshot["boot_id"].replace("-", ""), "_SYSTEMD_UNIT": "scd.service",
                 "_EXE": "/usr/sbin/sc", "MESSAGE": "T3 /etc/hosts: changed (333333)"}
        outputs = {"status": "scd: running (pid 1)", "space": str(256*1024**2),
                   "stock": base64.b64encode(stock).decode(), "stock-log": row("111111","auto"),
                   "edit": "saved /etc/hosts as 222222 (before: 111111)\ntakes effect at once\n",
                   "pre-external-log": row("222222","edit"), "external-log": row("333333","auto"),
                   "watch": json.dumps(event), "restore": "restored /etc/hosts from 111111 (mode 0644)",
                   "stock-check": check()["out"], "check": check()["out"]}
        outputs["undo-edit"] = outputs["restore"]
        for name in ("stock-snapshot","before-external","restored"):
            outputs[name] = hashlib.sha256(stock).hexdigest()
        for name in ("after-edit","after-external","external-snapshot"):
            outputs[name] = hashlib.sha256(candidate).hexdigest()
        for name, out in outputs.items():
            self.write(name, {"rc":0,"out":out,"err":""})
        self.write("health-before",snapshot)
        self.write("recovery",{"status":"healthy","health":snapshot})

    def write(self, name, data):
        (self.folder/(name+".json")).write_text(json.dumps(data))

    def test_full_fake_guest(self):
        result = scside.replay(self.folder,self.inc)
        self.assertEqual(result["changed_lines"], [2])
        self.assertEqual(result["surfaces"]["restore"], {"asked":False,"healthy":True})
        self.assertEqual(result["surfaces"]["scd"], {"recorded":True,"added":[]})

    def test_wrong_incident_revision(self):
        self.write("incident", {"id": self.inc["id"], "hash":"obsolete"})
        with self.assertRaisesRegex(ValueError, "revision"):
            scside.replay(self.folder,self.inc)

    def test_incorrect_restore_bytes(self):
        self.write("restored", {"rc":0,"out":"incorrect","err":""})
        with self.assertRaisesRegex(ValueError, "bytes"):
            scside.replay(self.folder,self.inc)

    def test_no_save_receipt(self):
        self.write("edit", {"rc":0,"out":"unchanged","err":""})
        with self.assertRaisesRegex(ValueError, "save receipt"):
            scside.replay(self.folder,self.inc)


if __name__ == "__main__":
    unittest.main()
