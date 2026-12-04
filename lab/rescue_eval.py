"""Measure M6 recovery in a new local QEMU overlay for one frozen boot incident."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import uuid

import boot_assess
import console
import e2e
import incidents
import oracle
import vm


# All targets and edits come from the fixed catalogue. Reject a changed definition
# until its new evidence and rescue procedure have been reviewed together.
REVIEWED = {
    "fstab-label-not-attached": ("emergency", "0ef1457ad4ba52c2c0697094ef37cbcb24e43871e93ddc9219325bbfa5a59bfa"),
    "fstab-uuid-one-char": ("emergency", "6eb04b4aca8886afdd7e84ff9980d04b49eafc3b5e79859ee108470e638ef50e"),
    "fstab-wrong-type": ("emergency", "d71441aa28c119f44f87f3c097c90199e6d7f7b2183a5142da3784788b84babb"),
    "grub-cfg-root-wrong": ("no-boot", "c6419af93d9cfe73cafefba5d3dd801f692a269bdb3216c2b1180d47bf34d443"),
    "grub-cmdline-root-wrong": ("no-boot", "6b70f9c139bc18948b1dde858e01599d51e2c5615e1d7d2d27aba3c8867f5523"),
    "grub-cfg-fi-deleted": ("no-boot", "8efd81ba1821a0472dea038641970b78119aedba9b087c908ceffbb7faeca831"),
}
GROUPS = {
    "fstab-uuid-one-char": ("fstab-uuid-one-char", "fstab-label-not-attached"),
    "fstab-wrong-type": ("fstab-wrong-type",),
    "grub-cfg-root-wrong": ("grub-cfg-root-wrong",),
    "grub-cmdline-root-wrong": ("grub-cmdline-root-wrong",),
    "grub-cfg-fi-deleted": ("grub-cfg-fi-deleted",),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root=None):
    root = Path(vm.REPO) / "eval" if root is None else root
    raw = (root / "labels.json").read_bytes()
    labels = json.loads(raw)
    if not re.fullmatch(r"eval-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{24}", str(labels.get("evidence_archive", ""))):
        raise ValueError("rescue inventory requires published frozen labels")
    catalogue = incidents.load_all(str(root))
    conf = vm.load_conf()
    if oracle.stale(labels, catalogue, conf["IMAGE_SHA256"], conf["PROVISION_REV"]):
        raise ValueError("stale rescue inventory")
    failed = {key for key, row in labels["labels"].items() if row["outcome"] in {"emergency", "no-boot"}}
    if failed != set(REVIEWED):
        raise ValueError("unclassified or missing failed boot in frozen labels")
    for key, (outcome, reviewed_hash) in REVIEWED.items():
        label = labels["labels"][key]
        if (label["hash"] != reviewed_hash or label["outcome"] != outcome or label["when"] != "boot"
                or label["severity"] != "blocker" or not label["evidence"]):
            raise ValueError(f"rescue case needs review: {key}")
    by_id = {inc["id"]: inc for inc in catalogue}
    labels_sha = digest(raw)
    return {key: dict(incident=by_id[key], members=members, label=labels["labels"][key]["outcome"],
                      labels_sha256=labels_sha, evidence_archive=labels["evidence_archive"])
            for key, members in GROUPS.items()}


def repair_commands(lines, path, good):
    # Only execute the known stock restore recipe. A syntactically valid
    # instruction about another row or file does not recover this incident.
    heading = f"To put {path} back:"
    sections = lines.count(heading)
    if sections != 1:
        raise ValueError(f"{path}: expected one restore section, found {sections}")
    if not re.fullmatch(r"[0-9a-f]{6}", good):
        raise ValueError("invalid stock version ID")
    got = e2e.undo_commands(lines[lines.index(heading):])
    expected = ["mount -o remount,rw /"]
    if path == "/boot/grub/grub.cfg":
        expected.append("mount /boot")
    expected += [f"sc restore {good}", "sync", "systemctl daemon-reload", "systemctl reboot"]
    if got != expected:
        raise ValueError("report did not provide the stock restore recipe")
    return expected


def hidden_menu_evidence(text):
    """Classify a hidden menu only when both GRUB observers and Linux were captured."""
    kernel = re.search(e2e.LINUX_RX, text)
    if not kernel or console.HEADER.search(text[:kernel.start()]):
        return False
    observations = console.observer_lines(text[:kernel.start()])
    if [o.get("phase") for o in observations] != ["pre", "post"]:
        return False
    return observations[-1].get("timeout") == "0" or observations[-1].get("style") == "hidden"


def bios_screens(run, attempt):
    if not attempt.vga or attempt.vga.error:
        raise vm.LabError("BIOS VGA observation unavailable")
    # Mux marks are rounded to hundredths. Require a whole poll beyond the
    # last possible reset time, including chained firmware resets.
    return attempt.vga.since(run.mux.t0 + attempt.mark.t + 0.005)


def bios_hidden_menu(serial, screens):
    """Return the saved firmware frame that explains an input-free Linux start."""
    if (len(boot_assess.KERNEL_START.findall(serial)) != 1
            or any(console.HEADER.search(row) for _, rows in screens for row in rows)):
        return None
    witness = None
    for name, rows in screens:
        text = "\n".join(rows)
        # These lab BIOS frames retain SeaBIOS and its hard-disk launch above
        # the GRUB echoes. Both phases must be complete on the same screen.
        if not text.startswith("SeaBIOS (version ") or "Booting from Hard Disk..." not in rows:
            continue
        before_linux = boot_assess.KERNEL_START.split(text, maxsplit=1)[0]
        pre = re.search(r"^sclab: pre platform=pc pending=\[(?:1)?\] recordfail=\[(1?)\] "
                        r"timeout=\[\d+\] style=\[(?:hidden|menu|countdown)?\]$", before_linux, re.M)
        if not pre:
            continue
        post = re.search(r"^sclab: post timeout=\[(-?\d+)\] style=\[(\w*)\]$", before_linux[pre.end():], re.M)
        if not post:
            continue
        if post[1] != "0" or not (post[2] == "hidden" or (post[2] == "" and pre[1] == "1")):
            return None
        witness = name
    return witness


COMPLETE_CHALLENGE = re.compile(r"^Give root password for maintenance *\n"
                                r"\(or press Control-D to continue\): *(?:$|\n)", re.M)
EMERGENCY_TARGET = re.compile(r"^\[\s*OK\s*\] Reached target emergency\.target - Emergency Mode\.$", re.M)
VGA_LOGIN = re.compile(r"^sclab login:(?: |$)", re.M)
VGA_REPORT = re.compile(r"^(?:sclab login: )?This boot: +([a-f0-9]{8}) \(emergency\), root read-(?:only|write)$", re.M)


def mixed_mount_evidence(serial, screens, cause):
    """Identify the S4 mount failure when getty and emergency share the console."""
    kernels = list(boot_assess.KERNEL_START.finditer(serial))
    if len(kernels) != 1 or cause not in ("/boot", "/data"):
        return None
    # Attribute the failure only to systemd messages before any serial prompt.
    early = serial[kernels[0].end():]
    for prompt in (boot_assess.LOGIN, boot_assess.MAINTENANCE, boot_assess.INIT, boot_assess.GRUB):
        hit = prompt.search(early)
        if hit:
            early = early[:hit.start()]
    unit = cause[1:] + ".mount"
    mount = next((m for m in boot_assess.MOUNT_FAILURE.finditer(early) if m[1] == f"{unit} - {cause}."), None)
    local = boot_assess.LOCAL_FS.search(early, mount.end()) if mount else None
    if not local or not EMERGENCY_TARGET.search(early, local.end()):
        return None
    for name, rows in reversed(screens):
        text = "\n".join(rows)
        report = VGA_REPORT.search(text)
        if report and VGA_LOGIN.search(text):
            if COMPLETE_CHALLENGE.search(text, report.end()):
                challenge = "vga"
            elif COMPLETE_CHALLENGE.search(serial, kernels[0].end()):
                challenge = "serial"
            else:
                continue
            return dict(failed_endpoint="mount failure with concurrent login", diagnostic=mount[0],
                        endpoint_screen=name, emergency_boot_prefix=report[1], maintenance_console=challenge)
    return None


def shared_root_limit(cmdline, text, wrong_uuid):
    roots = [arg for arg in cmdline.split() if arg.startswith("root=")]
    if roots[-1:] != ["root=UUID=" + wrong_uuid] or not {"fstab=no", "systemd.unit=rescue.target"} <= set(cmdline.split()):
        return False
    record = dict(console=text, retry=None, journal={"status": "absent"})
    try:
        return boot_assess.observed_end(record, wrong_uuid, False)[0] == "initramfs"
    except ValueError:
        return False


class ProductFailure(Exception):
    """A completed observation of product behavior that fails the rescue check."""


class RescueRun(e2e.E2E):
    def __init__(self, args, conf, scenario):
        super().__init__(args, conf)
        self.inc = scenario["incident"]
        self.ident = self.inc["id"]
        self.path = self.inc["path"]
        self.evidence = dict(id=self.ident, covers=scenario["members"], frozen_outcome=scenario["label"],
                             mode=self.mode, head=self.head, dirty=self.dirty, run=self.run,
                             labels_sha256=scenario["labels_sha256"], evidence_archive=scenario["evidence_archive"])

    def checked(self, command):
        result = self.sudo(command)
        if not result.ok:
            raise vm.LabError(f"guest measurement exited {result.rc}: {result.err.strip()}")
        return result.out

    def prepare_case(self):
        # start_vm checked the throwaway overlay's parent and QMP process. Bind
        # the private owner SSH session to the healthy boot just measured by boot1.
        self.checked(f'test "$(hostname -s)" = sclab && test "$(cat /proc/sys/kernel/random/boot_id)" = {self.v["B1"]}')
        self.checked("test -z \"$(systemctl --failed --no-legend --plain)\"")
        root_uuid = str(uuid.UUID(self.checked("findmnt -n -o UUID /").strip()))
        self.wrong_uuid = incidents.substitute("{root_uuid~1}", {"root_uuid": root_uuid})
        stock = self.checked("cat " + self.path).encode()
        self.stock_sha = digest(stock)
        action = incidents.plan_change(self.inc["change"], stock, {"root_uuid": root_uuid})
        if action.kind != "content" or not action.content:
            raise vm.LabError("expected a reviewed content-only incident")
        rows = e2e.log_rows(self.checked("sc log " + self.path))
        if not rows or rows[0][3] != self.path:
            raise vm.LabError("no recorded stock version")
        self.good = rows[0][0]
        if not re.fullmatch(r"[0-9a-f]{6}", self.good) or self.checked(
                f"sc cat --show-secrets {self.good} | sha256sum").split()[0] != self.stock_sha:
            raise vm.LabError("the latest stock version does not match the guest file")
        self.evidence.update(control_boot=self.v["B1"], stock_sha256=self.stock_sha, stock_version=self.good,
                             applied_sha256=digest(action.content), root_uuid=root_uuid)
        script = incidents.change_script(self.path, action, "/run/sc-rescue-evaluation/stock")
        changed = self.ssh("sudo -n sh -s", self.b("BUDGET_CMD"), input=script)
        if not changed.ok or self.checked("sha256sum " + self.path).split()[0] != digest(action.content):
            raise vm.LabError("guest file change was not confirmed")
        if self.inc["applies"] == "update-grub":
            self.checked("update-grub")

        def changed_row():
            seen = e2e.log_rows(self.checked("sc log " + self.path))
            if (seen and re.fullmatch(r"[0-9a-f]{6}", seen[0][0]) and seen[0][0] != self.good
                    and seen[0][2:4] == ("auto", self.path)):
                return seen[0][0]

        bad = self.poll(changed_row, self.b("BUDGET_POLL"))
        if not bad or self.checked(f"sc cat --show-secrets {bad} | sha256sum").split()[0] != digest(action.content):
            raise vm.LabError("no verified automatic version of the applied change")
        self.evidence["applied_version"] = bad

    def boot_failure(self, a):
        gaps = len(self.mux.gaps)
        if self.ident == "grub-cfg-fi-deleted":
            # A menu alone is normal. Require the parser diagnostic, selection,
            # and no automatic boot after the full 30-second menu interval.
            end = time.monotonic() + self.left(self.b("BUDGET_MENU"))
            observed_at = None
            while time.monotonic() < end:
                serial = self.text(a)
                if (self.unexpected(a) or len(self.mux.gaps) != gaps or self.mux.inputs(a.mark.inp)
                        or re.search(e2e.LINUX_RX, serial)):
                    raise vm.LabError("unattended damaged menu was not continuously observed")
                if self.uefi:
                    menu = console.parse_menu(serial)
                    syntax = "error: syntax error." in serial
                else:
                    frames = bios_screens(self, a)
                    menu = console.parse_menu(frames[-1][1]) if frames else None
                    syntax = any("error: syntax error." in row for _, rows in frames for row in rows)
                if (syntax and menu and menu.selected is not None and menu.entries[menu.selected] == "Ubuntu"
                        and not menu.grub_prompt and not menu.gone):
                    if observed_at is None:
                        observed_at = time.monotonic()
                    if time.monotonic() - observed_at >= 35:
                        break
                else:
                    observed_at = None
                self.mux.wait(self.mux.size(), 1)
            else:
                raise vm.LabError("incomplete damaged-menu observation")
            self.evidence["failed_endpoint"] = "syntax error at unattended Ubuntu menu for at least 35 seconds"
            return
        hit = self.wait_for(a, [e2e.MAINTENANCE_RX, e2e.LOGIN_RX, r"\(initramfs\)"],
                            self.b("BUDGET_KERNEL_LOGIN"), what="the frozen failure")
        if hit is None or self.mux.inputs(a.mark.inp) or len(self.mux.gaps) != gaps:
            raise vm.LabError("failed boot lacks an uninterrupted, input-free recording")
        cause = {"fstab-uuid-one-char": "/data", "fstab-wrong-type": "/boot"}.get(self.ident, self.wrong_uuid)
        wanted = "emergency" if self.path == "/etc/fstab" else "initramfs"
        if not self.uefi and wanted == "emergency":
            # getty, the report and sulogin can write concurrently. Allow the
            # current prompt and the VGA poll to finish without sending input.
            deadline = time.monotonic() + self.left(e2e.REPORT_WAIT)
            while time.monotonic() < deadline:
                size = self.mux.size()
                if self.unexpected(a) or self.mux.inputs(a.mark.inp) or len(self.mux.gaps) != gaps:
                    raise vm.LabError("interrupted BIOS mount-failure observation")
                text = self.text(a)
                frames = bios_screens(self, a)
                mixed = mixed_mount_evidence(text, frames, cause)
                if mixed:
                    self.evidence.update(mixed)
                    return
                competing = (boot_assess.TARGET.search(text) or re.search(e2e.LOGIN_RX, text)
                             or any(VGA_LOGIN.search(row) for _, rows in frames for row in rows))
                if not competing and COMPLETE_CHALLENGE.search(text):
                    break
                self.mux.wait(size, .25)
            else:
                raise vm.LabError("no confirmed BIOS maintenance challenge and mount-failure endpoint")
        text = self.text(a)
        endpoint, diagnostic = boot_assess.observed_end(
            dict(console=text, retry=None, journal={"status": "absent"}), cause, self.path.endswith("grub.cfg"))
        if endpoint != wanted:
            raise vm.LabError(f"expected {wanted}, observed {endpoint}")
        self.evidence.update(failed_endpoint=endpoint, diagnostic=diagnostic)

    def recovery(self, a):
        # On the menu-syntax case a countdown may itself be missing. Pick only
        # after reading the actual GRUB menu and seeing the exact rescue title.
        gaps = len(self.mux.gaps)
        deadline = time.monotonic() + self.left(self.b("BUDGET_MENU"))
        while time.monotonic() < deadline:
            if self.unexpected(a) or len(self.mux.gaps) != gaps:
                raise vm.LabError("rescue menu observation interrupted")
            serial = self.text(a)
            frames = [] if self.uefi else bios_screens(self, a)
            if re.search(e2e.LINUX_RX, serial):
                if not self.mux.inputs(a.mark.inp):
                    if self.uefi and hidden_menu_evidence(serial):
                        raise ProductFailure("after the failed boot GRUB hid the menu and began Linux unattended")
                    screen = bios_hidden_menu(serial, frames) if not self.uefi else None
                    if screen:
                        self.evidence["menu_decision_screen"] = screen
                        raise ProductFailure("after the failed boot GRUB hid the menu and began Linux unattended")
                raise vm.LabError("kernel started before an actionable rescue menu was observed")
            menu = console.parse_menu(serial if self.uefi else (frames[-1][1] if frames else []))
            if menu and menu.selected is not None and not menu.gone and not menu.grub_prompt and e2e.RESCUE_TITLE in menu.entries:
                break
            self.mux.wait(self.mux.size(), .1)
        else:
            raise vm.LabError("no confirmed rescue entry in the current menu")
        g = dict(menu_ev=self.sev(a.mark.txt, self.con.size()))
        self.pick(a, g, e2e.RESCUE_TITLE)
        g["kernel"] = self.wait_for(a, [e2e.LINUX_RX], self.b("BUDGET_MENU"), start=g["enter_pos"], what="rescue kernel")
        if not g["kernel"]:
            raise vm.LabError("no rescue kernel start")
        cmd = self.kernel_cmdline(a, g, "3.2").group(1)
        if not {"fstab=no", "systemd.unit=rescue.target"} <= set(cmd.split()):
            raise vm.LabError("selected entry did not start a verified rescue kernel")
        self.evidence["rescue_cmdline"] = cmd
        p = self.wait_for(a, [e2e.PROMPT_RX, r"\(initramfs\)", e2e.LOGIN_RX, e2e.SHELL_RX, "Press Enter for maintenance"],
                          self.b("BUDGET_KERNEL_RESCUE"), start=g["kernel"].start, what="rescue endpoint")
        if not p or len(self.mux.gaps) != gaps:
            raise vm.LabError("incomplete rescue endpoint evidence")
        if p.index == 1 and self.ident == "grub-cmdline-root-wrong" and shared_root_limit(cmd, self.text(a), self.wrong_uuid):
            self.evidence["expected_failure"] = "rescue kernel retains the missing root UUID and stops in initramfs"
            return
        if p.index == 1:
            raise vm.LabError("initramfs recorded without the expected, corroborated rescue-root diagnostic")
        if p.index != 0:
            raise ProductFailure("verified rescue kernel did not reach authenticated maintenance: " + p.text)
        pe = self.wait_for(a, [e2e.PROMPT_END_RX], 60, start=p.start, what="the complete maintenance challenge")
        if not pe:
            raise vm.LabError("incomplete maintenance challenge")
        block = console.report_block(self.con.text(a.mark.txt, pe.end), end=r"You are in rescue mode")
        if block is None:
            raise ProductFailure("no recovery report above the maintenance challenge")
        lines, _ = e2e.rescue_report_lines(block)
        self.save("report-rescue.txt", "\n".join(lines))
        try:
            cmds = repair_commands(lines, self.path, self.good)
        except ValueError as exc:
            raise ProductFailure(str(exc)) from exc
        self.authenticate_rescue(a, p, "3.7")
        if self.con.prepare_shell(self.b("BUDGET_CMD")).rc != 0:
            raise vm.LabError("could not prepare the authenticated shell")
        for command in cmds[:-1]:
            if self.unexpected(a) or not self.shell:
                raise vm.LabError("authenticated rescue session ended")
            result = self.con.cmd(command, self.b("BUDGET_CMD_SC"))
            if result.rc is None:
                raise vm.LabError("missing authenticated command receipt")
            if result.rc != 0:
                raise ProductFailure(f"reported recovery command exited {result.rc}: {command}")
            if command.startswith("sc restore") and f"restored {self.path} from {self.good} " not in result.out:
                raise ProductFailure("restore did not identify the stock version")
        self.evidence["restore_verified"] = self.good
        since = self.qmp.mark()
        if self.unexpected(a) or not self.shell or not self.con.line("systemctl reboot"):
            raise vm.LabError("could not request reboot from the authenticated rescue shell")
        self.shell = False
        ev = self.wait_reset(since, self.b("BUDGET_RESET"), ("RESET", "SHUTDOWN"), "guest reboot after repair")
        if ev["event"] != "RESET" or not ev["data"].get("guest"):
            raise vm.LabError("no guest-initiated reset after repair")
        self.new_boot(ev)

    def repaired(self, a):
        self.wait_healthy_end(a, "4.2")
        bid = self.wait_ssh(a)
        if bid == self.v["B1"]:
            raise vm.LabError("recovery health observation reused the control boot")
        status = self.ssh("systemctl is-system-running --wait", self.b("BUDGET_POLL"))
        failed = self.checked("systemctl --failed --no-legend --plain").strip()
        result = self.checked("sha256sum " + self.path).split()[0]
        self.evidence.update(recovered_boot=bid, system_running=status.out.strip(), failed_units=failed, recovered_sha256=result)
        if not status.ok or status.out.strip() != "running" or failed or self.stock_sha != result:
            raise ProductFailure("fresh owner SSH and sudo detected an unhealthy guest or an incomplete restore")

    def measure(self):
        try:
            with contextlib.ExitStack() as stack:
                try:
                    self.preflight(stack)
                    self.start_vm()
                    self.boot("0", self.boot0)
                    self.reboot_ssh("0.7")
                    self.boot("1", self.boot1)
                    self.prepare_case()
                    self.reboot_ssh("E.6")
                    self.boot("2", self.boot_failure)
                    self.reset_vm("confirmed failed-boot endpoint")
                    self.boot("3", self.recovery)
                    if "expected_failure" not in self.evidence:
                        self.boot("4", self.repaired)
                finally:
                    self.teardown()
                if self.rows.get("T.1") is None or self.rows["T.1"].status != "PASS":
                    raise vm.LabError("guest teardown incomplete")
            status = "EXPECTED_FAILURE" if "expected_failure" in self.evidence else "PASS"
        except ProductFailure as exc:
            status = "FAIL"
            self.evidence["reason"] = str(exc)
        except (Exception, KeyboardInterrupt, SystemExit) as exc:
            status = "INCONCLUSIVE"
            self.evidence["reason"] = str(exc)
        finally:
            self._logf.close()
        self.evidence.update(status=status, artefacts=self.sha, retries=self.retries)
        self.save_ledger(status)
        dest = Path(self.run) / "rescue-eval.json"
        dest.write_text(json.dumps(self.evidence, indent=2) + "\n")
        print(f"{status} {self.mode} {self.ident} {dest}", flush=True)
        return {"PASS": 0, "EXPECTED_FAILURE": 0, "FAIL": 1, "INCONCLUSIVE": 3}[status]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("case", choices=["inventory", *GROUPS])
    ap.add_argument("--mode", choices=vm.MODES, default="uefi")
    args = ap.parse_args(argv)
    try:
        scenarios = inventory()
        if args.case == "inventory":
            for key, item in scenarios.items():
                print(key, item["label"], ", ".join(item["members"]))
            return 0
        args.deb, args.keep, args.no_boot5, args.grub_password, args.boot2 = True, True, False, False, "natural"
        vm.install_signal_handlers()
        run = RescueRun(args, vm.load_conf(), scenarios[args.case])
        run.log(f"rescue measurement {args.case} in {run.run}")
        return run.measure()
    except (ValueError, OSError, vm.LabError) as exc:
        ap.exit(3, f"rescue evaluation: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
