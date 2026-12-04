"""Run M6's seeded config checks in one process on a copied guest corpus."""
import argparse
from collections import Counter
import grp
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys
import tempfile

import factory
import scside


def execute(argv, budget):
    try:
        result = subprocess.run(argv, capture_output=True, timeout=budget)
    except subprocess.TimeoutExpired:
        return dict(rc=None, out="", err="checker exceeded the wall-clock budget")
    return dict(rc=result.returncode, out=result.stdout.decode("utf-8", "surrogateescape"),
                err=result.stderr.decode("utf-8", "surrogateescape"))


def checked_output(path, record):
    """Verify the CLI contract. Preserve findings emitted before a documented partial exit."""
    rc = record["rc"]
    if rc is None:
        raise ValueError("timeout")
    if re.search(r"^(?:panic:|fatal error:|runtime: out of memory)", record["err"], re.M):
        raise ValueError("checker panic")
    lines = record["out"].splitlines()
    header = lines[0].split("\t") if lines else []
    if len(header) != 4 or header[:2] != ["file", path] or header[3] != "-":
        raise ValueError(f"missing TSV file record (exit {rc})")
    notes = [line.split("\t", 2)[2] for line in lines[1:] if line.startswith(f"note\t{path}\t")]
    state = header[2]
    if state == "checked":
        scside.check_rows(path, record)
        return "checked", notes, record
    if state not in ("unchecked", "incomplete") or not any(notes):
        raise ValueError(f"unexplained file state {state} (exit {rc})")
    findings = [line.split("\t") for line in lines[1:] if line.startswith("finding\t")]
    severe = any(len(fields) == 7 and fields[2] in ("error", "blocker") for fields in findings)
    explanation = "not checked" if state == "unchecked" else "not fully checked"
    if rc == 1 and record["err"].strip() != f"sc: 1 file {explanation} (see the notes)":
        raise ValueError("exit 1 lacks the documented diagnostic")
    if rc != (2 if severe else 1):
        raise ValueError(f"unexpected exit {rc} for {state}")
    # check_delta operates on complete records. Validate the same TSV fields for
    # partial checks and use their positive findings without inferring a clean result.
    comparable = dict(record, rc=2 if severe else 0, out="\n".join([f"file\t{path}\tchecked\t-", *lines[1:]]))
    scside.check_rows(path, comparable)
    return "partial", notes, comparable


def compare(path, before, after):
    try:
        status, notes, current = checked_output(path, after)
    except ValueError as exc:
        return dict(status="failure", reason=str(exc), added=[], notes=[])
    try:
        baseline, _, previous = checked_output(path, before)
        if baseline != "checked":
            raise ValueError("incomplete stock check")
    except ValueError as exc:
        return dict(status="baseline-unavailable", reason=str(exc), added=[], notes=notes)
    return dict(status=status, notes=notes, added=scside.check_delta(path, previous, current))


def summarize(rows, seed, sample_size):
    counts = Counter(row["status"] for row in rows)
    neutral = [row for row in rows if row["kind"] == "neutral"]
    false_alarms = [row["id"] for row in neutral
                    if any(f["severity"] in ("error", "blocker") for f in row["added"])]
    neutral_pass = None
    if false_alarms:
        neutral_pass = False
    elif neutral and all(row["status"] == "checked" for row in neutral):
        neutral_pass = True
    robust = None
    if counts["failure"]:
        robust = False
    elif rows and counts["checked"] + counts["partial"] == len(rows):
        robust = True
    silent = [row["id"] for row in rows if row["kind"] == "changed" and row["status"] == "checked"
              and not row["added"] and not row["notes"]]
    rank = ("warning", "error", "blocker")
    severities = Counter(max((f["severity"] for f in row["added"]), key=rank.index)
                         for row in neutral if row["added"])
    return dict(total=len(rows), neutral_added_severity=dict(severities),
                by_kind=dict(Counter(row["kind"] for row in rows)), by_status=dict(counts),
                neutral_false_alarm_pass=neutral_pass, neutral_error_or_blocker=false_alarms,
                robustness_pass=robust, silent_changed_count=len(silent),
                silent_changed_sample=factory.sample(silent, seed, sample_size))


def owner_ids(owner):
    user, group = owner.split(":")
    return pwd.getpwnam(user).pw_uid, grp.getgrnam(group).gr_gid


def verify_disk_stock(path, stock):
    target = Path(path)
    if path != "/etc/sudoers" and target.parent != Path("/etc/sudoers.d"):
        raise ValueError(f"unexpected metadata target {path}")
    info = target.lstat()
    if (not stat.S_ISREG(info.st_mode) or target.resolve() != target or stat.S_IMODE(info.st_mode) != stock.mode
            or (info.st_uid, info.st_gid) != owner_ids(stock.owner) or target.read_bytes() != stock.data):
        raise ValueError(f"guest policy differs from copied stock for {path}")


def disk_check(sc, path, stock, candidate, mode, owner, budget):
    """Bind a throwaway inode at its graph path in the checker child's mount namespace."""
    verify_disk_stock(path, stock)
    candidate.write_bytes(stock.data)
    try:
        os.chown(candidate, *owner_ids(owner))
        candidate.chmod(mode)
        # The parent guest and its sudo users keep their original mount and inode.
        return execute(["unshare", "--mount", "--propagation", "private", "--", "sh", "-ec",
                        'mount --bind "$1" "$2" || exit 125\nexec "$3" check --tsv "$2"',
                        "check-metadata", str(candidate), path, sc], budget)
    finally:
        candidate.unlink()


def identity(mutant):
    row = dict(id=mutant.id, kind=mutant.kind, path=mutant.path, op=mutant.op, mode=mutant.mode, owner=mutant.owner)
    if mutant.content is not None:
        row["sha256"] = hashlib.sha256(mutant.content).hexdigest()
    return row


def collect(sc, stocks, mutants, budget, metadata):
    baselines = {}
    rows = []
    with tempfile.TemporaryDirectory(prefix="sc-mutants-") as scratch:
        candidate = Path(scratch) / "candidate"
        for mutant in mutants:
            path = mutant.path
            stock = stocks[path]
            row = identity(mutant)
            rows.append(row)
            live = mutant.kind in ("mode", "owner")
            if live and not metadata:
                row.update(status="pending", notes=[], added=[])
                continue
            surface = "disk" if live else "content"
            bases = baselines.setdefault(path, {})
            argv = [sc, "check", "--tsv", "--as", path, str(candidate)]
            if surface not in bases:
                if live:
                    bases[surface] = disk_check(sc, path, stock, candidate, stock.mode, stock.owner, budget)
                else:
                    candidate.write_bytes(stock.data)
                    bases[surface] = execute(argv, budget)
            if live:
                after = disk_check(sc, path, stock, candidate, mutant.mode if mutant.mode is not None else stock.mode,
                                   mutant.owner or stock.owner, budget)
            else:
                candidate.write_bytes(mutant.content)
                after = execute(argv, budget)
            if live and not after["out"] and after["rc"] in (1, 125) and (
                    after["rc"] == 125 or after["err"].startswith("unshare:")):
                raise ValueError(f"could not establish metadata namespace for {path}")
            row.update(measurement=after, **compare(path, bases[surface], after))
    return baselines, rows


def graph_stock(root, checks, meta=None):
    """Read only graph-matched regular files. Leave symlinks and unrelated files alone."""
    files = {}
    meta = meta or {}
    for _, pattern in checks:
        if not pattern.startswith("/") or ".." in Path(pattern).parts:
            raise ValueError(f"invalid graph path {pattern}")
        for source in root.glob(pattern.lstrip("/")):
            path = "/" + str(source.relative_to(root))
            if path in files or source.resolve() != source or not source.is_file():
                continue
            info = source.stat()
            if info.st_size > 8 * 1024 * 1024:
                raise ValueError(f"stock file exceeds the checker input limit: {path}")
            spec = meta.get(path, {})
            data = source.read_bytes()
            if "sha256" in spec and hashlib.sha256(data).hexdigest() != spec["sha256"]:
                raise ValueError(f"stock checksum differs from metadata for {path}")
            if "mode" in spec:
                mode = int(spec["mode"], 8)
            else:
                mode = stat.S_IMODE(info.st_mode)
            owner = spec.get("owner")
            if owner is None:
                owner = f"{pwd.getpwuid(info.st_uid).pw_name}:{grp.getgrgid(info.st_gid).gr_name}"
            files[path] = factory.Stock(data, mode, owner)
    return files


def verify_corpus(stocks, actual):
    if stocks.keys() != actual.keys():
        raise ValueError("copied stock inventory differs from the guest graph")
    for path in stocks:
        if stocks[path] != actual[path]:
            raise ValueError(f"copied content, mode or owner differs from the guest for {path}")


def stock_manifest(stocks):
    return {p: dict(sha256=hashlib.sha256(s.data).hexdigest(), mode=s.mode, owner=s.owner)
            for p, s in stocks.items()}


def replay(report, stocks, graph):
    if (report["graph_sha256"] != hashlib.sha256(graph).hexdigest() or report["stock"] != stock_manifest(stocks)
            or type(report["metadata_requested"]) is not bool or report["python"] != sys.version.split()[0]):
        raise ValueError("graph, stock, runtime or run metadata differs")
    checks = factory.graph_checks(graph.decode())
    mutants = factory.generate(stocks, checks, report["seed"], report["per_file"])
    if not mutants or len(mutants) != len(report["results"]):
        raise ValueError("incomplete mutant inventory")
    used = set()
    for mutant, row in zip(mutants, report["results"]):
        expected = identity(mutant)
        if mutant.kind in ("mode", "owner") and not report["metadata_requested"]:
            expected.update(status="pending", added=[], notes=[])
        else:
            surface = "disk" if mutant.content is None else "content"
            used.add((mutant.path, surface))
            before = report["baselines"][mutant.path][surface]
            expected.update(measurement=row["measurement"], **compare(mutant.path, before, row["measurement"]))
        if expected != row:
            raise ValueError(f"mutant identity or recorded assessment differs for {mutant.id}")
    if used != {(p, s) for p, samples in report["baselines"].items() for s in samples}:
        raise ValueError("unexpected baseline in run")
    if report["summary"] != summarize(report["results"], report["seed"], report["sample_size"]):
        raise ValueError("summary disagrees with measured cases")


def write_run(out, report):
    # Publish one complete private run. A failed or simultaneous attempt cannot
    # replace an earlier result or leave a directory that looks finished.
    with tempfile.TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir(mode=0o700)
        with (stage / "mutants.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=1, sort_keys=True)
            stream.write("\n")
        stage.rename(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path, help="directory containing copied installed-server guest files")
    parser.add_argument("out", type=Path, help="new private run directory")
    parser.add_argument("--replay", action="store_true", help="verify an existing run against its stock and graph")
    parser.add_argument("--sc", type=Path, help="SmartConfig executable to measure")
    parser.add_argument("--graph", type=Path, default=Path(__file__).resolve().parents[1] / "internal/check/default.graph")
    parser.add_argument("--modes", type=Path, help="guest mode and owner map, or eval/guest.json")
    parser.add_argument("--seed")
    parser.add_argument("--per-file", type=int, default=40)
    parser.add_argument("--sample", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=60, help="wall-clock seconds per sc invocation")
    parser.add_argument("--metadata", action="store_true", help="run on-disk sudoers checks inside the disposable guest")
    args = parser.parse_args(argv)
    try:
        if args.per_file < 1 or args.timeout < 1 or args.sample < 0:
            raise ValueError("per-file and timeout must be positive and sample must be nonnegative")
        root, out = args.stock.resolve(), args.out.resolve()
        live_root = root == Path("/")
        if live_root and not args.metadata:
            raise ValueError("reading live stock requires an explicit guest --metadata run")
        if not root.is_dir() or (not live_root and (root == out or root in out.parents)):
            raise ValueError("use a stock directory and keep output outside that copy")
        if live_root and args.modes:
            raise ValueError("live guest stock supplies its own mode and owner")
        if args.metadata and os.geteuid() != 0:
            raise ValueError("metadata checks require root on the disposable guest")
        graph = args.graph.read_bytes()
        checks = factory.graph_checks(graph.decode())
        meta = json.loads(args.modes.read_bytes()) if args.modes else {}
        meta = meta.get("paths", meta)
        stocks = graph_stock(root, checks, meta)
        if not live_root:
            for path in stocks:
                spec = meta.get(path, {})
                if factory.checker_for(checks, path) == "sudoers" and ("mode" not in spec or not spec.get("owner")):
                    raise ValueError(f"missing sudoers stock metadata for {path}")
            if args.metadata and not args.replay:
                verify_corpus(stocks, graph_stock(Path("/"), checks))
        if args.replay:
            run = json.loads((out / "mutants.json").read_bytes())
            if args.sc and run["checker_sha256"] != hashlib.sha256(args.sc.read_bytes()).hexdigest():
                raise ValueError("checker binary differs from run")
            replay(run, stocks, graph)
        else:
            if not args.sc or not args.seed:
                raise ValueError("supply --sc and --seed to record a run")
            if out.exists():
                raise ValueError("output already exists")
            sc = args.sc.resolve(strict=True)
            mutants = factory.generate(stocks, checks, args.seed, args.per_file)
            if not mutants:
                raise ValueError("stock copy has no generated cases")
            run = dict(seed=args.seed, python=sys.version.split()[0], per_file=args.per_file, sample_size=args.sample,
                       timeout_seconds=args.timeout, metadata_requested=args.metadata,
                       checker_sha256=hashlib.sha256(sc.read_bytes()).hexdigest(),
                       graph_sha256=hashlib.sha256(graph).hexdigest(), stock=stock_manifest(stocks))
            bases, rows = collect(str(sc), stocks, mutants, args.timeout, args.metadata)
            run.update(baselines=bases, results=rows, summary=summarize(rows, args.seed, args.sample))
            write_run(out, run)
        print(json.dumps(run["summary"], sort_keys=True))
        if run["summary"]["robustness_pass"] is False or run["summary"]["neutral_false_alarm_pass"] is False:
            return 1
        return 0 if run["summary"]["robustness_pass"] and run["summary"]["neutral_false_alarm_pass"] else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"mutant run: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
