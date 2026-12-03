import unittest

import rescue_eval


class RescueEvaluationTest(unittest.TestCase):
    def test_frozen_inventory(self):
        cases = rescue_eval.inventory()
        self.assertEqual(len(cases), 5)
        self.assertEqual(sum(len(s["members"]) for s in cases.values()), 6)

    def test_recovery_commands_bound_to_stock_version_and_mount(self):
        block = ["To put /boot/grub/grub.cfg back:", "  mount -o remount,rw /", "  mount /boot",
                 "  sc restore abcdef", "  sync", "  systemctl daemon-reload", "  systemctl reboot", ""]
        self.assertEqual(rescue_eval.repair_commands(block, "/boot/grub/grub.cfg", "abcdef")[1], "mount /boot")
        for changed in ("  sc restore 123456", "  sc restore abcdef && date", "  sc restore --force abcdef"):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                rescue_eval.repair_commands(block[:3] + [changed] + block[4:], "/boot/grub/grub.cfg", "abcdef")

    def test_changed_file_list_without_restore_section(self):
        path = "/boot/grub/grub.cfg"
        lines = ["Changed since the last healthy boot, worst first:",
                 f"662cf3 12-03 13:18  no problem found  {path}"]
        with self.assertRaisesRegex(ValueError, "expected one restore section, found 0"):
            rescue_eval.repair_commands(lines, path, "abcdef")

    def test_shared_root_limit_requires_exact_effective_root_and_diagnostic(self):
        cmd = "BOOT_IMAGE=/vmlinuz root=UUID=good root=UUID=bad ro fstab=no systemd.unit=rescue.target"
        text = "ALERT!  UUID=bad does not exist.  Dropping to a shell!\n(initramfs) "
        self.assertTrue(rescue_eval.shared_root_limit(cmd, text, "bad"))
        self.assertFalse(rescue_eval.shared_root_limit(cmd + " root=UUID=good", text, "bad"))
        self.assertFalse(rescue_eval.shared_root_limit(cmd, "(initramfs) ", "bad"))
        self.assertFalse(rescue_eval.shared_root_limit(cmd.replace("fstab=no", ""), text, "bad"))

    def test_initramfs_expected_failure_never_sends_a_shell_command(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        menu = SimpleNamespace(selected=0, grub_prompt=False, gone=False, entries=["Ubuntu", "SmartConfig rescue"])
        a = SimpleNamespace(mark=SimpleNamespace(txt=0))
        driver = Mock()
        driver.uefi = True
        driver.mux.gaps = []
        driver.unexpected.return_value = None
        driver.text.return_value = "ALERT!  UUID=bad does not exist.  Dropping to a shell!\n(initramfs) "
        driver.left.return_value = 10
        driver.ident = "grub-cmdline-root-wrong"
        driver.wrong_uuid = "bad"
        driver.evidence = {}
        driver.pick.side_effect = lambda attempt, g, title: g.update(enter_pos=50)
        driver.wait_for.side_effect = [SimpleNamespace(start=80), SimpleNamespace(index=1, text="(initramfs) ")]
        driver.kernel_cmdline.return_value.group.return_value = "root=UUID=bad fstab=no systemd.unit=rescue.target"
        with patch.object(rescue_eval.console, "parse_menu", return_value=menu):
            rescue_eval.RescueRun.recovery(driver, a)
        self.assertIn("expected_failure", driver.evidence)
        driver.authenticate_rescue.assert_not_called()
        driver.con.cmd.assert_not_called()
        driver.con.prepare_shell.assert_not_called()
        driver.con.line.assert_not_called()

    def test_authentication_failure_stops_before_any_repair(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        menu = SimpleNamespace(selected=0, grub_prompt=False, gone=False, entries=["Ubuntu", "SmartConfig rescue"])
        a = SimpleNamespace(mark=SimpleNamespace(txt=0))
        driver = Mock()
        driver.uefi = True
        driver.mux.gaps = []
        driver.unexpected.return_value = None
        driver.left.return_value = 10
        driver.ident = "fstab-uuid-one-char"
        driver.good = "abcdef"
        driver.path = "/etc/fstab"
        driver.evidence = {}
        driver.pick.side_effect = lambda attempt, g, title: g.update(enter_pos=50)
        driver.wait_for.side_effect = [SimpleNamespace(start=80), SimpleNamespace(index=0, start=130),
                                       SimpleNamespace(end=170)]
        driver.kernel_cmdline.return_value.group.return_value = "root=UUID=good fstab=no systemd.unit=rescue.target"
        block = SimpleNamespace(lines=["To put /etc/fstab back:", "  mount -o remount,rw /", "  sc restore abcdef",
                                       "  sync", "  systemctl daemon-reload", "  systemctl reboot"], stripped=[])
        driver.authenticate_rescue.side_effect = rescue_eval.vm.LabError("authentication failed")
        with patch.object(rescue_eval.console, "parse_menu", return_value=menu), \
                patch.object(rescue_eval.console, "report_block", return_value=block), \
                self.assertRaisesRegex(rescue_eval.vm.LabError, "authentication failed"):
            rescue_eval.RescueRun.recovery(driver, a)
        driver.con.prepare_shell.assert_not_called()
        driver.con.cmd.assert_not_called()
        driver.con.line.assert_not_called()

    def test_hidden_menu_requires_complete_pre_kernel_observers(self):
        observer = "sclab: pre platform=efi pending=[1]\nsclab: post timeout=[0] style=[hidden]\n"
        kernel = "[ 0.0] Linux version 6.8\n"
        self.assertTrue(rescue_eval.hidden_menu_evidence(observer + kernel))
        self.assertFalse(rescue_eval.hidden_menu_evidence(observer))
        self.assertFalse(rescue_eval.hidden_menu_evidence(kernel))
        self.assertFalse(rescue_eval.hidden_menu_evidence(kernel + observer))
        self.assertFalse(rescue_eval.hidden_menu_evidence(observer.replace("timeout=[0] style=[hidden]",
                                                                         "timeout=[30] style=[menu]") + kernel))

    def test_unrelated_refreeze_preserves_rescue_set_but_changes_provenance(self):
        import json
        from pathlib import Path
        import tempfile

        source = Path(rescue_eval.vm.REPO) / "eval"
        labels = json.loads((source / "labels.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "incidents").symlink_to(source / "incidents", target_is_directory=True)
            p = root / "labels.json"
            labels["labels"]["fstab-noatime"]["evidence"].append("additional-control.json")
            labels["evidence_archive"] = "eval-20261203T123000Z-" + "0" * 24
            p.write_text(json.dumps(labels))
            result = rescue_eval.inventory(root)
            self.assertEqual(set(result), set(rescue_eval.GROUPS))
            self.assertEqual(result["fstab-wrong-type"]["labels_sha256"], rescue_eval.digest(p.read_bytes()))
            labels["labels"]["fstab-noatime"]["outcome"] = "emergency"
            p.write_text(json.dumps(labels))
            with self.assertRaisesRegex(ValueError, "unclassified"):
                rescue_eval.inventory(root)

    def test_refrozen_change_to_reviewed_incident_requires_review(self):
        import json
        from pathlib import Path
        import shutil
        import tempfile

        source = Path(rescue_eval.vm.REPO) / "eval"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(source / "incidents", root / "incidents")
            target = root / "incidents/fstab/fstab-wrong-type.json"
            inc = json.loads(target.read_bytes())
            inc["change"] = [{"append": "# different test case"}]
            target.write_text(json.dumps(inc))
            labels = json.loads((source / "labels.json").read_bytes())
            (root / "labels.json").write_text(json.dumps(labels))
            with self.assertRaisesRegex(ValueError, "stale"):
                rescue_eval.inventory(root)
            labels["labels"]["fstab-wrong-type"]["hash"] = rescue_eval.incidents.content_hash(inc)
            (root / "labels.json").write_text(json.dumps(labels))
            with self.assertRaisesRegex(ValueError, "needs review"):
                rescue_eval.inventory(root)
