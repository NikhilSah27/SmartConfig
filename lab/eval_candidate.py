"""Measure supported catalogue cases on a fresh guest with the candidate .deb installed."""
import argparse
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import eval_candidate_guest as observer
from eval_truth import healthy_control
import health
import incidents
import oracle
import score
import scside
import vm


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def write(path, data):
    tmp=path.with_name(path.name+".tmp")
    tmp.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    tmp.replace(path)


def verify_identity(record, challenge, binary, before, after, *, allow_failed_units=False):
    require(record["challenge"]==challenge and record["checker_sha256"]==binary
            and record["boot_id"]==before["boot_id"]==after["boot_id"],"challenge, candidate or boot mismatch")
    require(healthy_control(before) and after.get("run") == before["run"]
            and after.get("ssh") == "connected" and after.get("sudo") == "ok"
            and after.get("sudo_warning") is False and health.complete_units(after),
            "missing complete guest health controls")
    failures = after["failed_units"]
    require(not failures or allow_failed_units, "guest has failed units")
    return not failures


def added(path,before,after):
    # Reconstruct the TSV using opaque comparable identities stored by the
    # guest. check_delta performs the same multiset subtraction as Step 8.
    def tsv(measurement):
        require(measurement["state"] in ("checked","no-checker"),"incomplete checker observation")
        found=measurement["rows"]
        require(measurement["state"]=="checked" or not found,"finding without checker")
        lines=[f"file\t{path}\tchecked\t-"]
        for f in found:
            require(re.fullmatch("[0-9a-f]{128}",f["identity"]),"invalid private finding identity")
            lines.append(f"finding\t{f['rule']}\t{f['severity']}\t{path}\t{f['line'] or '-'}\t{f['identity']}\t-")
        return dict(rc=2 if any(f["severity"] in ("error","blocker") for f in found) else 0,out="\n".join(lines))
    return scside.check_delta(path,tsv(before),tsv(after))


def verify_result(inc,record,challenge,binary,before,after,plan):
    healthy = verify_identity(record, challenge, binary, before, after,
                              allow_failed_units="restore_refusal" not in record)
    require(record["id"]==inc["id"] and record["incident_hash"]==incidents.content_hash(inc)
            and record["unit"]=="sc-eval-"+challenge+".service", "incident or unit mismatch")
    require(record["stock"]!=record["candidate"] and record["live_before"]==record["live_after"]
            and record["free_bytes"]>=256*1024**2 and record["watcher_pid"]>1, "missing recovery or watcher evidence")
    require(all(re.fullmatch("[0-9a-f]{6}",record[k]) for k in ("stock_id","auto_id"))
            and record["stock_id"]!=record["auto_id"],"missing distinct store versions")
    require(record["live_before"]==plan["live"] and all(record[k]==plan[k] for k in ("stock","candidate","changed_lines")),
            "private mutation differs from independent stock and catalogue plan")
    observed=scside.watcher_findings(inc["path"],record["auto_id"],record["journal"],event=record["watcher_event"])
    require(observed==record["watcher_added"],"watcher journal differs from findings")
    kind=incidents.change_kind(inc["change"])
    if kind=="mode":
        require(record["candidate"]==record["stock"]|{"mode":int(inc["change"][0]["mode"],8)}
                and record["edit"] is None, "metadata case has incorrect candidate or editor result")
    else:
        require(record["stock"]==record["live_before"] and record["stock"]["sha256"]!=record["candidate"]["sha256"]
                and record["edit"]["decision"] in ("refused","saved"), "invalid content edit")
    event="changed" if kind=="content" else f"mode {record['stock']['mode']:04o}->{record['candidate']['mode']:04o}"
    if "restore_refusal" in record:
        guard = record["restore_refusal"]
        observer.verify_ownership_refusal(Path(inc["path"]), record["stock_id"], guard)
        require(guard["parents"] == plan.get("nonroot_parents") and record["restored"] == record["candidate"]
                and record["restore_asked"] is False and record["restore_receipt"] is None,
                "uncorroborated final restore refusal")
        restoration = dict(outcome="refused", asked=False)
    else:
        require(record["restored"] == record["stock"]
                and record["restore_receipt"] == f"restored {inc['path']} from {record['stock_id']}",
                "incorrect stock restore receipt or state")
        restoration = dict(asked=record["restore_asked"], healthy=healthy)
    require(record["watcher_event"]==event and type(record["restore_asked"]) is bool,"incorrect watcher event or restore decision")
    if record["edit"] is not None:
        for f in record["edit"]["added"]:
            n=f["line"]
            require(scside.finding(f["rule"],f["severity"],str(n) if n is not None else None)==f,
                    "invalid editor observation")
        require((record["edit"]["decision"]=="refused")==any(f["severity"] in ("error","blocker")
                for f in record["edit"]["added"]),"editor decision differs from added findings")
    surfaces=dict(check=dict(added=added(inc["path"],record["before"],record["after"])),
                  scd=dict(recorded=True,added=record["watcher_added"]),
                  restore=restoration)
    if record["edit"] is not None:
        surfaces["edit"]=record["edit"]
    require(set(surfaces)==set(incidents.surfaces(inc)),"applicable surface missing")
    return dict(id=inc["id"],changed_lines=record["changed_lines"],surfaces=surfaces)


def catalogue_verdict(scored):
    """Evaluate the catalogue portion of S3 using the measured surfaces."""
    alarms = scored["catalogue_false_alarm_pass"]
    restore = scored["restore"]
    if alarms is False or restore["healthy"] < restore["n"]:
        return "FAIL"
    if scored["unlabelled"] or scored["partial"] or alarms is None:
        return "PARTIAL"
    return "PASS"


def package_info(deb,work,head,source=None):
    current=Path(source or vm.REPO)/"bin/sc"
    require(current.is_file(),"make build and make deb for this candidate first")
    subprocess.run(["dpkg-deb","-x",deb,work/"package"],check=True,capture_output=True,timeout=90)
    pkg=work/"package"
    sha=vm.sha256_file(pkg/"usr/sbin/sc")
    require(sha==vm.sha256_file(current),"package executable differs from bin/sc")
    log=gzip.decompress((pkg/"usr/share/doc/smartconfig/changelog.gz").read_bytes()).decode()
    require(f"Built from {head[:12]}." in log,"package changelog differs from candidate revision")
    return dict(sha256=vm.sha256_file(deb),binary=sha)


def zip_observer(dest,permitted):
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("permitted.json",json.dumps(permitted))
        for p in Path(vm.LAB).glob("*.py"):
            if not p.name.startswith("test_"):
                archive.write(p,p.name)
        archive.writestr("__main__.py", "import eval_candidate_guest as g\n"
                         "try: g.main()\nexcept Exception as e:\n"
                         " import sys\n print(str(e) if type(e) is g.CaptureError else 'guest observation incomplete',file=sys.stderr)\n"
                         " sys.exit(2)\n")


@contextmanager
def fresh_guest(mode,conf,dest):
    password=secrets.token_urlsafe(32)
    with (dest/"guest.log").open("w") as log:
        child=subprocess.Popen([sys.executable,"-B",str(Path(vm.LAB)/"vm.py"),"up",mode,"--installed-server"],
                               stdin=subprocess.PIPE,stdout=log,stderr=log)
        try:
            child.stdin.write((password+"\n").encode())
            child.stdin.close()
            deadline=time.monotonic()+conf.int("BUDGET_KERNEL_LOGIN")
            while time.monotonic()<deadline:
                s=vm._read_up(vm.cache_dir())
                if s and s.get("pid")==child.pid and s.get("ready") and s.get("installed_server"):
                    yield s,password
                    return
                require(child.poll() is None,"guest exited before profile was ready")
                time.sleep(1)
            raise ValueError("guest startup timed out")
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=120)


def collect(state,password,deb,package,catalogue,selected,permitted,facts,dest,results=None):
    token=secrets.token_hex(16)
    remote="/var/tmp/sc-eval-"+token
    def admin(script,timeout=90):
        response=vm.ssh(state["ssh_port"],state["key"],"sudo -k -S -p '' sh -ec "+shlex.quote(script),
                        timeout,input=password+"\n")
        if not response.ok:
            # Never copy arbitrary command output into a report.
            msg=next((l for l in response.err.splitlines() if l.startswith("eval-observer: ") and
                      re.fullmatch(r"eval-observer: [A-Za-z0-9 ()_.-]{1,100}",l)),None)
            raise ValueError(msg or f"guest command failed (exit {response.rc})")
        return response.out
    def stage(p,name):
        upload="/home/owner/.sc-eval-"+token+"-"+name
        require(vm.scp_to(state["ssh_port"],state["key"],str(p),upload,120).ok,"guest upload failed")
        # Copy into a root-owned directory before checking or executing.
        admin(f"install -m 0600 {upload} {remote}/{name}; rm -f {upload}; "
              f"echo '{vm.sha256_file(p)}  {remote}/{name}' | sha256sum --check --status")
    if results is None:
        results = []
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        runner=work/"observer.pyz"
        zip_observer(runner,permitted)
        admin(f"test ! -e {remote} && mkdir -m 0700 {remote}")
        try:
            stage(deb,"candidate.deb")
            stage(runner,"observer.pyz")
            admin(f"echo '{package['sha256']}  {remote}/candidate.deb' | sha256sum --check --status; "
                  f"DEBIAN_FRONTEND=noninteractive dpkg -i {remote}/candidate.deb >/dev/null; "
                  f"echo '{package['binary']}  /usr/sbin/sc' | sha256sum --check --status; systemctl is-active --quiet scd",240)
            for inc in catalogue:
                if inc["id"] not in selected:
                    continue
                case=dest/inc["id"]
                case.mkdir()
                before=health.observe(state,password)
                verify_identity(dict(challenge=token,checker_sha256=package["binary"],boot_id=before["boot_id"]),
                                token,package["binary"],before,before)
                challenge=secrets.token_hex(16)
                req=dict(incident=inc,facts=facts,challenge=challenge,checker_sha256=package["binary"])
                write(work/"request.json",req)
                stage(work/"request.json","request.json")
                unit="sc-eval-"+challenge+".service"
                plan_cmd=f"/usr/bin/python3 -B {remote}/observer.pyz {remote}/request.json --plan"
                plan=json.loads(admin(plan_cmd))
                try:
                    out=admin(f"systemd-run --unit={unit} --quiet --wait --collect --pipe -p PrivateMounts=yes "
                              f"-p RuntimeMaxSec=240 /usr/bin/python3 -B {remote}/observer.pyz {remote}/request.json",270)
                    record=json.loads(out)
                except (ValueError,vm.LabError) as exc:
                    after=health.observe(state,password)
                    verify_identity(dict(challenge=challenge,checker_sha256=package["binary"],boot_id=before["boot_id"]),
                                    challenge,package["binary"],before,after)
                    require(plan==json.loads(admin(plan_cmd)),"live stock changed during failed capture")
                    write(case/"pending.json",dict(reason=str(exc),before=before,after=after,plan=plan))
                    continue
                after=health.observe(state,password)
                require(plan==json.loads(admin(plan_cmd)),"operational guest stock changed")
                row=verify_result(inc,record,challenge,package["binary"],before,after,plan)
                write(case/"observation.json",dict(observation=record,plan=plan,before=before,after=after))
                write(dest/"results.json", [*results, row])
                results.append(row)
                if row["surfaces"]["restore"].get("healthy") is False:
                    break
        finally:
            admin(f"rm -f {remote}/candidate.deb {remote}/observer.pyz {remote}/request.json; rmdir {remote}")
    return results


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--deb",type=Path,required=True)
    ap.add_argument("--signoff",type=Path,default=Path.home()/"smartconfig-work/signoff")
    ap.add_argument("--mode",choices=("bios","uefi"),default="uefi")
    ap.add_argument("--case",action="append",dest="cases",help="measure this supported catalogue ID (repeatable)")
    args=ap.parse_args(argv)
    head,_,dirty=vm.git_head()
    if dirty:
        ap.exit(2,"candidate evaluation needs a clean source revision\n")
    root=Path(vm.REPO)/"eval"
    args.signoff.mkdir(parents=True,exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix="eval-candidate-"+head[:12]+"-",dir=args.signoff))
    summary=dict(head=head,status="INCONCLUSIVE",mode=args.mode)
    results = []
    final_revision_verified = None
    try:
        catalogue=incidents.load_all(str(root))
        conf=vm.load_conf()
        labels=json.loads((root/"labels.json").read_bytes())
        require(not oracle.stale(labels,catalogue,conf["IMAGE_SHA256"],conf["PROVISION_REV"]),
                "unusable catalogue labels")
        guest=json.loads((root/"guest.json").read_bytes())
        permitted=observer.permitted(catalogue,guest["paths"])
        selected=set(args.cases or permitted)
        require(selected.issubset(permitted),"selected case requires an unsupported operation or path")
        summary.update(requested=sorted(selected),labels_sha256=vm.sha256_file(root/"labels.json"))
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            staged=work/"candidate.deb"
            shutil.copyfile(args.deb,staged)
            package=package_info(staged,work,head)
            summary["package"]=package
            try:
                with fresh_guest(args.mode,conf,dest) as (state,password):
                    collect(state,password,staged,package,catalogue,selected,permitted,guest["facts"],dest,results)
            finally:
                final_revision_verified = vm.git_head() == (head, head[:7], False)
        require(final_revision_verified,"candidate revision changed during capture")
        scored=score.score(catalogue,labels,results)
        write(dest/"results.json",results)
        write(dest/"score.json",scored)
        summary["status"] = catalogue_verdict(scored)
    except (OSError,ValueError,KeyError,TypeError,vm.LabError,subprocess.SubprocessError,KeyboardInterrupt) as exc:
        summary["reason"]=str(exc) or type(exc).__name__
    if "requested" in summary:
        measured = {row["id"] for row in results}
        if summary["status"] == "INCONCLUSIVE":
            summary["checkpointed"] = sorted(measured)
            summary["final_revision_verified"] = final_revision_verified
        catalogue_ids = {inc["id"] for inc in catalogue}
        summary.update(measured=len(measured), pending=sorted(catalogue_ids - measured),
                       unsupported=sorted(catalogue_ids - permitted.keys()),
                       requested_unmeasured=sorted(selected - measured),
                       requested_complete=selected == measured)
    write(dest/"summary.json",summary)
    print(f"{summary['status']} {dest/'summary.json'}")
    # Full sign-off cannot pass while any catalogue surface is pending.
    if summary["status"] == "PASS":
        return 0
    if summary["status"] == "PARTIAL" and args.cases and summary.get("requested_complete"):
        return 0
    return 2


if __name__=="__main__":
    sys.exit(main())
