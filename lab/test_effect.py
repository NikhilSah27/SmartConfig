"""Recorded, passive take-effect observations (M6 4.3)."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import incidents
import effect


class RecordedEffects(unittest.TestCase):
    def setUp(self):
        self.inc = dict(id="demo", path="/etc/demo.conf", change=[{"append": "on"}], applies="now", fix="restore",
                        expect=[{"run": "fixture", "as_written": "enabled", "match": "^on$"}])
        self.health = dict(run="run-a", ssh="connected", sudo="ok", failed_units=["old.service"])
        self.data = dict(incident_hash=incidents.content_hash(self.inc), control=dict(self.health, boot_id="2"*32),
                         observed=dict(self.health, boot_id="1"*32, sudo_warning=False), console=True, admin=True, network=True, delayed=False,
                         causal=False, runs=1, applied=0, expect=[{"rc": 0, "out": "on"}],
                         exposure=[], facts={},
                         journals=[dict(status="compared", unit="demo.service", new=[],
                                        control_boot="2"*32, observed_boot="1"*32)])

    def grade(self, **changes):
        return effect.assess(self.inc, dict(self.data, **changes))["outcome"]

    def test_disabled_dhcp4_requires_the_same_live_interface_and_an_ipv6_only_backend(self):
        mac = "52:54:00:12:34:56"
        config = f"[Match]\nPermanentMACAddress={mac}\nName=enp0s1\n\n[Network]\nDHCP=yes\nLinkLocalAddressing=ipv6\n"
        def sample(enabled):
            return dict(dhcp4=dict(rc=0, out="true" if enabled else "false", err=""),
                        link=dict(rc=0, out=json.dumps([dict(ifname="enp0s1", address=mac, flags=["UP", "LOWER_UP"])])),
                        backend=["10-netplan-enp0s1.network"], network_config=config if enabled else config.replace("DHCP=yes", "DHCP=ipv6"))
        before, after = sample(True), sample(False)
        self.assertTrue(effect.dhcp4_disabled(before, after))
        for field, wrong in (("dhcp4", before["dhcp4"]), ("network_config", config), ("backend", []),
                             ("link", dict(rc=0, out='[]')), ("network_config", after["network_config"] + "Address=10.0.2.15/24\n")):
            with self.subTest(field=field):
                self.assertFalse(effect.dhcp4_disabled(before, dict(after, **{field: wrong})))

    def test_unmatched_mac_requires_the_real_interface_and_both_generated_selectors(self):
        original_mac, edited_mac = "52:54:00:12:34:56", "52:54:00:12:34:65"
        def sample(mac):
            selector = f"[Match]\nPermanentMACAddress={mac}\n"
            return dict(match=dict(rc=0, out=json.dumps(mac), err=""), dhcp4=dict(rc=0, out="true", err=""),
                        interfaces={"enp0s1": dict(address=original_mac, assign_type="0")},
                        backend=["10-netplan-enp0s1.link", "10-netplan-enp0s1.network"],
                        link_config=selector + "\n[Link]\nName=enp0s1\n",
                        network_config=selector + "Name=enp0s1\n\n[Network]\nDHCP=yes\n")
        before, after = sample(original_mac), sample(edited_mac)
        def config(mac):
            return f'        macaddress: "{mac}"\n'.encode()
        def verifies(observed=after, edited=config(edited_mac)):
            return effect.unmatched_mac(before, observed, config(original_mac), edited)
        self.assertTrue(verifies())
        self.assertTrue(verifies(dict(after, interfaces={"ens3": before["interfaces"]["enp0s1"]})))
        competing = dict(after["interfaces"], eth1=dict(address=edited_mac, assign_type="0"))
        for field, value in (("match", before["match"]), ("interfaces", competing), ("interfaces", {}),
                             ("interfaces", {"ens3": dict(address=original_mac, assign_type="1")}),
                             ("backend", []), ("network_config", before["network_config"]),
                             ("link_config", before["link_config"]), ("dhcp4", dict(rc=0, out="false", err=""))):
            with self.subTest(field=field, value=value):
                self.assertFalse(verifies(dict(after, **{field: value})))
        self.assertFalse(verifies(edited=config(edited_mac) + b"      optional: true\n"))

    def test_each_take_effect_class(self):
        for change, outcome in [
            ({}, "same"), (dict(applied=1), "rejected"),
            (dict(observed=dict(self.data["observed"], failed_units=["old.service", "new.service"])), "degraded"),
            (dict(expect=[{"rc": 0, "out": "off"}]), "changed"), (dict(delayed=True), "delayed"),
            (dict(observed=dict(self.data["observed"], sudo_warning=True)), "changed"), (dict(console=False, causal=True), "access-lost"),
            (dict(console=False), "inconclusive")]:
            with self.subTest(outcome=outcome, change=change):
                self.assertEqual(self.grade(**change), outcome)
        self.inc["exposure"] = [{"run": "fixture", "shows": "test marker visible", "exit": 0}]
        self.assertEqual(self.grade(incident_hash=incidents.content_hash(self.inc), exposure=[True]), "exposed")

    def test_missing_stale_or_incomplete_measurement_is_inconclusive(self):
        for change in [dict(incident_hash="stale"), dict(expect=[]), dict(expect=[{"rc": None, "out": ""}]),
                       dict(exposure=[False]), dict(admin=None), dict(causal="false"), dict(runs=0), dict(applied=True),
                       dict(observed=dict(self.health, sudo="unknown")), dict(control=dict(self.health, run="other")),
                       dict(control=dict(self.health, sudo="failed")), dict(observed=dict(self.health, failed_units=None)),
                       dict(journals=[{"status": "inconclusive"}])]:
            with self.subTest(change=change):
                self.assertEqual(self.grade(**change), "inconclusive")

    def test_only_attributed_journal_evidence_changes_the_outcome(self):
        journal = dict(status="compared", unit="example.service", control_boot=self.data["control"]["boot_id"],
                       observed_boot=self.data["observed"]["boot_id"], new=[dict(priority=4, message_sha256="a"*64)])
        self.assertEqual(self.grade(journals=[journal]), "changed")
        self.assertEqual(self.grade(journals=[dict(journal, new=[])]), "same")
        self.assertEqual(self.grade(journals=[dict(journal, observed_boot="0"*32)]), "inconclusive")

    def test_same_boot_effect_requires_ordered_service_records(self):
        control = dict(self.data["control"], boot_id=self.data["observed"]["boot_id"])
        report = dict(self.data["journals"][0], control_boot=control["boot_id"])
        for proof, expected in [({}, "inconclusive"), ({"ordered_same_boot": False}, "inconclusive"),
                                ({"ordered_same_boot": True}, "same")]:
            with self.subTest(proof=proof):
                self.assertEqual(self.grade(control=control, journals=[dict(report, **proof)]), expected)

    def test_observed_ssh_refusal_requires_a_cause_and_repeat(self):
        observed = dict(self.data["observed"], ssh="refused")
        self.assertEqual(self.grade(observed=observed, causal=True), "inconclusive")
        self.assertEqual(self.grade(observed=observed, causal=True, runs=2), "access-lost")
        self.assertEqual(self.grade(observed=dict(observed, ssh="unavailable"), causal=True, runs=2), "inconclusive")

    def test_timeout_and_transport_errors_never_count_as_an_observed_effect(self):
        for rc in (124, 255):
            self.assertEqual(self.grade(applied=rc), "inconclusive")
            self.assertEqual(self.grade(expect=[{"rc": rc, "out": "on"}]), "inconclusive")

    def test_grub_hash_change_is_recorded_independently_of_the_exit_status(self):
        self.inc["applies"] = "update-grub"
        self.data["incident_hash"] = incidents.content_hash(self.inc)
        self.assertEqual(self.grade(), "inconclusive")
        for after, changed in [("a"*64, False), ("b"*64, True)]:
            res = effect.assess(self.inc, dict(self.data, grub_before="a"*64, grub_after=after))
            self.assertEqual(res["grub_cfg_changed"], changed)
            self.assertEqual(res["outcome"], "same")

    def test_failed_socket_restart_is_rejected(self):
        self.inc["applies"] = "socket:ssh"
        observed = dict(self.data["observed"], failed_units=["ssh.socket"])
        self.assertEqual(self.grade(incident_hash=incidents.content_hash(self.inc), observed=observed), "rejected")

    def test_cli_accepts_a_real_catalogue_entry(self):
        lab = Path(__file__).resolve().parent
        path = lab.parent / "eval/incidents/sysctl/sysctl-file-max-typo.json"
        inc = incidents.load(str(path))
        data = dict(self.data, incident_hash=incidents.content_hash(inc), expect=[dict(rc=0, out="1000")])
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.json"
            transcript.write_text(json.dumps(data))
            result = subprocess.run([sys.executable, str(lab / "effect.py"), str(path), str(transcript)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["outcome"], "same")

    def test_missing_observations_never_default_to_success(self):
        for key in self.data:
            with self.subTest(key=key):
                data = copy.deepcopy(self.data)
                del data[key]
                self.assertEqual(effect.assess(self.inc, data)["outcome"], "inconclusive")
