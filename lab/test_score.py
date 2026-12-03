"""Unit tests for lab/score.py, M6's score (docs/M6_PLAN.md, 6.2), on
canned truths and sc-side results.

  python3 -m unittest discover -s lab -p 'test_score.py'
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import vm  # noqa: E402
import oracle  # noqa: E402
import score  # noqa: E402


def inc(i, **kw):
    d = dict(id=i, path="/etc/fstab", change=[{"append": i}], applies="fstab-now", cause="Cause of %s." % i,
             fix="restore", guess="blocker")
    d.update(kw)
    return d


def f(sev, line=None, rule="r"):
    return {"rule": rule, "severity": sev, "line": line}


INCS = [inc("a"), inc("b"), inc("c"), inc("h", harmless=True, guess="none"), inc("d"), inc("e")]
TRUTH = {"a": ("emergency", "boot", "blocker"), "b": ("rejected", "effect", "error"),
         "c": ("changed", "effect", "warning"), "h": ("same", "effect", "none"),
         "e": ("degraded", "boot", "error")}
RESULTS = [
    {"id": "a", "changed_lines": [4], "surfaces": {
        "edit": {"decision": "refused", "added": [f("blocker", 4)]},
        "scd": {"recorded": True, "added": [f("blocker", 4)]},
        "check": {"added": [f("blocker", 4), f("warning", 1)]},
        "restore": {"healthy": True, "asked": False}}},
    {"id": "b", "changed_lines": [2], "surfaces": {
        "edit": {"decision": "saved", "added": [f("warning", 9)]},
        "scd": {"recorded": True, "added": []},
        "check": {"added": [f("error", 2)]},
        "restore": {"healthy": False, "asked": False}}},
    {"id": "c", "changed_lines": [1], "surfaces": {
        "check": {"added": [f("blocker", None)]},
        "restore": {"healthy": True, "asked": True}}},
    {"id": "h", "changed_lines": [3], "surfaces": {
        "edit": {"decision": "saved", "added": []},
        "scd": {"recorded": True, "added": []},
        "check": {"added": [f("warning", 3)]}}},
    {"id": "d", "changed_lines": [], "surfaces": {"check": {"added": []}}},
]


def labels():
    conf = vm.load_conf()
    lab = oracle.new_labels(conf["IMAGE_SHA256"], conf["PROVISION_REV"])
    for i in INCS:
        if i["id"] in TRUTH:
            o, w, s = TRUTH[i["id"]]
            lab["labels"][i["id"]] = oracle.record(i, oracle.Label(o, w, s, []), ["runs/%s.log" % i["id"]])
    return lab


class TestScore(unittest.TestCase):
    def setUp(self):
        self.s = score.score(INCS, labels(), RESULTS)

    def test_restore_refusal_is_distinct_from_post_restore_health(self):
        observations = {"restore": {"outcome": "refused", "asked": False}}
        measured = score.score(INCS, labels(), [{"id": "a", "surfaces": observations}])
        self.assertEqual(measured["restore"], {"n": 1, "healthy": 0, "asked": [],
                                                "unhealthy": [], "refused": ["a"]})
        self.assertIn("refused to write the stock version for a", score.report(measured))
        for invalid in ({"outcome": "refused", "healthy": True}, {"outcome": "other"}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                score.score(INCS, labels(), [{"id": "a", "surfaces": {"restore": invalid}}])

    def test_highest(self):
        self.assertEqual(score.highest([f("warning"), f("blocker"), f("error")]), "blocker")
        self.assertEqual(score.highest([]), "none")

    def test_what_is_scored(self):
        self.assertEqual((self.s["scored"], self.s["harmless"]), (4, 1))
        self.assertEqual(self.s["unlabelled"], {"d": "no label", "e": "no result from the sc-side run"})

    def test_catch_rate(self):
        c = self.s["catch"]
        self.assertEqual(c["check"]["blocker"], {"n": 1, "at_or_above": 1, "any": 1})
        self.assertEqual(c["check"]["error"], {"n": 1, "at_or_above": 1, "any": 1})
        self.assertEqual(c["check"]["warning"], {"n": 1, "at_or_above": 1, "any": 1})
        self.assertEqual(c["edit"]["error"], {"n": 1, "at_or_above": 0, "any": 1})
        self.assertEqual(c["scd"]["error"], {"n": 1, "at_or_above": 0, "any": 0})
        self.assertEqual(c["edit"]["warning"], {"n": 0, "at_or_above": 0, "any": 0})

    def test_severity_agreement(self):
        self.assertEqual(self.s["agreement"]["check"], {"right": 2, "over": 1, "under": 0, "missed": 0})
        self.assertEqual(self.s["agreement"]["edit"], {"right": 1, "over": 0, "under": 1, "missed": 0})
        self.assertEqual(self.s["agreement"]["scd"], {"right": 1, "over": 0, "under": 0, "missed": 1})

    def test_the_changed_line(self):
        self.assertEqual(self.s["lines"]["check"], {"caught": 3, "named": 2})  # c's finding has no line
        self.assertEqual(self.s["lines"]["edit"], {"caught": 2, "named": 1})  # b's is on line 9, not 2

    def test_false_alarms_and_goal_4(self):
        self.assertEqual(self.s["false_alarms"]["check"], {"warning": 1, "error": 0, "blocker": 0})
        self.assertTrue(self.s["catalogue_false_alarm_pass"])
        self.assertIsNone(self.s["goal4"])
        bad = [dict(r) for r in RESULTS]
        bad[3] = {"id": "h", "surfaces": {"scd": {"recorded": True, "added": [f("error", 3)]}}}
        s = score.score(INCS, labels(), bad)
        self.assertFalse(s["goal4"])
        self.assertIn("Catalogue controls **fail**", score.report(s))

    def test_clean_partial_control_cannot_establish_false_alarm_goal(self):
        result = {"id": "h", "surfaces": {"check": {"added": []}}}
        measured = score.score(INCS, labels(), [result])
        self.assertIsNone(measured["goal4"])
        self.assertIsNone(measured["catalogue_false_alarm_pass"])
        self.assertEqual(measured["partial"]["h"], ["edit", "scd", "restore"])
        self.assertIn("h: edit, scd, restore", score.report(measured))

    def test_guest_context_can_limit_applicable_surfaces(self):
        example = inc("h", harmless=True, change=[{"create": {"content": "", "mode": "0644"}}])
        lab = labels()
        lab["labels"] = {"h": oracle.record(example, oracle.Label("same", "effect", "none", []))}
        result = {"id": "h", "surface_context": {"in_scope": False},
                  "surfaces": {"check": {"added": []}}}
        measured = score.score([example], lab, [result])
        self.assertTrue(measured["catalogue_false_alarm_pass"])
        self.assertFalse(measured["partial"])
        self.assertIsNone(measured["goal4"])

    def test_invalid_context_or_inapplicable_measurement_is_rejected(self):
        result = {"id": "h", "surfaces": {"scd": {"recorded": True, "added": []}}}
        for context in ({"in_scope": "false"}, {"dir_exists": 0}, {"edit_mode": "0644"},
                        {"other": True}, {"in_scope": False}):
            with self.subTest(context=context), self.assertRaises(ValueError):
                score.score(INCS, labels(), [dict(result, surface_context=context)])

    def test_an_explicit_guest_can_score_a_matching_archived_set(self):
        lab = labels()
        lab["image_sha256"] = "ab" * 32
        guest = {k: lab[k] for k in ("image_sha256", "provision_rev", "profile")}
        measured = score.score(INCS, lab, RESULTS, guest=guest)
        self.assertEqual(measured["scored"], 4)
        self.assertEqual(measured["guest"], guest)

    def test_prevention_uses_the_observed_editor_decision(self):
        self.assertEqual(self.s["breaking_edits"], {"refused": 1, "saved": 1, "unchanged": 0})
        records = [dict(r) for r in RESULTS]
        surfaces = dict(records[0]["surfaces"])
        surfaces["edit"] = dict(surfaces["edit"], decision="saved")
        surfaces["scd"] = dict(surfaces["scd"], recorded=False)
        records[0] = dict(records[0], surfaces=surfaces)
        measured = score.score(INCS, labels(), records)
        self.assertEqual(measured["breaking_edits"], {"refused": 0, "saved": 2, "unchanged": 0})
        self.assertEqual(measured["watcher"], {"measured": 3, "recorded": 2})
        self.assertIn("0 of 2 measured edits were refused", score.report(measured))

    def test_malformed_surface_evidence_cannot_count_as_success(self):
        for surface, update in (("edit", {"decision": "unknown"}), ("scd", {"recorded": "false"}),
                                ("restore", {"healthy": "false"})):
            with self.subTest(surface=surface):
                surfaces = dict(RESULTS[0]["surfaces"])
                surfaces[surface] = dict(surfaces[surface], **update)
                with self.assertRaises(ValueError):
                    score.score(INCS, labels(), [dict(RESULTS[0], surfaces=surfaces)])

    def test_scoring_checks_guest_identity_independently(self):
        for field in ("image_sha256", "provision_rev", "profile"):
            with self.subTest(field=field):
                lab = labels()
                lab[field] = "different"
                measured = score.score(INCS, lab, RESULTS)
                self.assertEqual(measured["scored"], 0)
                self.assertIn("another guest", measured["unlabelled"]["a"])

    def test_duplicate_measurements_cannot_overwrite_an_observation(self):
        with self.assertRaisesRegex(ValueError, "duplicate.*h"):
            score.score(INCS, labels(), RESULTS + [{"id": "h", "surfaces": {}}])

    def test_suspected_problem_can_have_no_measured_effect(self):
        lab = labels()
        lab["labels"]["a"].update(outcome="same", severity="none")
        measured = score.score(INCS, lab, RESULTS)
        self.assertEqual(measured["scored"], 4)
        self.assertEqual(measured["harmless"], 1)
        self.assertEqual(measured["catch"]["check"]["blocker"]["n"], 0)
        self.assertIn("a", measured["unexpected_same"])
        self.assertIn("**a**", score.report(measured))

    def test_control_with_measured_effect_cannot_establish_false_alarms(self):
        lab = labels()
        lab["labels"]["h"].update(outcome="changed", severity="warning")
        measured = score.score(INCS, lab, RESULTS)
        self.assertIn("h", measured["unlabelled"])
        self.assertEqual(measured["harmless"], 0)
        self.assertIsNone(measured["goal4"])

    def test_false_alarm_claim_needs_measured_controls(self):
        for records in [[], [dict(id="h", surfaces={})]]:
            measured = score.score(INCS, labels(), records)
            self.assertIsNone(measured["goal4"])
            self.assertIn("inconclusive", score.report(measured))

    def test_disagree_misses_restore(self):
        self.assertEqual(self.s["disagree"], [
            {"id": "b", "highest": {"check": "error", "edit": "warning", "scd": "none"}},
            {"id": "h", "highest": {"check": "warning", "edit": "none", "scd": "none"}}])
        self.assertEqual([(m["id"], m["surfaces"]) for m in self.s["misses"]], [("b", ["scd"])])
        self.assertEqual(self.s["misses"][0]["evidence"], ["runs/b.log"])
        self.assertEqual(self.s["restore"], {"n": 3, "healthy": 2, "asked": ["c"], "unhealthy": ["b"]})

    def test_stale_labels_are_not_scored(self):
        changed = [dict(i, change=[{"append": "other"}]) if i["id"] == "a" else i for i in INCS]
        s = score.score(changed, labels(), RESULTS)
        self.assertEqual(s["unlabelled"]["a"], "the incident changed since its label")
        self.assertEqual(s["scored"], 3)

    def test_report(self):
        r = score.report(self.s)
        for want in ("Scored: 4 incidents (1 harmless); not scored: 2",
                     "| check | 1 of 1 (any: 1 of 1) | 1 of 1 (any: 1 of 1) | 1 of 1 (any: 1 of 1) |",
                     "| scd | 1 | 0 | 0 | 1 |", "- check: 2 of 3", "Catalogue controls **pass**",
                     "- b: check error, edit warning, scd none", "2 of 3 restores left a healthy guest.",
                     "Not healthy after the restore: b.", "asked first (then restored with --force): c.",
                     "- **b** (error, rejected at effect; missed by scd): Cause of b. Evidence: runs/b.log.",
                     "- d: no label", "- e: no result from the sc-side run"):
            self.assertIn(want, r)


if __name__ == "__main__":
    unittest.main()
