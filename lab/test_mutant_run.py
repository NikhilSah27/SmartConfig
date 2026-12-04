import json
import contextlib
import io
import shutil
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import factory
import mutant_run


PATH = "/etc/hosts"


def checked(rows="", rc=0, state="checked"):
    return dict(rc=rc, out=f"file\t{PATH}\t{state}\t-\n" + rows, err="")


def finding(line, severity="warning"):
    return f"finding\thosts-rule\t{severity}\t{PATH}\t{line}\t-\tduplicate name\n"


class MutantRunTests(unittest.TestCase):
    def test_stock_and_mutant_use_multiset_delta(self):
        baseline = checked(finding(2))
        same = mutant_run.compare(PATH, baseline, checked(finding(5)))
        self.assertEqual(same["added"], [])
        extra = mutant_run.compare(PATH, baseline, checked(finding(5) + finding(9)))
        self.assertEqual(extra["added"], [dict(rule="hosts-rule", severity="warning", line=9)])

    def test_documented_incomplete_is_distinct_from_crash_and_invalid_exit(self):
        note = f"note\t{PATH}\tvalidator cut short\n"
        for state, explanation in (("incomplete", "not fully checked"), ("unchecked", "not checked")):
            incomplete = checked(note, 1, state)
            incomplete["err"] = f"sc: 1 file {explanation} (see the notes)"
            self.assertEqual(mutant_run.compare(PATH, checked(), incomplete)["status"], "partial")
        extra_error = checked(note, 1, "incomplete")
        extra_error["err"] = "unexpected internal error\nsc: 1 file not fully checked (see the notes)"
        for sample in (extra_error, checked(note, 1, "incomplete"), checked("", 1, "incomplete"), dict(rc=1, out="", err="unexpected error"),
                       dict(rc=2, out="", err="panic: bad input"), checked(finding(2, "error"), 0),
                       dict(rc=-11, out="", err=""), dict(rc=None, out="", err="")):
            with self.subTest(sample=sample):
                self.assertEqual(mutant_run.compare(PATH, checked(), sample)["status"], "failure")

    def test_partial_with_severe_finding_can_disprove_neutral_goal(self):
        incomplete = checked(finding(4, "error") + f"note\t{PATH}\tvalidator cut short\n", 2, "incomplete")
        row = dict(id="one", kind="neutral", **mutant_run.compare(PATH, checked(), incomplete))
        self.assertEqual(row["status"], "partial")
        self.assertIs(mutant_run.summarize([row], "seed", 5)["neutral_false_alarm_pass"], False)

    def test_missing_baseline_is_never_clean_and_notes_are_retained(self):
        bad = checked("", 1, "unchecked")
        self.assertEqual(mutant_run.compare(PATH, bad, checked())["status"], "baseline-unavailable")
        note = f"note\t{PATH}\tnative validator absent\n"
        result = mutant_run.compare(PATH, checked(), checked(note))
        self.assertEqual(result["notes"], ["native validator absent"])

    def test_incomplete_sets_and_counts_do_not_become_passes(self):
        self.assertIsNone(mutant_run.summarize([], "t", 3)["robustness_pass"])
        rows = [dict(id="a",kind="neutral",status="partial",notes=["incomplete"],added=[]),
                dict(id="b",kind="mode",status="pending",notes=[],added=[]),
                dict(id="c",kind="changed",status="checked",notes=[],added=[]),
                dict(id="d",kind="changed",status="checked",notes=["partial coverage"],added=[])]
        result = mutant_run.summarize(rows, "t", 5)
        self.assertIsNone(result["robustness_pass"])
        self.assertIsNone(result["neutral_false_alarm_pass"])
        self.assertEqual(result["silent_changed_sample"], ["c"])
        rows.append(dict(id="e", kind="changed", status="failure", notes=[], added=[]))
        self.assertFalse(mutant_run.summarize(rows, "t", 5)["robustness_pass"])

    def test_runner_uses_one_saved_baseline_and_disposable_content(self):
        stocks = {PATH: factory.Stock(b"127.0.0.1 localhost\n", 0o644, "root:root")}
        mutants = factory.mutate(PATH, stocks[PATH], "hosts", "repeat", 4)
        seen = []
        def run(argv, budget):
            self.assertEqual(argv[1:5], ["check", "--tsv", "--as", PATH])
            candidate = Path(argv[-1])
            self.assertNotEqual(candidate, Path(PATH))
            seen.append((candidate, candidate.read_bytes()))
            return checked()
        with patch.object(mutant_run, "execute", side_effect=run):
            bases, rows = mutant_run.collect("/bin/sc", stocks, mutants, 3, metadata=False)
        self.assertEqual(len(bases), 1)
        self.assertEqual([b for _, b in seen], [stocks[PATH].data]+[m.content for m in mutants])
        self.assertFalse(any(p.exists() for p, _ in seen))
        self.assertEqual(len(rows), len(mutants))

    def test_metadata_uses_private_copy_and_unshare_restores_on_error(self):
        stock = factory.Stock(b"stock policy", 0o440, "root:root")
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "candidate"
            def check(argv, budget):
                self.assertEqual(argv[:5], ["unshare", "--mount", "--propagation", "private", "--"])
                self.assertEqual(argv[-3:], [str(candidate), "/etc/sudoers", "/bin/sc"])
                self.assertEqual(candidate.read_bytes(), stock.data)
                self.assertEqual(candidate.stat().st_mode & 0o777, 0o660)
                raise OSError("interrupted fixture")
            with patch.object(mutant_run, "verify_disk_stock"), patch("os.chown") as change, \
                    patch.object(mutant_run, "execute", side_effect=check):
                with self.assertRaises(OSError):
                    mutant_run.disk_check("/bin/sc", "/etc/sudoers", stock, candidate, 0o660, "root:root", 2)
                change.assert_called_once_with(candidate, 0, 0)
            self.assertFalse(candidate.exists())

    def test_replay_rejects_missing_duplicate_or_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "etc").mkdir()
            (root / "etc/hosts").write_text("127.0.0.1 localhost\n")
            graph = root / "graph"
            graph.write_text("check hosts /etc/hosts\n")
            modes = root / "modes.json"
            modes.write_text("{}")
            out = root.parent / (root.name + "-results")
            self.addCleanup(shutil.rmtree, out, True)
            args = ["--graph", str(graph), "--modes", str(modes), str(root), str(out)]
            self.enterContext(contextlib.redirect_stdout(io.StringIO()))
            self.enterContext(contextlib.redirect_stderr(io.StringIO()))
            with patch.object(mutant_run, "execute", return_value=checked()):
                rc = mutant_run.main(["--seed", "repeat", "--per-file", "4", "--sc", "/bin/true", *args])
            self.assertEqual(rc, 0)
            artifact = out / "mutants.json"
            original = artifact.read_text()
            self.assertEqual(mutant_run.main(["--replay", *args]), 0)
            for problem in ("missing", "duplicate", "content", "summary"):
                with self.subTest(problem=problem):
                    report = json.loads(original)
                    if problem == "missing":
                        report["results"].pop()
                    elif problem == "duplicate":
                        report["results"][1] = report["results"][0]
                    elif problem == "content":
                        report["results"][0]["sha256"] = "a" * 64
                    else:
                        report["summary"]["total"] = 99
                    artifact.write_text(json.dumps(report))
                    with self.assertRaises(SystemExit) as raised:
                        mutant_run.main(["--replay", *args])
                    self.assertEqual(raised.exception.code, 2)

    def test_real_process_timeout_is_observed(self):
        result = mutant_run.execute([sys.executable, "-c", "import time; time.sleep(10)"], 0.1)
        self.assertIsNone(result["rc"])
        self.assertEqual(mutant_run.compare(PATH, checked(), result)["reason"], "timeout")

    def test_neutral_warning_is_reported_by_severity(self):
        row = dict(id="a", kind="neutral", **mutant_run.compare(PATH, checked(), checked(finding(3))))
        summary = mutant_run.summarize([row], "t", 1)
        self.assertEqual(summary["neutral_added_severity"], {"warning": 1})
        self.assertTrue(summary["neutral_false_alarm_pass"])

    def test_copied_graph_inventory_matches_guest_before_metadata_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "etc").mkdir()
            (root / "etc/hosts").write_bytes(b"127.0.0.1 localhost\n")
            (root / "etc/hosts.extra").write_bytes(b"extra")
            (root / "etc/hosts.link").symlink_to(root / "etc/hosts")
            checks = [("hosts", "/etc/hosts*")]
            files = mutant_run.graph_stock(root, checks)
            self.assertEqual(set(files), {PATH, "/etc/hosts.extra"})
            mutant_run.verify_corpus(files, files)
            for changed in ({PATH: files[PATH]}, dict(files, **{PATH: files[PATH]._replace(data=b"different")})):
                with self.assertRaises(ValueError):
                    mutant_run.verify_corpus(files, changed)
