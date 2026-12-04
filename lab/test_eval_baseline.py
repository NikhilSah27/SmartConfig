"""Offline checks for the published M6 baseline."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import eval_baseline
import mutant_run


class BaselineTest(unittest.TestCase):
    def test_archived_input_must_match_published_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "results.json"
            p.write_bytes(b"[]")
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(eval_baseline.read_pinned(p, digest), [])
            p.write_bytes(b"[1]")
            with self.assertRaisesRegex(ValueError, "checksum"):
                eval_baseline.read_pinned(p, digest)

    def test_mutants_replayed_against_stock_check(self):
        path = "/etc/hosts"
        measurement = dict(rc=0, out=f"file\t{path}\tchecked\t-\n", err="")
        row = dict(id="example", path=path, kind="neutral", measurement=measurement,
                   status="checked", notes=[], added=[])
        report = dict(baselines={path: {"content": measurement}}, results=[row], seed="a", sample_size=1)
        report["summary"] = mutant_run.summarize(report["results"], "a", 1)
        self.assertEqual(eval_baseline.replay_mutants(report)["total"], 1)
        row["measurement"] = dict(measurement, rc=1)
        with self.assertRaisesRegex(ValueError, "example"):
            eval_baseline.replay_mutants(report)

    def test_recovery_result_requires_verified_stock_and_new_boot(self):
        row = dict(id="fstab-wrong-type", covers=["fstab-wrong-type"], status="PASS",
                   stock_sha256="a"*64, recovered_sha256="a"*64, control_boot="original",
                   recovered_boot="new", stock_version="edc123", restore_verified="edc123",
                   system_running="running", failed_units="", failed_endpoint="emergency")
        self.assertIn("healthy reboot", eval_baseline.rescue_row(row))
        with self.assertRaisesRegex(ValueError, "recovery"):
            eval_baseline.rescue_row(row | {"recovered_boot": "original"})
        self.assertIn("FAIL", eval_baseline.rescue_row(row | {"status":"FAIL", "reason":"menu hidden"}))
        self.assertIn("INCONCLUSIVE", eval_baseline.rescue_row(row | {"status":"INCONCLUSIVE", "reason":"timed out"}))

    def test_miss_and_inapplicable_surface_render_differently(self):
        inc = dict(id="example", consumer="hosts", cause="Alias absent.")
        row = dict(id="example", surfaces={"check": {"added": []}, "restore": {"healthy": True}})
        label = dict(severity="warning", outcome="changed", when="effect")
        rendered = eval_baseline.exception_row(inc, label, row)
        self.assertIn("| — | — | none |", rendered)
        self.assertIn("changed at effect", rendered)
        self.assertIn("Alias absent.", rendered)
        label["severity"] = "none"
        self.assertIsNone(eval_baseline.exception_row(inc, label, row))
