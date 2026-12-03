import json
import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import eval_candidate as candidate


class TestInterruptedCandidate(unittest.TestCase):
    def test_summary_reports_only_verified_checkpoints(self):
        first = "grub-cfg-root-wrong"
        second = "grub-disable-os-prober"
        clean = ("a" * 40, "a" * 7, False)
        changed = ("b" * 40, "b" * 7, False)

        for final, expected in ((clean, True), (changed, False)):
            with self.subTest(final=final), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                deb = root / "test.deb"
                deb.touch()

                def interrupt(state, password, staged, package, catalogue, selected, allowed,
                              facts, dest, results=None):
                    row = {"id": first}
                    candidate.write(dest / "results.json", [row])
                    if results is not None:
                        results.append(row)
                    # Simulate a stale checkpoint naming the unfinished second case.
                    if expected:
                        candidate.write(dest / "results.json", [row, {"id": second}])
                    else:
                        (dest / "results.json").write_text("{")
                    raise ValueError("capture interrupted")

                with (patch.object(candidate.vm, "git_head", side_effect=[clean, final]),
                      patch.object(candidate, "package_info", return_value={}),
                      patch.object(candidate, "fresh_guest", return_value=nullcontext((None, None))),
                      patch.object(candidate, "collect", side_effect=interrupt),
                      redirect_stdout(StringIO())):
                    status = candidate.main(["--deb", str(deb), "--signoff", str(root),
                                             "--case", first, "--case", second])
                dest = next(root.glob("eval-candidate-*"))
                summary = json.loads((dest / "summary.json").read_bytes())
                self.assertEqual(status, 2)
                self.assertEqual(summary["status"], "INCONCLUSIVE")
                self.assertEqual(summary.get("checkpointed"), [first])
                self.assertEqual(summary["measured"], 1)
                self.assertEqual(summary["requested_unmeasured"], [second])
                self.assertIn(second, summary["pending"])
                self.assertNotIn(first, summary["pending"])
                self.assertEqual(summary["final_revision_verified"], expected)
                self.assertEqual(summary["reason"], "capture interrupted")
                self.assertFalse((dest / "score.json").exists())

    def test_unknown_case_still_reports_original_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with (patch.object(candidate.vm, "git_head", return_value=("a" * 40, "a" * 7, False)),
                  redirect_stdout(StringIO())):
                status = candidate.main(["--deb", "unused", "--signoff", directory, "--case", "missing"])
            summary = json.loads(next(Path(directory).glob("*/summary.json")).read_bytes())
        self.assertEqual(status, 2)
        self.assertEqual(summary["status"], "INCONCLUSIVE")
        self.assertIn("unsupported", summary["reason"])
