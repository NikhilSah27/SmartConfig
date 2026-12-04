import json
import tempfile
from pathlib import Path

import incidents
import vm
import unittest
from unittest.mock import Mock, patch

import eval_candidate as candidate
import eval_candidate_guest as guest


class TestCandidate(unittest.TestCase):
    def test_catalogue_verdict_uses_measured_results(self):
        clean = dict(catalogue_false_alarm_pass=True, restore={"healthy": 82, "n": 82},
                     unlabelled={}, partial={})
        self.assertEqual(candidate.catalogue_verdict(clean), "PASS")
        for change in ({"unlabelled": {"example": "no result"}}, {"partial": {"example": ["edit"]}},
                       {"catalogue_false_alarm_pass": None}):
            self.assertEqual(candidate.catalogue_verdict(clean | change), "PARTIAL")
        for change in ({"catalogue_false_alarm_pass": False},
                       {"restore": {"healthy": 81, "n": 82, "refused": ["private-fixture"]}}):
            # A measured failure stays visible even if other cases are pending.
            self.assertEqual(candidate.catalogue_verdict(clean | change), "FAIL")
            self.assertEqual(candidate.catalogue_verdict(clean | change | {"partial": {"other": ["check"]}}), "FAIL")

    def test_refused_requires_table_and_receipt(self):
        path = "/etc/default/grub"
        output = ("SEVERITY FILE LINE RULE PROBLEM\nblocker /etc/default/grub 11 grub-cmdline-root missing\n\n"
                  "not saved: /etc/default/grub is unchanged; your version is kept at /tmp/example\n")
        self.assertEqual(guest.refused(path, output)[0]["rule"], "grub-cmdline-root")
        with self.assertRaises(ValueError):
            guest.refused(path, output.replace("not saved:", "saved:"))

    def test_final_restore_ownership_guard(self):
        # Step 8's private PAM fixture. Its diagnostic is reused offline only.
        path = Path("/home/owner/example")
        stock = {"sha256": "a" * 64}
        changed = {"sha256": "b" * 64}
        refused = dict(rc=1, out="", err="sc: refusing to restore into /home/owner "
                       "(owner uid 1000, not root); see it with: sc cat bfef69\n")
        with patch.object(guest, "nonroot_parents", return_value={"/home/owner": 1000}), \
                patch.object(guest, "state", return_value=changed):
            command = Mock(return_value=refused)
            result = guest.restore_version(command, path, "bfef69", stock, final_candidate=changed)
            command.assert_called_once_with("restore", "bfef69", codes=(0, 1, 2))
            self.assertEqual(result["restore_refusal"]["result"], refused)
            self.assertFalse(result["restore_asked"])
            for invalid in (refused | {"out": "extra"}, refused | {"err": refused["err"] + "extra"},
                            refused | {"err": refused["err"].replace("bfef69", "aaa111")},
                            refused | {"err": refused["err"].replace("/home/owner", "/elsewhere")},
                            refused | {"err": refused["err"].replace("uid 1000", "uid 1001")}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    guest.restore_version(Mock(return_value=invalid), path, "bfef69", stock,
                                          final_candidate=changed)
            with patch.object(guest, "state", side_effect=[changed, stock]), self.assertRaises(ValueError):
                guest.restore_version(command, path, "bfef69", stock, final_candidate=changed)

    def test_guard_uses_first_nonroot_parent_from_root(self):
        path = Path("/home/owner/subdir/sample")
        evidence = dict(path=str(path), parents={"/home/owner/subdir": 1001, "/home/owner": 1000},
                        result=dict(rc=1, out="", err="sc: refusing to restore into /home/owner "
                                    "(owner uid 1000, not root); see it with: sc cat bfef69\n"))
        guest.verify_ownership_refusal(path, "bfef69", evidence)
        evidence["result"]["err"] = evidence["result"]["err"].replace("/home/owner ", "/home/owner/subdir ")
        with self.assertRaises(ValueError):
            guest.verify_ownership_refusal(path, "bfef69", evidence)

    def test_only_named_cases_and_paths(self):
        root=Path(vm.REPO)/"eval"
        catalogue=incidents.load_all(str(root))
        ids=guest.permitted(catalogue,json.loads((root/"guest.json").read_bytes())["paths"])
        self.assertIn("grub-cfg-root-wrong",ids)
        self.assertIn("fstab-uuid-one-char",ids)
        self.assertIn("accounts-shadow-world-readable",ids)
        self.assertNotIn("sudoers-main-world-writable",ids)
        self.assertNotIn("grub-custom-cfg-unclosed",ids)
        with self.assertRaises(ValueError):
            guest.verify_case(dict(id="grub-cfg-root-wrong", path="/etc/shadow"))

    def test_challenge_and_health(self):
        snap = dict(boot_id="11111111-1111-4111-8111-111111111111", ssh="connected", sudo="ok",
                    sudo_warning=False, failed_units=[], run="r")
        record = dict(challenge="a"*32, checker_sha256="b"*64, boot_id=snap["boot_id"])
        candidate.verify_identity(record, "a"*32, "b"*64, snap, snap)
        for broken in (dict(challenge="c"*32), dict(checker_sha256="c"*64), dict(boot_id="")):
            with self.assertRaises(ValueError):
                candidate.verify_identity(record | broken, "a"*32, "b"*64, snap, snap)
        with self.assertRaises(ValueError):
            candidate.verify_identity(record, "a"*32, "b"*64, snap, snap | dict(sudo_warning=True))

    def test_collection_stops_after_checkpointing_unhealthy_restore(self):
        snap = dict(boot_id="11111111-1111-4111-8111-111111111111", run="r", ssh="connected",
                    sudo="ok", sudo_warning=False, failed_units=[])
        cases = [{"id": "first"}, {"id": "second"}]
        row = {"id": "first", "surfaces": {"restore": {"asked": False, "healthy": False}}}
        response = Mock(ok=True, out="{}")
        with (tempfile.TemporaryDirectory() as name,
              patch.object(vm, "ssh", return_value=response),
              patch.object(vm, "scp_to", return_value=response),
              patch.object(candidate.health, "observe", side_effect=[snap, snap | {"failed_units":["test.service"]}]),
              patch.object(candidate, "verify_result", return_value=row)):
            root = Path(name)
            deb = root / "candidate.deb"
            deb.touch()
            package = dict(binary="b"*64, sha256="c"*64)
            results = candidate.collect({"ssh_port": 22, "key": "key"}, "secret", deb, package, cases,
                                        {"first","second"}, {}, {}, root)
            self.assertEqual(results, [row])
            self.assertEqual(json.loads((root/"results.json").read_bytes()), [row])
            proof = json.loads((root/"first"/"observation.json").read_bytes())
            self.assertEqual(proof["after"]["failed_units"], ["test.service"])
            self.assertFalse((root/"second").exists())

    def test_guest_redaction_preserves_added_identity_and_journal(self):
        path="/etc/hosts"
        def tsv(contents):
            return dict(rc=0,out=f"file\t{path}\tchecked\t-\n"+ "".join(
                f"finding\thosts-test\twarning\t{path}\t{n}\tprivate-key\tprivate-{msg}\n" for n,msg in contents))
        guest.check_record.salt=b"abc"
        before=guest.check_record(path,tsv([(1,"old")]))
        after=guest.check_record(path,tsv([(3,"old"),(4,"new")]))
        self.assertNotIn("private",json.dumps([before,after]))
        self.assertEqual(candidate.added(path,before,after),[dict(rule="hosts-test",severity="warning",line=4)])
        msgs=["T1 /etc/hosts: changed (123abc)","T1 /etc/hosts: check: warning hosts-test, line 4: private text (123abc)"]
        redacted=guest.private_journal(path,"123abc","changed",msgs)
        self.assertNotIn("private",json.dumps(redacted))
        self.assertEqual(candidate.scside.watcher_findings(path,"123abc",redacted),candidate.added(path,before,after))

    def test_metadata_requires_private_plan_and_distinct_watcher_row(self):
        inc=dict(id="accounts-shadow-world-readable",consumer="accounts",path="/etc/smartconfig-shadow-marker",
                 change=[dict(mode="0644")],cause="permission marker",applies="now",guess="error",fix="restore")
        token="a"*32
        binary="b"*64
        snap=dict(run="test",boot_id="11111111-1111-4111-8111-111111111111",ssh="connected",
                  sudo="ok",sudo_warning=False,failed_units=[])
        stock=dict(sha256="c"*64,uid=0,gid=42,mode=0o640)
        mode=stock|dict(mode=0o644)
        plan=dict(live=None,stock=stock,candidate=mode,changed_lines=[])
        record=dict(id=inc["id"],incident_hash=incidents.content_hash(inc),unit="sc-eval-"+token+".service",
                    challenge=token,checker_sha256=binary,boot_id=snap["boot_id"],stock=stock,restored=stock,
                    candidate=mode,live_after=None,live_before=None,free_bytes=300*1024**2,watcher_pid=40,
                    stock_id="abc123",auto_id="123abc",watcher_added=[],watcher_event="mode 0640->0644",
                    journal=["T1 /etc/smartconfig-shadow-marker: mode 0640->0644 (123abc)"],changed_lines=[],
                    before=dict(state="no-checker",rows=[]),after=dict(state="no-checker",rows=[]),edit=None,
                    restore_asked=False,restore_receipt="restored /etc/smartconfig-shadow-marker from abc123")
        result=candidate.verify_result(inc,record,token,binary,snap,snap,plan)
        self.assertEqual(set(result["surfaces"]),{"scd","check","restore"})
        self.assertTrue(result["surfaces"]["restore"]["healthy"])
        failed = snap | {"failed_units": ["example.service"]}
        unhealthy = candidate.verify_result(inc,record,token,binary,snap,failed,plan)
        self.assertEqual(unhealthy["surfaces"], result["surfaces"] | {"restore": {"asked":False, "healthy":False}})
        root = Path(vm.REPO) / "eval"
        scored = candidate.score.score(incidents.load_all(str(root)), json.loads((root/"labels.json").read_bytes()),
                                       [unhealthy])
        self.assertEqual(scored["restore"]["unhealthy"], [inc["id"]])
        self.assertEqual(candidate.catalogue_verdict(scored), "FAIL")
        failed_mount = snap | {"failed_units": ["data.mount"]}
        row = candidate.verify_result(inc, record, token, binary, snap, failed_mount, plan)
        self.assertFalse(row["surfaces"]["restore"]["healthy"])
        for incomplete in ({"ssh":"unavailable"}, {"sudo":"failed"}, {"sudo_warning":True},
                           {"run":"different"}, {"boot_id":"22222222-2222-4222-8222-222222222222"},
                           {"failed_units":None}, {"failed_units":[""]}):
            with self.subTest(incomplete=incomplete), self.assertRaises(ValueError):
                candidate.verify_result(inc,record,token,binary,snap,failed | incomplete,plan)
        with self.assertRaises(ValueError):
            candidate.verify_result(inc,record,token,binary,failed,failed,plan)
        with self.assertRaises(ValueError):
            candidate.verify_result(inc,record | {"restored":mode},token,binary,snap,failed,plan)
        guard = dict(path=inc["path"], parents={"/etc": 1000}, result=dict(rc=1, out="",
                     err="sc: refusing to restore into /etc (owner uid 1000, not root); see it with: sc cat abc123\n"))
        refused = record | dict(restore_receipt=None, restore_refusal=guard, restored=mode)
        observed_plan = plan | dict(nonroot_parents={"/etc": 1000})
        row = candidate.verify_result(inc,refused,token,binary,snap,snap,observed_plan)
        with self.assertRaises(ValueError):
            candidate.verify_result(inc,refused,token,binary,snap,failed,observed_plan)
        self.assertEqual(row["surfaces"], result["surfaces"] | {"restore": {"outcome":"refused", "asked":False}})
        for bad in (dict(restored=stock), dict(restore_asked=True), dict(restore_receipt=record["restore_receipt"]),
                    dict(restore_refusal=guard | {"path":"/etc/unrelated"}), dict(stock_id="abc124")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                candidate.verify_result(inc,refused|bad,token,binary,snap,snap,observed_plan)
        for owners in ({}, {"/etc":0}, {"/etc":1001}, {"/etc":True}, {"/etc":1000,"/":1001}):
            with self.subTest(owners=owners), self.assertRaises(ValueError):
                candidate.verify_result(inc,refused|{"restore_refusal":guard | {"parents":owners}},
                                        token,binary,snap,snap,plan | {"nonroot_parents":owners})
        with self.assertRaises(ValueError):
            candidate.verify_result(inc,refused,token,binary,snap,snap,plan)
        for bad in (dict(candidate=stock),dict(stock_id="123abc"),dict(journal=[]),dict(changed_lines=[1]),
                    dict(restore_asked="false")):
            with self.assertRaises(ValueError):
                candidate.verify_result(inc,record|bad,token,binary,snap,snap,plan)
