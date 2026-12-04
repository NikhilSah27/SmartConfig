"""Check the two privileged restore outcomes for the frozen private PAM fixture."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import tempfile
import zipfile

import eval_candidate
import eval_candidate_guest as observer
import eval_truth
import health
import incidents
import vm

SC = observer.SC
GUARD = Path("/home/owner/.sc-dependency-observation/policy/sc-dependency-check")
CASE = "incidents/pam/pam-sshd-module-missing.json"
require = eval_candidate.require


def verify_row(row, path, guarded, stock_hash, changed_hash):
    uid = 1000 if guarded else 0
    stock = dict(sha256=stock_hash, uid=uid, gid=uid, mode=0o600)
    changed = dict(sha256=changed_hash, uid=1000, gid=1000, mode=0o600 if guarded else 0o640)
    require(stock_hash != changed_hash and row["path"] == str(path) and row["stock"] == stock
            and row["changed"] == changed, "fixture setup differs")
    snap = row["snapshot"]
    ident = snap["out"].strip()
    require(re.fullmatch("[0-9a-f]{6}", ident) and snap == dict(argv=[SC, "snapshot", "-q", str(path)],
            rc=0, out=ident+"\n", err=""), "incorrect stock snapshot")
    result = row["restore"].copy()
    require(result.pop("argv") == [SC, "restore", ident], "incorrect restore command")
    if guarded:
        require(row["parents"].get("/home/owner") == 1000 and row["after"] == changed,
                "refusal did not preserve the user-owned fixture")
        observer.verify_ownership_refusal(path, ident, dict(parents=row["parents"], result=result, path=str(path)))
    else:
        receipt = f"restored {path} from {ident} (mode 0600 root:root), previous state saved as "
        require(row["parents"] == {} and row["after"] == stock and result["rc"] == 0 and result["err"] == ""
                and re.fullmatch(re.escape(receipt) + "[0-9a-f]{6}\n", result["out"]), "incomplete stock recovery")


def measure(path, guarded, stock, changed):
    def sc(*args):
        argv = [SC, *args]
        return dict(argv=argv, **observer.command(argv, codes=(0, 1, 2)))

    uid = 1000 if guarded else 0
    path.parent.mkdir(mode=0o700, parents=True)
    with path.open("xb") as f:
        f.write(stock)
        os.fchown(f.fileno(), uid, uid)
        os.fchmod(f.fileno(), 0o600)
    row = dict(path=str(path), parents=observer.nonroot_parents(path), stock=observer.state(path))
    row["snapshot"] = sc("snapshot", "-q", str(path))
    require(row["snapshot"]["rc"] == 0, "snapshot failed: "+row["snapshot"]["err"])
    path.write_bytes(changed)
    os.chown(path, 1000, 1000)
    path.chmod(0o600 if guarded else 0o640)
    row["changed"] = observer.state(path)
    row["restore"] = sc("restore", row["snapshot"]["out"].strip())
    row["after"] = observer.state(path)
    return row


def guest(base):
    require(os.geteuid() == 0 and Path("/proc/self/ns/mnt").readlink() != Path("/proc/1/ns/mnt").readlink(),
            "requires a private guest mount namespace")
    require(GUARD.parent.parent.parent.samefile(base/"owner"), "incorrect private home mount")
    require(not os.path.lexists(Path("/proc/1/root") / GUARD.relative_to("/")), "operational fixture exists")
    os.environ["SC_HOME"] = str(base/"store")
    observer.command([SC, "init"])
    with zipfile.ZipFile(base/"observer.pyz") as archive:
        stock, changed = (archive.read(name) for name in ("stock", "changed"))
    control = base/"root-policy"/GUARD.name
    print(json.dumps(dict(boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                          binary=vm.sha256_file(SC), guard=measure(GUARD, True, stock, changed),
                          recovery=measure(control, False, stock, changed))))


def verify(record, expected):
    require(record["candidate"] == expected, "candidate or frozen fixtures differ")
    stage = Path(record["stage"])
    require(re.fullmatch(r"/var/tmp/sc-pair-[0-9a-f]{24}", str(stage)), "invalid guest staging path")
    before, after, pair = record["before"], record["after"], record["pair"]
    require(eval_truth.healthy_control(before) and eval_truth.healthy_control(after)
            and before["boot_id"] == pair["boot"] == after["boot_id"] and before["run"] == after["run"],
            "missing healthy controls on the same guest boot")
    require(pair["binary"] == expected["binary"], "installed executable differs")
    for key, path, guarded in (("guard", GUARD, True), ("recovery", stage/"root-policy"/GUARD.name, False)):
        verify_row(pair[key], path, guarded, expected["stock"], expected["changed"])


def inputs(source, deb, work):
    def git(*args):
        return subprocess.check_output(["git", "-C", source, *args])

    head = git("rev-parse", "HEAD").decode().strip()
    spec = json.loads(git("show", "HEAD:eval/"+CASE))
    require(spec["id"] == "pam-sshd-module-missing" and spec["path"] == str(GUARD), "unexpected case definition")
    stock = git("show", "HEAD:eval/guest"+str(GUARD))
    changed = incidents.plan_change(spec["change"], stock, {}).content
    digest = observer.digest
    # package_info verifies the candidate checkout's built executable and embedded revision.
    package = eval_candidate.package_info(deb, work, head, source=source)
    return dict(head=head, package=package["sha256"], binary=package["binary"],
                labels=digest(git("show", "HEAD:eval/labels.json")), stock=digest(stock), changed=digest(changed)), stock, changed


def collect(state, password, dest, deb, archive, expected):
    stage = "/var/tmp/sc-pair-" + secrets.token_hex(12)

    def admin(cmd):
        result = vm.ssh(state["ssh_port"], state["key"], "sudo -k -S -p '' sh -ec "+shlex.quote(cmd),
                        180, input=password+"\n")
        require(result.ok, f"guest command exited {result.rc}: {result.err[-600:]}")
        return result.out

    admin(f"mkdir -m 0700 {stage} {stage}/owner {stage}/store && chown 1000:1000 {stage}/owner")
    for local, name in ((deb, "candidate.deb"), (archive, "observer.pyz")):
        upload = "/home/owner/." + Path(stage).name + "-" + name
        require(vm.scp_to(state["ssh_port"], state["key"], str(local), upload, 150).ok, "upload failed")
        admin(f"install -m 0600 {upload} {stage}/{name}; rm {upload}; "
              f"echo '{vm.sha256_file(local)}  {stage}/{name}' | sha256sum -c")
    install = admin(f"DEBIAN_FRONTEND=noninteractive dpkg -i {stage}/candidate.deb; "
                    f"echo '{expected['binary']}  {SC}' | sha256sum -c")
    (dest/"install.log").write_text(install)
    before = health.observe(state, password)
    require(eval_truth.healthy_control(before), "initial guest health check failed")
    raw = admin(f"systemd-run --quiet --wait --pipe --collect -p PrivateNetwork=yes "
                f"-p BindPaths={stage}/owner:/home/owner /usr/bin/python3 -I {stage}/observer.pyz {stage}")
    return dict(stage=stage, candidate=expected, before=before, pair=json.loads(raw), after=health.observe(state, password))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="built candidate checkout")
    parser.add_argument("--deb", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new evidence directory, or existing with --replay")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    dest = args.output
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        expected, stock, changed = inputs(args.source, args.deb, work)
        if not args.replay:
            dest.mkdir(mode=0o700)
            archive = work/"observer.pyz"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                for module in Path(__file__).resolve().parent.glob("*.py"):
                    if not module.name.startswith("test_"):
                        z.write(module, module.name)
                z.writestr("stock", stock)
                z.writestr("changed", changed)
                z.writestr("__main__.py", "import sys\nfrom restore_pair import guest, Path\nguest(Path(sys.argv[1]))\n")
            with eval_candidate.fresh_guest("uefi", vm.load_conf(), dest) as (state, password):
                record = collect(state, password, dest, args.deb, archive, expected)
                (dest/"capture.json").write_text(json.dumps(record, indent=2)+"\n")
        verify(json.loads((dest/"capture.json").read_text()), expected)
    print("PASS: case #50 ownership refusal and root-owned fixture recovery")


if __name__ == "__main__":
    main()
