# lab: the QEMU rescue lab (`make lab-e2e`)

The M4 owner scenario, end to end, in a throwaway Ubuntu 24.04 VM. It
installs this checkout's `bin/sc`, units, drop-in and `42_smartconfig`,
breaks `/etc/fstab` the way an owner would, and checks that GRUB's menu
comes back by itself, that "SmartConfig rescue" gives a root shell with
sc's report above the prompt, and that the report's own commands fix the
machine. Plan: `docs/M4_PLAN.md` (step 11, sign-off S1); the check IDs
below are the step 11 design's (docs/WORKLOG.md links it).

Dev only: Python 3 standard library and POSIX sh, never shipped. The VM
runs are not in CI; the unit tests are, through `go test` (`TestLabPython`
in `cmd/sc`). QEMU runs as your user with TCG by default. If your user can
access `/dev/kvm`, set `SC_LAB_ACCEL=kvm` to use hardware acceleration
with the host CPU model. An explicit KVM run fails if KVM is unavailable.
Both modes use user networking and forward SSH from 127.0.0.1 only. Nothing
outside the lab cache and `bin/` is touched, but for one empty lock file,
`$XDG_RUNTIME_DIR/smartconfig-lab.lock` (a tmpfs of yours, gone at
logout): it keeps the lab to one command per user whatever the cache.

## What one run proves

`lab/e2e.py --mode uefi|bios` (OVMF with a serial console, or SeaBIOS
with the VGA text screen) runs six boots on one overlay disk (nine with
`--grub-password`):

| Boot | What happens | Checks |
|---|---|---|
| 0 install | ssh in, copy the files, `install.sh`, `update-grub` | 0.1-0.7 |
| 1 normal | no menu; `sc-boot-seen` and `sc-boot-ok` record an ok boot; then the edit: a line for a missing disk goes into `/etc/fstab`, scd records it as BAD | 1.0-1.9, E.1-E.6 |
| 2 broken | nothing is typed; the disk times out, local-fs fails, emergency mode (outcome a, b or c); a hard reset | 2.1-2.7 |
| 3 rescue | the menu shows by itself; "SmartConfig rescue" is picked; the report matches the golden Go renders; Enter gives `#`; the report's commands restore fstab and reboot | 3.0-3.9 |
| 4 healthy | the menu once more, left to time out; an ok verdict clears it | 4.1-4.6 |
| 5 normal | no menu again; poweroff (`--no-boot5` leaves it out) | 5.1-5.2 |
| D package | `--deb` only, before the poweroff: the package was what boot 0 installed (`dpkg -i`; its postinst ran update-grub, and 0.5 holds that, not one of the lab's own); a later build of it goes in over it through `apt-get install`, its `42_smartconfig` given a comment in the guest so the run changes a watched file (scd restarted, update-grub, the store's rows and boots kept; that file's row origin `apt` with the run, apt's mark gone after it, a change after the run `auto`), then `dpkg -r` (scd stopped, no unit enabled, no rescue entry, no flag, the store kept), then `dpkg -P` (42_smartconfig gone, the store still kept); then the README's hand install up to M4 (the `m4` tag's units, drop-ins and `42_smartconfig`, with this tree's `sc` from the package in `/usr/local/sbin`, scd running) and `dpkg -i` over it (each file moved aside as `NAME.dpkg-old`, the units from `/usr/lib`, scd from `/usr/sbin/sc`, postinst's update-grub, one rescue entry); then `dpkg -r` and `dpkg -i` once more (the package's own `42_smartconfig` stays; `dpkg --verify` clean) | D.1-D.5 |
| 6a-6c GRUB password | `--grub-password` only, before the poweroff: the README's GRUB superuser recipe; the default boot asks for nothing; the rescue entry asks for the user and the password, and boots with them; Ubuntu from the menu asks for nothing | 6.1-6.5 |

Every check has a class and a strength. **[M4]** checks SmartConfig
(**[M5]**: the package's D.x); **[lab]** checks the lab itself (tools, QEMU, the VGA channel, keys). **H**
stops the mode, **F** fails it and goes on, **W** only warns. A known lab
flake is retried, the whole boot after a reset, at most `RETRIES_MODE`
times a mode: TCG's own panic ("IO-APIC + timer doesn't work"; any other
panic is not retried, and in the rescue boot it fails the check: that
kernel runs with the arguments 42_smartconfig wrote), a healthy boot that
TCG starved into emergency mode (slow udev on `LABEL=BOOT`, `LABEL=UEFI`
or ttyS0), a missed menu or a `grub>` prompt, on bios a gap of over 2 s in
the VGA polling before the menu's first screen (its countdown cannot be
held to 30 s then), a login prompt without ssh, a stall (below). Nothing
else is ever retried, but for two reads over ssh (`facts.sh normal` and
the boots file): one that ran out of time while the host stood still is
run once more. On bios a menu counts as missed only while the
screen does not say that GRUB drew none: observer lines still on it with
`timeout=[0]` or `style=[hidden]` are GRUB's decision, and with the flag
set that fails x.1. A reboot over ssh that
ssh lost (exit 255) is sent once more only when the guest answers from the
same boot with no reboot queued; otherwise its RESET decides. A guest RESET within 2 s
of the one before it (on bios every guest reboot gives two, about 15 ms
apart: the firmware resets once more) is the same boot's start, not a
reset of its own; `e2e.log` and `ledger.json` (`chained_resets`) list each.
On bios the VGA screen is the only evidence of what GRUB did: a failed
poll, or screens with neither an observer line nor a menu, is a [lab]
failure, never a pass.

Verdicts: **PASS** (exit 0), **FAIL** (1: an [M4] or [M5] check failed),
**INCONCLUSIVE** (3: a [lab] check failed, the retries or the time ran
out). `make lab-e2e` runs both modes, echoes each mode's summary line, and
ends with `lab-e2e: PASS`, `FAIL` (a mode FAILed and said so in its
summary line) or `INCONCLUSIVE`; make shows the last two as `Error 1` and
`Error 3` and exits 2. What makes a PASS not a whole one is in the summary
lines and in make's last line: `boot5=no` (`--no-boot5`), `dirty=yes` (a
run on a dirty tree; `LAB_REQUIRE_CLEAN=1` refuses one) and
`boot2=a(forced)` (`--boot2 reset-at-timeout`, which leaves 2.5 and 2.6
out). None of them counts for sign-off.

What the lab could not read is never taken for the guest's answer: an ssh
call that fails by itself (exit 255), or runs out of time while the host
stood still (twice, for the two reads above), is a [lab] error, and a poll gets back the time the host
stood still. The other way round, a wait that runs out in the rescue boot
with userspace up and no gap in the lab's own running fails its check
(3.5, 3.7, 6.4) as [M4]: sc's report runs before the shell, and one that hangs
must not be a run to repeat. 1.1 and 5.1 must have been checked in some
attempt; if every attempt had a flake first, the mode is INCONCLUSIVE. Preflight (P.2)
rebuilds the tree with the Makefile's recipe into the run directory and
refuses a `bin/sc` that is not byte for byte that build (`make build`;
`make lab-e2e` builds first). Go stamps the commit into `sc`, so do not
commit while `make lab-e2e` runs: the next mode's P.2 refuses the build. Sign-off also needs at least one run with
`goal3=multi-user` (boot 2 outcome b or c).

Boot 2's outcome is b or c only once ssh answers with `multi-user.target`
active (then `sc boot verdict` gives B2 a bad line), else a. ssh can come
up without that: when the console getty hangs up the emergency shell,
systemd starts `default.target` again, waits for the device once more and
drops back into emergency mode (plan A2). The report could be lost in that
race (plan A7); since `55d2bde` `sc status --console` outlives the
hang-up, so a report lost or cut fails 2.5 (F) in every outcome, c
included. The hang-up can also end the shell before its first
line: the console then has the report, the getty's login prompt and no
"You are in emergency mode". 2.5 then holds the block above the login
prompt to the golden, as strictly, and notes it. `sc status --console`
itself must outlive the hang-up: `sc: interrupted by hangup` (as in two
runs before it did) fails 2.5.

## Prerequisites

- `qemu-system-x86`, `qemu-utils`, `ovmf`, `openssh-client`, `curl`, Go
- about 3 GB free in the cache, 2 GB RAM for the guest
- no other VM of yours running (the lab refuses to start a second one)

## Commands

```sh
make lab-image                 # once: the pinned image, then the reference image (~30 min)
make lab-image LAB_IMAGE_FROM=~/smartconfig-work/m4lab/noble-server-cloudimg-amd64.img
make lab-image LAB_FORCE=1     # after an ovmf update (P.5): the reference image again
make lab-e2e                   # both modes, ~25 min each under TCG
make lab-e2e LAB_MODES=uefi LAB_E2E_ARGS=--no-boot5     # while iterating
make lab-e2e LAB_E2E_ARGS=--grub-password                 # the README's GRUB password recipe too (6.x)
make lab-e2e LAB_E2E_ARGS=--deb                           # from the package (make deb's), and its upgrade, remove, purge (D.x)
make lab-test                  # the unit tests and sh -n (no QEMU, seconds)
make lab-clean                 # old runs, stale reference images

python3 lab/e2e.py --mode bios --boot2 reset-at-timeout --keep
python3 lab/vm.py up uefi      # a throwaway VM to poke at by hand:
python3 lab/vm.py ssh          #   its shell (as owner, with sudo)
python3 lab/vm.py console      #   its serial console (Ctrl-] leaves)
python3 lab/vm.py stop
```

`--boot2 reset-at-timeout` resets boot 2 right at the device timeout,
which forces outcome a. `--grub-password` runs the README's GRUB password
recipe after boot 5 and three more boots (6.x; the summary line ends
`grubpw=yes`); without it 6.x are skipped. `--deb` installs the package
(scripts/build-deb.sh of this tree) instead of the files, so check 0.4
holds the package's files to their paths in it (each must be this tree's), and adds D.1-D.5 (`deb=yes`;
D.4 needs the `m4` tag in the clone: `git fetch --tags`).
Neither runs with `--no-boot5`. `--keep` keeps the run's disk after a PASS too.

## Stalls

Under TCG a boot sometimes stands still for ten minutes and more. The lab
retries one only where SmartConfig has no part in the boot yet, so the
reset loses nothing sc did:

- before GRUB ran its configuration: a whole `BUDGET_MENU` with no
  `sclab: pre` line and no menu (41_sclab's line comes before
  42_smartconfig's flag block);
- in the kernel before `Run /init as init process`: a whole
  `BUDGET_KERNEL_LOGIN` in a boot that should reach a login prompt
  (boots 0, 1, 4 and 5).

Once per boot. A stall anywhere else is still INCONCLUSIVE. Each one
leaves `evidence/stall-<boot>-<attempt>.txt`: QEMU's CPU time over 5 s and
its registers before and after (a vCPU that spins, halts or moves), and
the mux's gaps. A gap is the lab's own process not running for over 10 s,
which means the host was paused or starved, not the guest; `mux.log` has
them for every run.

After a reset that came later than GRUB (a stall in the kernel, a panic),
Ubuntu's `recordfail` is still 1 in the next attempt of that boot and
`00_header` sets no `timeout_style`. Without the flag, 42_smartconfig must
leave it so: x.1 then expects `recordfail=[1]` and `style=[]`. In every
other attempt x.1 holds the observers to `recordfail=[]` and
`style=[hidden]`, and 1.6 and 4.4 hold grubenv to no `recordfail=1`: a
healthy boot unsets it, and one left set is a write to grubenv that sc's
units lost (the chunk C review).

Serial can lose a byte when the host is starved: the kernel's early
console waits only so long for the UART. The kernel prints its command
line twice, so x.2, 3.4 and 4.1.cmdline take the second line where the
first differs and the second is right, with a note. The reports (2.5,
3.6) have no second copy on serial: a report that differs by a missing
character, in a run with gaps in `mux.log`, is read before it is called
a bug. Run `make lab-e2e` on a quiet machine: no test runs, builds or
agents beside it.

## Cost

A mode takes about 25 minutes on this host (75 at most: `BUDGET_MODE`),
two CPUs at nice 10. Under TCG this host has stalled for over ten minutes
at a time; the budgets in `lab.conf` are wall clock and generous for that.

## The cache

`${SC_LAB_CACHE:-${XDG_CACHE_HOME:-~/.cache}/smartconfig-lab}`, mode 0700:

```
.smartconfig-lab                 says the directory is the lab's (see below)
lock, key, key.pub               the flock; the lab's ssh key (no passphrase)
images/<release>-<name>.img      the pinned cloud image (0444, sha256 = lab.conf)
ref-<h12>.qcow2 .VARS.fd .json   the reference image (0444); <h12> hashes the
                                 image, cloud-init/*.in, guest/60-sclab.cfg,
                                 the key and PROVISION_REV
runs/<UTC>-<mode>-<git7>/        one e2e run (also -provision-<h12>, -up-<mode>-<git7>)
```

The lab chmods this directory and `make lab-clean` deletes in it, so it
must be the lab's own: one it made, one with `.smartconfig-lab` in it, or
an older cache that holds nothing but the names above. Any other
directory in `SC_LAB_CACHE` is refused before anything in it is touched,
and `lab-clean` removes only names the lab makes (runs named by their UTC
time, `ref-*`, `*.img`, its own `.part` files). The reference image
remembers the sha256 of the `OVMF_CODE` it was made under; P.5 refuses a
uefi run after the firmware package changed. Its name does not depend on
the firmware, so build it again with `make lab-image LAB_FORCE=1`
(about 4 to 30 minutes).

A run directory holds:

| File | What |
|---|---|
| `result.txt` | a row per check: ID, status, class, strength, channel, evidence, expected, from, seen, notes |
| `ledger.json` | the run's values (GOOD, BAD, PRE, B1-B5, N, K, R1, R4, the outcome), every boot attempt, every check result in order |
| `e2e.log` | the progress lines |
| `serial.raw`, `serial.txt`, `serial.ts` | the serial console: raw, cleaned, with `[+seconds]` per line |
| `input.log`, `marks.log` | every byte and key sent; where each boot starts (QMP RESET) |
| `qmp.log`, `qemu.log`, `mux.log`, `ssh.log` | QMP traffic, QEMU's command line and output, the serial mux, every ssh call |
| `evidence/` | facts.sh output per boot, install.sh output, grub.cfg, the reports, VGA dumps (bios), the menu PNG, `stall-*.txt` after a stall |
| `stage/` | exactly what was copied to the guest, with `MANIFEST` |
| `disk.qcow2`, `VARS.fd` | the overlay; deleted after a PASS unless `--keep` |

## Reading a failed run

The last lines say which mode, the verdict and the run directory, then the
failing rows, the last 40 serial lines and `facts.sh dump` from the guest
(over ssh, or the rescue shell). Then:

1. `result.txt`: the first FAIL row. Its EVIDENCE column names the file
   and line range (`serial.txt:812-830`, `evidence/facts-boot4.txt:40-52`);
   NOTES says what differed from EXPECTED. A class shown as `M4(lab)` is
   an [M4] check that the lab could not finish (QEMU died, time ran out).
2. `serial.ts` around those lines, for the timing.
3. `ledger.json` `attempts`: which boots were retried and why.
4. INCONCLUSIVE with no FAIL row: `e2e.log` has the lab error.

A FAIL is a SmartConfig bug until shown otherwise: it gets its own product
commit and a test, never a lab change that makes it pass. An INCONCLUSIVE
is read before it is run again: `e2e.log`'s lab error, `mux.log` for gaps
(the host stood still), `evidence/stall-*.txt`.

Stopping a run: one Ctrl-C, SIGTERM or SIGHUP. The first one starts the
teardown (QEMU quit, T.1, `result.txt`, the ledger) and the lab ignores
the rest, so a second Ctrl-C cannot cut it. To keep a run going when the
terminal goes away, start it with `setsid nohup make lab-e2e`.

## Files

| File | |
|---|---|
| `lab.conf` | pins (image, kernel, OVMF), machine size, budgets, retries |
| `vm.py` | cache, image, key, provisioning, overlays, QEMU and QMP, the lock, ssh, gc; the debug CLI |
| `serialmux.py` | the one client of QEMU's serial socket: logs, cleaned text, input log, marks |
| `console.py` | expect, the shell sentinel, the GRUB menu parser and closed-loop pick, VGA text, the boot classifier, golden matching |
| `e2e.py` | the scenario: check registry, retries, ledger, verdicts, result.txt, teardown |
| `cloud-init/` | the provisioning recipe (user `owner` with a key, root locked, no passwords) |
| `guest/` | `60-sclab.cfg` (baked into the reference image), the GRUB observers `41_sclab`/`43_sclab` (echo only), `install.sh`, `facts.sh` (read-only) |
| `testdata/` | short excerpts of real console captures; `console-*.golden` from `go test ./cmd/sc -run TestStatusConsoleLab -update` |
| `test_lab.py`, `test_e2e.py` | unit tests; `go test ./cmd/sc` runs them too (TestLabPython) |

## M6 guest profile and failed-boot evidence

Run `python3 lab/vm.py up uefi --installed-server --keep` for a fresh
evaluation overlay. Supply a new guest-only password at the prompt or on
one line of standard input. Once ready, the owner logs in over SSH with
the lab key and uses the supplied password for sudo or console login.
This mode omits the console keystroke log. The usual `vm.py up` defaults
still apply to ordinary rescue-lab runs.

After the guest has stopped, collect a single attempt:

```sh
python3 lab/boot_evidence.py "$run_dir" "$start_byte" "$end_byte" --boot-id "$guest_boot_id"
```

Use the attempt's offsets in `serial.raw`, with an exclusive end.
Omit `--boot-id` if the guest boot ID is unknown. Output is JSON
containing the console text and, when available, systemd manager records
for that boot. Keep the output with the run's private evidence. The disk
reader uses `qemu-img`, `sfdisk`, `debugfs` and `journalctl` with a
private temporary raw copy of the pinned Ubuntu image. Allow space for
the copy and extracted journals (roughly 2 GiB used for the tested overlays).
Inspection takes the lab lock.

The journal status is `present` with matching records, `no-matching-records`
after querying the journal copies, `boot-id-unavailable` if no ID was
supplied, or `unavailable` if the disk or journal could not be read.
An empty or missing source leaves the boot outcome undetermined by that source.

### M6 post-repair health check

Once the installed-server guest is ready, capture a control before changing
the guest. After the repair, compare a fresh observation with that control.

```sh
python3 lab/health.py > control.json
python3 lab/health.py --control control.json
```

Both commands take the disposable owner's password at the prompt or on
one line of standard input. Each opens a fresh owner SSH connection, checks
sudo with cached credentials ignored, and reads the names of failed systemd
units. The control belongs to the same run directory. An existing failure
in that control is allowed. A new failed unit or unsuccessful sudo check
makes the result unhealthy. Missing measurements can leave it inconclusive.
For a comparison, the exit codes are 0 (healthy), 1 (unhealthy) and
2 (inconclusive or input error). Check for exit 0 when capturing a control.

### Comparing service diagnostics

For each observation window, export the service's journal on that guest
with `journalctl -b --no-pager --all -o json -u NAME.service`. For changes
during the same boot, select the appropriate time window for each export.
Keep these files with the private lab evidence. Compare windows from
the same service and guest configuration using the independently recorded
boot IDs.

```sh
python3 lab/consumer_journal.py NAME.service control.jsonl observed.jsonl \
    --control-boot "$control_id" --observed-boot "$observed_id"
```

The JSON lists new warning-or-higher messages emitted by the unit, keyed
by priority and SHA-256 of the message bytes. For a known diagnostic logged
at a lower priority, pass a pattern such as `--include-message "Invalid key"`.
Repeated identical messages
count once. The comparison ignores journal metadata such as timestamps.
Text that includes changing values can still yield distinct fingerprints.
For a quiet oneshot service, pass `--manager-completion` with a full
unit export from `journalctl -u`. A successful start-job completion from
PID 1 for that unit and boot establishes that the service ran. Its
timestamp bounds the observation window. Only messages emitted by the
service contribute diagnostic fingerprints. Empty exports and a start
announcement alone give an inconclusive result. Review the original diagnostic in the private export before
attributing it to a change. A clean comparison applies only to the
selected service and priorities in the recorded windows.

### Evaluating a recorded change

`python3 lab/effect.py INCIDENT.json TRANSCRIPT.json` reports the outcome
observed when a change took effect. It reads local measurements. Supply
measurements from the same overlay, with separate journal windows for the
control and observation even when they share a boot. The output describes
the effect phase. The boot phase and final incident label are separate.

| Transcript field | Recorded value |
| --- | --- |
| `incident_hash` | `incidents.content_hash` of the incident file used to collect the evidence |
| `control`, `observed` | Snapshots from `health.py` including boot ID and the observed sudo warning flag. A separately confirmed SSH refusal can be recorded as `refused`. An unavailable connection stays `unavailable`. |
| `console`, `admin`, `network` | Booleans from the console login, owner identity lookup and route check |
| `applied`, `delayed`, `causal`, `runs` | Apply exit code, whether a measured delay exceeded its budget, whether independent evidence names the cause, and the number of matching observations (1 or 2) |
| `expect`, `facts` | One completed result per declared expectation, in order, with integer `rc` and text `out`. Guest facts supply the incident's placeholders. |
| `exposure` | One previously observed boolean per declared exposure check, in order. Use an empty array when none is declared. |
| `journals` | Completed `consumer_journal.py` reports for the relevant services. Include at least one. The assessor checks both boot IDs. For one boot, regenerate older comparison reports with the current comparator. Every selected control record must precede the observed records by journal monotonic time. |
| `grub_before`, `grub_after` | SHA-256 of grub.cfg around an `update-grub` apply |

Exit 0 means the reader assigned an effect outcome, including outcomes
such as `rejected`. Exit 2 means inconclusive or invalid input. Keep
recorded probe output in the private lab evidence. The reader prints
classification reasons and diagnostic fingerprints.

### Replaying one boot incident

Use `python3 lab/boot_assess.py reboot BOOT_ID` to request one normal reboot
of the active installed-server guest. Supply the disposable owner's password
on stdin or at the prompt. Capture the pre-reboot ID with `health.py`.
Confirm the reset from the lab marks or a different authenticated guest boot
ID before selecting the serial interval. A lost SSH reply leaves the request
unconfirmed. Check which boot is running before issuing another request.

`python3 lab/boot_assess.py replay INCIDENT.json RECORDING.json` prints
the observed boot endpoint, the supporting attempt intervals and the
boot-phase outcome. Exit 2 means the outcome is inconclusive. A login or
a boot-specific multi-user target transition establishes the endpoint
`up`. The functional probes determine what worked after that boot.
An earlier emergency can still be decisive after the guest recovers.

The recording is a JSON object with these fields.

| Field | What to record |
| --- | --- |
| `incident_hash` | The incident's content hash when recording began. |
| `cause` | A literal identifier from the incident's path or edit, e.g. the missing device label. Use the distinctive visible part of a UUID if systemd shortened it on the console. Use an empty string for a normal boot without a causal diagnostic. |
| `trials` | One or two objects with `mode` (`bios` or `uefi`), the `incident_hash` recorded for that trial, and `control` and `attempt` evidence. Include guest `facts` if the edit uses placeholders. |

For each trial, take both evidence objects from `boot_evidence.py` with
half-open serial offsets from the run's reset marks. The control is an
unchanged, earlier boot of that overlay. Supply its independently observed,
authenticated boot ID. Attach its `health.py` result as `control.health`
when available. Add a `retry` field to **each** evidence object with the
lab's recorded retry signature, or JSON `null` for an attempt that finished
without one. Retain the original run ledger and retry evidence with the
recording. Two attempts that share a boot ID or an overlapping interval
cannot establish a blocking outcome. Early failures without IDs require
separate run directories for the two trials.

For a guest that reached userspace, attach the post-reboot take-effect
transcript described above as `trial.measurements`. Both health snapshots
and the journal comparison must match that trial's boots. For an access
refusal, include the recorded consumer journal row as `trial.refusal`
with `_BOOT_ID`, `_SYSTEMD_UNIT` and `MESSAGE`. Its message must name the
incident identifier and match a new diagnostic fingerprint for the same
unit. The assessor derives the repeat count and attribution from the
evidence. Keep the original transcripts private. The replay writes no
catalogue labels.

Run `python3 lab/smoke_boot_snapshot.py` to try QMP snapshot save and
load on a temporary UEFI VM with a blank disk, qcow2 variable storage
and 128 MiB RAM. The probe checks the snapshot tag on both writable
images after QEMU exits.

### Reviewing and freezing Step 7 labels

A run writes `candidate-labels.json` using `oracle.new_labels` and
`oracle.record`. Keep the evidence paths relative to that file. To see
catalogue coverage and replay the proposed labels, run

```sh
make eval-review EVAL_LABELS=/path/to/run/candidate-labels.json
```

The JSON report gives the number of usable labels, each unresolved case
and the measured coverage per checker. A designated harmless case must
measure `same`. A case intended to break something that measures `same`
contributes a measured result but leaves the breaking-case count unchanged.
Exit 2 means the set still needs work. With no argument the command checks
the published labels, or reports missing labels if the first run is pending.

Each case cites its effect transcript (`effect.json`) and repair check
(`recovery.json`, with a `health.py` snapshot under `health` and the
comparison result under `status`). Include the authenticated control's
`control-boot.json` with its `health`, `firmware`, `serial_bytes` count and
any retry signature, and the matching bounded `control-boot.raw`. A
boot-specific PID 1 `journal` can also supply the control's multi-user
target transition. Cases requiring a reboot also cite `boot.json`,
the recording accepted by `boot_assess.py replay`. A repair snapshot needs
a valid boot ID. After a reboot its ID must differ from the earlier
control boot on that overlay. Each case can cite
additional files, including checks of the file and runtime value after repair.
For emergency and no-boot outcomes, cite a separate raw serial capture for
each control and each failed boot in the two independent trials. UEFI GRUB
configuration edits that take effect at boot also need these captures for
boots with functional measurements.
The default filenames are `control-boot.raw` and `observed-boot.raw`.
For a second trial, set `serial_file` on each side to its unique cited filename.
Each file contains exactly the bytes from its half-open `console_bytes` interval.
On successful boots the reviewer compares GRUB syntax errors between Ubuntu's
EFI loader startup and the Linux EFI stub loading the initrd. A new diagnostic
without a recognized syntax error, or missing firmware coverage, requires review.

For each functional journal comparison, cite the raw `control.jsonl` and
`observed.jsonl` windows. If a comparison uses different filenames or
selects specific lower-priority messages, record `control_file`,
`observed_file` or `include_message` on that comparison. The reviewer
recomputes its diagnostic fingerprints and same-boot window ordering. Shared controls can be cited by more
than one case. Keep candidate files and raw guest observations private.

Inspect the evidence and the consumer-specific observations for each case.
After review, publish a complete set with

```sh
make eval-freeze EVAL_LABELS=/path/to/run/candidate-labels.json
```

The command verifies the case hashes and guest profile, replays the
required phases, checks the minimums in goal 1 and repeats the checks on
the archived copy. It fingerprints every cited file. The private evidence
archive lives under `~/smartconfig-work/signoff/`; the published
`eval/labels.json` names it. An interrupted freeze can be retried. A
subsequent review checks the archived bytes even if the original VM run
has been pruned. Step 7 publishes labels. The score report belongs to the
later evaluation steps.
