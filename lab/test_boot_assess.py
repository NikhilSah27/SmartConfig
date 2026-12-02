import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

import boot_assess as boot
import vm
import incidents


class RebootTests(unittest.TestCase):
    state = {"installed_server": True, "ssh_port": 12345, "key": "disposable-key"}
    boot_id = "e40cf35f-fa0e-40f5-acc9-ae418c513ffe"

    @patch("vm.ssh")
    def test_authenticated_request_is_bound_to_observed_boot(self, ssh):
        ssh.return_value = vm.Result([], 0, "", "", False, 1)
        boot.request_reboot(self.state, "test-password", self.boot_id)
        command = ssh.call_args.args[2]
        self.assertIn(self.boot_id, command)
        self.assertIn("&& sudo", command)
        self.assertIn("systemd-run --on-active=3s", command)
        self.assertIn("systemctl reboot", command)
        self.assertNotIn("test-password", command)
        self.assertEqual(ssh.call_args.kwargs["input"], "test-password\n")

    @patch("vm.ssh")
    def test_ambiguous_reply_is_never_retried(self, ssh):
        ssh.return_value = vm.Result([], 255, "", "", False, 1)
        with self.assertRaises(vm.LabError):
            boot.request_reboot(self.state, "pw", self.boot_id)
        self.assertEqual(ssh.call_count, 1)

    @patch("vm.ssh")
    def test_requires_profile_and_boot_id(self, ssh):
        for state, bid in (({}, self.boot_id), (self.state, "invalid")):
            with self.assertRaises((ValueError, vm.LabError)):
                boot.request_reboot(state, "pw", bid)
        ssh.assert_not_called()


DATA = Path(__file__).parent / "testdata"
CAUSE = "8f2a-5d6e7f8a9b0c"
TARGET = "[  OK  ] Reached target multi-user.target - Multi-User System.\n"
CONTROL = "sclab login: "


def fixture(name):
    return vm.plain_text((DATA / name).read_bytes())


def evidence(text, run="r1", start=0, boot_id=None, retry=None):
    return {"run": run, "console_bytes": [start, start + 100], "console": text,
            "boot_id": boot_id, "retry": retry, "journal": {"status": "unavailable", "records": []}}


def trial(text, n, retry=None):
    ctrl_id = f"00000000-0000-4000-8000-{n:012d}"
    bid = f"01000000-0000-4000-8000-{n:012d}"
    return {"control": evidence(CONTROL, str(n), 0, ctrl_id),
            "attempt": evidence(text, str(n), 100, bid, retry), "mode": "uefi"}


class BootReports(unittest.TestCase):
    def result(self, trials, path="/etc/fstab", cause=CAUSE):
        return boot.assess(path, cause, trials)["end"]

    def test_emergency_followed_by_login(self):
        text = fixture("q2-bad-fstab.raw")
        self.assertEqual(self.result([trial(text, 1), trial(text, 2)]), "emergency")

    def test_emergency_requires_cause_and_failed_target(self):
        text = fixture("q2-bad-fstab.raw")
        for sample in (text.replace(CAUSE, "different"), text.replace("local-fs.target", "other.target"),
                       text.replace("You are in emergency mode", "No mode recorded")):
            self.assertEqual(self.result([trial(sample, 1), trial(sample, 2)]), "inconclusive")

    def test_up_needs_a_login_or_a_real_target_transition(self):
        for sample in (CONTROL, TARGET):
            self.assertEqual(self.result([trial(sample, 1)]), "up")
        for sample in ("", "sclab$ echo 'sclab login: '", "Stopped target multi-user.target.",
                       "systemctl get-default\nmulti-user.target"):
            self.assertEqual(self.result([trial(sample, 1)]), "inconclusive")

    def test_no_tty_journal_must_belong_to_this_boot(self):
        t = trial("no prompt", 1)
        row = {"_BOOT_ID": t["attempt"]["boot_id"].replace("-", ""), "UNIT": "multi-user.target",
               "MESSAGE": "Reached target multi-user.target - Multi-User System."}
        t["attempt"]["journal"] = {"status": "present", "records": [row]}
        self.assertEqual(self.result([t]), "up")
        row["_BOOT_ID"] = t["control"]["boot_id"].replace("-", "")
        self.assertEqual(self.result([t]), "inconclusive")

    def test_control_must_be_successful_and_separate(self):
        t = trial(CONTROL, 1)
        for fields in ({"retry": "no-ssh"}, {"console": ""}, {"boot_id": None},
                       {"console": fixture("slow-udev-emergency.raw") + CONTROL},
                       {"boot_id": t["attempt"]["boot_id"]}, {"console_bytes": [2, 101]}):
            with self.subTest(fields=fields.keys()):
                self.assertEqual(self.result([dict(t, control=dict(t["control"], **fields))]), "inconclusive")

    def test_exactly_two_independent_matching_observations(self):
        text = fixture("q2-bad-fstab.raw")
        a, b = trial(text, 1), trial(text, 2)
        for group in ([a], [a, a], [a, trial(CONTROL, 2)], [a, b, trial(text, 3)],
                      [a, dict(b, mode="bios")], [a, dict(b, attempt=dict(b["attempt"], boot_id=a["attempt"]["boot_id"]))]):
            self.assertEqual(self.result(group), "inconclusive")

    def test_lab_retries(self):
        for sig in ("stall", "panic", "tcg-panic", "slow-udev", "no-ssh", "vga-gap", "menu-missed",
                    "missed-menu", "grub-prompt", "unrecognised-retry"):
            self.assertEqual(self.result([trial(CONTROL, 1, sig)]), "inconclusive")
        for name in ("q3c-panic-tcg.raw", "slow-udev-emergency.raw"):
            text = fixture(name)
            self.assertEqual(self.result([trial(text, 1), trial(text, 2)]), "inconclusive")

    def test_grub_prompt_exception_names_the_file_in_the_diagnostic(self):
        text = "error: file '/boot/missing.cfg' not found.\ngrub> "
        pair = [trial(text, i, "grub-prompt") for i in (1, 2)]
        self.assertEqual(self.result(pair, "/boot/grub/custom.cfg", "/boot/missing.cfg"), "no-boot")
        self.assertEqual(self.result(pair, "/etc/fstab", "/boot/missing.cfg"), "inconclusive")
        self.assertEqual(self.result(pair, "/boot/grub/custom.cfg", "/boot/other.cfg"), "inconclusive")

    def test_initramfs_and_non_tcg_panic(self):
        for text in ("Gave up waiting for root file system device.\nALERT! UUID=missing-root does not exist. Dropping to a shell!\n(initramfs) ",
                     "[    2.111] Kernel panic - not syncing: VFS: Unable to mount root fs on missing-root"):
            self.assertEqual(self.result([trial(text, 1), trial(text, 2)], cause="missing-root"), "no-boot")

    def test_login_shell_echo_cannot_establish_cause(self):
        text = CONTROL + "\n$ echo \"error: missing-root\"\ngrub> "
        self.assertNotEqual(self.result([trial(text, 1), trial(text, 2)], "/boot/grub/grub.cfg", "missing-root"), "no-boot")

class FunctionalBootTests(unittest.TestCase):
    def setUp(self):
        self.inc = dict(id="fixture", path="/etc/demo.conf", change=[{"append": "fixture-token"}],
                        applies="now", fix="restore")
        self.digest = incidents.content_hash(self.inc)
        self.message = "Access refused for fixture-token"
        self.fingerprint = hashlib.sha256(self.message.encode()).hexdigest()

    def observed(self, n, ssh="connected"):
        t = trial(TARGET, n)
        ctrl = t["control"]["boot_id"]
        obs = t["attempt"]["boot_id"]
        base = dict(run=str(n), sudo="ok", ssh="connected", failed_units=[], sudo_warning=False)
        t["measurements"] = dict(incident_hash=self.digest, causal=True, runs=2, applied=0,
                                 control=dict(base, boot_id=ctrl), observed=dict(base, boot_id=obs, ssh=ssh),
                                 expect=[], facts={}, delayed=False, exposure=[], admin=True, console=True,
                                 network=True, journals=[dict(control_boot=ctrl, observed_boot=obs,
                                 unit="demo.service", status="compared", new=[dict(priority=4,
                                 message_sha256=self.fingerprint)] if ssh == "refused" else [])])
        t["refusal"] = dict(_BOOT_ID=obs.replace("-", ""), _SYSTEMD_UNIT="demo.service", MESSAGE=self.message)
        return t

    def report(self, trials, **overrides):
        return boot.recorded(self.inc, dict(dict(trials=[dict(t, incident_hash=self.digest) for t in trials], cause="fixture-token",
                                                 incident_hash=self.digest), **overrides))

    def test_healthy_functional_boot_or_endpoint_only(self):
        report = self.report([self.observed(1)])
        self.assertEqual((report["phase"], report["outcome"], report["reasons"]), ("boot", "same", []))
        self.assertEqual(self.report([trial(TARGET, 1)])["outcome"], "inconclusive")

    def test_successful_uefi_grub_boot_compares_parser_diagnostics_before_linux(self):
        self.inc.update(path="/boot/grub/custom.cfg", applies="boot")
        self.digest = incidents.content_hash(self.inc)
        start = 'BdsDxe: starting Boot0007 "Ubuntu" from HD(15)/\\EFI\\ubuntu\\shimx64.efi\n'
        end = "EFI stub: Loaded initrd from LINUX_EFI_INITRD_MEDIA_GUID device path\n"
        warning = "error: syntax error.\n"
        for control, observed, expected in (
                (start + end, start + warning * 2 + end, "changed"),
                (start + warning + end, start + warning + end, "same"),
                (start + end, start + end + CONTROL + "\n" + warning, "same"),
                (start + end, start + CONTROL + "\n" + warning + end, "inconclusive"),
                (start + end, start + "error: unclassified.\n" + end, "inconclusive"),
                (start + end, start + warning, "inconclusive")):
            with self.subTest(observed=observed, expected=expected):
                t = self.observed(1)
                t["control"]["console"] = control + CONTROL
                t["attempt"]["console"] = observed + CONTROL
                report = self.report([t])
                self.assertEqual(report["outcome"], expected)
                if expected == "changed":
                    self.assertEqual(report["reasons"], ["new message: GRUB: syntax error."])

    def test_ssh_only_requires_two_attributed_refusals(self):
        a, b = (self.observed(n, "refused") for n in (1, 2))
        self.assertEqual(self.report([a, b])["outcome"], "access-lost")
        self.assertEqual(self.report([a])["outcome"], "inconclusive")
        for field in ("_BOOT_ID", "_SYSTEMD_UNIT", "MESSAGE"):
            broken = dict(b, refusal=dict(b["refusal"], **{field: "other"}))
            self.assertEqual(self.report([a, broken])["outcome"], "inconclusive")

    def test_rejects_mismatched_health_hash_and_cause(self):
        t = self.observed(1)
        for overrides in (dict(incident_hash="stale"), dict(cause="unrelated")):
            self.assertEqual(self.report([t], **overrides)["outcome"], "inconclusive")
        t["measurements"]["observed"]["run"] = "wrong"
        self.assertEqual(self.report([t])["outcome"], "inconclusive")

    def test_missing_retry_record_or_unhealthy_control_on_a_blocker(self):
        t = self.observed(1)
        del t["attempt"]["retry"]
        self.assertEqual(self.report([t])["end"], "inconclusive")
        trials = [trial(fixture("q2-bad-fstab.raw"), n) for n in (1, 2)]
        cases = dict(self.inc, change=[{"append": CAUSE}])
        digest = incidents.content_hash(cases)
        for t in trials:
            t["incident_hash"] = digest
        recording = dict(trials=trials, cause=CAUSE, incident_hash=digest)
        self.assertEqual(boot.recorded(cases, recording)["outcome"], "emergency")
        control = trials[0]["control"]
        control["health"] = dict(run=control["run"], boot_id=control["boot_id"], ssh="unavailable")
        result = boot.recorded(cases, recording)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertIn("authenticated control health check failed", result["reasons"])

    def test_mixed_no_boot_mechanisms_need_review(self):
        a = trial("error: file 'fixture-token' not found.\ngrub> ", 1)
        b = trial("[  1.8] Kernel panic - not syncing: missing fixture-token", 2)
        self.assertEqual(boot.assess("/boot/grub/custom.cfg", "fixture-token", [a, b])["end"], "inconclusive")

    def test_cli_requires_the_same_incident_revision_for_each_trial(self):
        import json
        import subprocess
        import sys
        import tempfile
        lab = Path(__file__).resolve().parent
        path = lab.parent / "eval/incidents/fstab/fstab-label-not-attached.json"
        digest = incidents.content_hash(incidents.load(str(path)))
        diagnostic = fixture("q2-bad-fstab.raw").replace(CAUSE, "backup")
        trials = [dict(trial(diagnostic, n), incident_hash=digest) for n in (1, 2)]
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "recording.json"
            for revision, outcome, rc in ((digest, "emergency", 0), ("old-revision", "inconclusive", 2)):
                trials[1]["incident_hash"] = revision
                manifest.write_text(json.dumps(dict(incident_hash=digest, trials=trials, cause="backup")))
                result = subprocess.run([sys.executable, lab / "boot_assess.py", "replay", path, manifest],
                                        capture_output=True, text=True)
                self.assertEqual(json.loads(result.stdout)["outcome"], outcome)
                self.assertEqual(result.returncode, rc)

    def test_mount_failure_can_name_the_path_without_a_device_timeout(self):
        text = ("[FAILED] Failed to mount mnt-logs.mount - /mnt/logs.\n"
                "[DEPEND] Dependency failed for local-fs.target - Local File Systems.\n"
                "You are in emergency mode.\nPress Enter for maintenance\n")
        trials = [trial(text, n) for n in (1, 2)]
        self.assertEqual(boot.assess("/etc/fstab", "/mnt/logs", trials)["end"], "emergency")
        self.assertEqual(boot.assess("/etc/fstab", "/mnt/log", trials)["end"], "inconclusive")

    def test_uuid_prefix_cannot_match_a_different_device(self):
        text = fixture("q2-bad-fstab.raw").replace(CAUSE, CAUSE + "e")
        self.assertEqual(boot.assess("/etc/fstab", CAUSE, [trial(text, n) for n in (1, 2)])["end"], "inconclusive")

    def test_grub_retry_exception_requires_a_causal_grub_error(self):
        text = "[    2.11] Kernel panic - not syncing: missing fixture-token\ngrub> "
        trials = [trial(text, n, "grub-prompt") for n in (1, 2)]
        self.assertEqual(boot.assess("/boot/grub/custom.cfg", "fixture-token", trials)["end"], "inconclusive")

    def test_truncated_early_boot_requires_distinct_runs(self):
        text = "error: file 'fixture-token' not found.\ngrub> "
        trials = [trial(text, n) for n in (1, 2)]
        for t in trials:
            t["attempt"]["boot_id"] = None
        self.assertEqual(boot.assess("/boot/grub/custom.cfg", "fixture-token", trials)["end"], "no-boot")
        for t in trials:
            t["attempt"]["run"] = t["control"]["run"] = "same-run"
        trials[1]["control"]["console_bytes"] = [200, 300]
        trials[1]["attempt"]["console_bytes"] = [300, 400]
        self.assertEqual(boot.assess("/boot/grub/custom.cfg", "fixture-token", trials)["end"], "inconclusive")


class SnapshotProbeTests(unittest.TestCase):
    @patch("time.sleep")
    def test_save_waits_for_its_job(self, sleep):
        import smoke_boot_snapshot
        from unittest.mock import Mock
        qmp = Mock()
        qmp.cmd.side_effect = [None, [{"id": "unrelated", "status": "concluded"}],
                               [{"id": "sc-probe", "status": "concluded"}], None]
        smoke_boot_snapshot.snapshot(qmp, "snapshot-save")
        self.assertEqual(qmp.cmd.call_args.args, ("job-dismiss", {"id": "sc-probe"}))
        sleep.assert_called_once()

    def test_failed_load_raises_even_after_command_was_accepted(self):
        import smoke_boot_snapshot
        from unittest.mock import Mock
        qmp = Mock()
        qmp.cmd.side_effect = [None, [{"id": "sc-probe", "status": "concluded", "error": "missing tag"}], None]
        with self.assertRaisesRegex(vm.LabError, "missing tag"):
            smoke_boot_snapshot.snapshot(qmp, "snapshot-load")
