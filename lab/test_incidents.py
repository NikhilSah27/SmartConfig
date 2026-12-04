"""Unit tests for lab/incidents.py, M6's incident format
(docs/M6_PLAN.md, section 3). No QEMU, no guest: the edits run on
fixture text, and the files are written to a temporary directory.

  python3 -m unittest discover -s lab -p 'test_incidents.py'
"""
import contextlib
import fnmatch
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import factory  # noqa: E402
import incidents  # noqa: E402
from incidents import IncidentError  # noqa: E402

FACTS = {"root_uuid": "0d4f9a1c-2b3e-4f5a-8c7d-9e0f1a2b3c4d", "nic": "enp0s2",
         "admin": "owner", "kernel": "6.8.0-142-generic"}
FSTAB = (b"# /etc/fstab: static file system information.\n"
         b"LABEL=cloudimg-rootfs\t/\text4\tdiscard,commit=30,errors=remount-ro\t0 1\n"
         b"LABEL=BOOT\t/boot\text4\tdefaults\t0 2\n"
         b"LABEL=UEFI\t/boot/efi\tvfat\tumask=0077\t0 1\n")


def incident(**over):
    inc = {
        "id": "fstab-uuid-one-char",
        "path": "/etc/fstab",
        "change": [{"append": "UUID={root_uuid~1} /data ext4 defaults 0 2"}],
        "applies": "fstab-now",
        "expect": [{"run": "findmnt -n /data", "exit": 0, "as_written": "a mount on /data"}],
        "cause": "A disk's UUID with one character wrong, on a line without nofail.",
        "fix": "restore",
        "guess": "blocker",
        "source": "the journey film; the M3 owner scenario",
    }
    inc.update(over)
    return {k: v for k, v in inc.items() if v is not None}


def plan(edits, base=FSTAB):
    return incidents.plan_change(edits, base, FACTS)


class TestContentEdits(unittest.TestCase):
    def test_append_adds_a_line_with_the_facts(self):
        a = plan([{"append": "UUID={root_uuid~1} /data ext4 defaults 0 2"}])
        self.assertEqual(a.kind, "content")
        self.assertEqual(a.content, FSTAB + b"UUID=0d4f9a1c-2b3e-4f5a-8c7d-9e0f1a2b3c4e /data ext4 defaults 0 2\n")

    def test_append_to_a_file_without_a_final_newline(self):
        a = plan([{"append": "x"}], base=b"a\nb")
        self.assertEqual(a.content, b"a\nb\nx\n")

    def test_append_keeps_a_newline_the_text_has(self):
        self.assertEqual(plan([{"append": "x\n"}], base=b"a\n").content, b"a\nx\n")

    def test_insert_before_the_first_line_that_matches(self):
        a = plan([{"insert": {"before": r"^LABEL=BOOT", "text": "tmpfs /tmp tmpfs defaults 0 0"}}])
        lines = a.content.decode().splitlines()
        self.assertEqual(lines[2], "tmpfs /tmp tmpfs defaults 0 0")
        self.assertTrue(lines[3].startswith("LABEL=BOOT"))

    def test_insert_with_no_match_is_refused(self):
        with self.assertRaisesRegex(IncidentError, "insert: no line matches"):
            plan([{"insert": {"before": "^nothing", "text": "x"}}])

    def test_replace_every_match_or_count(self):
        base = b"a=1\nb=1\nc=1\n"
        self.assertEqual(plan([{"replace": {"pattern": "=1", "with": "=2"}}], base).content, b"a=2\nb=2\nc=2\n")
        self.assertEqual(plan([{"replace": {"pattern": "=1", "with": "=2", "count": 1}}], base).content,
                         b"a=2\nb=1\nc=1\n")

    def test_replace_is_per_line_anchored(self):
        a = plan([{"replace": {"pattern": r"^LABEL=BOOT\t/boot\text4\tdefaults", "with": r"LABEL=BOOT\t/boot\text4\tdefautls"}}])
        self.assertIn(b"LABEL=BOOT\t/boot\text4\tdefautls\t0 2\n", a.content)

    def test_replace_backreference_but_not_in_a_value(self):
        a = plan([{"replace": {"pattern": r"^(LABEL=BOOT)", "with": r"#\1"}}])
        self.assertIn(b"#LABEL=BOOT\t", a.content)
        facts = dict(FACTS, admin="a\\1b")
        a = incidents.plan_change([{"replace": {"pattern": "^x$", "with": "{admin}"}}], b"x\n", facts)
        self.assertEqual(a.content, b"a\\1b\n")

    def test_replace_pattern_escapes_a_fact(self):
        facts = dict(FACTS, nic="en.0")
        a = incidents.plan_change([{"replace": {"pattern": "{nic}", "with": "eth9"}}], b"enX0 en.0\n", facts)
        self.assertEqual(a.content, b"enX0 eth9\n")

    def test_replace_with_no_match_is_refused(self):
        with self.assertRaisesRegex(IncidentError, "replace: nothing matches"):
            plan([{"replace": {"pattern": "^nothing", "with": "x"}}])

    def test_delete_every_line_that_matches(self):
        a = plan([{"delete": r"^LABEL=(BOOT|UEFI)"}])
        self.assertEqual(a.content.count(b"\n"), 2)
        self.assertNotIn(b"/boot", a.content)

    def test_delete_with_no_match_is_refused(self):
        with self.assertRaisesRegex(IncidentError, "delete: no line matches"):
            plan([{"delete": "^nothing"}])

    def test_write_the_whole_content_crlf_and_bom_kept(self):
        self.assertEqual(plan([{"write": "﻿a\r\nb\r\n"}]).content, "﻿a\r\nb\r\n".encode())
        self.assertEqual(plan([{"write": ""}]).content, b"")

    def test_lines_match_without_their_crlf(self):
        a = plan([{"delete": "^b$"}], base=b"a\r\nb\r\nc\r\n")
        self.assertEqual(a.content, b"a\r\nc\r\n")

    def test_edits_in_order(self):
        a = plan([{"delete": "^LABEL=UEFI"}, {"append": "# end"}])
        self.assertTrue(a.content.endswith(b"defaults\t0 2\n# end\n"))

    def test_bytes_that_are_not_utf8_survive(self):
        a = plan([{"append": "x"}], base=b"\xff\xfe\n")
        self.assertEqual(a.content, b"\xff\xfe\nx\n")

    def test_a_change_that_changes_nothing_is_refused(self):
        with self.assertRaisesRegex(IncidentError, "leaves the file as it was"):
            plan([{"replace": {"pattern": "defaults", "with": "defaults"}}])

    def test_a_content_edit_needs_a_file(self):
        with self.assertRaisesRegex(IncidentError, "no file to change"):
            plan([{"append": "x"}], base=None)


class TestOtherKinds(unittest.TestCase):
    def test_create(self):
        a = plan([{"create": "Defaults:{admin} !authenticate\n"}], base=None)
        self.assertEqual((a.kind, a.content, a.mode), ("create", b"Defaults:owner !authenticate\n", None))
        a = plan([{"create": {"content": "", "mode": "0440"}}], base=None)
        self.assertEqual((a.content, a.mode), (b"", 0o440))

    def test_create_over_a_file_is_refused(self):
        with self.assertRaisesRegex(IncidentError, "there already"):
            plan([{"create": "x"}])

    def test_mode_owner_symlink_unlink(self):
        self.assertEqual(plan([{"mode": "0666"}]), ("mode", None, 0o666, None, None))
        self.assertEqual(plan([{"mode": "644"}]).mode, 0o644)
        self.assertEqual(plan([{"owner": "{admin}:root"}]).owner, "owner:root")
        self.assertEqual(plan([{"symlink": "/dev/null"}]).target, "/dev/null")
        self.assertEqual(plan([{"unlink": True}]).kind, "unlink")
        for edits in ([{"mode": "0666"}], [{"owner": "root:root"}], [{"unlink": True}]):
            with self.assertRaisesRegex(IncidentError, "no file to change"):
                plan(edits, base=None)

    def test_a_symlink_may_make_a_new_path(self):
        # Masking a unit links a path in /etc/systemd/system that was not there.
        self.assertEqual(plan([{"symlink": "/dev/null"}], base=None), ("symlink", None, None, None, "/dev/null"))

    def test_a_single_change_is_never_mixed(self):
        for other in ({"mode": "0600"}, {"append": "x"}):
            with self.assertRaisesRegex(IncidentError, "a change of its own"):
                plan([{"mode": "0666"}, other])

    def test_change_kind(self):
        self.assertEqual(incidents.change_kind([{"append": "x"}, {"delete": "y"}]), "content")
        for op, v in (("create", "x"), ("mode", "0600"), ("owner", "a:b"), ("symlink", "/x"), ("unlink", True)):
            self.assertEqual(incidents.change_kind([{op: v}]), op)


class TestPlaceholders(unittest.TestCase):
    def test_facts(self):
        self.assertEqual(incidents.substitute("{nic} {admin} {kernel}", FACTS), "enp0s2 owner 6.8.0-142-generic")

    def test_uuid_off_by_n(self):
        u = FACTS["root_uuid"]
        one = incidents.substitute("{root_uuid~1}", FACTS)
        self.assertEqual(sum(a != b for a, b in zip(u, one)), 1)
        self.assertEqual(one[-1], "e")
        two = incidents.substitute("{root_uuid~2}", FACTS)
        self.assertEqual(two[-2:], "5e")  # each of the last two digits moved on
        self.assertEqual(incidents.substitute("{root_uuid~1}", dict(FACTS, root_uuid="AF")), "A0")
        self.assertEqual(incidents.substitute("{root_uuid~1}", dict(FACTS, root_uuid="1f-")), "10-")

    def test_other_braces_are_left_alone(self):
        rule = 'SUBSYSTEM=="net", ATTR{address}=="52:54:00:12:34:56", NAME="eth9"'
        self.assertEqual(incidents.substitute(rule, FACTS), rule)

    def test_a_missing_fact(self):
        with self.assertRaisesRegex(IncidentError, "no nic"):
            incidents.substitute("{nic}", {"admin": "owner"})

    def test_unknown_or_misused_placeholders_are_refused_at_load(self):
        with self.assertRaisesRegex(IncidentError, r"unknown placeholder \{rootuuid~"):
            incidents.check(incident(change=[{"append": "UUID={rootuuid~1} /x ext4 defaults 0 2"}]))
        with self.assertRaisesRegex(IncidentError, r"only \{root_uuid\} takes ~N"):
            incidents.check(incident(change=[{"append": "{nic~1}"}]))

    def test_a_step_is_one_digit_1_to_9(self):
        # Else the typo reaches the guest's file as literal text.
        for text in ("UUID={root_uuid~0} /x", "UUID={root_uuid~10} /x", "{nic~0}", "{root_uuid~}", "{admin~a}"):
            with self.assertRaisesRegex(IncidentError, "takes one digit, 1 to 9"):
                incidents.check(incident(change=[{"append": text}]))
        # Not a fact and not a number: shell's ${VAR~~} and the like stay.
        incidents.check(incident(change=[{"append": "X=${GRUB_X~~}"}]))

    def test_every_field_is_checked_for_placeholders(self):
        bad = "{rootuuid~1}"
        for over in ({"change": [{"append": bad}]}, {"change": [{"write": bad}]},
                     {"change": [{"insert": {"before": bad, "text": "x"}}]},
                     {"change": [{"insert": {"before": "x", "text": bad}}]},
                     {"change": [{"replace": {"pattern": bad, "with": "x"}}]},
                     {"change": [{"replace": {"pattern": "x", "with": bad}}]},
                     {"change": [{"delete": bad}]}, {"change": [{"create": bad}]},
                     {"change": [{"owner": bad + ":root"}]}, {"change": [{"symlink": bad}]},
                     {"expect": [{"run": bad, "exit": 0, "as_written": "x"}]},
                     {"exposure": [{"run": bad, "exit": 0, "shows": "x"}]}):
            with self.assertRaisesRegex(IncidentError, "unknown placeholder", msg=over):
                incidents.check(incident(**over))

    def test_upper_case_and_every_edit_substitute(self):
        self.assertEqual(incidents.substitute("{root_uuid~2}", dict(FACTS, root_uuid="9F")), "A0")
        self.assertEqual(plan([{"write": "{admin}\n"}]).content, b"owner\n")
        self.assertEqual(plan([{"symlink": "/home/{admin}/x"}], base=None).target, "/home/owner/x")
        self.assertEqual(plan([{"owner": "{admin}:{admin}"}]).owner, "owner:owner")
        # A fact in a pattern is matched as text, not as a regex.
        dotted = dict(FACTS, nic="en.1")
        a = incidents.plan_change([{"insert": {"before": "^{nic}$", "text": "x"}}], b"enx1\nen.1\n", dotted)
        self.assertEqual(a.content, b"enx1\nx\nen.1\n")


class TestCheck(unittest.TestCase):
    def assertRefused(self, regex, **over):
        with self.assertRaisesRegex(IncidentError, regex):
            incidents.check(incident(**over))

    def test_the_plan_example_is_good(self):
        self.assertEqual(incidents.check(incident()), "content")

    def test_fields(self):
        inc = incident()
        del inc["cause"]
        with self.assertRaisesRegex(IncidentError, "missing cause"):
            incidents.check(inc)
        self.assertRefused("unknown field label", label="x")
        with self.assertRaisesRegex(IncidentError, "must be a JSON object"):
            incidents.check([])

    def test_id_and_path(self):
        self.assertRefused(r"\.id: must be", id="Fstab_1")
        for p in ("etc/fstab", "/", "/etc/../etc/fstab", "/etc//fstab", "/etc/fstab/", 7):
            self.assertRefused(r"\.path: must be", path=p)

    def test_applies(self):
        for a in ("sudo", "boot", "socket:ssh", "restart:ssh.service", "restart:serial-getty@ttyS0.service"):
            incidents.check(incident(applies=a))
        for a in ("reboot", "restart:", "restart:ssh", "restart:a b.service", ""):
            self.assertRefused(r"\.applies: must be", applies=a)

    def test_edits(self):
        self.assertRefused("non-empty list of edits", change=[])
        self.assertRefused("one key", change=[{"append": "x", "delete": "y"}])
        self.assertRefused("unknown edit", change=[{"chmod": "0666"}])
        self.assertRefused("not a regular expression", change=[{"delete": "(unclosed"}])
        self.assertRefused('"before": REGEX', change=[{"insert": {"text": "x"}}])
        self.assertRefused(r'\.count: must be', change=[{"replace": {"pattern": "a", "with": "b", "count": 0}}])
        self.assertRefused("octal mode", change=[{"mode": 666}])
        self.assertRefused("octal mode", change=[{"mode": "0999"}])
        self.assertRefused('"USER:GROUP"', change=[{"owner": "root"}])
        self.assertRefused(r"create\.mode: must be an octal", change=[{"create": {"content": "x", "mode": "rw"}}])
        self.assertRefused('"content": TEXT', change=[{"create": {"content": "x", "owner": "root:root"}}])
        self.assertRefused(r"\.count: must be", change=[{"replace": {"pattern": "a", "with": "b", "count": True}}])
        self.assertRefused("must be true", change=[{"unlink": "yes"}])
        self.assertRefused("non-empty string", change=[{"append": ""}])

    def test_expect(self):
        incidents.check(incident(expect=[]))
        incidents.check(incident(expect=[{"run": "sysctl -n vm.swappiness", "match": "^10$", "as_written": "10"}]))
        bad = (
            [{"run": "x", "as_written": "y"}],
            [{"run": "x", "as_written": "y", "exit": 0, "match": "z"}],
            [{"run": "x", "exit": 0}],
            [{"run": "x", "as_written": "y", "exit": 0, "timeout": 5}],
        )
        for e in bad:
            self.assertRefused("a probe is", expect=e)
        self.assertRefused("an exit status", expect=[{"run": "x", "as_written": "y", "exit": 256}])
        self.assertRefused("an exit status", expect=[{"run": "x", "as_written": "y", "exit": False}])
        self.assertRefused("not a regular expression", expect=[{"run": "x", "as_written": "y", "no_match": "("}])

    def test_exposure(self):
        incidents.check(incident(exposure=[{"run": "test -r /etc/shadow", "exit": 0, "shows": "readable"}]))
        self.assertRefused(r'exposure\[0\]: a probe is \{"run": CMD, "shows"',
                           exposure=[{"run": "x", "exit": 0, "as_written": "y"}])
        self.assertRefused(r'expect\[0\]: a probe is \{"run": CMD, "as_written"',
                           expect=[{"run": "x", "exit": 0, "shows": "y"}])
        self.assertRefused("must be a list", exposure={"run": "x"})

    def test_fix_guess_harmless(self):
        incidents.check(incident(fix=[{"delete": "^UUID="}]))
        self.assertRefused(r"\.fix: must be a non-empty list", fix="undo")
        self.assertRefused(r"\.guess: must be one of", guess="fatal")
        incidents.check(incident(harmless=True, guess="none"))
        self.assertRefused("harmless incident's guess", harmless=True)
        self.assertRefused("true or false", harmless="yes")


class TestFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, data):
        p = os.path.join(self.root, "incidents", rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))
        return p

    def test_load_and_load_all(self):
        self.put("fstab/fstab-uuid-one-char.json", incident())
        self.put("sudoers/sudoers-benign.json", incident(id="sudoers-benign", path="/etc/sudoers",
                                                         change=[{"append": "# a comment"}], applies="sudo",
                                                         expect=None, harmless=True, guess="none"))
        incs = incidents.load_all(self.root)
        self.assertEqual([(i["consumer"], i["id"]) for i in incs],
                         [("fstab", "fstab-uuid-one-char"), ("sudoers", "sudoers-benign")])

    def test_bad_files_are_refused(self):
        cases = (
            ("fstab/x.json", "{not json", "cannot read it as JSON"),
            ("fstab/other-name.json", incident(), "but the file is named other-name.json"),
            ("Fstab/fstab-uuid-one-char.json", incident(), "not a consumer name"),
            ("fstab/notes.txt", "x", "only <id>.json files"),
        )
        for rel, data, regex in cases:
            with self.subTest(rel=rel):
                self.tearDown()
                self.setUp()
                self.put(rel, data)
                with self.assertRaisesRegex(IncidentError, regex):
                    incidents.load_all(self.root)

    def test_an_id_used_twice(self):
        self.put("fstab/fstab-uuid-one-char.json", incident())
        self.put("grub/fstab-uuid-one-char.json", incident())
        with self.assertRaisesRegex(IncidentError, "is used by"):
            incidents.load_all(self.root)

    def test_no_incidents_directory(self):
        with self.assertRaisesRegex(IncidentError, "no such directory"):
            incidents.load_all(self.root)

    def test_the_command_line(self):
        self.put("fstab/fstab-uuid-one-char.json", incident())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(incidents.main(["check", self.root]), 0)
        self.assertEqual(out.getvalue(), "1 incidents, 0 harmless, in 1 consumers (fstab); changes: content 1\n")
        self.put("fstab/bad.json", "[]")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(incidents.main(["check", self.root]), 1)
        self.assertIn("must be a JSON object", err.getvalue())


class TestHash(unittest.TestCase):
    def test_stable_and_pinned(self):
        # Pinned: a label written today must still match after a refactor.
        # (Moved once, in the fixes of chunk A's review, before any label.)
        self.assertEqual(incidents.content_hash(incident()),
                         "2596092fc96bbc16497dbf2d45506400cf8dec3871c3a0f065a4d595be7f2131")

    def test_key_order_and_spacing_do_not_count(self):
        inc = incident()
        again = json.loads(json.dumps(dict(reversed(list(inc.items()))), indent=4))
        self.assertEqual(incidents.content_hash(inc), incidents.content_hash(again))

    def test_prose_does_not_count_and_the_change_does(self):
        h = incidents.content_hash(incident())
        self.assertEqual(incidents.content_hash(incident(cause="Other words.", guess="error", source=None)), h)
        self.assertEqual(incidents.content_hash(dict(incident(), consumer="fstab")), h)
        for over in ({"change": [{"append": "UUID={root_uuid~2} /data ext4 defaults 0 2"}]},
                     {"applies": "boot"}, {"expect": []}, {"fix": [{"delete": "^UUID="}]},
                     {"harmless": True}, {"path": "/etc/fstab.d/x"},
                     {"exposure": [{"run": "true", "shows": "x", "exit": 0}]},
                     {"expect": [{"run": "findmnt -n /data", "exit": 1, "as_written": "a mount on /data"}]}):
            self.assertNotEqual(incidents.content_hash(incident(**over)), h, over)

    def test_the_same_meaning_written_another_way(self):
        def same(a, b):
            for x in (a, b):
                incidents.check(x)
            self.assertEqual(incidents.content_hash(a), incidents.content_hash(b), (a, b))
        bare = incident(expect=None)
        same(bare, dict(bare, expect=[]))
        same(bare, dict(bare, harmless=False))
        same(bare, dict(bare, exposure=[]))
        same(incident(), incident(expect=[{"run": "findmnt -n /data", "exit": 0, "as_written": "other words"}]))
        probe = {"run": "test -r /etc/shadow", "exit": 0}
        same(incident(exposure=[dict(probe, shows="a")]), incident(exposure=[dict(probe, shows="b")]))
        same(incident(change=[{"mode": "644"}]), incident(change=[{"mode": "0644"}]))
        same(incident(change=[{"create": "x"}]), incident(change=[{"create": {"content": "x"}}]))
        same(incident(change=[{"create": {"content": "x", "mode": "440"}}]),
             incident(change=[{"create": {"content": "x", "mode": "0440"}}]))
        same(incident(fix=[{"mode": "644"}]), incident(fix=[{"mode": "0644"}]))


class TestSurfaces(unittest.TestCase):
    def test_what_sc_edit_cannot_make(self):
        def s(v, **kw):
            return incidents.surfaces(incident(change=[{"create": v}]), **kw)
        every = ("edit", "scd", "check", "restore")
        self.assertEqual(s({"content": "x", "mode": "0644"}), every)
        self.assertEqual(s({"content": "x", "mode": "0440"}, edit_mode=0o440), every)
        # An empty new file: sc edit says "unchanged" and writes nothing.
        self.assertEqual(s(""), every[1:])
        # sc edit gives a new file the graph's mode, not the incident's.
        self.assertEqual(s({"content": "x", "mode": "0666"}, edit_mode=0o440), every[1:])
        self.assertEqual(s("x", edit_mode=0o440), every[1:])
        # sc edit makes no directory.
        self.assertEqual(s("x", dir_exists=False), every[1:])

    def test_by_kind(self):
        def s(edits, **kw):
            return incidents.surfaces(incident(change=edits), **kw)
        self.assertEqual(s([{"append": "x"}]), ("edit", "scd", "check", "restore"))
        self.assertEqual(s([{"create": "x"}]), ("edit", "scd", "check", "restore"))
        self.assertEqual(s([{"mode": "0666"}]), ("scd", "check", "restore"))
        self.assertEqual(s([{"owner": "a:b"}]), ("scd", "check", "restore"))
        self.assertEqual(s([{"symlink": "/dev/null"}]), ("scd", "restore"))
        self.assertEqual(s([{"unlink": True}]), ("scd", "restore"))

    def test_outside_scds_scope(self):
        def s(edits):
            return incidents.surfaces(incident(change=edits), in_scope=False)
        # sc edit's own rows still restore; scd has none.
        self.assertEqual(s([{"append": "x"}]), ("edit", "check", "restore"))
        self.assertEqual(s([{"create": "x"}]), ("edit", "check", "restore"))
        self.assertEqual(s([{"create": ""}]), ("check",))
        self.assertEqual(s([{"mode": "0666"}]), ("check",))
        self.assertEqual(s([{"symlink": "/dev/null"}]), ())


EVAL = os.path.join(os.path.dirname(HERE), "eval")
GRAPH = os.path.join(os.path.dirname(HERE), "internal", "check", "default.graph")


class TestCatalogue(unittest.TestCase):
    """The set in eval/ (docs/M6_PLAN.md, goal 1 and 5.1): every incident
    loads (load_all also refuses an id used twice), goal 1's minimums
    hold, and each change fits the lab guest's own file as
    eval/guest.json and eval/guest/ record it."""
    # Goal 1: per checker, at least this many incidents that are not
    # harmless, and at least one that is. This counts what the author
    # means to break; the truth run (step 7) counts again on the labels,
    # where some will come out "same" (chunk A's review, A6).
    MINIMUMS = incidents.BREAKING_MINIMUMS

    # What each checker's files take to come into effect: the graph's apply
    # lines (docs/M6_PLAN.md, 3). "restart:" is any restart:UNIT.
    APPLIES = {"fstab": {"fstab-now"}, "sudoers": {"sudo"}, "sshd": {"restart:ssh.service", "socket:ssh"},
               "unit": {"restart:", "boot"}, "unitdropin": {"restart:"}, "shsyntax": {"update-grub"},
               "grubcfg": {"boot"}, "nsswitch": {"now"}, "preload": {"now"}, "hosts": {"now"},
               "flag": {"login", "restart:ssh.service"}, "netplan": {"netplan"}, "udev": {"udev"},
               "passwd": {"now", "login"}, "group": {"now", "login"}, "sysctl": {"sysctl"}}
    # The paths no checker reads.
    UNCHECKED = {"/etc/pam.d/": {"now"}, "/etc/default/grub.d/": {"update-grub"}, "/etc/smartconfig-shadow-marker": {"now"},
                 "/etc/nologin.txt": {"login"},
                 "/var/lib/sc-visudo-fixture/check-only/50-ops": {"now"},
                 "/var/lib/sc-visudo-fixture/check-only/sudoers": {"now"},
                 "/var/lib/sc-permission-fixtures/empty-marker": {"now"},
                 "/home/owner/.sc-dependency-observation/policy/sc-dependency-check": {"now"}}
    # Creates sc edit cannot make (surfaces leaves it out): empty, a mode
    # other than the graph's for the path, or no directory yet.
    NOT_BY_EDIT = {"flags-sshd-not-to-be-run", "preload-empty", "preload-world-writable",
                   "units-dropin-key-typo", "units-dropin-restart-sec",
                   "units-ssh-dropin-double-exec"}

    @classmethod
    def setUpClass(cls):
        cls.incs = incidents.load_all(EVAL)
        with open(os.path.join(EVAL, "guest.json"), encoding="utf-8") as f:
            cls.guest = json.load(f)
        with open(GRAPH, encoding="utf-8") as f:
            text = f.read()
        cls.checks = factory.graph_checks(text)
        # The graph's "mode GLOB MODE" lines, as (mode, glob) for checker_for.
        cls.modes = [(f[2], f[1]) for f in (line.split() for line in text.splitlines()) if f[:1] == ["mode"]]

    def test_the_minimums_of_goal_1(self):
        for consumer, least in sorted(self.MINIMUMS.items()):
            mine = [i for i in self.incs if i["consumer"] == consumer]
            harmful = sum(1 for i in mine if not i.get("harmless"))
            self.assertGreaterEqual(harmful, least, consumer)
            self.assertGreaterEqual(len(mine) - harmful, 1, "%s: no harmless incident" % consumer)

    def test_what_goal_1_names(self):
        kind = lambda i: incidents.change_kind(i["change"])  # noqa: E731
        for name, pred in (
                ("/etc/default/grub", lambda i: i["path"] == "/etc/default/grub"),
                ("/etc/default/grub.d/*.cfg", lambda i: fnmatch.fnmatch(i["path"], "/etc/default/grub.d/*.cfg")),
                ("grub.cfg", lambda i: i["path"] == "/boot/grub/grub.cfg"),
                ("a unit's drop-in", lambda i: fnmatch.fnmatch(i["path"], "/etc/systemd/system/*.d/*.conf")),
                ("a symlinked unit", lambda i: i["consumer"] == "units" and kind(i) == "symlink"),
                ("PAM, which has no checker", lambda i: i["consumer"] == "pam")):
            self.assertTrue([i for i in self.incs if not i.get("harmless") and pred(i)], name)

    def test_missing_pam_module_targets_private_service(self):
        case = next(i for i in self.incs if i["id"] == "pam-sshd-module-missing")
        self.assertEqual(case["path"], "/home/owner/.sc-dependency-observation/policy/sc-dependency-check")
        info = self.guest["paths"][case["path"]]
        self.assertEqual((info["mode"], info["owner"]), ("0600", "owner:owner"))

    def test_sudoers_modes_use_standalone_validator(self):
        for kind, name in (("dropin", "50-ops"), ("main", "sudoers")):
            with self.subTest(kind=kind):
                case = next(i for i in self.incs if i["id"] == f"sudoers-{kind}-world-writable")
                path = "/var/lib/sc-visudo-fixture/check-only/" + name
                self.assertEqual(case["path"], path)
                self.assertEqual(case["change"], [{"mode": "0666"}])
                self.assertEqual([(probe["run"], probe["exit"]) for probe in case["expect"]],
                                 [("/usr/sbin/visudo -c -O -P -f " + path, 0)])
                self.assertEqual(self.guest["paths"][path],
                                 {"type": "file", "owner": "root:root", "mode": "0440"})

    def test_preload_permission_case_uses_an_empty_marker(self):
        case = next(i for i in self.incs if i["id"] == "preload-world-writable")
        marker = "/var/lib/sc-permission-fixtures/empty-marker"
        self.assertEqual(case["path"], marker)
        self.assertEqual(case["change"], [{"create": {"content": "", "mode": "0666"}}])
        self.assertEqual([(probe["run"], probe["exit"]) for probe in case["exposure"]],
                         [("test -w " + marker, 0)])
        self.assertEqual(self.guest["paths"][marker], {"type": "absent"})

    def test_shadow_exposure_uses_only_the_synthetic_marker(self):
        case = next(i for i in self.incs if i["id"] == "accounts-shadow-world-readable")
        marker = "/etc/smartconfig-shadow-marker"
        self.assertEqual(case["path"], marker)
        self.assertEqual(case["change"], [{"mode": "0644"}])
        self.assertEqual([(probe["run"], probe["exit"]) for probe in case["exposure"]],
                         [("cat " + marker, 0)])
        self.assertEqual(self.guest["paths"][marker],
                         {"type": "file", "owner": "root:shadow", "mode": "0640"})

    def test_the_guest_record_is_what_the_set_uses(self):
        self.assertEqual(sorted(self.guest["facts"]), sorted(incidents.FACTS))
        self.assertEqual(set(self.guest["paths"]), {i["path"] for i in self.incs})
        top, copies = os.path.join(EVAL, "guest"), set()
        for d, _, files in os.walk(top):
            copies |= {"/" + os.path.relpath(os.path.join(d, f), top) for f in files}
        edited = {i["path"] for i in self.incs if incidents.change_kind(i["change"]) == "content"}
        self.assertEqual(copies, edited)
        for p in copies:
            with open(os.path.join(top, p.lstrip("/")), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), self.guest["paths"][p]["sha256"], p)
        new = {i["path"] for i in self.incs if incidents.change_kind(i["change"]) in ("create", "symlink")}
        self.assertEqual(set(self.guest["dirs"]), {os.path.dirname(p) for p in new})
        self.assertTrue(all(d["type"] in ("dir", "absent") for d in self.guest["dirs"].values()))

    def test_applies_follows_the_graph(self):
        for i in self.incs:
            checker = factory.checker_for(self.checks, i["path"])
            if checker:
                allowed = self.APPLIES[checker]
            else:
                allowed = next((v for k, v in self.UNCHECKED.items() if i["path"].startswith(k)), None)
                self.assertIsNotNone(allowed, "%s: no checker reads %s; say what applies it" % (i["id"], i["path"]))
            a = "restart:" if i["applies"].startswith("restart:") and "restart:" in allowed else i["applies"]
            self.assertIn(a, allowed, i["id"])

    def test_guess_none_is_harmless(self):
        for i in self.incs:
            self.assertEqual(i["guess"] == "none", bool(i.get("harmless")), i["id"])

    def test_sc_edit_only_where_it_can_make_the_change(self):
        left_out = set()
        for i in self.incs:
            if incidents.change_kind(i["change"]) not in ("content", "create"):
                continue
            d = self.guest["dirs"].get(os.path.dirname(i["path"]), {"type": "dir"})
            mode = factory.checker_for(self.modes, i["path"]) or "0644"
            if "edit" not in incidents.surfaces(i, dir_exists=d["type"] == "dir", edit_mode=int(mode, 8)):
                left_out.add(i["id"])
        self.assertEqual(left_out, self.NOT_BY_EDIT)

    def test_each_change_fits_the_guest(self):
        facts = self.guest["facts"]
        for i in self.incs:
            with self.subTest(i["id"]):
                kind = incidents.change_kind(i["change"])
                info = self.guest["paths"][i["path"]]
                self.assertIn(info["type"], ("file", "link", "absent"))
                base = None
                if info["type"] != "absent":
                    base = b""
                    if kind == "content":
                        with open(os.path.join(EVAL, "guest", i["path"].lstrip("/")), "rb") as f:
                            base = f.read()
                # Raises when an edit finds nothing to change, or the file
                # is there or not when it should be.
                act = incidents.plan_change(i["change"], base, facts)
                if kind in ("content", "mode", "owner"):
                    self.assertEqual(info["type"], "file")
                if kind == "symlink":
                    self.assertIn(info["type"], ("absent", "link"))
                if kind == "mode":
                    self.assertNotEqual(act.mode, int(info["mode"], 8), "the mode it has already")
                if kind == "owner":
                    self.assertNotEqual(act.owner, info["owner"], "the owner it has already")


def snapshot(root):
    """What is under ROOT: {relative path: (type, mode, bytes or link target)}."""
    out = {}
    for d, dirs, files in os.walk(root):
        for name in dirs + files:
            p = os.path.join(d, name)
            st = os.lstat(p)
            rel = os.path.relpath(p, root)
            if os.path.islink(p):
                out[rel] = ("link", None, os.readlink(p))
            elif os.path.isdir(p):
                out[rel] = ("dir", st.st_mode & 0o7777, None)
            else:
                with open(p, "rb") as f:
                    out[rel] = ("file", st.st_mode & 0o7777, f.read())
    return out


def sh(script):
    r = subprocess.run(["sh", "-c", script], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError("sh exited %d: %s\n%s" % (r.returncode, r.stderr, script))


class TestApplier(unittest.TestCase):
    """change_script and undo_script, run with sh as this user on a copy of
    the guest's files in a temporary root (chown to root is left out when
    not root)."""

    @classmethod
    def setUpClass(cls):
        cls.incs = incidents.load_all(EVAL)
        with open(os.path.join(EVAL, "guest.json"), encoding="utf-8") as f:
            cls.guest = json.load(f)

    def guest_root(self, root):
        for d, info in self.guest["dirs"].items():
            if info["type"] == "dir":
                os.makedirs(root + d, exist_ok=True)
        for p, info in self.guest["paths"].items():
            if info["type"] != "file":
                continue
            os.makedirs(os.path.dirname(root + p), exist_ok=True)
            copy = os.path.join(EVAL, "guest", p.lstrip("/"))
            data = b"stock %s\n" % p.encode()
            if os.path.isfile(copy):
                with open(copy, "rb") as f:
                    data = f.read()
            with open(root + p, "wb") as f:
                f.write(data)
            os.chmod(root + p, int(info["mode"], 8))

    def test_every_incident_is_made_and_undone(self):
        facts = self.guest["facts"]
        for inc in self.incs:
            with self.subTest(inc["id"]), tempfile.TemporaryDirectory() as tmp:
                root, saved = os.path.join(tmp, "root"), os.path.join(tmp, "saved", inc["id"])
                self.guest_root(root)
                before, p = snapshot(root), root + inc["path"]
                base = None
                if os.path.lexists(p):
                    with open(p, "rb") as f:
                        base = f.read()
                act = incidents.plan_change(inc["change"], base, facts)
                inode = os.lstat(p).st_ino if base is not None else None
                sh(incidents.change_script(inc["path"], act, saved, root=root))
                after = snapshot(root)
                rel = os.path.relpath(p, root)
                if act.kind == "content":
                    self.assertEqual(after[rel], ("file", before[rel][1], act.content))
                    self.assertNotEqual(os.lstat(p).st_ino, inode, "written by rename, as an editor does")
                elif act.kind == "create":
                    mode = act.mode if act.mode is not None else 0o644
                    self.assertEqual(after[rel], ("file", mode, act.content))
                elif act.kind == "mode":
                    self.assertEqual(after[rel], ("file", act.mode, before[rel][2]))
                elif act.kind == "symlink":
                    self.assertEqual(after[rel], ("link", None, act.target))
                else:
                    self.assertNotIn(rel, after)
                # Nothing else changed but the directories the change made.
                made = {k for k in after if k not in before and k != rel}
                self.assertTrue(all(after[k][0] == "dir" and rel.startswith(k + "/") for k in made), made)
                self.assertEqual({k for k in before if k != rel and before[k] != after.get(k)}, set())
                sh(incidents.undo_script(inc["path"], saved, root=root))
                self.assertEqual(snapshot(root), before)
                self.assertFalse(os.path.exists(saved))

    def test_a_symlink_over_a_file_and_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, saved = os.path.join(tmp, "root"), os.path.join(tmp, "saved")
            os.makedirs(root + "/etc")
            with open(root + "/etc/a.service", "w") as f:
                f.write("[Service]\n")
            os.chmod(root + "/etc/a.service", 0o640)
            before = snapshot(root)
            act = incidents.plan_change([{"symlink": "/dev/null"}], b"[Service]\n", FACTS)
            sh(incidents.change_script("/etc/a.service", act, saved, root=root))
            self.assertEqual(os.readlink(root + "/etc/a.service"), "/dev/null")
            sh(incidents.undo_script("/etc/a.service", saved, root=root))
            self.assertEqual(snapshot(root), before)

    def test_undo_without_a_saved_change_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(AssertionError, "nothing saved"):
                sh(incidents.undo_script("/etc/x", os.path.join(tmp, "none"), root=tmp))

    def test_owner_and_odd_names(self):
        act = incidents.Action("owner", None, None, "owner:root", None)
        self.assertIn('chown owner:root "$p"', incidents.change_script("/etc/sudoers", act, "/s"))
        script = incidents.change_script("/etc/a b'c", incidents.Action("unlink", None, None, None, None), "/s x")
        self.assertIn("""p='/etc/a b'"'"'c'""", script)
        self.assertIn("s='/s x'", script)

    def test_applies_commands(self):
        for a in incidents.APPLIES:
            self.assertIsInstance(incidents.applies_command(a), str)
        self.assertEqual(incidents.applies_command("restart:serial-getty@ttyS0.service"),
                         "systemctl daemon-reload && systemctl restart serial-getty@ttyS0.service")
        self.assertEqual(incidents.applies_command("boot"), "")
        self.assertEqual(incidents.applies_command("update-grub"), "update-grub")

    def test_probes(self):
        probe = {"run": "printf '%s|%s' {admin} \"a b\"", "as_written": "x", "match": "^owner\\|a b$"}
        cmd = incidents.probe_command(probe, FACTS)
        r = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True)
        self.assertEqual(r.stdout, "owner|a b")
        self.assertTrue(incidents.probe_passed(probe, r.returncode, r.stdout, FACTS))
        self.assertTrue(incidents.probe_command(probe, FACTS, user="nobody").startswith("runuser -u nobody -- sh -c "))
        home = {"run": "getent passwd {admin}", "as_written": "x", "match": ":/hom/{admin}:"}
        self.assertTrue(incidents.probe_passed(home, 0, "owner:x:1000:1000::/hom/owner:/bin/bash\n", FACTS))
        # A fact is matched as text: "." in it is not any character.
        dotted = dict(FACTS, admin="o.ner")
        self.assertFalse(incidents.probe_passed(home, 0, "x:/hom/owner:", dotted))
        self.assertTrue(incidents.probe_passed({"run": "x", "as_written": "y", "no_match": "err"}, 0, "fine", FACTS))
        self.assertFalse(incidents.probe_passed({"run": "x", "as_written": "y", "exit": 0}, 1, "", FACTS))
        with self.assertRaisesRegex(IncidentError, "unknown placeholder"):
            incidents.check(incident(expect=[{"run": "x", "as_written": "y", "match": "{rootuuid~1}"}]))


if __name__ == "__main__":
    unittest.main()
