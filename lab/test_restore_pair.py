import copy
from pathlib import Path
import unittest

import restore_pair as pair


class RestorePairTest(unittest.TestCase):
    def setUp(self):
        self.root = Path("/var/tmp/sc-pair-123/root-policy/sc-dependency-check")
        self.guard = Path("/home/owner/.sc-dependency-observation/policy/sc-dependency-check")

    def row(self, path, guarded):
        ident = "abcdef"
        uid = 1000 if guarded else 0
        stock = dict(sha256="stock", uid=uid, gid=uid, mode=0o600)
        edited = dict(sha256="changed", uid=1000, gid=1000, mode=0o600 if guarded else 0o640)
        out = f"restored {path} from {ident} (mode 0600 root:root), previous state saved as 123456\n"
        err = f"sc: refusing to restore into /home/owner (owner uid 1000, not root); see it with: sc cat {ident}\n"
        return dict(path=str(path), stock=stock, changed=edited, after=copy.copy(edited if guarded else stock),
                    parents={"/home/owner": 1000} if guarded else {},
                    snapshot=dict(argv=[pair.SC, "snapshot", "-q", str(path)], rc=0, out=ident+"\n", err=""),
                    restore=dict(argv=[pair.SC, "restore", ident], rc=int(guarded),
                                 out="" if guarded else out, err=err if guarded else ""))

    def check(self, row, guarded):
        pair.verify_row(row, self.guard if guarded else self.root, guarded, "stock", "changed")

    def test_guard_needs_owner_refusal_and_unchanged_file(self):
        row = self.row(self.guard, True)
        self.check(row, True)
        for field, value in (("restore", {"err": "permission denied"}), ("after", {"mode": 0o640}),
                             ("after", {"sha256": "stock"}), ("parents", {"/home/owner": 0})):
            with self.subTest(field=field, value=value):
                damaged = copy.deepcopy(row)
                damaged[field].update(value)
                with self.assertRaises(ValueError):
                    self.check(damaged, True)

    def test_recovery_needs_package_receipt_and_exact_stock(self):
        row = self.row(self.root, False)
        self.check(row, False)
        for field, value in (("restore", {"argv": [pair.SC, "restore", "--force", "abcdef"]}),
                             ("restore", {"out": ""}), ("after", {"uid": 1000}),
                             ("after", {"gid": 1000}), ("after", {"mode": 0o640}),
                             ("after", {"sha256": "changed"}), ("changed", {"mode": 0o600})):
            with self.subTest(field=field, value=value):
                damaged = copy.deepcopy(row)
                damaged[field].update(value)
                with self.assertRaises(ValueError):
                    self.check(damaged, False)

    def test_pair_requires_both_results_and_same_healthy_boot(self):
        stage = Path("/var/tmp/sc-pair-"+"a"*24)
        root = stage/"root-policy"/pair.GUARD.name
        expected = dict(binary="binary", stock="stock", changed="changed")
        control = dict(run="test", boot_id="b7160b3f-f57c-4c85-ba6b-38bbed470d75",
                       ssh="connected", sudo="ok", sudo_warning=False, failed_units=[])
        results = dict(binary="binary", boot=control["boot_id"], guard=self.row(self.guard, True),
                       recovery=self.row(root, False))
        record = dict(stage=str(stage), candidate=expected, before=control, after=control, pair=results)
        pair.verify(record, expected)
        for section, update in (("after", {"failed_units": ["ssh.service"]}), ("after", {"run": "another-guest"}),
                                ("pair", {"boot": "other-boot"}), ("pair", {"binary": "other-binary"}),
                                ("pair", {"recovery": results["guard"]})):
            with self.subTest(section=section, update=update):
                damaged = dict(record)
                damaged[section] = {**record[section], **update}
                with self.assertRaises(ValueError):
                    pair.verify(damaged, expected)
