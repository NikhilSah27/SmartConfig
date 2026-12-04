"""Observe candidate commands on private copies inside one installed-server guest."""
import difflib
import grp
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

import e2e
import incidents
import scside


SC = "/usr/sbin/sc"
CONTENT_PATHS = {
    "fstab": {"/etc/fstab"},
    "grub": {"/etc/default/grub", "/boot/grub/grub.cfg", "/etc/default/grub.d/50-cloudimg-settings.cfg"},
    "hosts": {"/etc/hosts"},
    "netplan": {"/etc/netplan/50-cloud-init.yaml"},
    "sshd": {"/etc/ssh/sshd_config"},
}

def supported(inc):
    if inc.get("id")=="accounts-shadow-world-readable":
        return (inc.get("path")=="/etc/smartconfig-shadow-marker" and inc.get("consumer")=="accounts"
                and inc.get("change")==[{"mode":"0644"}])
    return (inc.get("path") in CONTENT_PATHS.get(inc.get("consumer"),set())
            and incidents.change_kind(inc["change"])=="content")


def permitted(catalogue, stock):
    return {inc["id"]:incidents.content_hash(inc) for inc in catalogue
            if supported(inc) and stock.get(inc["path"],{}).get("type")=="file"}



class CaptureError(ValueError):
    """A fixed diagnostic safe to report outside the private guest view."""


def require(ok, reason):
    if not ok:
        raise CaptureError("eval-observer: "+reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_case(inc):
    require(supported(inc), "unsupported incident path")


def command(args, *, codes=(0,), env=None):
    r = subprocess.run(list(map(str, args)), stdin=subprocess.DEVNULL, capture_output=True, timeout=50, env=env)
    require(r.returncode in codes, f"unexpected {Path(args[0]).name} exit {r.returncode}")
    return dict(rc=r.returncode, out=r.stdout.decode("utf-8", "strict"), err=r.stderr.decode("utf-8", "strict"))


def state(path):
    if not path.exists() and not path.is_symlink():
        return None
    m = path.lstat()
    require(stat.S_ISREG(m.st_mode) and m.st_size <= 8*1024**2, "expected a regular fixture")
    return dict(sha256=digest(path.read_bytes()), mode=stat.S_IMODE(m.st_mode), uid=m.st_uid, gid=m.st_gid)


def nonroot_parents(path):
    """Measure ownership of the actual directory chain in this mount namespace."""
    owners = {}
    for parent in path.parents:
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode), "non-directory or symbolic parent")
        if info.st_uid != 0:
            owners[str(parent)] = info.st_uid
    return owners


def verify_ownership_refusal(path, ident, guard):
    owners = guard["parents"]
    require(guard["path"] == str(path) and isinstance(owners, dict) and owners,
            "missing restore parent")
    chain = [str(p) for p in reversed(path.parents) if p != Path("/")]
    require(owners.keys() <= set(chain) and all(type(uid) is int and uid > 0 for uid in owners.values())
            and re.fullmatch("[0-9a-f]{6}", ident),
            "invalid restore parent or version")
    # The store walks from the root towards the file, stopping at the first refusal.
    parent = next(p for p in chain if p in owners)
    uid = owners[parent]
    diagnostic = f"sc: refusing to restore into {parent} (owner uid {uid}, not root); see it with: sc cat {ident}\n"
    result = guard["result"]
    require(type(result["rc"]) is int and result == dict(rc=1, out="", err=diagnostic),
            "unverified restore ownership refusal")


def restore_version(sc, path, ident, stock, *, final_candidate=None):
    if final_candidate is not None:
        require(state(path) == final_candidate, "final restore candidate changed")
    r = sc("restore", ident, codes=(0, 1, 2) if final_candidate is not None else (0, 2))
    if r["rc"] == 1:
        guard = dict(path=str(path), parents=nonroot_parents(path), result=r)
        verify_ownership_refusal(path, ident, guard)
        require(final_candidate is not None and state(path) == final_candidate,
                "refused restore changed the candidate")
        return dict(restore_asked=False, restore_receipt=None, restore_refusal=guard)
    asked = r["rc"] == 2
    if asked:
        require(f"not restored: {path} is unchanged" in r["err"], "unexpected restore decision")
        r = sc("restore", "--force", ident)
    require(r["out"].startswith(f"restored {path} from {ident} ") and state(path) == stock,
            "restore verification failed")
    return dict(restore_asked=asked, restore_receipt=r["out"].split(" (", 1)[0].strip())


def fixture_plan(req):
    """Read the operational stock from outside the observer's private namespace."""
    inc=req["incident"]
    verify_case(inc)
    path=Path(inc["path"])
    live=state(path)
    if inc["id"]=="accounts-shadow-world-readable":
        require(live is None,"synthetic marker already exists")
        data=b"SmartConfig permission marker\n"
        stock=dict(sha256=digest(data),mode=0o640,uid=0,gid=grp.getgrnam("shadow").gr_gid)
    else:
        require(live is not None,"missing live stock")
        stock=live
        data=path.read_bytes()
        require(digest(data)==stock["sha256"],"stock changed during read")
    action=incidents.plan_change(inc["change"],data,req["facts"])
    body=action.content if action.kind=="content" else data
    candidate=stock | dict(sha256=digest(body),mode=action.mode if action.mode is not None else stock["mode"])
    delta=difflib.SequenceMatcher(None,data.splitlines(),body.splitlines(),autojunk=False)
    lines=[n for tag,_,_,i,j in delta.get_opcodes() if tag!="equal" for n in range(i+1,j+1)]
    return dict(live=live,stock=stock,candidate=candidate,changed_lines=lines,
                nonroot_parents=nonroot_parents(path))


def private_journal(path, auto, event, messages):
    prefix=r"T[0-9]+ "+re.escape(str(path))
    keep=[]
    for message in messages:
        if re.fullmatch(prefix+": "+re.escape(event)+r" \("+auto+r"\)",message):
            keep.append(message)
        match=re.fullmatch("("+prefix+r": check: (?:warning|error|blocker) [a-z0-9-]+(?:, line [0-9]+)?: ).+ \("+auto+r"\)",message)
        if match:
            keep.append(match[1]+"[redacted] ("+auto+")")
    return keep


def check_record(path, cmd):
    name = str(path)
    if cmd["rc"] == 0 and cmd["out"] == (f"file\t{name}\tno-checker\t-\n"
                                         f"note\t{name}\tno checker reads this file\n"):
        return dict(state="no-checker", rows=[])
    rows = scside.check_rows(name, cmd)
    # Preserve equality of the fields check.Added compares without storing
    # configuration values, validator text, or a secret-derived plain hash.
    redacted = []
    for (rule, severity, text, key), item in rows:
        identity = json.dumps([text, key]).encode()
        redacted.append(dict(item, identity=hashlib.blake2b(identity, key=check_record.salt).hexdigest()))
    return dict(state="checked", rows=redacted)


def refused(path, text):
    lines = text.splitlines()
    require(lines and lines[0].split() == ["SEVERITY","FILE","LINE","RULE","PROBLEM"], "missing editor table")
    added = []
    for line in lines[1:]:
        if not line:
            break
        match = re.fullmatch(r"(warning|error|blocker)\s+"+re.escape(str(path))+r"\s+(\S+)\s+(\S+)\s+.+", line)
        require(match, "unrecognized editor table")
        added.append(scside.finding(match[3],match[1],match[2]))
    require(any(f["severity"] in ("blocker","error") for f in added)
            and any(line.startswith(f"not saved: {path} is unchanged; your version is kept at ") for line in lines),
            "unverified editor refusal")
    return added


def measure(req, work, unit):
    inc = req["incident"]
    verify_case(inc)
    path = Path(inc["path"])
    live = Path("/proc/1/root") / path.relative_to("/")
    pristine = state(live)
    require(state(path) == pristine, "initial private view differs")
    require(path.parent.resolve() == path.parent and not path.is_symlink(), "unsafe fixture path")
    # The calling transient service has its own mount namespace. Changes to
    # this overlay and its private sc store never reach PID 1's consumers.
    for name in ("upper","work","view","store"):
        (work/name).mkdir(mode=0o700)
    command(["mount","--make-rprivate","/"])
    options = f"lowerdir={path.parent},upperdir={work/'upper'},workdir={work/'work'}"
    command(["mount","-t","overlay","overlay","-o",options,work/"view"])
    command(["mount","--bind",work/"view",path.parent])
    sentinel = path.parent / (".sc-eval-"+req["challenge"])
    require(not sentinel.exists(), "private marker collision")
    sentinel.touch(mode=0o600)
    require(not (live.parent/sentinel.name).exists(), "private mount isolation failed")
    if inc["id"] == "accounts-shadow-world-readable":
        require(pristine is None, "synthetic marker already exists")
        path.write_bytes(b"SmartConfig permission marker\n")
        os.chown(path,0,grp.getgrnam("shadow").gr_gid)
        path.chmod(0o640)
    stock = state(path)
    require(stock is not None, "missing stock fixture")
    original = path.read_bytes()
    action = incidents.plan_change(inc["change"],original,req["facts"])
    require(action.kind in ("content","mode"), "unsupported catalogue operation")
    changed = action.content if action.kind=="content" else original
    candidate = stock | dict(sha256=digest(changed), mode=action.mode if action.mode is not None else stock["mode"])
    require(candidate != stock, "catalogue did not change stock")
    env = dict(os.environ, SC_HOME=str(work/"store"), LC_ALL="C")
    for k in ("SUDO_EDITOR","VISUAL","EDITOR","NOTIFY_SOCKET"):
        env.pop(k,None)
    def sc(*args, codes=(0,), editor=None):
        return command([SC,*args],codes=codes,env=(env | {"EDITOR":str(editor)} if editor else env))
    def rows():
        return e2e.log_rows(sc("log","-n","30",path, codes=(0,1))["out"])
    # systemd-cat execs sc; journal entries identify the candidate by the
    # transient service, its actual PID, boot ID and executable.
    # sc emits journald's priority prefix when JOURNAL_STREAM identifies
    # its actual stderr. systemd-cat establishes that stream.
    exec_watcher = ("import os; s=os.fstat(2); os.environ['JOURNAL_STREAM']=f'{s.st_dev}:{s.st_ino}'; "
                    "os.execv('/usr/sbin/sc',['/usr/sbin/sc','watch'])")
    watcher = subprocess.Popen(["systemd-cat","/usr/bin/python3","-c",exec_watcher],env=env,stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic()+60
        while time.monotonic()<deadline:
            require(watcher.poll() is None, "watcher exited during startup")
            history=rows()
            if history and history[0][3]==str(path):
                break
            time.sleep(.3)
        else:
            raise CaptureError("eval-observer: missing watcher stock row")
        statout=sc("status",codes=(0,2))["out"]
        require(re.search(r"^scd:\s+running \(pid [0-9]+\)",statout,re.M), "missing running watcher status")
        require(digest(Path(f"/proc/{watcher.pid}/exe").read_bytes())==req["checker_sha256"],"wrong watcher binary")
        free=shutil.disk_usage(work/"store").free
        require(free>=256*1024**2,"insufficient store free space")
        require("recorded: yes," in sc("scope",path)["out"], "target outside watcher scope")
        ident=history[0][0]
        check_record.salt=os.urandom(32)
        before=check_record(path,sc("check","--tsv",path,codes=(0,2)))
        edit=None
        if action.kind=="content":
            (work/"candidate").write_bytes(changed)
            editor=work/"editor"
            editor.write_text('#!/bin/sh\nexec /bin/cat '+str(work/"candidate")+' > "$1"\n')
            editor.chmod(0o700)
            ed=sc("edit",path,codes=(0,2),editor=editor)
            if ed["rc"]==2:
                edit=dict(decision="refused",added=refused(path,ed["out"]))
                require(state(path)==stock, "refused editor wrote file")
            else:
                editrow,added=scside.saved_edit(str(path),ident,ed["out"])
                require(state(path)==candidate and any(r[0]==editrow and r[2]=="edit" for r in rows()),"unverified saved edit")
                edit=dict(decision="saved",added=added)
                restore_version(sc, path, ident, stock)
        known={r[0] for r in rows()}
        cursor=command(["journalctl","-n","1","--show-cursor","--no-pager"])["out"].split("-- cursor: ")[-1].strip()
        require(cursor.startswith("s="),"missing journal cursor")
        if action.kind=="mode":
            path.chmod(action.mode)
        else:
            path.write_bytes(changed)
        require(state(path)==candidate and state(live)==pristine,"private or live candidate mismatch")
        after=check_record(path,sc("check","--tsv",path,codes=(0,2)))
        until=time.monotonic()+30
        auto=None
        while time.monotonic()<until:
            require(watcher.poll() is None,"watcher exited during observation")
            new=[r for r in rows() if r[0] not in known and r[2:4]==("auto",str(path))]
            if new:
                require(len(new)==1,"ambiguous watcher rows")
                auto=new[0][0]
                break
            time.sleep(.4)
        require(auto is not None,"watcher row missing")
        time.sleep(6)
        command(["journalctl","--sync"])
        boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        log=command(["journalctl","-u",unit,"--after-cursor",cursor,"--no-pager","-o","json"])["out"]
        log_rows=[json.loads(line) for line in log.splitlines()]
        messages=[v["MESSAGE"] for v in log_rows if v.get("_EXE")==SC and v.get("_PID")==str(watcher.pid)
                  and v.get("_BOOT_ID")==boot.replace("-","") and v.get("_SYSTEMD_UNIT")==unit]
        event=f"mode {stock['mode']:04o}->{candidate['mode']:04o}" if action.kind=="mode" else "changed"
        added=scside.watcher_findings(str(path),auto,messages,event=event)
        restoration=restore_version(sc, path, ident, stock, final_candidate=candidate)
        require(state(live)==pristine, "live configuration changed")
        changes=difflib.SequenceMatcher(None,original.splitlines(),changed.splitlines(),autojunk=False)
        lines=[n for tag,_,_,i,j in changes.get_opcodes() if tag!="equal" for n in range(i+1,j+1)]
        return dict(challenge=req["challenge"],checker_sha256=req["checker_sha256"],boot_id=boot,
                    id=inc["id"],incident_hash=incidents.content_hash(inc),stock=stock,candidate=candidate,
                    restored=state(path),live_before=pristine,live_after=state(live),free_bytes=free,unit=unit,
                    watcher_pid=watcher.pid,stock_id=ident,auto_id=auto,changed_lines=lines,before=before,after=after,
                    edit=edit,watcher_added=added,watcher_event=event,journal=private_journal(path,auto,event,messages),
                    **restoration)
    finally:
        watcher.terminate()
        try:
            watcher.wait(timeout=15)
        except subprocess.TimeoutExpired:
            watcher.kill()
            watcher.wait()


def main():
    req=json.loads(Path(sys.argv[1]).read_bytes())
    inc=req["incident"]
    verify_case(inc)
    with zipfile.ZipFile(sys.argv[0]) as bundle:
        approved=json.loads(bundle.read("permitted.json"))
    require(approved.get(inc["id"])==incidents.content_hash(inc),"incident differs from staged candidate catalogue")
    if sys.argv[2:]==["--plan"]:
        require(socket.gethostname().split(".")[0]=="sclab" and digest(Path(SC).read_bytes())==req["checker_sha256"],
                "installed guest binary mismatch")
        print(json.dumps(fixture_plan(req)))
        return
    require(os.geteuid()==0 and socket.gethostname().split(".")[0]=="sclab"
            and os.readlink("/proc/self/ns/mnt")!=os.readlink("/proc/1/ns/mnt"),"dedicated guest namespace required")
    require(re.fullmatch("[0-9a-f]{32}",req["challenge"]) and digest(Path(SC).read_bytes())==req["checker_sha256"],
            "candidate challenge or binary mismatch")
    unit="sc-eval-"+req["challenge"]+".service"
    require(unit in Path("/proc/self/cgroup").read_text(),"incorrect transient unit")
    with tempfile.TemporaryDirectory(dir="/var/tmp",prefix="sc-eval-") as name:
        work=Path(name)
        try:
            result=measure(req,work,unit)
        finally:
            # Overlay remains mounted at view even after the bind is gone.
            for p in (Path(req["incident"]["path"]).parent, work/"view"):
                # Only undo mounts established with this private upper directory.
                if f"upperdir={work}/upper" in command(["findmnt","-n","-o","OPTIONS","--mountpoint",p],codes=(0,1))["out"]:
                    command(["umount",p])
        print(json.dumps(result))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        # Captured checker/admin output and fixture contents remain in this process.
        # Only fixed internal errors may leave the guest.
        print(str(exc) if type(exc) is CaptureError else "candidate guest observation incomplete", file=sys.stderr)
        sys.exit(2)
