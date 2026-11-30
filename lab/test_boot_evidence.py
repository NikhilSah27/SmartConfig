"""Stopped-guest evidence belongs to one boot attempt."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import boot_evidence as evidence


BOOT = "8c1bc16c-e726-44da-869c-41004165fda8"


class BootEvidenceTests(unittest.TestCase):
    def test_console_is_available_without_a_boot_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "serial.raw").write_bytes(b"old\nfailed mount\nnext\n")
            found = evidence.collect(run, 4, 17, None)
        self.assertEqual(found["console"], "failed mount\n")
        self.assertEqual(found["console_bytes"], [4, 17])
        self.assertEqual(found["journal"]["status"], "boot-id-unavailable")

    def test_refuses_invalid_or_truncated_console_ranges(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "serial.raw").write_bytes(b"1234")
            for start, end in [(-1, 2), (2, 1), (0, 5)]:
                with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                    evidence.collect(run, start, end, None)

    def test_recovers_rotated_journals_and_excludes_user_files(self):
        listing = """/7/100640/0/0/system.journal/8388608/
/8/100640/0/0/system@aa-bb.journal~/8192/
/9/100640/0/0/user-1000.journal/4096/
/10/100640/0/0/system@cc.journal/0/
/11/120777/0/0/system@ee.journal/21/
"""
        self.assertEqual(evidence.system_files(listing),
                         [("system.journal", 8388608), ("system@aa-bb.journal~", 8192)])

    def test_missing_disk_evidence_preserves_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "serial.raw").write_bytes(b"prompt")
            found = evidence.collect(run, 0, 6, BOOT)
        self.assertEqual(found["console"], "prompt")
        self.assertEqual(found["journal"]["status"], "unavailable")

    def test_empty_source_and_absent_boot_have_different_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "serial.raw").write_bytes(b"ok")
            (run / "disk.qcow2").touch()
            with patch.object(evidence, "copy_system_journals", return_value=[]):
                self.assertEqual(evidence.collect(run, 0, 2, BOOT)["journal"]["status"], "unavailable")
            with patch.object(evidence, "copy_system_journals", return_value=[Path("copy.journal")]), \
                    patch.object(evidence, "manager_records", return_value=[]):
                self.assertEqual(evidence.collect(run, 0, 2, BOOT)["journal"]["status"], "no-matching-records")

    def test_no_journal_files_never_queries_host(self):
        with patch.object(evidence, "output", side_effect=AssertionError("read host journal")):
            self.assertEqual(evidence.manager_records([], BOOT), [])

    def test_journal_reader_binds_boot_and_process(self):
        row = {"_BOOT_ID": BOOT.replace("-", ""), "MESSAGE": "Reached emergency.target"}
        with patch.object(evidence, "output", return_value=json.dumps(row).encode()) as call:
            self.assertEqual(evidence.manager_records([Path("copy.journal")], BOOT), [row])
        self.assertIn("_BOOT_ID=" + row["_BOOT_ID"], call.call_args.args)
        self.assertIn("_PID=1", call.call_args.args)
        self.assertIn("--file", call.call_args.args)
        with patch.object(evidence, "output", return_value=b'{"_BOOT_ID":"other"}'):
            with self.assertRaises(ValueError):
                evidence.manager_records([Path("copy.journal")], BOOT)
