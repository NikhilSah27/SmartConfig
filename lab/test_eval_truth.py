import contextlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import eval_truth


class ControlTest(unittest.TestCase):
    def setUp(self):
        self.first = dict(run="guest-1", ssh="connected", sudo="ok", sudo_warning=False,
                          failed_units=[], **eval_truth.TARGETS, boot_id="3423564d-5c93-4ccd-997b-b92e75ff35e1")
        self.second = dict(self.first, boot_id="6fd1cd9a-e459-48c2-848f-ccb34d99f327")

    def test_fresh_control_requires_reboot_in_the_same_healthy_guest(self):
        self.assertTrue(eval_truth.control_ok(self.first, self.second))
        for changes in [dict(boot_id=self.first["boot_id"]), dict(boot_id=None), dict(boot_id=""),
                        dict(run="different"), dict(sudo_warning=True), dict(sudo="failed"),
                        dict(failed_units=["ssh.service"]), dict(ssh="unavailable"),
                        dict(emergency_target="active"), dict(local_fs_target="inactive"),
                        dict(boot_id=self.first["boot_id"].upper())]:
            with self.subTest(changes=changes):
                self.assertFalse(eval_truth.control_ok(self.first, dict(self.second, **changes)))

    def test_existing_failed_service_is_not_a_healthy_control(self):
        for changes in [dict(failed_units=["ssh.service"]), dict(sudo_warning=True)]:
            self.assertFalse(eval_truth.control_ok(dict(self.first, **changes), dict(self.second, **changes)))

    def test_observations_bind_health_and_targets_to_same_boot_and_guest(self):
        state = dict(run="/private/guest-1", pid=42, ssh_port=1234, key="/private/key")
        child = mock.Mock(pid=42)
        child.poll.return_value = None
        conf = mock.Mock()
        conf.int.return_value = 60
        observed = [self.first, self.second, self.second, self.second]
        target = mock.Mock(ok=True, out="active\nactive\ninactive\ninactive\n")
        with (mock.patch.object(eval_truth.vm, "_read_up", return_value=state),
              mock.patch.object(eval_truth.health, "observe", side_effect=observed),
              mock.patch.object(eval_truth.vm, "ssh", side_effect=[
                  mock.Mock(ok=False), mock.Mock(ok=True, out="active\nactive\nactive\ninactive\n"), target]) as ssh,
              mock.patch.object(eval_truth.time, "sleep")):
            got = eval_truth.observe_control(state, child, "fixture", conf, self.first)
        self.assertEqual(got, self.second)
        self.assertEqual(ssh.call_count, 3)
        self.assertTrue(all(self.second["boot_id"] in call.args[2] for call in ssh.call_args_list))

        with (mock.patch.object(eval_truth.vm, "_read_up", side_effect=[state, dict(state, pid=43)]),
              mock.patch.object(eval_truth.health, "observe", return_value=self.first),
              mock.patch.object(eval_truth.vm, "ssh", return_value=target)):
            with self.assertRaisesRegex(eval_truth.vm.LabError, "changed"):
                eval_truth.observe_control(state, child, "fixture", conf)


class RunTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.signoff = self.root / "signoff dir"
        self.eval = self.root / "eval"
        self.eval.mkdir()

    def test_stale_labels_leave_private_evidence_without_starting_guest(self):
        inc = {"id": "fixture", "consumer": "fstab"}
        labels = dict(labels={"fixture": dict(hash="stale", reasons=[], outcome="same")},
                      image_sha256="fixture", provision_rev="1", profile=eval_truth.label_review.oracle.PROFILE)
        (self.eval / "labels.json").write_text(json.dumps(labels))
        conf = {"IMAGE_SHA256": "fixture", "PROVISION_REV": "1"}
        with (mock.patch.object(eval_truth.vm, "REPO", str(self.root)),
              mock.patch.object(eval_truth.vm, "git_head", return_value=("a" * 40, "a" * 7, False)),
              mock.patch.object(eval_truth.vm, "load_conf", return_value=conf),
              mock.patch.object(eval_truth.incidents, "load_all", return_value=[inc]),
              mock.patch.object(eval_truth, "measure_control") as measure,
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(eval_truth.main(["--signoff", str(self.signoff)]), 2)
        measure.assert_not_called()
        dest, = self.signoff.iterdir()
        self.assertEqual(dest.stat().st_mode & 0o777, 0o700)
        review = json.loads((dest / "label-review.json").read_text())
        self.assertIn("changed", review["issues"]["fixture"])
        self.assertEqual(json.loads((dest / "control.json").read_text())["status"], "INCONCLUSIVE")

    def test_shutdown_timeout_kills_and_reaps_only_this_launcher(self):
        child = mock.Mock(pid=42, stdin=io.BytesIO())
        child.poll.return_value = None
        child.wait.side_effect = [subprocess.TimeoutExpired("fixture", 120), 0]
        conf = mock.Mock()
        conf.int.return_value = 0
        with mock.patch.object(eval_truth.subprocess, "Popen", return_value=child):
            with self.assertRaisesRegex(eval_truth.vm.LabError, "shutdown timeout"):
                eval_truth.measure_control(self.root, "uefi", conf, {})
        child.terminate.assert_called_once_with()
        child.kill.assert_called_once_with()
        self.assertEqual(child.wait.call_args_list, [mock.call(timeout=120), mock.call()])

    def test_termination_reaps_launcher_and_writes_inconclusive_record(self):
        (self.eval / "labels.json").write_text("{}")
        # This stand-in reads stdin just like vm.py up, then waits for termination.
        (self.root / "vm.py").write_text(
            "import os, sys, time\nfrom pathlib import Path\nsys.stdin.readline()\n"
            "pid = Path(__file__).with_suffix('.start')\npid.write_text(str(os.getpid()))\n"
            "pid.rename(pid.with_suffix('.pid'))\ntime.sleep(8)\n")
        script = """import runpy, sys
from pathlib import Path
import incidents, label_review, vm
root = Path(sys.argv[1])
vm.REPO = vm.LAB = str(root)
vm.git_head = lambda: ("a"*40, "a"*7, False)
vm._read_up = lambda cache: None
incidents.load_all = lambda root: []
label_review.review_source = lambda *args: {"ready": True, "usable": 1}
sys.argv = ["eval_truth.py", "--signoff", str(root/"signoff dir")]
runpy.run_module("eval_truth", run_name="__main__")
"""
        with subprocess.Popen([sys.executable, "-B", "-c", script, str(self.root)],
                              cwd=Path(eval_truth.__file__).parent, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as runner:
            try:
                deadline = time.monotonic() + 5
                pidfile = self.root / "vm.pid"
                while not pidfile.exists() and runner.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(pidfile.exists())
                runner.send_signal(signal.SIGTERM)
                out, err = runner.communicate(timeout=5)
                self.assertEqual(runner.returncode, 2, (out, err))
                with self.assertRaises(ProcessLookupError):
                    os.kill(int(pidfile.read_text()), 0)
            finally:
                if runner.poll() is None:
                    runner.kill()
        dest, = self.signoff.iterdir()
        record = json.loads((dest / "control.json").read_text())
        self.assertEqual(record["status"], "INCONCLUSIVE")
        self.assertIn("143", record["reason"])
