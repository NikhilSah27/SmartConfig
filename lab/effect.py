"""Assess recorded take-effect measurements for one M6 incident (plan 4.3)."""
import argparse
import json
from pathlib import Path
import re
import sys
import uuid

import health
import incidents
import oracle


def require(ok, message):
    if not ok:
        raise ValueError(message)


def boot_id(value):
    require(isinstance(value, str), "expected a guest boot ID")
    return uuid.UUID(value).hex


def journal_messages(reports, control_boot, observed_boot):
    require(isinstance(reports, list) and reports, "missing consumer journal comparison")
    messages = []
    for report in reports:
        require(isinstance(report, dict) and report.get("status") == "compared", "journal coverage incomplete")
        require(boot_id(report.get("control_boot")) == control_boot
                and boot_id(report.get("observed_boot")) == observed_boot, "journal belongs to another boot")
        if control_boot == observed_boot:
            require(report.get("ordered_same_boot") is True, "same-boot service records lack ordered timestamps")
        unit = report.get("unit")
        require(isinstance(unit, str) and unit and isinstance(report.get("new"), list), "invalid journal report")
        for diagnostic in report["new"]:
            require(isinstance(diagnostic, dict), "invalid diagnostic")
            digest, priority = diagnostic.get("message_sha256"), diagnostic.get("priority")
            require(isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest)
                    and type(priority) is int and 0 <= priority <= 7, "invalid diagnostic fingerprint")
            messages.append(f"{unit} priority {priority} {digest}")
    return sorted(set(messages))


def expectation_results(probes, results, facts):
    require(isinstance(results, list) and len(results) == len(probes), "expected probe count differs")
    require(isinstance(facts, dict) and all(isinstance(v, str) for v in facts.values()), "invalid guest facts")
    passed = []
    for probe, measurement in zip(probes, results):
        require(isinstance(measurement, dict), "missing probe measurement")
        rc, out = measurement.get("rc"), measurement.get("out")
        require(type(rc) is int and 0 <= rc <= 255 and isinstance(out, str), "incomplete probe result")
        require(rc not in (124, 255), "probe timed out or transport failed")
        passed.append(incidents.probe_passed(probe, rc, out, facts))
    return passed


def observation(incident, data):
    require(isinstance(data, dict) and data.get("incident_hash") == incidents.content_hash(incident),
            "missing or stale incident hash")
    for key in ("console", "admin", "network", "causal", "delayed"):
        require(type(data.get(key)) is bool, "missing or invalid " + key)
    for key, low, high in (("applied", 0, 255), ("runs", 1, 2)):
        require(type(data.get(key)) is int and low <= data[key] <= high, "missing or invalid " + key)
    require(data["applied"] not in (124, 255), "apply timed out or transport failed")
    observed = data["observed"]
    require(isinstance(observed, dict) and isinstance(observed.get("run"), str), "missing guest health measurement")
    comparison = health.compare(data["control"], observed)
    require(comparison["new_failed_units"] is not None and observed.get("ssh") in ("connected", "refused")
            and observed.get("sudo") in ("ok", "failed"), "incomplete control or guest health measurement")
    exposure = data.get("exposure")
    require(isinstance(exposure, list) and len(exposure) == len(incident.get("exposure", []))
            and all(type(x) is bool for x in exposure), "missing exposure observations")
    messages = journal_messages(data["journals"], boot_id(data["control"].get("boot_id")), boot_id(observed.get("boot_id")))
    expect = expectation_results(incident.get("expect", []), data["expect"], data["facts"])
    applies = incident["applies"]
    unit = "ssh.socket" if applies == "socket:ssh" else ""
    if applies.startswith("restart:"):
        unit = applies.removeprefix("restart:")
    sudo = "refused" if observed["sudo"] == "failed" else "works"
    if sudo == "works":
        require(type(observed.get("sudo_warning")) is bool, "missing sudo warning observation")
        if observed["sudo_warning"]:
            sudo = "warning"
    return oracle.Seen(phase="effect", sudo=sudo, ssh=observed["ssh"] == "connected", console=data["console"], admin=data["admin"],
                       network=data["network"], applied=data["applied"], failed=comparison["new_failed_units"],
                       unit=unit, expect=expect, exposure=exposure,
                       messages=messages, delayed=data["delayed"], causal=data["causal"], runs=data["runs"])


def assess(incident, data):
    try:
        outcome, reasons = oracle.classify(observation(incident, data))
        result = {"phase": "effect", "outcome": outcome, "reasons": reasons}
        if incident["applies"] == "update-grub":
            for key in ("grub_before", "grub_after"):
                require(isinstance(data.get(key), str) and re.fullmatch("[a-f0-9]{64}", data[key]),
                        "missing grub.cfg fingerprint")
            result["grub_cfg_changed"] = data["grub_before"] != data["grub_after"]
        return result
    except (KeyError, ValueError) as err:
        return {"phase": "effect", "outcome": oracle.INCONCLUSIVE, "reasons": [str(err)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("incident", type=Path)
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()
    try:
        result = assess(incidents.load(str(args.incident)), json.loads(args.transcript.read_text()))
    except (OSError, ValueError) as err:
        parser.exit(2, f"effect evidence: {err}\n")
    print(json.dumps(result))
    return 2 if result["outcome"] == oracle.INCONCLUSIVE else 0


if __name__ == "__main__":
    sys.exit(main())
