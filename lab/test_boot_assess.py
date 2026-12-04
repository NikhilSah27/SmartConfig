import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import boot_assess as boot
import effect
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

    def test_ubuntu_initramfs_root_diagnostic_spacing(self):
        text = "ALERT!  UUID=missing-root does not exist.  Dropping to a shell!\n(initramfs) "
        pair = [trial(text, i) for i in (1, 2)]
        self.assertEqual(self.result(pair, cause="missing-root"), "no-boot")
        self.assertEqual(self.result(pair, cause="other-root"), "inconclusive")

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

    def test_grub_menu_requires_a_measured_loss_and_restoration_of_the_timeout(self):
        cfg = "/boot/grub/grub.cfg"
        stock = "if true; then\n  if true; then\n    set timeout=0\n  fi\nfi\n### END /etc/grub.d/00_header ###\n"
        self.inc.update(path=cfg, applies="boot", change=[{"replace": {"pattern": "^  fi\nfi$", "with": "fi"}}])
        self.digest = incidents.content_hash(self.inc)
        shim = 'BdsDxe: starting Boot0007 "Ubuntu" from HD(15)/\\EFI\\ubuntu\\shimx64.efi\n'
        linux = "EFI stub: Loaded initrd from LINUX_EFI_INITRD_MEDIA_GUID device path\n[    0.000000] Linux version 6.8\nsclab login: "
        error = "error: syntax error.\n"
        menu = "GNU GRUB  version 2.12\n*Ubuntu\n Advanced options for Ubuntu\n"
        marker = "SC-GRUB-TIMER timeout=[{}] style=[{}] default=[0]\n"
        trials = []
        for n in (1, 2):
            t = trial(shim+error+menu, n)
            t["attempt"]["boot_id"] = None
            t["control"]["console"] = shim+linux
            diag = {}
            texts = {"control": shim+marker.format("0", "hidden")+linux,
                     "edited": shim+error+marker.format("", "")+menu,
                     "short-timeout": shim+error+marker.format("", "")+"SC-GRUB-TEST timeout=[3]\n"+menu+
                                      "The highlighted entry will be executed automatically in 3s.\n"+linux}
            for i, (phase, text) in enumerate(texts.items()):
                record = evidence(text, f"probe-{n}", i*100)
                if phase != "edited":
                    record["boot_id"] = f"00000000-0000-4000-{n:04d}-{i+1:012d}"
                    record["health"] = dict(run=record["run"], boot_id=record["boot_id"], failed_units=[], ssh="connected",
                                            sudo="ok", sudo_warning=False)
                diag[phase] = record
            diag["edited"]["from_boot"] = diag["short-timeout"]["from_boot"] = diag["control"]["boot_id"]
            t["grub_timeout"] = dict(original=stock, edited=stock.replace("  fi\n", ""), recordings=diag)
            trials.append(t)
        def result(ts):
            return self.report(ts, cause="grub.cfg")["outcome"]
        self.assertEqual(result(trials), "no-boot")
        self.assertEqual(result(trials[:1]), "inconclusive")
        for phase, original, replacement in (("edited", "timeout=[]", "timeout=[8]"),
                                             ("short-timeout", "timeout=[3]", "timeout=[]"),
                                             ("control", "timeout=[0]", "timeout=[]")):
            record = diag[phase]
            with self.subTest(phase=phase), patch.dict(record, console=record["console"].replace(original, replacement)):
                self.assertEqual(result(trials), "inconclusive")
        for obj, fields in ((t["attempt"], dict(retry="missed-menu")), (t["attempt"], dict(console=shim+menu)),
                            (t["attempt"], dict(console=shim+error+menu+linux)),
                            (diag["edited"], dict(console=diag["edited"]["console"]+"grub> ")),
                            (t["grub_timeout"], dict(edited=stock)), (t, dict(grub_timeout=trials[0]["grub_timeout"]))):
            with self.subTest(fields=list(fields)), patch.dict(obj, fields):
                self.assertEqual(result(trials), "inconclusive")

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

    def test_default_target_symlink_requires_ordered_pid1_boot_evidence(self):
        self.inc.update(path="/etc/systemd/system/default.target", applies="boot",
                        change=[{"symlink": "/usr/lib/systemd/system/example.targt"}])
        self.digest = incidents.content_hash(self.inc)
        kernel = "[    0.000000] Linux version 6.8.0\n"
        system = "[    1.000000] systemd[1]: systemd 255 running in system mode (+PAM)\n"
        reject = ('[    2.000000] systemd[1]: default.target points to "example.targt" '
                  'which is not a valid unit name: Invalid cross-device link\n')
        queue = "[    3.000000] systemd[1]: Queued start job for default target graphical.target.\n"
        start = kernel + system
        base = start + queue
        for control, observed, outcome in (
                (base, start + reject + queue, "changed"),
                (base, base, "inconclusive"),
                (base, start + reject, "inconclusive"),
                (kernel, start + reject + queue, "inconclusive"),
                (start + reject + queue, start + reject + queue, "inconclusive"),
                (base, system + reject + queue, "inconclusive"),
                (base, start + queue + reject, "inconclusive"),
                (base, start + reject.replace("2.000000", "4.000000") + queue, "inconclusive"),
                (base, reject + start + queue, "inconclusive"),
                (base, start + reject.replace("example.targt", "example.targt2") + queue, "inconclusive"),
                (base, start + reject.replace("systemd[1]", "systemd[7]") + queue, "inconclusive"),
                (base, start + reject + CONTROL + "\n" + queue, "inconclusive"),
                (base, start + queue + CONTROL + "\n" + reject + queue, "inconclusive"),
                (base, start + reject + queue + queue, "inconclusive")):
            with self.subTest(control=control, observed=observed):
                t = self.observed(1)
                t["control"]["console"] = control + CONTROL
                t["attempt"]["console"] = observed + CONTROL
                report = self.report([t], cause="")
                self.assertEqual(report["outcome"], outcome)
                if outcome == "changed":
                    self.assertIn("example.targt", report["reasons"][0])
                    self.assertIn("graphical.target", report["reasons"][0])

        self.inc["change"] = [{"symlink": "graphical.target"}]
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1)
        t["control"]["console"] = t["attempt"]["console"] = base + CONTROL
        self.assertEqual(self.report([t], cause="")["outcome"], "same")
        t["attempt"]["console"] = start + reject.replace("example.targt", "graphical.target") + queue + CONTROL
        self.assertEqual(self.report([t], cause="")["outcome"], "inconclusive")

    def sudoers_parse_trial(self, invalid, pattern, replacement, column, caret):
        path = "/etc/sudoers"
        original = "%sudo\tALL=(ALL:ALL) ALL"
        self.inc.update(path=path, applies="sudo", change=[{"replace": {"pattern": pattern, "with": replacement}}])
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1)
        data = t["measurements"]
        data["facts"] = {"admin": "owner", "hostname": "sclab"}
        data["observed"]["sudo"] = "failed"
        def sha(value):
            return hashlib.sha256(value.encode()).hexdigest()
        def sample(phase, line, snap, result):
            return dict(file=dict(phase=phase, sha256=sha(line + "\n"), boot=snap["boot_id"], uid=0, gid=0, mode=0o440),
                        owner=dict(health=snap, sudo=result))
        diagnostic = f"/etc/sudoers:1:{column}: syntax error"
        denial = "owner is not in the sudoers file."
        err = "\n".join([diagnostic, invalid, " " * (column - 1) + caret, denial])
        after = sample("boot", invalid, data["observed"], dict(rc=1, out="", err=err))
        before = sample("control", original, data["control"], dict(rc=0, out="0", err=""))
        data["sudoers_policy"] = dict(original=original + "\n", control=before, attempt=after)
        messages = [diagnostic, invalid, "User owner is not allowed to run sudo on sclab.", "parse-exit=1"]
        journal = data["journals"][0]
        journal.update(unit="sc-step7-policy-probe.service", new=[dict(priority=6, message_sha256=sha(m)) for m in messages])
        return t

    def test_deleted_sudo_rule_requires_unchanged_groups_and_valid_policy(self):
        original = "# policy\n%sudo\tALL=(ALL:ALL) ALL\n"
        edited = "# policy\n"
        self.inc.update(path="/etc/sudoers", applies="sudo", change=[{"delete": r"^%sudo\t"}])
        self.digest = incidents.content_hash(self.inc)
        trial = self.observed(1)
        data = trial["measurements"]
        data["facts"] = dict(admin="owner", hostname="sclab")
        data["observed"]["sudo"] = "failed"
        policy = dict(original=original)
        data["sudoers_policy"] = policy
        for side, phase, snap, text, result in (
                ("control", "control", data["control"], original, dict(rc=0, out="0", err="")),
                ("attempt", "boot", data["observed"], edited, dict(rc=1, out="", err="owner is not in the sudoers file."))):
            policy[side] = dict(parsed=True, owner=dict(health=snap, groups=["owner", "sudo"], sudo=result),
                                file=dict(phase=phase, boot=snap["boot_id"], uid=0, gid=0, mode=0o440,
                                          sha256=hashlib.sha256(text.encode()).hexdigest()))
        denial = "User owner is not allowed to run sudo on sclab."
        journal = data["journals"][0]
        journal.update(unit="sc-step7-policy-probe.service",
                       new=[dict(priority=6, message_sha256=hashlib.sha256(denial.encode()).hexdigest())])
        def outcome():
            return self.report([trial], cause="/etc/sudoers")["outcome"]
        self.assertEqual(outcome(), "access-lost")
        for target, changes in ((policy["attempt"], dict(parsed=False)), (policy["control"], dict(parsed=False)),
                                (policy["attempt"]["owner"], dict(groups=["owner"])),
                                (policy["attempt"]["owner"], dict(groups=["owner", "adm", "sudo"])),
                                (policy["attempt"]["file"], dict(sha256=policy["control"]["file"]["sha256"])),
                                (journal, dict(new=[]))):
            with self.subTest(changes=changes), patch.dict(target, changes):
                self.assertEqual(outcome(), "inconclusive")

    def test_sudoers_missing_command_points_to_the_end_of_the_edited_line(self):
        for column, caret, outcome in ((20, "^", "access-lost"), (21, "^", "inconclusive"), (20, "^~", "inconclusive")):
            with self.subTest(column=column, caret=caret):
                trial = self.sudoers_parse_trial("%sudo\tALL=(ALL:ALL)", r" ALL$", "", column, caret)
                self.assertEqual(self.report([trial], cause="/etc/sudoers")["outcome"], outcome)

    def test_sudoers_parser_refusal_requires_edited_line_and_owner_denial(self):
        path = "/etc/sudoers"
        original, invalid = "%sudo\tALL=(ALL:ALL) ALL", "%sudo\tALL=(ALL:ALL ALL"
        t = self.sudoers_parse_trial(invalid, r"ALL:ALL\)", "ALL:ALL", 18, "^~~")
        data = t["measurements"]
        before, after = (data["sudoers_policy"][side] for side in ("control", "attempt"))
        err = after["owner"]["sudo"]["err"]
        journal = data["journals"][0]
        self.assertEqual(self.report([t], cause=path)["outcome"], "access-lost")
        for key, value in (("err", err.replace("1:18", "2:18")), ("err", err.replace("owner", "guest")),
                           ("err", err.replace(invalid, original)), ("rc", 0)):
            with self.subTest(field=key, value=value):
                with patch.dict(after["owner"]["sudo"], {key: value}):
                    self.assertEqual(self.report([t], cause=path)["outcome"], "inconclusive")
        for key, value in (("phase", "effect"), ("sha256", before["file"]["sha256"]), ("mode", 0o666)):
            with patch.dict(after["file"], {key: value}):
                self.assertEqual(self.report([t], cause=path)["outcome"], "inconclusive")
        with patch.dict(journal, new=journal["new"][:-1]):
            self.assertEqual(self.report([t], cause=path)["outcome"], "inconclusive")

    def sshd_keyword_trials(self, path, original, content, change, errors=None, applies="restart:ssh.service"):
        self.inc.update(path=path, applies=applies, change=[change])
        self.digest = incidents.content_hash(self.inc)
        if errors is None:
            errors = [f"{path}: line 2: Bad configuration option: ExampleTypo", f"{path}: terminating, 1 bad configuration options"]
        def command(rc, out="", err=""):
            return dict(rc=rc, out=out, err=err)
        def sha(value):
            return hashlib.sha256(value.encode()).hexdigest()
        trials = []
        for number in (1, 2):
            t = self.observed(number, "unavailable")
            trials.append(t)
            data = t["measurements"]
            data["observed"]["failed_units"] = ["ssh.service"]
            key = "sshd_dropin" if original is None else "sshd_config"
            proof = data[key] = {}
            if original is not None:
                data["sshd_original"] = original
            for side, phase, snap in (("control", "control", data["control"]), ("attempt", "boot", data["observed"])):
                broken = side == "attempt"
                bid = snap["boot_id"]
                file = dict(sha256=sha(content), mode=0o644, uid=0, gid=0) if broken else None
                main = sha("main")
                if original is not None:
                    main = sha(content if broken else original)
                    file = dict(sha256=main, mode=0o644, uid=0, gid=0)
                sample = dict(boot=bid, phase=phase, file=file, main=main, apply=None, root_uid=0,
                              admin=command(0, "1000"), route=command(0, "192.0.2.1 via 10.0.2.2 dev eth0"))
                post = dict(boot=bid, phase=phase, service=command(3, "failed") if broken else command(0, "active"),
                            parser=command(255, err="\n".join(errors)) if broken else command(0),
                            result=command(0, "exit-code" if broken else "success"),
                            failed=command(0, '[{"unit":"ssh.service","active":"failed"}]' if broken else "[]"))
                ssh = command(255, err="Connection closed") if broken else command(0, "1000\n" + bid)
                proof[side] = dict(sample=sample, post=post, ssh=dict(ssh, timeout=False))
            data["journals"][0].update(unit="ssh.service", new=[dict(priority=3, message_sha256=sha(m)) for m in errors])
        return trials, errors

    def test_common_auth_typo_requires_module_diagnostic_and_owner_probe(self):
        path = "/etc/pam.d/common-auth"
        old = "auth [success=1 default=ignore] pam_unix.so nullok\n"
        new = old.replace("pam_unix.so", "pam_unx.so")
        self.inc.update(path=path, applies="now", change=[{"replace": {"pattern": r"pam_unix\.so nullok$", "with": "pam_unx.so nullok"}}])
        self.digest = incidents.content_hash(self.inc)
        trial = self.observed(1)
        d = trial["measurements"]
        d.update(causal=False, console=False, facts={"admin": "owner"})
        d["observed"].update(sudo="failed", sudo_warning=None)
        proof = d["pam_auth"] = {}
        def cmd(out="", rc=0, err=""):
            return dict(rc=rc, out=out, err=err)
        for side, phase, config, snapshot in (("control", "control", old, d["control"]), ("attempt", "boot", new, d["observed"])):
            control = side == "control"
            bid = snapshot["boot_id"]
            sample = dict(phase=phase, boot=bid, config=config, owner=cmd("1000"), gids=cmd("1000 27"),
                          file=dict(uid=0, gid=0, mode=0o644, sha256=hashlib.sha256(config.encode()).hexdigest()),
                          modules={"pam_unix.so": True, "pam_unx.so": False}, includes=dict(login="@include common-auth", sudo="@include common-auth"),
                          addresses=cmd(json.dumps([dict(ifname="eth0", addr_info=[dict(family="inet", scope="global", local="10.0.2.15")])])),
                          route=cmd("192.0.2.1 via 10.0.2.2 dev eth0"), failed=cmd("[]"))
            ok = dict(cmd("0"), timeout=False)
            sudo = ok if control else dict(cmd(rc=1, err="sudo: 1 incorrect password attempt"), timeout=False)
            serial = (dict(status="authenticated", uid="1000", tty="/dev/ttyS0", boot=bid, sudo=ok) if control else
                      dict(status="denied", diagnostic="Login incorrect", returned_to_login=True))
            proof[side] = dict(sample=sample, owner=dict(ssh=dict(cmd("1000\n"+bid), timeout=False), sudo=sudo, serial=serial))
        row = dict(MESSAGE="PAM adding faulty module: pam_unx.so", _EXE="/usr/bin/sudo", _AUDIT_LOGINUID="1000",
                   _PID="123", _BOOT_ID=bid.replace("-", ""))
        d["pam_refusal"] = row
        digest = hashlib.sha256(row["MESSAGE"].encode()).hexdigest()
        d["journals"][0].update(unit="/usr/bin/sudo", new=[dict(priority=3, message_sha256=digest)])
        def outcome():
            return self.report([trial], cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        for obj, fields in ((sample, dict(config=old)), (sample, dict(modules={"pam_unix.so": True, "pam_unx.so": True})),
                            (sample["includes"], dict(login="# @include common-auth")), (sudo, dict(rc=255)),
                            (serial, dict(returned_to_login=False)), (row, dict(_AUDIT_LOGINUID="0")),
                            (row, dict(MESSAGE="PAM adding faulty module: unrelated.so")), (d["journals"][0], dict(new=[]))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(outcome(), "inconclusive")

    def test_missing_passwd_provider_requires_the_local_account_and_consumer_refusal(self):
        path, old, new = "/etc/nsswitch.conf", "passwd: files systemd\n", "passwd: systemd\n"
        self.inc.update(path=path, applies="now", change=[{"replace": {"pattern": "^passwd: files systemd$", "with": new.strip()}}])
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1, "unavailable")
        d = t["measurements"]
        d.update(causal=False, admin=False, console=False, facts={"admin": "owner"})
        d["observed"].update(sudo="failed", sudo_warning=None)
        def cmd(rc=0, out="", err=""):
            return dict(rc=rc, out=out, err=err)
        proof = d["nss_passwd"] = {}
        local = cmd(out="owner:x:1000:1000:Owner:/home/owner:/bin/bash")
        refusal = "sudo: you do not exist in the passwd database"
        for side, phase, config, health in (("control", "control", old, d["control"]), ("attempt", "boot", new, d["observed"])):
            broken = side == "attempt"
            boot_id = health["boot_id"]
            sample = dict(config=config, phase=phase, boot=boot_id, local=local, account=cmd(2) if broken else local,
                          owner=cmd(1, err="id: ‘owner’: no such user") if broken else cmd(out="1000"),
                          sudo=dict(cmd(1, err=refusal if broken else "sudo: a password is required"), uid=1000),
                          file=dict(uid=0, gid=0, mode=0o644, sha256=hashlib.sha256(config.encode()).hexdigest()),
                          failed=cmd(out="[]"), route=cmd(out="192.0.2.1 via 10.0.2.2 dev eth0"),
                          addresses=cmd(out=json.dumps([dict(ifname="eth0", addr_info=[dict(family="inet", scope="global", local="10.0.2.15")])])))
            ok_sudo = dict(cmd(out="0"), timeout=False)
            failed_ssh = dict(cmd(255), timeout=False)
            serial = (dict(status="denied", diagnostic="Login incorrect", returned_to_login=True) if broken else
                      dict(status="authenticated", tty="/dev/ttyS0", boot=boot_id, uid="1000", sudo=ok_sudo))
            login = dict(ssh=failed_ssh if broken else dict(cmd(out="1000\n"+boot_id), timeout=False),
                         sudo=failed_ssh if broken else ok_sudo, serial=serial)
            proof[side] = dict(sample=sample, owner=login)
        msg = "getent passwd owner rc=2; sudo uid=1000 rc=1 stderr=" + refusal
        d["journals"][0].update(unit="sc-nsspasswd-lookup.service", new=[dict(priority=6, message_sha256=hashlib.sha256(msg.encode()).hexdigest())])
        def outcome():
            return self.report([t], cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        for obj, fields in ((sample, dict(account=local)), (sample, dict(local=cmd(2))), (sample, dict(config=old)),
                            (sample["sudo"], dict(uid=0)), (serial, dict(returned_to_login=False)),
                            (d["journals"][0], dict(new=[])), (d, dict(network=False))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(outcome(), "inconclusive")

    def test_nss_group_refusal_requires_an_intact_local_group_and_failed_default_lookup(self):
        path = "/etc/nsswitch.conf"
        old = "group: files systemd\n"
        new = "group: file systemd\n"
        self.inc.update(path=path, applies="now", change=[{"replace": {"pattern": "^group: files systemd$", "with": new.strip()}}])
        self.digest = incidents.content_hash(self.inc)
        trial = self.observed(1)
        data = trial["measurements"]
        data["facts"] = {"admin": "owner"}
        data["observed"].update(sudo="failed", sudo_warning=None)
        data["causal"] = False
        msg = "   owner : user NOT in sudoers ; TTY=ttyS0 ; PWD=/home/owner ; USER=root ; COMMAND=/usr/bin/id -u"
        row = dict(_EXE="/usr/bin/sudo", _AUDIT_LOGINUID="1000", _PID="214", _BOOT_ID=data["observed"]["boot_id"].replace("-", ""), MESSAGE=msg)
        data["nss_group_refusal"] = row
        data["journals"][0].update(unit="/usr/bin/sudo", new=[dict(priority=2, message_sha256=hashlib.sha256(msg.encode()).hexdigest())])
        proof = data["nss_group"] = {}
        def cmd(out, rc=0, err=""):
            return dict(out=out, rc=rc, err=err)
        local = cmd("sudo:x:27:owner")
        for side, phase, snap, config in (("control", "control", data["control"], old), ("attempt", "boot", data["observed"], new)):
            broken = side == "attempt"
            sample = dict(phase=phase, boot=snap["boot_id"], config=config, owner=cmd("1000"),
                          file=dict(sha256=hashlib.sha256(config.encode()).hexdigest(), mode=0o644, uid=0, gid=0),
                          group=cmd("", 2) if broken else local, local=local, gids=cmd("1000" if broken else "1000 27"),
                          route=cmd("192.0.2.1 via 10.0.2.2 dev eth0"), failed=cmd("[]"))
            sudo = cmd("", 1, "owner is not in the sudoers file.") if broken else cmd("0")
            owner = dict(ssh=dict(cmd("1000\n" + snap["boot_id"]), timeout=False), sudo=dict(sudo, timeout=False),
                         serial=dict(status="authenticated", uid="1000", tty="/dev/ttyS0", boot=snap["boot_id"]))
            owner["serial"]["sudo"] = dict(owner["sudo"])
            sample["addresses"] = cmd(json.dumps([{"ifname": "eth0", "addr_info": [{"scope": "global", "family": "inet", "local": "10.0.2.15"}]}]))
            proof[side] = dict(sample=sample, owner=owner)
        def outcome():
            return self.report([trial], cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        for obj, fields in ((sample, dict(group=local)), (sample, dict(local=cmd("sudo:x:27:"))),
                            (sample, dict(config=new+"# unrelated\n")), (sample, dict(gids=cmd("1000 27"))),
                            (owner["sudo"], dict(timeout=True)), (row, dict(_EXE="/usr/bin/logger")),
                            (data["journals"][0], dict(new=[]))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(outcome(), "inconclusive")

        data.update(network=False)
        data["observed"]["ssh"] = "unavailable"
        sample.update(route=cmd("", 2, "RTNETLINK answers: Network is unreachable"),
                      addresses=cmd(json.dumps([{"ifname": "lo", "addr_info": [{"scope": "host", "family": "inet", "local": "127.0.0.1"}]}])))
        owner["ssh"] = owner["sudo"] = dict(cmd("", 255, "Connection timed out during banner exchange"), timeout=False)
        self.assertEqual(outcome(), "access-lost")
        for obj, fields in ((sample, dict(route=cmd("", 127))), (owner["serial"]["sudo"], dict(rc=255)),
                            (sample, dict(addresses=proof["control"]["sample"]["addresses"])), (data, dict(network=True))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(outcome(), "inconclusive")

    def test_nologin_requires_the_marker_notice_and_a_pam_account_refusal(self):
        path = "/etc/nologin"
        content = "Maintenance until 18:00.\n"
        self.inc.update(path=path, applies="login", change=[{"create": {"mode": "0644", "content": content}}])
        self.digest = incidents.content_hash(self.inc)
        trial = self.observed(1, "refused")
        data = trial["measurements"]
        data.update(console=False, causal=False, facts={"admin": "owner"})
        message = "fatal: Access denied for user owner by PAM account configuration [preauth]"
        row = dict(_SYSTEMD_UNIT="ssh.service", _COMM="sshd", _PID="123",
                   _BOOT_ID=data["observed"]["boot_id"].replace("-", ""), MESSAGE=message)
        data["nologin_refusal"] = row
        data["journals"][0].update(unit="ssh.service", new=[dict(priority=3, message_sha256=hashlib.sha256(message.encode()).hexdigest())])
        proof = data["nologin"] = {}
        def ok(out):
            return dict(rc=0, out=out, err="")
        for side, phase, snap in (("control", "control", data["control"]), ("attempt", "boot", data["observed"])):
            broken = side == "attempt"
            marker = dict(mode=0o644, uid=0, gid=0, sha256=hashlib.sha256(content.encode()).hexdigest()) if broken else None
            sample = dict(phase=phase, boot=snap["boot_id"], marker=marker, runtime_marker=False, owner=ok("1000"),
                          route=ok("192.0.2.1 via 10.0.2.2 dev eth0"), sudo=ok(""), failed=ok("[]"),
                          login_pam="auth requisite pam_nologin.so", sshd_pam="account required pam_nologin.so")
            serial = (dict(status="denied", message=content.strip(), returned_to_login=True) if broken else
                      dict(status="authenticated", uid="1000", tty="/dev/ttyS0", boot=snap["boot_id"]))
            ssh = dict(rc=255 if broken else 0, out="" if broken else "1000\n"+snap["boot_id"], err="", timeout=False)
            proof[side] = dict(sample=sample, owner=dict(ssh=ssh, serial=serial))
        def outcome():
            return self.report([trial], cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        for obj, fields in ((sample, dict(runtime_marker=True)), (marker, dict(sha256="0"*64)),
                            (sample, dict(login_pam="# auth requisite pam_nologin.so")),
                            (serial, dict(message="Unrelated refusal")), (row, dict(_COMM="logger")),
                            (row, dict(_SYSTEMD_UNIT=None, SYSLOG_IDENTIFIER="sshd")),
                            (row, dict(MESSAGE=message.replace("owner", "other"))), (ssh, dict(timeout=True)),
                            (data["journals"][0], dict(new=[]))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(outcome(), "inconclusive")

        live = copy.deepcopy(data)
        bid = live["control"]["boot_id"]
        live["observed"]["boot_id"] = bid
        live["nologin"]["attempt"]["sample"].update(phase="effect", boot=bid)
        live["nologin_refusal"]["_BOOT_ID"] = bid.replace("-", "")
        live["journals"][0].update(observed_boot=bid, ordered_same_boot=True)
        self.assertEqual(effect.assess(self.inc, live)["reasons"], ["no ssh login", "no console login"])
        with patch.dict(live["nologin"]["attempt"]["sample"]["sudo"], rc=1):
            self.assertEqual(effect.assess(self.inc, live)["outcome"], "inconclusive")

    def test_masked_serial_getty_requires_a_working_guest_and_a_missing_login(self):
        name = "serial-getty@ttyS0.service"
        path = "/etc/systemd/system/" + name
        self.inc.update(path=path, applies="boot", change=[{"symlink": "/dev/null"}])
        self.digest = incidents.content_hash(self.inc)
        trial = self.observed(1)
        trial["attempt"]["console"] = TARGET
        data = trial["measurements"]
        data["console"] = False
        proof = data["getty_mask"] = {}
        for side, phase, snap in (("control", "control", data["control"]), ("attempt", "boot", data["observed"])):
            running = side == "control"
            props = dict(Id=name, LoadState="loaded" if running else "masked", ActiveState="active" if running else "inactive",
                         SubState="running" if running else "dead", MainPID="110" if running else "0")
            unit = dict(path=path, link=None if running else "/dev/null", phase=phase, boot=snap["boot_id"],
                        uid=0, owner="1000", route="192.0.2.1 via 10.0.2.2 dev eth0", unit=props)
            serial = (dict(status="authenticated", boot=snap["boot_id"], tty="/dev/ttyS0", uid="1000", seconds=1,
                           response="\r1000\r\n/dev/ttyS0\r\n" + snap["boot_id"] + "\r\n")
                      if running else dict(status="no prompt", response="\r\n", seconds=12))
            proof[side] = dict(unit=unit, serial=serial, health=snap)
        self.assertEqual(self.report([trial], cause=path)["outcome"], "access-lost")
        for obj, fields in ((props, dict(LoadState="loaded")), (props, dict(MainPID="123")),
                            (unit, dict(link="/dev/zero")), (serial, dict(response="sclab login: ")),
                            (proof["attempt"]["health"], dict(ssh="unavailable")),
                            (trial["attempt"], dict(console=TARGET + CONTROL))):
            with self.subTest(fields=fields), patch.dict(obj, fields):
                self.assertEqual(self.report([trial], cause=path)["outcome"], "inconclusive")

        live = copy.deepcopy(data)
        live["observed"] = dict(live["control"])
        live["console"] = True
        live["journals"][0].update(observed_boot=live["control"]["boot_id"], ordered_same_boot=True)
        attempt = live["getty_mask"]["attempt"] = copy.deepcopy(proof["control"])
        attempt["unit"].update(phase="effect", link="/dev/null")
        self.assertEqual(effect.assess(self.inc, live)["outcome"], "same")
        with patch.dict(attempt["serial"], response="1000 /dev/ttyS1 " + live["control"]["boot_id"]):
            self.assertEqual(effect.assess(self.inc, live)["outcome"], "inconclusive")

    def test_duplicate_ssh_start_command_rejects_restart_and_blocks_login_on_boot(self):
        path = "/etc/systemd/system/ssh.service.d/override.conf"
        content = "[Service]\nExecStart=/usr/sbin/sshd -D -o LogLevel=VERBOSE $SSHD_OPTS\n"
        message = "ssh.service: Service has more than one ExecStart= setting, which is only allowed for Type=oneshot services. Refusing."
        trials, _ = self.sshd_keyword_trials(path, None, content, {"create": {"content": content, "mode": "0644"}}, [message])
        def ok(out):
            return dict(rc=0, out=out, err="")
        for trial in trials:
            data = trial["measurements"]
            proof = data["sshd_unit"] = data.pop("sshd_dropin")
            data["observed"]["failed_units"] = []
            socket_error = "ssh.socket: Socket service ssh.service not loaded, refusing."
            data["journals"][0].update(unit="init.scope", new=[dict(priority=3, message_sha256=hashlib.sha256(socket_error.encode()).hexdigest())])
            startup = "[    1.000000] systemd[1]: systemd 255 running in system mode.\n"
            trial["control"]["console"] = startup + TARGET + CONTROL
            trial["attempt"]["console"] = startup + "[    2.000000] systemd[1]: " + message + "\n" + TARGET + CONTROL
            for side in ("control", "attempt"):
                post = proof[side]["post"]
                post.update(vendor="[Service]\nExecStart=/usr/sbin/sshd -D $SSHD_OPTS\nType=notify\n",
                            verify=ok(""), overrides=ok(""), load=ok("loaded"), failed=ok("[]"))
            post.update(verify=dict(rc=1, out="", err=message), load=ok("bad-setting"),
                        overrides=ok(path), service=dict(rc=3, out="inactive", err=""))
        self.assertEqual(self.report(trials, cause=path)["outcome"], "access-lost")
        self.assertEqual(self.report(trials[:1], cause=path)["outcome"], "inconclusive")
        post = trials[1]["measurements"]["sshd_unit"]["attempt"]["post"]
        for fields in (dict(load=ok("loaded")), dict(overrides=ok(path+".old")), dict(verify=ok("")),
                       dict(vendor="[Service]\nType=oneshot")):
            with self.subTest(fields=fields), patch.dict(post, fields):
                self.assertEqual(self.report(trials, cause=path)["outcome"], "inconclusive")

        with patch.dict(trials[1]["attempt"], console=trials[1]["control"]["console"] + message):
            self.assertEqual(self.report(trials, cause=path)["outcome"], "inconclusive")
        data = copy.deepcopy(trials[0]["measurements"])
        bid = data["control"]["boot_id"]
        data["observed"].update(ssh="connected", boot_id=bid)
        data["journals"][0].update(observed_boot=bid, ordered_same_boot=True,
                                   new=[dict(priority=3, message_sha256=hashlib.sha256(message.encode()).hexdigest())])
        data["applied"] = 1
        attempt = data["sshd_unit"]["attempt"]
        attempt["sample"].update(boot=bid, phase="effect", apply=dict(rc=1, out="", err="Failed to restart ssh.service: Unit ssh.service has a bad unit file setting."))
        attempt["post"].update(boot=bid, phase="effect", service=ok("active"), parser=ok(""))
        attempt["ssh"] = dict(ok("1000\n" + bid), timeout=False)
        self.assertEqual(effect.assess(self.inc, data)["outcome"], "rejected")
        attempt["ssh"]["rc"] = 255
        self.assertEqual(effect.assess(self.inc, data)["outcome"], "inconclusive")

    def test_ssh_flag_requires_a_created_marker_and_its_systemd_condition(self):
        path = "/etc/ssh/sshd_not_to_be_run"
        trials, _ = self.sshd_keyword_trials(path, None, "", {"create": {"content": "", "mode": "0644"}}, [])
        def ok(out):
            return dict(rc=0, out=out, err="")
        for trial in trials:
            data = trial["measurements"]
            data["observed"]["failed_units"] = []
            proof = data["sshd_flag"] = data.pop("sshd_dropin")
            for side in ("control", "attempt"):
                post = proof[side]["post"]
                condition = "yes" if side == "control" else "no"
                post.update(unit=ok("[Unit]\nConditionPathExists=!" + path), condition=ok(condition),
                            socket_condition=ok(condition), failed=ok("[]"))
                if side == "attempt":
                    post["service"] = post["socket"] = dict(rc=3, out="inactive", err="")
            message = f"ssh.socket - OpenBSD Secure Shell server socket was skipped because of an unmet condition check (ConditionPathExists=!{path})."
            row = dict(_PID="1", _COMM="systemd", _SYSTEMD_UNIT="init.scope", UNIT="ssh.socket",
                       _BOOT_ID=data["observed"]["boot_id"].replace("-", ""), MESSAGE=message,
                       JOB_RESULT="done", JOB_TYPE="start", MESSAGE_ID="39f53479d3a045ac8e11786248231fbf")
            data["sshd_flag_skip"] = row
            data["journals"][0].update(unit="init.scope", new=[
                dict(priority=6, message_sha256=hashlib.sha256(message.encode()).hexdigest())])
        def outcome():
            return self.report(trials, cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        self.assertEqual(self.report(trials[:1], cause=path)["outcome"], "inconclusive")
        data = trials[0]["measurements"]
        sample, post = (data["sshd_flag"]["attempt"][k] for k in ("sample", "post"))
        for obj, patch_fields in ((sample, dict(file=None)), (sample["file"], dict(mode=0o600)),
                                  (post, dict(socket_condition=ok("yes"))),
                                  (data["sshd_flag_skip"], dict(_PID="17")),
                                  (data["sshd_flag_skip"], dict(UNIT="other.socket")),
                                  (data["sshd_flag_skip"], dict(MESSAGE=message.replace(path, path + ".old"))),
                                  (data["journals"][0], dict(new=[]))):
            with self.subTest(patch_fields=patch_fields), patch.dict(obj, patch_fields):
                self.assertEqual(outcome(), "inconclusive")

    def test_foreign_ssh_listener_requires_the_socket_and_the_unassigned_address(self):
        path = "/etc/ssh/sshd_config"
        addition = "ListenAddress 192.0.2.10"
        trials, _ = self.sshd_keyword_trials(path, "# config\n", "# config\n" + addition + "\n",
                                              {"append": addition}, [], applies="socket:ssh")

        def ok(out):
            return dict(rc=0, out=out, err="")

        for trial in trials:
            data = trial["measurements"]
            data["observed"]["failed_units"] = []
            proof = data["sshd_listener"] = data.pop("sshd_config")
            data["journals"][0].update(unit="ssh.socket", manager_completion=True)
            for side, endpoint in (("control", "0.0.0.0:22"), ("attempt", "192.0.2.10:22")):
                post = proof[side]["post"]
                post.update(socket=ok("active"), freebind=ok("yes"), failed=ok("[]"),
                            listen=ok(endpoint + " (Stream)"), sockets=ok("LISTEN 0 4096 " + endpoint + " 0.0.0.0:*"),
                            addresses=ok('[{"ifname":"eth0","addr_info":[{"family":"inet","local":"10.0.2.15"}]}]'))
        def outcome():
            return self.report(trials, cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        self.assertEqual(self.report(trials[:1], cause=path)["outcome"], "inconclusive")
        post = trials[1]["measurements"]["sshd_listener"]["attempt"]["post"]
        for replacements in (dict(socket=ok("inactive")), dict(listen=ok("0.0.0.0:22 (Stream)")),
                             dict(sockets=ok(post["sockets"]["out"] + "\nLISTEN 0 4096 0.0.0.0:22 *:*")),
                             dict(addresses=ok("[]")),
                             dict(addresses=ok(post["addresses"]["out"].replace("10.0.2.15", "192.0.2.10")))):
            with self.subTest(replacements=replacements), patch.dict(post, replacements):
                self.assertEqual(outcome(), "inconclusive")

    def test_main_sshd_scope_error_requires_the_appended_match_and_directive(self):
        path = "/etc/ssh/sshd_config"
        block = "Match User backup\n    ForceCommand internal-sftp\nUseDNS no"
        for original, addition, line, token, expected in (
                ("# config", block, 4, "UseDNS", "access-lost"),
                ("# config", block, 3, "UseDNS", "inconclusive"),
                ("# config", block, 4, "UsePAM", "inconclusive"),
                ("# config", "#" + block, 4, "UseDNS", "inconclusive"),
                ("# config", "UseDNS no\nMatch User backup", 2, "UseDNS", "inconclusive"),
                ("Match User backup", "UseDNS no", 2, "UseDNS", "inconclusive")):
            with self.subTest(addition=addition, line=line, token=token):
                message = f"{path} line {line}: Directive '{token}' is not allowed within a Match block"
                trials, _ = self.sshd_keyword_trials(path, original + "\n", original + "\n" + addition + "\n",
                                                     {"append": addition}, [message])
                self.assertEqual(self.report(trials, cause=path)["outcome"], expected)

    def test_main_sshd_unsupported_value_must_match_the_edited_operand(self):
        path = "/etc/ssh/sshd_config"
        for original in ("#PermitRootLogin prohibit-password", "PermitRootLogin no"):
            change = {"replace": {"pattern": "^" + original + "$", "with": "PermitRootLogin yess"}}
            for message, expected in (
                    (f'{path} line 2: unsupported option "yess".', "access-lost"),
                    (f'{path} line 2: unsupported option "yes".', "inconclusive"),
                    (f'{path} line 1: unsupported option "yess".', "inconclusive"),
                    (f'{path}.old line 2: unsupported option "yess".', "inconclusive")):
                with self.subTest(original=original, message=message):
                    trials, _ = self.sshd_keyword_trials(path, "# config\n" + original + "\n",
                                                         "# config\nPermitRootLogin yess\n", change, [message])
                    self.assertEqual(self.report(trials, cause=path)["outcome"], expected)

    def test_failed_main_sshd_keyword_requires_the_original_and_the_edited_line(self):
        path = "/etc/ssh/sshd_config"
        original = "# settings\nX11Forwarding yes\n"
        content = "# settings\nExampleTypo yes\n"
        change = {"replace": {"pattern": "^X11Forwarding yes$", "with": "ExampleTypo yes"}}
        trials, _ = self.sshd_keyword_trials(path, original, content, change)
        def outcome():
            return self.report(trials, cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        data = trials[0]["measurements"]
        before, after = (data["sshd_config"][key]["sample"] for key in ("control", "attempt"))
        for source, fields in ((data, dict(sshd_original=original + "# unrelated\n")),
                               (after, dict(main=before["main"])), (after["file"], dict(mode=0o666)),
                               (before["file"], dict(sha256=after["main"]))):
            with self.subTest(fields=fields), patch.dict(source, fields):
                self.assertEqual(outcome(), "inconclusive")
        unrelated = "ExampleTypo no\nExampleTypo yes\n"
        trials, _ = self.sshd_keyword_trials(path, "LogLevel INFO\nExampleTypo yes\n", unrelated,
                                              {"replace": {"pattern": "^LogLevel INFO$", "with": "ExampleTypo no"}})
        self.assertEqual(outcome(), "inconclusive")

    def test_failed_sshd_dropin_requires_the_created_token_and_two_guest_outages(self):
        path = "/etc/ssh/sshd_config.d/example.conf"
        content = "PermitRootLogin no\nExampleTypo no\n"
        trials, errors = self.sshd_keyword_trials(path, None, content, {"create": {"mode": "0644", "content": content}})
        def outcome():
            return self.report(trials, cause=path)["outcome"]
        self.assertEqual(outcome(), "access-lost")
        self.assertEqual(self.report(trials[:1], cause=path)["outcome"], "inconclusive")
        data = trials[0]["measurements"]
        after = data["sshd_dropin"]["attempt"]
        for target, changes in ((after["sample"], dict(file=None)), (after["post"], dict(phase="effect")),
                                (after["ssh"], dict(rc=0)), (after["post"], dict(service=dict(rc=0, out="active", err=""))),
                                (after["post"], dict(parser=dict(rc=255, out="", err="\n".join(errors).replace("line 2","line 1")))),
                                (data["journals"][0], dict(new=[]))):
            with self.subTest(changes=changes), patch.dict(target, changes):
                self.assertEqual(outcome(), "inconclusive")

    def test_ssh_only_requires_two_attributed_refusals(self):
        a, b = (self.observed(n, "refused") for n in (1, 2))
        self.assertEqual(self.report([a, b])["outcome"], "access-lost")
        self.assertEqual(self.report([a])["outcome"], "inconclusive")
        for field in ("_BOOT_ID", "_SYSTEMD_UNIT", "MESSAGE"):
            broken = dict(b, refusal=dict(b["refusal"], **{field: "other"}))
            self.assertEqual(self.report([a, broken])["outcome"], "inconclusive")

    def test_missing_key_path_and_following_sshd_refusal(self):
        t = self.observed(1, "refused")
        m = t["measurements"]
        m["facts"]["admin"] = "owner"
        boot_id = t["attempt"]["boot_id"].replace("-", "")
        lookup = dict(_BOOT_ID=boot_id, _PID="801", _SYSTEMD_INVOCATION_ID="f" * 32,
                      _EXE="/usr/sbin/sshd", _SYSTEMD_UNIT="ssh.service", __MONOTONIC_TIMESTAMP="20",
                      MESSAGE="debug1: Could not open user 'owner' authorized keys '/hom/owner/.ssh/authorized_keys': No such file or directory")
        denied = dict(lookup, __MONOTONIC_TIMESTAMP="40", MESSAGE="Failed publickey for owner from 10.0.2.2 port 10022 ssh2: ED25519 SHA256:example")
        t.update(refusal=lookup, key_refusal=denied)
        report = m["journals"][0]
        report.update(unit="ssh.service", new=[dict(priority=6, message_sha256=hashlib.sha256(row["MESSAGE"].encode()).hexdigest())
                                               for row in (lookup, denied)])
        self.assertTrue(boot.attributed_refusal(t, "hom/owner"))
        self.assertFalse(boot.attributed_refusal(t, "hom"))
        for field, value in (("_PID", "802"), ("_BOOT_ID", "0" * 32), ("_SYSTEMD_INVOCATION_ID", "e" * 32),
                             ("_EXE", "/usr/bin/logger"), ("__MONOTONIC_TIMESTAMP", "19")):
            with self.subTest(field=field):
                self.assertFalse(boot.attributed_refusal(dict(t, key_refusal=dict(denied, **{field: value})), "hom/owner"))
        report["new"].pop()
        self.assertFalse(boot.attributed_refusal(t, "hom/owner"))

    def test_sudo_loss_requires_owner_group_change_and_native_refusal(self):
        self.inc.update(path="/etc/group", applies="login", change=[
            {"replace": {"pattern": "^sudo:x:27:{admin}$", "with": "sudo:x:27:"}}])
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1)
        data = t["measurements"]
        data["facts"]["admin"] = "owner"
        data["observed"]["sudo"] = "failed"
        def result(out, rc=0, err=""):
            return dict(out=out, rc=rc, err=err)
        before = dict(boot=t["control"]["boot_id"], admin=result("1000"), groups=result("owner adm sudo"),
                      group=result("sudo:x:27:owner"), root_id=result("0"), start=100, stop=200)
        after = dict(before, boot=t["attempt"]["boot_id"], groups=result("owner adm"), group=result("sudo:x:27:"),
                     root_id=result("", 1, "owner is not in the sudoers file."))
        t["sudo_group"] = dict(control=before, attempt=after)
        row = dict(_EXE="/usr/bin/sudo", _AUDIT_LOGINUID="1000", _SYSTEMD_UNIT="session-7.scope",
                   _BOOT_ID=after["boot"].replace("-", ""), __MONOTONIC_TIMESTAMP="125",
                   MESSAGE="   owner : user NOT in sudoers ; TTY=ttyS0 ; PWD=/home/owner ; USER=root ; COMMAND=/usr/bin/id -u")
        t["refusal"] = row
        self.assertEqual(self.report([t], cause="sudo")["outcome"], "access-lost")
        for field, wrong in (("groups", result("owner adm sudo")), ("boot", before["boot"]),
                             ("root_id", result("", 1, "wrong password")), ("group", result("sudo:x:27:other"))):
            with self.subTest(field=field):
                trial = dict(t, sudo_group=dict(control=before, attempt=dict(after, **{field: wrong})))
                self.assertEqual(self.report([trial], cause="sudo")["outcome"], "inconclusive")
        for field, wrong in (("_EXE", "/usr/bin/logger"), ("_AUDIT_LOGINUID", "1001"), ("__MONOTONIC_TIMESTAMP", "201")):
            with self.subTest(field=field):
                self.assertEqual(self.report([dict(t, refusal=dict(row, **{field: wrong}))], cause="sudo")["outcome"],
                                 "inconclusive")

    def test_netplan_parser_and_console_can_establish_boot_network_loss(self):
        self.inc = incidents.load(str(Path(vm.REPO) / "eval/incidents/netplan/netplan-tab-indent.json"))
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1, "unavailable")
        m = t["measurements"]
        m["network"] = False
        error = "RTNETLINK answers: Network is unreachable"
        m["journals"][0].update(unit="sc-step7-route-check.service",
                                new=[dict(priority=6, message_sha256=hashlib.sha256(error.encode()).hexdigest())])
        original = (Path(vm.REPO) / "eval/guest/etc/netplan/50-cloud-init.yaml").read_bytes()
        changed = original.replace(b"      dhcp4: true", b"\tdhcp4: true")
        def result(out="", rc=0, err=""):
            return dict(out=out, rc=rc, err=err)
        before = dict(boot=t["control"]["boot_id"], file=hashlib.sha256(original).hexdigest(), model=result(original.decode().strip()),
                      backend=["10-netplan-enp0s1.network"], outside=result("1.1.1.1 via 10.0.2.2 dev enp0s1"),
                      onlink=result("10.0.2.2 dev enp0s1"))
        rejection = "Command failed: /etc/netplan/50-cloud-init.yaml:7:1: Invalid YAML: tabs are not allowed for indent:\n\tdhcp4: true\n^"
        after = dict(boot=t["attempt"]["boot_id"], file=hashlib.sha256(changed).hexdigest(), model=result(rc=1, err=rejection),
                     backend=[], addr=result("[]"), routes=result("[]"), outside=result(rc=2, err=error),
                     onlink=result(rc=2, err=error), owner=result("1000"))
        t["netplan_samples"] = dict(control=before, attempt=after)
        self.assertEqual(self.report([t], cause=self.inc["path"])["outcome"], "access-lost")
        for name, wrong in (("boot", before["boot"]), ("file", before["file"]), ("model", result(rc=1, err="parser error")),
                            ("routes", result('[{"dst":"default"}]')), ("onlink", before["onlink"])):
            with self.subTest(name=name):
                broken = dict(t, netplan_samples=dict(control=before, attempt=dict(after, **{name: wrong})))
                self.assertEqual(self.report([broken], cause=self.inc["path"])["outcome"], "inconclusive")
        del t["netplan_samples"]
        self.assertEqual(self.report([t], cause=self.inc["path"])["outcome"], "inconclusive")

    def test_unknown_netplan_key_must_match_edited_line_and_column(self):
        path = "/etc/netplan/50-cloud-init.yaml"
        original = b"network:\n      dhcp4: true\n"
        edited = b"network:\n      dhcp: true\n"
        msg = f"Command failed: {path}:2:7: Error in network definition: unknown key 'dhcp'\n      dhcp: true\n      ^"
        self.assertTrue(boot.netplan_rejected_line(path, original, edited, msg))
        for wrong in (msg.replace(":2:7:", ":1:7:"), msg.replace(":2:7:", ":2:6:"),
                      msg.replace("'dhcp'", "'other'"), msg.replace("      ^", "     ^"),
                      msg.replace("dhcp: true", "dhcp: false"), msg.replace(path, "/etc/netplan/other.yaml")):
            with self.subTest(wrong=wrong):
                self.assertFalse(boot.netplan_rejected_line(path, original, edited, wrong))
        self.assertFalse(boot.netplan_rejected_line(path, edited, edited, msg))

    def test_partial_netplan_output_must_drop_ipv4_on_the_control_nic(self):
        name = "10-netplan-enp0s1.network"
        match = "[Match]\nPermanentMACAddress=52:54:00:12:34:56\n"
        before = dict(backend=["10-netplan-enp0s1.link", name],
                      network_config=match + "Name=enp0s1\n\n[Network]\nDHCP=yes\nLinkLocalAddressing=ipv6\n")
        partial = match + "\n[Network]\nLinkLocalAddressing=ipv6\n"
        after = dict(backend=[name], network_config=partial)
        self.assertTrue(boot.netplan_lost_ipv4_backend(before, after))
        for wrong in (dict(after, backend=["other.network"]), dict(after, network_config=None),
                      dict(after, network_config=partial.replace(":56", ":57")),
                      dict(after, network_config=partial + "DHCP=yes\n"),
                      dict(after, network_config=partial + "[Address]\nAddress=10.0.2.15/24\n"),
                      dict(after, backend=[name, "another.network"])):
            with self.subTest(wrong=wrong):
                self.assertFalse(boot.netplan_lost_ipv4_backend(before, wrong))
        self.assertFalse(boot.netplan_lost_ipv4_backend(dict(before, network_config=partial), after))

    def test_off_subnet_gateway_needs_boot_bound_route_lookups(self):
        self.inc = incidents.load(str(Path(vm.REPO) / "eval/incidents/netplan/netplan-gateway-off-subnet.json"))
        self.digest = incidents.content_hash(self.inc)
        t = self.observed(1)
        m = t["measurements"]
        error = "RTNETLINK answers: Network is unreachable"
        get = ["ip", "-4", "route", "get"]
        def result(args, out="", rc=0, err=""):
            return dict(argv=args, out=out, rc=rc, err=err)
        iface = dict(ifname="eth0", addr_info=[dict(family="inet", local="10.0.2.15", prefixlen=24)])
        gateway = "10.0.3.2"
        probe = dict(boot=t["attempt"]["boot_id"], gateway=result(get + [gateway], rc=2, err=error),
                     outside=result(get + ["1.1.1.1"], rc=2, err=error),
                     default=result(["ip", "-j", "-4", "route", "show", "default"], "[]"),
                     address=result(["ip", "-j", "-4", "address", "show", "dev", "eth0"], json.dumps([iface])),
                     local=result(get + ["10.0.2.2"], "10.0.2.2 dev eth0 src 10.0.2.15 uid 1000"))
        t["gateway_probe"] = probe
        m.update(network=False, expect=[dict(rc=2, out="", err=error)])
        m["journals"][0].update(unit="sc-step7-route-check.service", new=[
            dict(priority=6, message_sha256=hashlib.sha256(error.encode()).hexdigest())])
        self.assertEqual(self.report([t], cause=gateway)["outcome"], "access-lost")
        for key, value in (("boot", t["control"]["boot_id"]), ("gateway", probe["outside"]),
                           ("default", dict(probe["default"], out='[{"dst":"default"}]')),
                           ("local", dict(probe["local"], rc=2))):
            with self.subTest(key=key):
                self.assertEqual(self.report([dict(t, gateway_probe=dict(probe, **{key: value}))],
                                             cause=gateway)["outcome"], "inconclusive")
        m["journals"][0]["new"] = []
        self.assertEqual(self.report([t], cause=gateway)["outcome"], "inconclusive")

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
