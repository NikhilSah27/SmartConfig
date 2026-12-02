"""Review a recorded catalogue and preserve its evidence before publishing the Step 7 labels."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import boot_assess
import consumer_journal
import effect
import health
import incidents
import oracle
import vm

MINIMUMS = incidents.BREAKING_MINIMUMS
ARCHIVE_NAME = re.compile(r"eval-(\d{8}T\d{6}Z)-([0-9a-f]{24})")


def evidence_file(root, name):
    if not isinstance(name, str) or not name or any(p in ("", ".", "..") for p in name.split("/")):
        raise ValueError("expected a relative evidence filename")
    path = root / name
    if path.resolve() != path or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"missing, empty or linked evidence file: {name}")
    return path


def check_journals(data, evidence):
    for report in data["journals"]:
        include = re.compile(report["include_message"]) if report.get("include_message") else None
        manager_completion = report.get("manager_completion", False)
        if type(manager_completion) is not bool:
            raise ValueError("invalid journal coverage option")
        before_file = evidence(report.get("control_file", "control.jsonl"))
        after_file = evidence(report.get("observed_file", "observed.jsonl"))
        with before_file.open() as stream:
            before, before_times = consumer_journal.read_export(
                stream, report["control_boot"], report["unit"], include, manager_completion=manager_completion)
        with after_file.open() as stream:
            after, after_times = consumer_journal.read_export(
                stream, report["observed_boot"], report["unit"], include, manager_completion=manager_completion)
        diff = consumer_journal.compare(before, after)
        if diff["status"] != "compared" or diff["new"] != report["new"]:
            raise ValueError("consumer journal comparison disagrees with the cited records")
        if effect.boot_id(report["control_boot"]) == effect.boot_id(report["observed_boot"]):
            if not before_times or not after_times or before_times[1] >= after_times[0]:
                raise ValueError("same-boot journal windows overlap or lack timestamps")


def check_raw_console(record, path):
    raw = path.read_bytes()
    start, stop = record["console_bytes"]
    if stop - start != len(raw) or record["console"] != vm.plain_text(raw):
        raise ValueError("boot transcript disagrees with its raw serial recording")
    return hashlib.sha256(raw).digest()


def replay(inc, record, paths):
    """Independently derive the phase and outcome from the cited transcripts."""
    def one(name):
        matches = [p for p in paths if p.name == name]
        if len(matches) != 1:
            raise ValueError(f"expected one {name} in the cited evidence")
        return matches[0]

    observation = json.loads(one("effect.json").read_text())
    check_journals(observation, one)
    result = effect.assess(inc, observation)
    control = observation["control"]
    metadata = json.loads(one("control-boot.json").read_text())
    captured = metadata["health"]
    raw = one("control-boot.raw").read_bytes()
    if (metadata["firmware"] != "uefi" or metadata["serial_bytes"] != len(raw)
            or captured["run"] != control["run"] or effect.boot_id(captured["boot_id"]) != effect.boot_id(control["boot_id"])
            or captured.get("sudo_warning") is not False or health.compare(captured, control)["status"] != "healthy"):
        raise ValueError("unchanged control does not match the healthy evaluation boot")
    control_evidence = dict(console=vm.plain_text(raw), retry=metadata.get("retry"), boot_id=captured["boot_id"],
                            journal=metadata.get("journal", {"status": "unavailable"}))
    endpoint, _ = boot_assess.observed_end(control_evidence, "", False)
    if endpoint != "up":
        raise ValueError("unchanged control boot failed")
    results = [result]
    earlier_boots = set()
    if not inc.get("harmless"):
        boot = json.loads(one("boot.json").read_text())
        if any(trial["mode"] != "uefi" for trial in boot["trials"]):
            raise ValueError("catalogue boot used a different firmware")
        boot_result = boot_assess.recorded(inc, boot)
        blocking_boot = boot_result["end"] in ("emergency", "no-boot")
        serial_digests = set()
        for trial in boot["trials"]:
            if trial["control"]["run"] == control["run"]:
                earlier_boots.add(effect.boot_id(trial["control"]["boot_id"]))
            if "measurements" in trial:
                check_journals(trial["measurements"], one)
            if blocking_boot or ("measurements" in trial and boot_assess.reads_grub_config_at_boot(inc, trial)):
                for side, default in (("control", "control-boot.raw"), ("attempt", "observed-boot.raw")):
                    recording = trial[side]
                    digest = check_raw_console(recording, one(recording.get("serial_file", default)))
                    if digest in serial_digests:
                        raise ValueError("reused raw serial capture across boots")
                    serial_digests.add(digest)
        results.append(boot_result)
    if any(r["outcome"] not in oracle.RANK for r in results):
        raise ValueError("a required phase replayed as inconclusive")
    worst = min(results, key=lambda r: oracle.RANK[r["outcome"]])
    if (worst["outcome"], worst["phase"], worst["reasons"]) != (record["outcome"], record["when"], record["reasons"]):
        raise ValueError("recorded label disagrees with the replay")
    recovery = json.loads(one("recovery.json").read_text())
    if effect.boot_id(recovery["health"].get("boot_id")) in earlier_boots:
        raise ValueError("repair evidence belongs to a pre-reboot control")
    if (recovery["status"] != "healthy" or recovery["health"].get("sudo_warning") is not False
            or health.compare(control, recovery["health"])["status"] != "healthy"):
        raise ValueError("repair health check failed")


def review(labels, catalogue, image, revision, root):
    root = root.resolve()
    if not isinstance(labels, dict) or not isinstance(labels.get("labels"), dict):
        raise ValueError("expected a labels object")
    records = labels["labels"]
    issues = {}
    valid = {}
    for key, rec in records.items():
        if (not isinstance(rec, dict) or not isinstance(rec.get("hash"), str)
                or not isinstance(rec.get("outcome"), str) or not isinstance(rec.get("reasons"), list)
                or not all(isinstance(s, str) for s in rec["reasons"])):
            issues[key] = "malformed label"
        else:
            valid[key] = rec
    stale = oracle.stale(dict(labels, labels=valid), catalogue, image, revision)
    issues = stale | issues
    counts = {name: dict(breaking=0, harmless=0, required_breaking=need) for name, need in MINIMUMS.items()}
    usable = 0
    for inc in catalogue:
        key = inc["id"]
        if key in issues:
            continue
        rec = records[key]
        outcome = rec["outcome"]
        harmless = inc.get("harmless", False)
        try:
            if outcome not in oracle.SEVERITY or rec.get("severity") != oracle.SEVERITY[outcome]:
                raise ValueError("outcome and severity disagree")
            if rec.get("when") not in ("effect", "boot") or (harmless and rec["when"] != "effect"):
                raise ValueError("invalid observation phase")
            if harmless and outcome != "same":
                raise ValueError("harmless control did not measure same")
            refs = rec.get("evidence")
            if not isinstance(refs, list) or not refs:
                raise ValueError("no evidence cited")
            replay(inc, rec, [evidence_file(root, ref) for ref in refs])
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, re.error) as exc:
            issues[key] = str(exc)
            continue
        usable += 1
        count = counts.get(inc["consumer"])
        if count is not None:
            if harmless:
                count["harmless"] += 1
            elif outcome != "same":
                count["breaking"] += 1
    deficits = sorted(k for k, v in counts.items() if not v["harmless"] or v["breaking"] < v["required_breaking"])
    return dict(catalogue=len(catalogue), usable=usable, issues=issues, consumers=counts, below_minimum=deficits,
                ready=not issues and not deficits and usable == len(catalogue))


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def archive_digest(labels, digests):
    payload = dict(labels)
    payload.pop("evidence_archive", None)
    key = hashlib.sha256(json.dumps([payload, digests], sort_keys=True).encode()).hexdigest()
    return key[:24]


def verify_archive(archive, frozen):
    if archive.is_symlink() or not archive.is_dir():
        raise ValueError("invalid evidence archive")
    root = archive.resolve()
    if oracle.read_labels(evidence_file(root, "labels.json")) != frozen:
        raise ValueError("archive and published labels differ")
    digests = json.loads(evidence_file(root, "evidence-sha256.json").read_text())
    names = {n for rec in frozen["labels"].values() for n in rec["evidence"]}
    if (not isinstance(digests, dict) or names != digests.keys()
            or archive_digest(frozen, digests) != archive.name.rsplit("-", 1)[-1]
            or any(checksum(evidence_file(root, n)) != digest for n, digest in digests.items())):
        raise ValueError("archive checksum mismatch")
    return root


def source_root(source, labels, signoff):
    root = source.resolve().parent
    if isinstance(labels, dict) and "evidence_archive" in labels:
        name = labels["evidence_archive"]
        if not isinstance(name, str) or not ARCHIVE_NAME.fullmatch(name):
            raise ValueError("invalid evidence archive name")
        root = verify_archive(signoff / name, labels)
    return root


def review_source(source, catalogue, image, revision, signoff):
    labels = oracle.read_labels(source)
    return review(labels, catalogue, image, revision, source_root(source, labels, signoff))


def freeze(source, catalogue, image, revision, signoff, dest):
    labels = oracle.read_labels(source)
    root = source_root(source, labels, signoff)
    report = review(labels, catalogue, image, revision, root)
    if not report["ready"]:
        raise ValueError(f"catalogue incomplete: {report['usable']}/{report['catalogue']} usable, "
                         f"{len(report['below_minimum'])} consumers below minimum; run eval-review for details")
    names = sorted({name for rec in labels["labels"].values() for name in rec["evidence"]})
    reserved = {"labels.json", "evidence-sha256.json"}
    if any(n.split("/")[0] in reserved or evidence_file(root, n) == source.resolve() for n in names):
        raise ValueError("evidence filename conflicts with the archive metadata or candidate labels")
    digests = {n: checksum(evidence_file(root, n)) for n in names}
    # The archive name binds the reviewed labels and every cited byte. A retry
    # reuses an identical archive, including after an interrupted publication.
    if "evidence_archive" in labels:
        archive = signoff / labels["evidence_archive"]
    else:
        # Use the evidence date so publishing identical input tomorrow is a retry.
        recorded_at = max(evidence_file(root, n).stat().st_mtime for n in names)
        stamp = datetime.fromtimestamp(recorded_at, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive = signoff / f"eval-{stamp}-{archive_digest(labels, digests)}"
    frozen = dict(labels, evidence_archive=archive.name)
    signoff.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=signoff) as tmp:
        stage = Path(tmp) / "archive"
        stage.mkdir(mode=0o700)
        for name in names:
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with evidence_file(root, name).open("rb") as src, target.open("xb") as copied:
                shutil.copyfileobj(src, copied)
                copied.flush()
                os.fsync(copied.fileno())
            if checksum(target) != digests[name]:
                raise ValueError(f"evidence changed while copying: {name}")
        if not review(labels, catalogue, image, revision, stage)["ready"]:
            raise ValueError("archived evidence does not support the candidate labels")
        oracle.write_labels(stage / "labels.json", frozen)
        oracle.write_labels(stage / "evidence-sha256.json", digests)
        for directory, _, _ in os.walk(stage, topdown=False):
            vm._fsync_dir(directory)
        if not archive.exists():
            try:
                stage.rename(archive)
            except OSError:
                if not archive.is_dir():
                    raise
        verify_archive(archive, frozen)
        vm._fsync_dir(signoff)
        oracle.write_labels(dest, frozen)
        vm._fsync_dir(dest.parent)
    return archive


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("review", "freeze"))
    parser.add_argument("source", type=Path)
    parser.add_argument("--eval-dir", type=Path, default=Path(vm.REPO) / "eval")
    parser.add_argument("--signoff", type=Path, default=Path.home() / "smartconfig-work" / "signoff")
    args = parser.parse_args(argv)
    try:
        conf = vm.load_conf()
        catalogue = incidents.load_all(str(args.eval_dir))
        image, revision = conf["IMAGE_SHA256"], conf["PROVISION_REV"]
        if args.action == "freeze":
            archive = freeze(args.source, catalogue, image, revision, args.signoff, args.eval_dir / "labels.json")
            print(f"Frozen {len(catalogue)} labels. Evidence in {archive}")
            return 0
        if args.source.resolve() == (args.eval_dir / "labels.json").resolve() and not args.source.exists():
            result = review(oracle.new_labels(image, revision), catalogue, image, revision, args.eval_dir)
        else:
            result = review_source(args.source, catalogue, image, revision, args.signoff)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["ready"] else 2
    except (OSError, ValueError, KeyError, TypeError, AttributeError, vm.LabError) as exc:
        parser.exit(2, f"label {args.action}: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
