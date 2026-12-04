"""Recompute the December 2026 M6 baseline from archived observations, offline."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import incidents
import mutant_run
import score
import vm


CASES = "eval-20261203T113105Z-step8-remaining-MnY9"
FACTORY = "eval-20261203T114725Z-step10-factory-0Jik"
DEFAULT_SIGNOFF = Path.home() / "smartconfig-work" / "signoff"


def read_pinned(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"baseline checksum mismatch for {path}")
    return json.loads(raw)


def replay_mutants(run):
    """Use the captured stock and mutant TSV, including the on-disk metadata checks."""
    for row in run["results"]:
        path = row["path"]
        surface = "disk" if row["kind"] in ("owner", "mode") else "content"
        delta = mutant_run.compare(path, run["baselines"][path][surface], row["measurement"])
        if any(row.get(key) != value for key, value in delta.items()):
            raise ValueError(f"mutant assessment differs for {row['id']}")
    summary = mutant_run.summarize(run["results"], run["seed"], run["sample_size"])
    if summary != run["summary"]:
        raise ValueError("mutant summary differs from the archived result")
    return summary


def exception_row(inc, label, row):
    levels = [score.highest(row["surfaces"][k]["added"]) if k in row["surfaces"] else "—"
              for k in score.FINDING_SURFACES]
    if all(level in (label["severity"], "—") for level in levels):
        return None
    ident = inc["id"]
    link = f"[`{ident}`](incidents/{inc['consumer']}/{ident}.json)"
    return (f"| {link} | {label['outcome']} at {label['when']} | {label['severity']} | "
            + " | ".join(levels) + " | " + inc["cause"].replace("|", r"\|") + " |")


def rescue_row(row):
    status = row["status"]
    if status == "PASS":
        if (not row["stock_version"] or row["restore_verified"] != row["stock_version"]
                or not row["stock_sha256"] or row["stock_sha256"] != row["recovered_sha256"]
                or not row["recovered_boot"] or row["control_boot"] == row["recovered_boot"]
                or row["system_running"] != "running" or row["failed_units"]):
            raise ValueError(f"unverified recovery for {row['id']}")
        detail = "Restored stock and verified a healthy reboot."
    elif status == "EXPECTED_FAILURE":
        detail = row["expected_failure"]
    elif status in ("FAIL", "INCONCLUSIVE"):
        detail = row["reason"]
    else:
        raise ValueError(f"unknown rescue status for {row['id']}")
    cases = ", ".join(f"`{name}`" for name in row["covers"])
    detail = " ".join(detail.splitlines()).replace("|", r"\|")
    return f"| {cases} | {status} | {detail} |"


def baseline(signoff):
    root = Path(vm.REPO) / "eval"
    catalogue = incidents.load_all(str(root))
    labels = read_pinned(root / "labels.json",
                         "6ec58e99a362ba83aebe5b92f7d6418582d5f10db44276dc5a2dfac097bcb5a4")
    results = read_pinned(signoff / CASES / "results.json",
                          "5872a527aa92743eb9e251e0f0cd04f8b2dd7d7a5e92191a8e58d339f38f273f")
    run = read_pinned(signoff / FACTORY / "factory/attempt-1/mutants.json",
                      "6f226c9da8b4e061d6c6db9fed2fa26551e51d47e64763fbffe8b0c5b80b4174")
    s = score.score(catalogue, labels, results)
    if s["unlabelled"] or s["partial"] or s["scored"] != len(results):
        raise ValueError("stale catalogue, missing labels or incomplete catalogue observations")
    archived_score = read_pinned(signoff / CASES / "score.json",
                                 "d7f233191d2cbab7f4b9428ef525bd5bc877dada20d7d4be0f14ba34c18f23a6")
    if s != archived_score:
        raise ValueError("recomputed catalogue score differs from the measured baseline")
    mutants = replay_mutants(run)
    by_id = {row["id"]: row for row in results}
    truth = labels["labels"]
    severity = Counter(label["severity"] for label in truth.values())
    edits = s["breaking_edits"]
    watcher = s["watcher"]
    restore = s["restore"]
    kinds = mutants["by_kind"]
    lines = [
        "# SmartConfig evaluation baseline · 3 December 2026", "",
        f"Of {s['scored']} catalogue cases, {s['scored'] - severity['none']} had a measured adverse effect "
        f"({severity['blocker']} blocker, {severity['error']} error, {severity['warning']} warning). "
        f"The editor refused **{edits['refused']} of {sum(edits.values())} applicable adverse edits**. "
        "One refusal came from the parent-directory write guard. "
        f"The watcher recorded **{watcher['recorded']} of {watcher['measured']}** applicable external changes.", "",
        f"The package added zero findings on the {s['harmless']} harmless catalogue controls "
        f"and {kinds['neutral']} neutral mutants. "
        f"All {mutants['total']:,} mutants completed their checks within the {run['timeout_seconds']}-second "
        "per-invocation budget, with no panic or unexpected exit.", "",
        f"Of {restore['n']} attempted restores, {restore['healthy']} wrote the stock version and left "
        f"the guest healthy. {len(restore['asked'])} required confirmation and were retried with `--force`. "
        "For `pam-sshd-module-missing`, restore refused the user-owned parent of the private fixture. "
        "The harness repaired it. The all-restores criterion remains open.", "",
        "These measurements cover the pre-triage package. The distinct-path rescue runs and the "
        "clean tag-candidate measurements require separate evidence. [Evaluation procedure](README.md).", "",
        "## Detection by surface", "",
        "Each catch-rate cell shows cases caught at or above the frozen severity, then cases with "
        "any added finding, over the eligible cases. The denominators vary with operation, "
        "change type and watcher scope.", "",
        "| Surface | Blocker | Error | Warning | Exact | Too high | Too low | Missed | Changed line named / caught |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for surface in score.FINDING_SURFACES:
        catch = s["catch"][surface]
        cells = [f"{catch[t]['at_or_above']}/{catch[t]['n']}, {catch[t]['any']}/{catch[t]['n']}"
                 for t in score.TRUTHS]
        agreement = s["agreement"][surface]
        cells.extend(str(agreement[k]) for k in ("right", "over", "under", "missed"))
        line = s["lines"][surface]
        lines.append(f"| {surface} | " + " | ".join(cells) + f" | {line['named']}/{line['caught']} |")
    lines += [
        "", "All applicable finding surfaces agreed on their highest added severity. "
        f"In addition to the {s['harmless']} deliberate controls, these suspected problems had the "
        "same measured outcome as stock and added zero findings on each applicable surface — "
        + ", ".join(f"`{k}`" for k in sorted(s["unexpected_same"])) + ".", "",
        "## Misses and severity differences", "",
        "Each row links to the incident. Its ID indexes the observation files in "
        "[the frozen labels](labels.json). “none” means no added finding on that surface. "
        "A dash marks an inapplicable surface. “effect” means after the consumer took up the change, "
        "and “boot” means after reboot.", "",
        "| Incident | Observed outcome | Truth | Edit | Watcher | Check | Cause |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for inc in sorted(catalogue, key=lambda i: i["id"]):
        row = exception_row(inc, truth[inc["id"]], by_id[inc["id"]])
        if row:
            lines.append(row)
    lines += [
        "", "## Mutant coverage", "",
        f"Seed `{run['seed']}` covered {len(run['stock'])} regular files in the guest graph. "
        f"The {mutants['total']:,} checks comprised {kinds['changed']} changed content inputs, "
        f"{kinds['neutral']} neutral inputs, {kinds['mode']} mode changes and {kinds['owner']} owner changes. "
        f"{mutants['silent_changed_count']} changed content inputs produced neither an added finding "
        "nor a note. Their service effects are unknown. The archive includes a seeded review of ten "
        "such inputs in `sample-review.md`.", "",
        "## Provenance", "",
        f"- Ubuntu 24.04, image SHA-256 `{s['guest']['image_sha256']}`, "
        f"provision revision `{s['guest']['provision_rev']}`, profile `{s['guest']['profile']}`.",
        "- Package `0.5.99+git138.20261202190818.ba5a665`, SHA-256 "
        "`14fc54506a20b169b2a596352e389793a6831c61598af99e37086f2140b1a5e4`. "
        f"Packaged executable SHA-256 `{run['checker_sha256']}`.",
        f"- Frozen truth archive `{labels['evidence_archive']}`.",
        f"- Catalogue measurements `{CASES}`. The archive includes the 85-case CSV, individual "
        "restore decisions and references to earlier batches.",
        f"- Mutant measurements `{FACTORY}`. The guest replay regenerated the inventory "
        "and the host replay recomputes findings from the archived checks.", "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signoff", type=Path, default=DEFAULT_SIGNOFF)
    args = parser.parse_args(argv)
    try:
        sys.stdout.write(baseline(args.signoff))
    except (ValueError, KeyError, OSError, vm.LabError) as exc:
        parser.exit(2, f"baseline replay: {exc}\n")


if __name__ == "__main__":
    main()
