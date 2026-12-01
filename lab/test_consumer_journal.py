"""A consumer's diagnostic is comparable only with evidence from the same service."""
import hashlib
import io
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import consumer_journal as journal

BOOT = "1" * 32
UNIT = "example.service"


def row(message, priority="4", unit=UNIT, boot=BOOT):
    return {"_BOOT_ID": boot, "_SYSTEMD_UNIT": unit, "MESSAGE": message, "PRIORITY": priority}


class ConsumerJournalTests(unittest.TestCase):
    def read(self, *records, include=None):
        lines = "\n".join(json.dumps(r) for r in records)
        return journal.diagnostics(io.StringIO(lines), BOOT, UNIT, include)

    def test_cli_distinguishes_ordered_records_from_replay_and_missing_time(self):
        cli = Path(journal.__file__)
        with tempfile.TemporaryDirectory() as tmp:
            control, observed = (Path(tmp) / name for name in ("before", "after"))
            control.write_text(json.dumps(dict(row("baseline", "6"), __MONOTONIC_TIMESTAMP="500")))
            for stamp, ordered in [("501", True), ("500", False), ("499", False), (None, False)]:
                with self.subTest(stamp=stamp):
                    observed.write_text(json.dumps(dict(row("test warning"), __MONOTONIC_TIMESTAMP=stamp)))
                    out = subprocess.check_output([sys.executable, str(cli), UNIT, str(control), str(observed),
                                                   "--control-boot", BOOT, "--observed-boot", BOOT])
                    self.assertIs(json.loads(out).get("ordered_same_boot"), ordered)

    def test_service_diagnostics_survive_duplicate_and_timestamp_changes(self):
        base = self.read(row("existing warning"), row("started", "6"))
        after = self.read(dict(row("existing warning"), __REALTIME_TIMESTAMP="1234"),
                          row("Invalid key on line 5"), row("Invalid key on line 5"),
                          row("unrelated", unit="other.service"), row("ordinary startup", "6"))
        diff = journal.compare(base, after)
        expected = hashlib.sha256(b"Invalid key on line 5").hexdigest()
        self.assertEqual(diff, {"status": "compared", "new": [{"priority": 4, "message_sha256": expected}]})
        self.assertEqual(journal.compare(base, base), {"status": "compared", "new": []})

    def test_missing_unit_or_incomplete_warning_never_proves_a_clean_read(self):
        for records in [[], [row("hi", unit="other.service")], [row(None)],
                        [row("bad", "bad")], [row("bad", "8")], [row([300])]]:
            with self.subTest(records=records):
                self.assertIsNone(self.read(*records))
        present = self.read(row("starting", "6"))
        self.assertEqual(present, set())
        for pair in [(None, present), (present, None)]:
            self.assertEqual(journal.compare(*pair)["status"], "inconclusive")

    def test_cli_preserves_the_filter_for_evidence_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = Path(tmp) / "before", Path(tmp) / "after"
            before.write_text(json.dumps(dict(row("ready", "6"), __MONOTONIC_TIMESTAMP="1")))
            after.write_text(json.dumps(dict(row("Invalid key", "6"), __MONOTONIC_TIMESTAMP="2")))
            result = subprocess.check_output([sys.executable, journal.__file__, UNIT, str(before), str(after),
                                              "--control-boot", BOOT, "--observed-boot", BOOT,
                                              "--include-message", "Invalid key"])
            report = json.loads(result)
            self.assertEqual(report["include_message"], "Invalid key")
            self.assertEqual([r["priority"] for r in report["new"]], [6])

    def test_known_diagnostic_can_be_recorded_at_info_level(self):
        pattern = re.compile("Invalid key")
        control = self.read(row("started", "6"), include=pattern)
        observed = self.read(row("ready", "6"), row("Invalid key in input", "6"), include=pattern)
        report = journal.compare(control, observed)
        self.assertEqual([d["priority"] for d in report["new"]], [6])

    def test_mixed_boot_or_invalid_file_is_rejected(self):
        for records in [[row("ok"), row("wrong boot", boot="2"*32)], [[]], [{}]]:
            with self.subTest(records=records), self.assertRaises(ValueError):
                self.read(*records)

    def test_binary_journal_message_has_the_same_fingerprint_as_text(self):
        self.assertEqual(self.read(row(list(b"warning"))), self.read(row("warning")))
