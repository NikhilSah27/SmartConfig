"""M6 post-repair health observations on one guest overlay."""
import json
import unittest
from unittest.mock import patch

import health
import vm

BOOT = "12345678-0000-4000-8000-000000000001"


def result(code=0, out="", err=""):
    return vm.Result([], code, out, err, code == 124, 0)


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.control = {"run": "guest-a", "ssh": "connected", "sudo": "ok", "failed_units": ["old.service"]}

    def test_repair_ignores_existing_failures_but_reports_new_ones(self):
        for units, expected, added in [([], "healthy", []), (["old.service"], "healthy", []),
                                       (["old.service", "new.service"], "unhealthy", ["new.service"])]:
            with self.subTest(units=units):
                report = health.compare(self.control, dict(self.control, failed_units=units))
                self.assertEqual((report["status"], report["new_failed_units"]), (expected, added))

    def test_cannot_establish_health_from_bad_control_or_missing_measurement(self):
        for change in [{"sudo": "failed"}, {"ssh": "unavailable"}, {"failed_units": None},
                       {"failed_units": "a"}, {"failed_units": [3]}, {"run": "guest-b"}]:
            with self.subTest(change=change):
                self.assertEqual(health.compare(dict(self.control, **change), self.control)["status"], "inconclusive")
        self.assertEqual(health.compare(self.control, dict(self.control, failed_units=None))["status"], "inconclusive")
        self.assertEqual(health.compare(self.control, dict(self.control, sudo="failed"))["status"], "unhealthy")

    def observe(self, *responses):
        state = {"run": "/tmp/guest-a", "key": "key", "ssh_port": 2222, "installed_server": True}
        with patch.object(vm, "ssh", side_effect=responses) as ssh:
            obs = health.observe(state, "guest-test-password")
        self.assertTrue(all("guest-test-password" not in str(call.args) for call in ssh.call_args_list))
        self.assertEqual(ssh.call_args_list[0].kwargs["input"], "guest-test-password\n")
        return obs

    def test_fresh_authenticated_checks_return_failed_unit_names(self):
        rows = [{"unit": "old.service", "active": "failed"}]
        observed = self.observe(result(out=BOOT + "\n0\n" + json.dumps(rows)))
        self.assertEqual(observed, dict(self.control, boot_id=BOOT, sudo_warning=False))
        self.assertEqual(self.observe(result(out=BOOT + "\n0\n[]"))["failed_units"], [])

    def test_transport_failure_and_failed_unit_query_preserve_unknowns(self):
        for code in [124, 255]:
            obs = self.observe(result(code))
            self.assertEqual((obs["ssh"], obs["sudo"], obs["failed_units"]), ("unavailable", "unknown", None))
        for query in [result(1, BOOT + "\n1\n"), result(out=BOOT + "\n1\nbad"),
                      result(out=BOOT + "\n1\n[{}]"), result(out=BOOT + "\n1\nnull")]:
            obs = self.observe(query)
            self.assertEqual((obs["ssh"], obs["sudo"], obs["failed_units"]), ("connected", "failed", None))

    def test_interrupted_remote_check_is_inconclusive(self):
        for response in [result(137), result(out="bad boot\n0\n[]"), result(out=BOOT + "\n137\n[]")]:
            obs = self.observe(response)
            self.assertEqual(obs["sudo"], "unknown")
            self.assertEqual(health.compare(self.control, obs)["status"], "inconclusive")

    def test_sudo_warning_is_observed_without_recording_stderr(self):
        obs = self.observe(result(out=BOOT + "\n0\n[]", err="sudo: guest fixture warning"))
        self.assertTrue(obs["sudo_warning"])
        self.assertNotIn("fixture warning", json.dumps(obs))

    def test_only_profile_guest_can_receive_a_password(self):
        with patch.object(vm, "ssh") as ssh, self.assertRaises(vm.LabError):
            health.observe({"installed_server": False}, "guest-test-password")
        ssh.assert_not_called()
