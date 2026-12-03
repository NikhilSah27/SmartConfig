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
        driver.text.return_value = ""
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

    def test_bios_frames_exclude_polls_overlapping_reset(self):
        watch = rescue_eval.e2e.VgaWatch(None, "")
        watch.screens = [(99, ["old"], "one", None), (101, ["stale"], "two", 99),
                         (103, ["new"], "three", 102)]
        self.assertEqual(watch.since(100), [("three", ["new"])])

    def test_bios_unattended_boot_needs_complete_pc_decision_and_one_kernel(self):
        pre = "sclab: pre platform=pc pending=[] recordfail=[1] timeout=[0] style=[]"
        post = "sclab: post timeout=[0] style=[]"
        firmware = ["SeaBIOS (version 1.16.3)", "Booting from Hard Disk..."]
        kernel = "[    0.000000] Linux version 6.8.0"
        frame = ("screen.bin", firmware + [pre, post])
        # A mark may divide two serial writes on one timestamped line.
        self.assertEqual(rescue_eval.bios_hidden_menu(kernel, [frame]), "screen.bin")
        for serial, frames in (
                ("", [frame]), (kernel + "\n" + kernel, [frame]), ("chat: " + kernel, [frame]),
                (kernel, [("a", firmware + [pre]), ("b", [post])]),
                (kernel, [("a", [pre, post])]),
                (kernel, [("a", firmware + [pre.replace("=pc", "=efi"), post])]),
                (kernel, [("a", firmware + [pre, "sclab: post timeout=[0]"])]),
                (kernel, [("a", firmware + [pre, post.replace("[0]", "[30]")])]),
                (kernel, [("a", ["GNU GRUB  version 2.12"]), frame])):
            with self.subTest(serial=serial, frames=frames):
                self.assertIsNone(rescue_eval.bios_hidden_menu(serial, frames))

    def test_bios_mixed_mount_failure_requires_independent_target_and_challenge(self):
        kernel = "[    0.000000] Linux version 6.8.0"
        mount = "[DEPEND] Dependency failed for data.mount - /data."
        local = "[DEPEND] Dependency failed for local-fs.target - Local File Systems."
        emerg = "[  OK  ] Reached target emergency.target - Emergency Mode."
        mode = "This boot:     8You are in emergency mode. After logging in,"
        prompt = ["Give root password for maintenance", "(or press Control-D to continue):"]
        report = "sclab login: This boot:     8bc9eeee (emergency), root read-write"
        screen = ("vga.bin", [report, *prompt])
        serial = "\n".join((kernel, mount, local, emerg, mode))
        result = rescue_eval.mixed_mount_evidence(serial, [screen], "/data")
        self.assertEqual(result["failed_endpoint"], "mount failure with concurrent login")
        self.assertEqual(result["diagnostic"], mount)
        self.assertEqual(result["endpoint_screen"], "vga.bin")
        # A later poll may still be drawing the VGA prompt when the complete
        # challenge is already present on serial.
        partial = [("vga.bin", [report, "Give"])]
        self.assertIsNotNone(rescue_eval.mixed_mount_evidence(serial + "\n" + "\n".join(prompt), partial, "/data"))
        for text, frames in (
                (serial.replace("/data.", "/other."), [screen]), (serial.replace("/data.", "/data/sub."), [screen]),
                (serial.replace(local, ""), [screen]),
                (serial.replace(emerg, ""), [screen]), (serial.replace(kernel, ""), [screen]),
                (serial + "\n" + kernel, [screen]), (serial.replace(mount, "sclab login: \n" + mount), [screen]),
                (serial.replace(mount, "(initramfs) \n" + mount), [screen]),
                (serial, partial), (serial, [("vga.bin", [report, "output " + prompt[0], prompt[1]])]),
                (serial, [("vga.bin", ["sclab login:", *prompt])])):
            with self.subTest(text=text, frames=frames):
                self.assertIsNone(rescue_eval.mixed_mount_evidence(text, frames, "/data"))

    def test_recovery_rejects_unattended_bios_kernel_before_acting_on_stale_menu(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        driver = Mock()
        driver.uefi = False
        driver.left.return_value = 10
        driver.unexpected.return_value = None
        driver.mux.gaps = []
        driver.mux.t0 = 10
        driver.mux.inputs.return_value = []
        driver.text.return_value = "[    0.000000] Linux version 6.8.0"
        driver.evidence = {}
        frame = ["SeaBIOS (version 1.16.3)", "Booting from Hard Disk...",
                 "sclab: pre platform=pc pending=[] recordfail=[1] timeout=[0] style=[]",
                 "sclab: post timeout=[0] style=[]"]
        watch = Mock(error=None)
        watch.all_rows.return_value = ["GNU GRUB  version 2.12", "*Ubuntu", " SmartConfig rescue"]
        watch.since.return_value = [("firmware.bin", frame)]
        attempt = SimpleNamespace(mark=SimpleNamespace(txt=0, inp=0, t=5), vga=watch)
        with self.assertRaisesRegex(rescue_eval.ProductFailure, "began Linux unattended"):
            rescue_eval.RescueRun.recovery(driver, attempt)
        self.assertEqual(driver.evidence["menu_decision_screen"], "firmware.bin")
        driver.pick.assert_not_called()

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
