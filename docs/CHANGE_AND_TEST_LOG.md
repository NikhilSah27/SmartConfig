# SmartConfig change and test log

Append dated entries in chronological order. Each entry records the reason for
the work, the files or commands involved, how the change was made, the tests
actually run and their results, and any remaining gaps. Distinguish fresh
runs from earlier evidence. Add a new entry when correcting an earlier one.
The [worklog](WORKLOG.md) tracks milestone status and earlier project history.

## 2026-11-30 — M6 step 5 signed off

The owner accepted recorded observations for admin access loss and a harmless
marker for exposure. Ordinary configuration and recovery checks ran on live
UEFI guests. Step 5 closes on that basis. Steps 0–5 and 9 are complete.

| Change already on main | How it works | Recorded test evidence |
| --- | --- | --- |
| Step 2, `bf7dfb7` | `sc check --tsv` emits file, finding and note records and redacts secret-bearing input. | Go suite, race detector and migrated M1 store compatibility. [CI](https://github.com/NikhilSah27/SmartConfig/actions/runs/46498248943) |
| Step 4, `f0e13fe` | `lab/vm.py` sets up the disposable owner account. `lab/boot_evidence.py` reads one stopped boot's serial interval and persisted system-manager journal. | Fresh UEFI control and rescue transition, plus archived BIOS and UEFI mount failures compared with their healthy controls. Disk hashes matched after inspection. 495 lab tests passed. [CI](https://github.com/NikhilSah27/SmartConfig/actions/runs/46507724959) |
| Step 5 health check, `680f889` | `lab/health.py` compares owner SSH, sudo and newly failed units with the control. | A temporary service failed in a live guest. The check identified it and returned healthy after recovery. 501 lab tests passed. [CI](https://github.com/NikhilSah27/SmartConfig/actions/runs/46513033763) |
| Step 5 effect assessment, `f54f80c` | `lab/consumer_journal.py` compares service messages. `lab/effect.py` checks the transcript, incident hash and boot IDs before classifying the effect. | A benign live fixture read the requested value and logged one warning. The outcome was `changed`, and the repair passed. The private marker fixture measured unreadable and readable states. Access-loss classifications used transcripts. 516 lab tests passed. [CI](https://github.com/NikhilSah27/SmartConfig/actions/runs/46520007872) |

Local integration command at step 5 sign-off: `make build fmt vet test race lab-test m1-compat`.
The private lab summaries use the prefixes `step5-effect-live`, `step5-health-live`,
`step5-marker` and `step5-observer-checks` under `~/smartconfig-work/m6/logs/`.

## 2026-11-30 — Project review after step 5

Reviewed the milestone sequence, traced the main CLI, daemon, rescue, package
and evaluation paths, and checked the supporting tests. The product remains
aligned with its purpose on Ubuntu 24.04. M1–M5 have release tags. The M6
catalogue loaded 83 entries across 14 consumers, including 15 designated
harmless controls. The full evaluation has yet to measure checker accuracy.

| Project promise | Implementation and verification |
| --- | --- |
| Recover a previous configuration | The [store](../internal/store/store.go) captures revisions and [restore](../internal/store/restore.go) preserves the pre-restore state. The new [temporary-store smoke test](../scripts/smoke-store.sh) invokes the built CLI to snapshot, change, diff and restore a file, then verifies its bytes, mode and history. |
| Record edits from other tools | The [watcher](../internal/watch/watcher.go) processes notifications and rescans. The Go suite includes [overflow and rescan tests](../internal/watch/limits_test.go). |
| Warn before saving a risky edit | [sc edit](../cmd/sc/edit.go) checks the original and proposed contents and uses [added findings](../internal/check/check.go) to decide whether to ask before saving. The [CLI tests](../cmd/sc/edit_test.go) exercise a blocker, an existing finding and a concurrently changed file. |
| Explain recovery after a failed boot | The boot units record startup and health. [sc status](../cmd/sc/status.go) and the [boot ledger](../internal/boot/boot.go) relate changes to the last healthy boot. The BIOS and UEFI mount-failure comparisons in the step 4 entry are archived evidence. The M5 package upgrade and rescue sign-offs remain historical runs. |
| Distribute a usable binary | The [package builder](../scripts/build-deb.sh) stages the CLI, units and package lifecycle scripts. CI checks a static binary and inspects the Debian package. |
| Measure what SmartConfig catches | [The effect assessor](../lab/effect.py) reads observations, [the oracle](../lab/oracle.py) derives labels, and [the scorer](../lab/score.py) compares those labels with checker results. The shipped CLI does not depend on the Python evaluation lab. |

### Defects reproduced and corrected

- A suspected harmful change can have a measured outcome of `same`. The
  scorer crashed with `KeyError: 'none'` on that valid label. It now lists
  such cases and their findings separately and keeps them out of the
  harmful catch-rate denominators.
- The false-alarm report could say the goal held with zero measured
  controls, or count a designated harmless control that actually changed
  the guest. The scorer now requires the control's measured outcome to
  be `same` and requires finding-surface evidence. A measured violation
  fails the goal. Incomplete controls otherwise make it inconclusive.
- Boot identity alone allowed an effect transcript to reuse the control's
  service records. The comparator now checks journal monotonic timestamps
  across the selected unit's records. When both exports belong to one
  boot, the effect assessor requires the last control record to precede
  the first observed record. Older same-boot reports need regeneration.
  A self-comparison remains usable as a calibration check.

### Remaining integration work

The boot assessor in step 6, the labelled catalogue run and the sc-side
runner are still ahead. The planned `make eval`, frozen labels and baseline
report are absent at this checkpoint. One concrete requirement for the
runner is to supply the actual guest's image, recipe and profile to
`oracle.stale`. The scorer currently takes those values from the labels
themselves, so calling the scorer alone cannot verify a match to the run.
The journal comparison also depends on the collector selecting the relevant
services. Its timestamps establish the ordering of the records supplied.
The live fixture exercises one service. These limits matter when interpreting
a later score.

### Tests and repeatability

From the repository root, `python3 -m unittest discover -s lab -p test_score.py`
first reproduced three failures, then passed all 12 scorer tests after the
fix. The two new journal/effect regression tests first failed on reused or
unverified records. After the fix, `PYTHONPATH=lab python3 -m unittest
test_consumer_journal test_effect test_score` passed all 28 tests.
`make build` followed by `./scripts/smoke-store.sh` passed as the regular
user with a fresh temporary `SC_HOME`. CI now runs this script after the
static build. The [repository instructions](../CLAUDE.md) require a test
for each functionality change and a new entry here for subsequent work.

The current false-alarm table covers the finding surfaces present in the
catalogue results. The eventual evaluation driver must distinguish an
inapplicable surface from a missing measurement and include neutral mutant
results before claiming the milestone-wide false-alarm goal.

### Watcher timing discovered during the full suite

The first full race-detector run failed `TestAptChangeJustBeforeEnd` after
the ordinary Go suite and 521 Python tests passed. The watcher saved the
file with origin `auto`. Inspection of `markLocked` in
[watcher.go](../internal/watch/watcher.go) and the apt hook showed that
origin is sampled when the reader handles the event. The old test assumed
the reader had done so after a 20 ms sleep.

The boundary tests now wait until the reader has registered a directory
watch queued after the file events. A separate regression holds the
watcher mutex across the fixture write and marker removal to exercise
late delivery deterministically. The [README](../README.md) now documents
the attribution limit. This change addresses the test timing and the
documentation. A heavily delayed reader can still save an apt edit as
`auto`. Exact writer attribution would require additional evidence.

The first fresh UEFI control for this review entered emergency mode with
timeouts for the BOOT and UEFI labelled devices before owner SSH became
ready. The fixture never ran. The attempt is recorded as inconclusive in
`~/smartconfig-work/m6/logs/step5-project-review-live.log`.

Local verification after the review changes:

| Command | What it tested and what happened |
| --- | --- |
| `make fmt vet build` and `go test -count=1 ./...` | Formatting, static analysis, the production build and fresh regular-user tests of all Go packages passed. |
| `make lab-test` | All 521 Python lab tests and the guest shell syntax checks passed. |
| `CGO_ENABLED=1 go test -race -run '^TestApt(ChangeJustBeforeEnd\|DirMovedJustBeforeEnd\|EditJustBeforeBegin\|LatestEventWins)$' -count=10 ./internal/watch` | Each of the four timing cases passed ten runs after the test synchronization change. |
| `make fmt vet race m1-compat deb` | The full race suite passed on recheck, including the delayed-delivery regression. The M1 binary read the migrated store and the Debian package built. |
| `file bin/sc` and `./scripts/smoke-store.sh` | The CLI was statically linked. The temporary store round trip passed again on the package build. |

Code commits were `1018a2a` (scores), `1e9ac61` (journal ordering),
`61b7a16` (watcher tests) and `655d434` (CLI smoke test and CI).
The local transcripts use the prefix `step5-project-review-` under
`~/smartconfig-work/m6/logs/`.

GitHub CI passed on the code revision `655d434`, including fresh Go tests
as the regular user and root, race detection, the static build, the new
temporary-store smoke test and the package check. [CI run 46530614206](https://github.com/NikhilSah27/SmartConfig/actions/runs/46530614206).

The second fresh UEFI guest also encountered device timeouts and briefly
entered emergency mode, then recovered and authenticated. Its post-login
control, disjoint service-journal comparison and post-repair health check
all passed. The classifier found one new service warning while the file
expectation passed. Use this as live service/recovery evidence only. The
boot had already shown a fault. The replay command was
`PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step5-effect-smoke.py`
from the repository root. The summary is in `step5-project-review-live-retry.log`.

A separate read-only replay used 11 real `systemd-journald.service`
records from archived UEFI run `20261008T005327Z-uefi-526f14b`. Splitting
the records in time produced `ordered_same_boot=true`. Reusing the control
record for both sides produced `false`. Command:
`PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step5-review-journal-replay.py`.
The summary is in `step5-project-review-replay.log`.

## 2026-11-30 — M6 step 6 boot assessment

Added `lab/boot_assess.py` to replay an incident against the console and
boot-specific PID 1 journal collected in step 4. It compares each trial
with its unchanged control. A blocking boot outcome needs a diagnostic
naming the edit and two independent observations of the same kind.
Reaching multi-user mode with no getty prompt is sufficient to establish
a userspace endpoint. The post-reboot functional outcome uses step 5's
measurements. A reported SSH-only refusal requires two independent trials
and a new consumer diagnostic attributed to each boot. The recording
format and commands are in [the lab guide](../lab/README.md#replaying-one-boot-incident).

The tests in `lab/test_boot_assess.py` exercise real saved consoles,
target transitions, mixed or overlapping trials, stale incident versions,
matching and mismatched consumer messages, QMP job errors and reboot
acknowledgments. The VM argument test in `lab/test_lab.py` also checks
raw and qcow2 firmware-variable images. The snapshot probe uses named
writable nodes when the vars copy is qcow2.

| Check | Evidence |
| --- | --- |
| `PYTHONPATH=lab python3 -m unittest test_boot_assess` | All 25 focused tests passed. During development these caught missing case-hash validation, inconsistent GRUB and panic evidence and a device identifier that accidentally matched the prefix of another device. |
| `PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step6-archive-replay.py` | The normal CLI classified an archived M4 missing-disk case as emergency twice against separate controls. Both UEFI runs used revision `c7bc566`. Seven recorded retries covered a stall, slow-udev, two missed menus and three VGA gaps. A separate UEFI login recording had a host SSH banner timeout (exit 255). All eight retries were inconclusive. These are replay checks, independent of the M6 catalogue labels. |
| `python3 lab/smoke_boot_snapshot.py` | QMP `snapshot-save` and `snapshot-load` jobs concluded successfully in a running 128 MiB UEFI firmware VM. After QEMU exited, `qemu-img info` showed the same tag on the temporary qcow2 guest disk and firmware vars. The experiment used a blank disk. |
| First BIOS reboot smoke | The guest entered emergency mode after a lab UEFI-device timeout, then recovered. A fresh SSH login, sudo and the failed-unit check all passed. Its serial evidence still classified the control as inconclusive. The initial immediate reboot implementation lost SSH with exit 255 before acknowledgment. The revised request uses a transient guest timer tied to the observed boot ID. |
| Local integration | `make fmt vet build`, `CGO_ENABLED=0 go test -count=1 ./...`, `make race lab-test m1-compat deb`, `file bin/sc` and `./scripts/smoke-store.sh` all passed. All nine Go packages passed the regular suite. The race run passed, with eight unchanged packages served from Go's cache. All 547 Python lab tests passed, as did the shell syntax checks, M1 store compatibility, static build, Debian package build and temporary-store round trip. |
| `PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step6-target-replay.py` | A 128-byte early serial slice contained no login prompt. The 487 PID 1 records from the matching archived BIOS boot included the multi-user target transition. The result was `up`. This checks missing serial coverage on a real boot using a deliberately shortened serial recording. |

## 2026-12-01 — M6 step 6 live reboot verification

The implementation commit `d7fb345` passed CI, including fresh root and
regular-user tests, the race detector, the static build, store smoke and
package checks. [CI run 46540984393](https://github.com/NikhilSah27/SmartConfig/actions/runs/46540984393).

A fresh BIOS guest (`20261130T235606Z-up-bios-592eec4`) had no emergency
marker or device timeout, authenticated as the owner, passed sudo and had
zero failed units. It acknowledged the timer and QEMU recorded a guest
reset. A second owner SSH session returned boot ID
`3acc8b2c-288c-4da1-ba72-4cb85368b3e6` instead of the control ID
`1f357bab-fcee-4e2f-aa6e-7cca091edca1`. The new boot also had zero failed
units. A replay starting immediately after the serial restart message
(bytes 84152–140774, exclusive end) reported `up` against its control.

The smoke harness originally gave its SSH readiness probe eight seconds.
Two successful independent observations took 13.9 and 14.7 seconds.
The guest was stopped after the independent confirmation. The scratch
harness now calls the regular authenticated health probe directly, with its
60-second command timeout and the lab's overall boot budget. The source is
`~/smartconfig-work/m6/scratch/tools/step6-reboot-smoke.py`. The initial
live runs, independent replay and snapshot and integration checks are in
`~/smartconfig-work/m6/logs/step6-*.log`.

The corrected harness then passed end to end on a fresh BIOS overlay from
`d7fb345`. Both authenticated health checks had working SSH and sudo, no
sudo warning and zero failed units. The control boot ID was
`b6f14fdc-1a94-4b9b-8bda-2c6ec4f5b405`. The reboot ID was
`7ea6f6f4-f3ff-496a-ac4e-5b58e03c5654`. QEMU recorded the guest reset.
Replaying the new boot's serial interval [78675, 134637) gave `up`.
The live command was
`PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step6-reboot-smoke.py`,
followed by
`PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step6-verify-reboot.py`.
Both ran from the repository root. M6 now has eight completed steps of 17
(0–6 and 9). Step 7's catalogue run and label review are outstanding.

## 2026-12-01 — M6 step 7 catalogue pilot and evidence review

The initial audit found 83 catalogue entries, zero measured labels and
13 checker coverage minimums outstanding. A read-only search of 129 JSON
and JSONL files in the existing sign-off directory, the M6 logs and the
lab run cache found no current catalogue incident hashes. Earlier health,
boot and service fixtures exercised their observers on separate cases.

Added `make eval-review` and `make eval-freeze`. The reviewer replays
each cited effect, any required boot and the repair health check. It
checks the consumer journal against the raw service records and counts
measured outcomes against goal 1. Freeze copies the cited evidence into
a private dated archive, verifies the staged measurements and checksums,
then publishes the label file by rename. A later review can use the
archive after the VM cache is pruned. The tests include missing and
stale labels, incorrect phase or reasons, failed controls or repairs,
missing boot evidence, altered journals, a retry, archive tampering and
preservation of existing labels when a freeze fails.

Live evidence is under
`~/smartconfig-work/signoff/eval-20261201T123429Z-KRhS/`. The UEFI
installed-server control boot passed the serial check, owner SSH, sudo
and failed-unit check. The disposable overlay ran two fixed benign
catalogue edits. The local scripts in that directory preserve the pilot
procedure. The command was
`PYTHONPATH=lab python3 ~/smartconfig-work/m6/scratch/tools/step7-control-guest.py RUN_DIR`
from the repository root, under the lab workload lock. The saved baseline
console ends before the first interactive owner login. The candidate
labels and private run evidence stay separate from the published catalogue.

| Pilot observation | Independently checked result |
| --- | --- |
| `hosts-gateway-name` | The local files resolver returned no gateway alias before the edit, then `10.0.2.2 gateway`. After repair the original file hash, mode, ownership and absent alias were restored. The consumer produced one control and two observed journal entries with no new diagnostic. |
| `sysctl-swappiness` | The running kernel value moved from 60 to 10 and returned to 60 after repair. The temporary configuration file was gone after repair. The 34 control and 36 observed journal entries had no new diagnostic; the observed consumer output explicitly recorded the value 10. |
| Both cases | The recorded owner SSH, password-based sudo, console login, identity, network and health checks passed. The effect and independent journal replays gave `same` for each case. The guest was stopped normally. |

`step7-review-controls.py RUN_DIR` rechecked the original consumer filter,
the content hashes, the runtime values and the repair records. It added
the independent comparisons and procedure files to
`reviewed-candidates.json` alongside the original `candidate-labels.json`.
`make eval-review EVAL_LABELS=RUN_DIR/reviewed-candidates.json` replayed
2 of 83 cases and returned 2. Its JSON report is `pilot-review.json`.
All 81 other cases were missing. All 13 checker groups still need
breaking-case coverage. `make eval-freeze` on the same candidate returned
2 and produced no published labels. These two controls establish 2.4%
case coverage. Step 7 remains open. Cases involving access loss or
permission exposure still need case-specific recorded evidence.

Local verification passed with `make fmt vet build`,
`CGO_ENABLED=0 go test -count=1 ./...`, `make lab-test` and
`git diff --check`. All nine Go packages and all 561 Python lab tests
passed, along with the guest shell syntax checks. This change added
13 review and freeze tests and one check that the journal CLI preserves
the selected diagnostic filter for replay. The integration transcript is
`local-checks.log` in the pilot evidence directory.

## 2026-12-01 — M6 step 7, replaying quiet boot services

On the unchanged Ubuntu UEFI guest, the kernel reported swappiness 60.
The journal for `systemd-sysctl.service` contained two PID 1 records,
one announcing the start and one confirming successful completion. The
service itself emitted no message. The new optional
`consumer_journal.py --manager-completion` checks the boot ID, trusted
PID 1 fields, service name, successful start job and systemd's
unit-started message ID. The timestamp establishes coverage of the
window. Service diagnostics still come from the service's own records.
The CLI records this option and the label reviewer replays it against
the two cited raw exports.

The initial quiet-service regression failed on the missing reader
argument. After implementation,
`PYTHONPATH=lab python3 -m unittest test_consumer_journal test_label_review`
passed all 22 tests. These include the diagnostic beside the completion
marker, unrelated units or boots, a stop or failed job, and review of a
stored option with the wrong type. `git diff --check` also passed.

During the same review, a new regression showed that pre-reboot control
health could be reused as proof of repair. The old reviewer also accepted
an absent or invalid repair boot ID. All three examples failed the new
test. The reviewer now parses the repair boot ID and rejects a recorded
control boot from before the restart on the same overlay. Repair on the
observed boot and a subsequent fresh boot remain valid. The same focused
test command then passed all 23 tests.

**First completed case in this batch.** The fixed `sysctl-key-typo`
edit asked for swappiness 10 and misspelled the key. `sysctl --system`
returned 0 while `sysctl -n vm.swappiness` still returned 60. The next
authenticated boot reached login, kept 60 and recorded a priority-4
warning for the unknown key in `systemd-sysctl.service`. After removal
of the test file the guest had the original value, working SSH and
sudo, and no failed units. Both phases replayed as `changed`. The
first phase wins the tie. A partial review including the two older
controls replayed three labels and listed 80 missing cases.

**Four additional controls on the second UEFI guest.** Before the
sysctl edit, each case used its own control and observed journal windows,
a fresh authenticated health check, console login, and a repair check.
Mount cases used `systemctl daemon-reload` and `mount -av`. The login
case used actual owner logins and the logind journal. The GRUB case ran
`update-grub` and compared the generated file's SHA-256. All four
measured `same` and passed independent replay.

| Case | Measured effect and repair |
| --- | --- |
| `fstab-tmpfs` | The new mount at `/mnt/scratch` was tmpfs, exactly 67,108,864 bytes. Repair restored fstab and removed the mount and its directory. |
| `fstab-noatime` | The configured root options acquired `noatime`. The live root retained `relatime` after mount-all. Both option lists matched their baselines after repair. |
| `flags-nologin-txt` | The ordinary maintenance note existed with mode 0644. Owner logins succeeded with the note present and after its removal. |
| `grub-disable-os-prober` | GRUB regenerated successfully. The generated menu had the same hash before the edit, with the preference set, and after restoring the defaults. |

**Inline-comment result and batch review.** The running kernel accepted
`vm.swappiness = 10 # prefer RAM` both at apply and after the real
reboot. Procps and the native boot service both exited 0. The fresh
boot reached login, the native journal showed successful completion
with no service diagnostic, and the repair restored 60. The measured
label is `same`, despite the catalogue's initial error guess. This case
contributes a label and leaves the sysctl breaking-case count at one.

The private evidence directory `RUN` for this batch is
`~/smartconfig-work/signoff/eval-20261201T135121Z-batch2-9Khd/`.
From the repository root the live procedure used
`flock ~/smartconfig-work/m6/heavy.lock env PYTHONPATH=lab python3 -u "$RUN/launch.py"`.
Each sysctl case ran on its own installed-server UEFI overlay. The four
controls ran and were restored on the second guest before the sysctl edit.
Fresh owner SSH, password-based sudo and serial logins were checked.
The live progress is in `progress.log`. The timing observer for the
second reboot was `python3 "$RUN/boot_timing.py"`.

`PYTHONPATH=lab python3 "$RUN/combine.py"` combined the six new records
with byte-verified copies of the earlier two cases' evidence.
`make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` returned
2 and wrote `coverage.json`. All eight candidates replayed. All 75
issues were missing labels. `python3 "$RUN/verify_batch.py"` also
checked the six new sets of file, runtime, health, boot and repair
observations. `make eval-freeze EVAL_LABELS="$RUN/reviewed-candidates.json"`
returned 2 and created no `eval/labels.json`. None of the 13 checker
groups has reached its minimum yet.

The full local check ran under the lab workload lock after the guests
stopped. `make fmt vet build`, `CGO_ENABLED=0 go test -count=1 ./...`,
`make lab-test` and `git diff --check` passed. The uncached Go run
passed all nine packages. The lab run passed 564 Python tests and the
guest shell syntax checks. The transcript is `local-checks.log` in the
batch evidence directory.

## 2026-12-01 — M6 step 7, loader and service controls

This run started from eight reviewed labels on `6c9ffe7`. The evidence
directory `RUN` is
`~/smartconfig-work/signoff/eval-20261201T153151Z-batch3-Rhdk/`.
The earlier pilot's `m6plan/results.txt` records checker predictions.
The earlier boot replays exercise individual boot observations. A
catalogue label requires the matching case's full evidence and repair.

From the repository root, the live command was
`flock ~/smartconfig-work/m6/heavy.lock env PYTHONPATH=lab python3 -u "$RUN/run_controls.py"`.
The script started a fresh Ubuntu UEFI overlay, verified its serial
boot and authenticated health, and ran each fixed case against that
baseline. The private `controls.py` records the procedures.
`PYTHONPATH=lab python3 -m unittest test_label_review test_consumer_journal test_effect`
passed all 33 focused tests. Independent replay of the starting evidence
gave eight usable cases and 75 missing cases.

For `preload-empty`, the loader configuration was initially absent. A
zero-byte, root-owned file with mode 0644 was installed. An independent
run of `getconf GNU_LIBC_VERSION` in each journal window reported
`glibc 2.39`. The new console and SSH logins and sudo checks passed.
After repair the file was absent and the program still reported the
original version.

On that guest the effective SSH keepalive interval went from 0 to 120
seconds, then returned to 0 after the original file was restored.
Systemd reported the SSH service restart delay as 100ms, 5s and 100ms
respectively. Each case included an actual SSH service restart, the
service journal, and a fresh login. The DNS case first confirmed that
DHCP supplied 10.0.2.3. Netplan accepted the same server configured
explicitly. The active resolver, route, guest address, SSH and console
logins all remained available. The original Netplan file, including its
mode and owner, was restored and reapplied. All four labels independently
replayed as `same`; at this point 12 of 83 cases had usable candidates.

The five further controls used a second fresh overlay and the same
workload lock, with the launcher and measurements in `$RUN/extra/`.
For each case the procedure checked its path, operation and content
against the catalogue before changing the guest. Both overlays used
fresh owner SSH health checks, password-based sudo and serial logins.

| Case | Observations |
| --- | --- |
| `accounts-new-group` | The group name and ID were unused. The owner's group list acquired `deploy` and the group record matched the requested membership. Both the group file and the original membership returned after repair. |
| `nsswitch-sudoers-files` | The local policy source remained available. The owner's effective sudo policy matched before, during and after the edit, and sudo authentication succeeded. |
| `pam-mkhomedir` | A fresh owner login processed the optional session setting. The existing home directory kept its inode, ownership and mode. The original PAM file was restored. |
| `sudoers-timestamp-timeout` | The compiled default was 15 minutes. The effective sudo policy listed the explicit 10-minute timeout after the edit. Policy validation and fresh password-based sudo succeeded, and repair restored the original policy. The timeout evidence comes from the effective policy listing. |
| `udev-usb-stick` | The guest had no matching USB vendor device. After rule reload, trigger and settle, the attached block devices kept their modes and owners. The temporary rule was removed, udev was reloaded, and the guest health and device checks passed again. |

`PYTHONPATH=lab python3 "$RUN/combine.py"` copied and verified the cited
evidence for the previous eight cases, then added nine new records.
`make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` returned
2 and produced `coverage.json`. All 17 candidates independently replayed.
All 66 issues were missing labels. `python3 "$RUN/verify_controls.py"`
checked the nine new measurements against their raw exports, effective
settings, file metadata and repair records. All 15 designated harmless
cases measured `same`. Each of the 13 checker groups now has a harmless
control and still needs breaking-case coverage. The earlier two sysctl
experiments account for the other two labels.

`make eval-freeze EVAL_LABELS="$RUN/reviewed-candidates.json"`
returned 2. The check confirmed that `eval/labels.json` was absent both
before and after the command. Step 7 stays open.

The full local verification after the live runs used
`make fmt vet build`, `CGO_ENABLED=0 go test -count=1 ./...`,
`make lab-test` and `git diff --check`. All nine Go packages and all
564 Python lab tests passed, along with the guest shell syntax checks.
The transcript is `local-checks.log` under `RUN`.

## 2026-12-01 — M6 readiness review and scorer corrections

Reviewed the 17 steps in section 9 of the M6 plan against main at
`f673758`, the repository commands, and the latest private candidate
set. The owner needs an empirical report showing which harmful edits sc
actually prevents, false alarms, missed cases, severity agreement and
repair health. The catalogue alone establishes guest outcomes. SmartConfig
measurements on those same cases supply the other half of the comparison.

| Steps | Readiness and remaining evidence |
| --- | --- |
| 0–3 | Plan, loader, TSV interface and 83-entry catalogue are in place. |
| 4–6 | The server profile, effect measurements and boot assessor have signed-off tests. Step 5 includes the approved recorded observations and harmless exposure fixture. |
| 7 | In progress. The candidate set replays 17 cases, including all 15 harmless controls. All 13 checker groups still need breaking-case coverage. Complete case evidence, a reproducible truth run and the frozen label set remain outstanding. The Makefile currently exposes `eval-review` and `eval-freeze`; `eval-truth` is a planned entry point. |
| 8 | The sc-side run and its input contract are specified. Its driver, `make eval`, fake-guest test and live end-to-end check remain outstanding. The agreed sequence puts this after step 7. |
| 9 | The scorer and Markdown renderer exist and have fixture tests. The audit found the reporting defects described below. Real baseline results belong to step 13. |
| 10 | The deterministic mutant generator and fixture tests exist. Running those cases and measuring robustness and neutral false alarms depends on step 8. |
| 11–12 | Turning the existing fstab rescue test into a general rescue test needs fresh packaged runs in both firmware modes. The UEFI rescue evaluation needs the failure paths identified from step 7. |
| 13–14 | Produce the baseline from measured results, then triage named misses and severity disagreements with the owner. |
| 15–16 | Final evaluation docs, review, sign-off runs and the M6 tag follow the baseline and triage. |

The initial eight-module Python suite passed 180 tests. Additional fixtures
reproduced a partial clean control being accepted as a false-alarm pass,
duplicate results hiding earlier observations and guest identity being
checked against the labels' own metadata. The scorer now uses an
independent guest identity, rejects duplicate records, lists applicable
surfaces missing from partial results, and keeps the catalogue verdict
separate from goal 4, which also depends on neutral mutants. Observed
false alarms still fail the goal immediately. The report now counts actual
editor refusals and watcher recordings. Invalid editor decisions and
non-boolean watcher or restore-health observations are rejected.

The new checks initially failed against the previous behavior, then
`PYTHONPATH=lab python3 -m unittest test_score` passed all 18 tests.
`make eval-review` against the third batch's reviewed candidates returned
2 with exactly 66 missing labels and 17 usable records. No new VM trial
or catalogue label was needed for this scorer fix.

Two further tests covered malformed applicability data and an explicitly
identified archived guest. All 20 scorer tests passed. Full local
verification passed with `make fmt vet build`,
`CGO_ENABLED=0 go test -count=1 ./...`, `make lab-test` and
`git diff --check`. All nine Go packages and all 572 Python lab tests
passed. The transcripts are in
`~/smartconfig-work/m6/logs/readiness-1mU8pO/`.

## 2026-12-01 — M6 step 7, optional backup service

The starting candidate set had 17 independently reviewed labels. This
batch evaluates two fixed definitions of a new, optional `backup.service`
on separate installed-server UEFI overlays. The catalogue names a malformed
section header and a missing backup executable. The observer checks file
and unit absence on the unchanged guest, records the explicit restart
and systemd state, then samples the next boot before requesting the
unit's state. The repair restores the original absent file and unit.

The private evidence directory `RUN` is
`~/smartconfig-work/signoff/eval-20261201T181024Z-batch4-hKfi/`.
The command from the repository root is
`flock ~/smartconfig-work/m6/heavy.lock env PYTHONPATH=lab python3 -u "$RUN/launch.py"`.
The procedure retains native PID 1 journal windows, the selected
records, unit-specific journal entries, CLI output, owner checks and
bounded serial evidence. `PYTHONPATH=lab python3 -m unittest test_effect test_boot_assess test_consumer_journal test_label_review`
passed 58 tests. Two focused tests exercise the private journal selector.
One initially exposed an error on journal messages encoded as byte
arrays. Both passed after the selector decoded those messages.

The first unchanged guest reached the serial login prompt and failed
the combined baseline check before any catalogue edit. Its console,
exception and teardown log were retained. The failed health fields were
unavailable for retrospective diagnosis. The launcher retried on a
fresh overlay and excluded the discarded trial from the candidate set.

A second control stopped in installed-server owner setup. The lab did
not apply either incident on that guest. A third fresh overlay used
`launch_retry.py` with the same owner profile and boot budget. Its
setup wrapper logs the SSH exit status and elapsed time and allows the
normal lab command budget for provisioning. The retry procedure saves
each unchanged health sample and uses a shared SSH connection for file
and journal reads. Each health check still opens a fresh connection.

On temporary files, unprivileged `systemd-analyze verify` returned 0
for the valid control and 1 for each catalogue file. It reported an
invalid section header at line 4 and a missing executable at the
configured path. The outputs are in `host-parser-check.json`. These
parser checks contribute zero guest labels.

The third control passed a fresh SSH and sudo check with no failed
units. For `units-bad-section`, the explicit restart exited 1. PID 1
identified the invalid section header at line 4. The file remained
present across a normal reboot. The new boot accepted SSH and sudo in
516 seconds, had no failed units and had not loaded the optional unit.
Removing the file restored the original absent service and healthy
owner access. The effect assessor replayed `rejected`, the boot assessor
replayed `same`, and the raw journal, file hash and repair checks passed.
`bash "$RUN/replay-batch.sh"` then reported 18 of 83 usable cases.

For `units-exec-missing`, the optional service loaded and then failed
at start. The CLI returned 1 and the journal reported `203/EXEC`. The
reboot accepted SSH and sudo after 479 seconds with no failed units.
The service had not loaded on that boot. Removing the measured file
restored its original absent state, and the owner health check passed.

Both successful trials used the stock lab QEMU UEFI guests with TCG
software emulation. Each included an actual reboot. Both were stopped
after measurement. Recheck the private batch from the repository with
`bash "$RUN/replay-batch.sh"`. This combines the records, runs
`make eval-review`, checks the new records against the raw observations
with `verify.py`, and tests `make eval-freeze`. The review found 19 of
83 usable cases (22.9%) and 64 missing. The unit checker now has two
verified breaking cases toward its five-case minimum. All 13 groups
remain below their minimum. The freeze returned 2 and published no
label file.

Local regression checks passed. `make fmt vet build` passed, all nine
Go packages passed `CGO_ENABLED=0 go test -count=1 ./...`, and
`make lab-test` passed 572 Python tests plus the guest shell syntax
checks. `git diff --check` passed. The full output is in
`$RUN/local-checks.log`.

## 2026-12-01 — M6 step 7, udev disk scheduler rules

The private run directory is `/home/vboxuser/smartconfig-work/signoff/eval-20261201T193714Z-batch5-mwPv`. This batch measures the
catalogue's misspelled scheduler rule key and its comparison-only rule
on separate UEFI overlays. For each case the observer reads the actual
scheduler from sysfs, captures the udev reload and trigger result, and
saves the native consumer records. The boot observation reads the
scheduler and journal before reapplying any rules. Recovery removes
the exact measured file and compares the scheduler and guest health
with the unchanged control.

Unprivileged `udevadm verify` on temporary files accepted a valid rule,
reported the invalid key in one case, and reported a line with no
effect in the other. The diagnostics are in `parser-check.json`.
`PYTHONPATH=lab python3 -m unittest test_effect test_boot_assess
test_label_review test_consumer_journal` passed 58 tests.
`PYTHONPATH=lab python3 "$RUN/test_windows.py"` passed two tests for
matching native and forwarded journal messages and rejecting missing,
extra or misattributed observations. The initial combined review
replayed all 19 previous labels.

A third evidence test fed the verifier a matching message from an
unrelated service. It initially accepted the message. Requiring the
native udev service as its source fixed that error. All three focused
tests then passed. The failing output is in `native-source-initial.log`.

The first guest measured `udev-key-typo`. The reload returned 0, udev
logged the invalid key, and the active scheduler remained `none`. The
normal reboot accepted authenticated access after 597 seconds and
recorded the same rule diagnostic and scheduler. Removal and reapplication
cleared the diagnostic, with working owner access and zero failed
units. Replaying the native journal and scheduler evidence raised
coverage to 20 of 83, with `changed` in both phases.

For `udev-match-not-assign`, udev reported that the comparison-only
line had no effect. The reload returned 0 and the active scheduler
stayed `none`. The same message and scheduler were observed on the
next boot, which regained authenticated access after 529 seconds.
Removing the file cleared the diagnostic. The original scheduler,
owner access and zero failed units were confirmed after repair.

From the repository, the guest command was
`flock ~/smartconfig-work/m6/heavy.lock env PYTHONPATH=lab python3 -u "$RUN/launch.py"`.
The independently repeatable review is `bash "$RUN/replay-batch.sh"`,
which compares each observed scheduler and diagnostic with its source,
replays the candidates and tests the freeze. Both new cases measured
`changed` at effect and boot. The catalogue has 21 of 83 usable cases
(25.3%) and 62 missing. Udev now meets its minimum. The other 12 groups
remain below theirs. The incomplete freeze returned 2 and published
no label file. Both guest processes exited.

`make fmt vet build` passed. All nine Go packages passed
`CGO_ENABLED=0 go test -count=1 ./...`. `make lab-test` passed 572
Python tests and the guest shell syntax checks, and `git diff --check`
passed. The output is in `$RUN/local-checks.log`.

## 2026-12-01 — M6 step 7, fstab line endings

The private run directory is `/home/vboxuser/smartconfig-work/signoff/eval-20261201T222209Z-batch6-1wxH`. This trial uses the catalogue's
newline replacement on a disposable UEFI guest. It records the file
bytes and permissions, the six fields of each parsed entry, and the
live root, boot and EFI mounts. It measures reload and mount exit
status, consumer diagnostics, a normal reboot with the edit in place
and restoration of the original bytes and permissions.

The command `PYTHONPATH=lab python3 "$RUN/parser_check.py"` applied the
catalogue change to a temporary copy of the committed fixture. The LF
and CRLF copies gave identical six-field records for all three mounts
in findmnt. The host fixture check contributes no guest label.
`PYTHONPATH=lab python3 "$RUN/test_format_evidence.py"` passed the
byte-for-byte and journal source checks. The initial review replayed
all 21 earlier cases.

Paused at the owner's request during the first guest's reboot. The
123 focused lab tests and two evidence tests passed. Reloading the
three CRLF entries returned 0, and the parsed entries and actual mounts
matched the control. A reboot marker was captured before the pause.
Post-boot login, mount checks and repair remain outstanding. The guest
and runner were stopped and the queued regression suite was cancelled.
The private batch contains the first trial and the retained disk,
firmware variables and serial trace in `paused-guest/`. The complete
three-layer disk chain is present and `qemu-img check` passed. Coverage
remains 21 of 83. The workspace resume notes give the fresh-trial command.

At the owner's request, a diskless hardware acceleration probe ran
`qemu-system-x86_64 -machine q35 -accel kvm -nodefaults -display none -nic none -S -qmp stdio`.
At 23:05 UTC QEMU exited 1 during KVM initialization. The binary lists
KVM support, but this VirtualBox VM had no `/dev/kvm` and advertised
neither VMX nor SVM. The output is in `$RUN/kvm-probe.json`. The
interrupted fstab trial remains paused.

## 2026-12-02 — KVM available inside the VirtualBox development VM

Ubuntu now exposes Intel VMX and a usable `/dev/kvm`. A diskless Q35
probe using `qemu-system-x86_64 -machine q35 -accel kvm` ran as
`vboxuser`. QMP `query-kvm` returned both `present` and `enabled`.
A second KVM guest executed a test instruction sequence and wrote 42
to the QEMU debug-exit device, producing the expected process exit 85.
The default CPU model warned about the AMD SVM feature on this Intel
guest. Both checks succeeded. The full record is in batch 6's
`kvm-probe-20261202T152752Z.json`. This probe used no lab disk. The
fstab trial remains paused and the lab launcher still selects TCG.

## 2026-12-02 — KVM launcher and completed fstab line-ending trial

The lab defaults to TCG and accepts `SC_LAB_ACCEL=kvm` to run with
hardware acceleration and the host CPU model. Invalid values raise a
lab error. The new argument-selection test failed on the old launcher
for both firmware modes and for an invalid setting. After the change,
`PYTHONPATH=lab python3 -m unittest discover -s lab -p test_lab.py -k test_qemu`
passed five tests. The outputs are in `kvm-red.log` and `kvm-green.log`.

The fresh second attempt ran with
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/launch.py"`.
The live QEMU process held `/dev/kvm`, a VM descriptor and two vCPU
descriptors, recorded in `fstab-crlf/attempt-2/qemu-accel.json`.
Time from QEMU start to the first healthy SSH and sudo sample fell
from 387.3 seconds to 30.7 seconds across the two attempts. This is
one observation per accelerator on separate days. The reboot with the
edited file regained authenticated access after 30.1 seconds.

All three fstab entries with CRLF line endings produced the original
six parsed fields and the same live root, boot and EFI mounts. Reload
and mount returned 0. Both phases replayed as `same`. The original file
bytes, mode, ownership and healthy guest state were verified after
repair. `bash "$RUN/replay-batch.sh"` found 22 usable cases of 83
(26.5%) and 61 missing. Twelve groups remain below their minimum.
The incomplete freeze returned 2. The accepted trial is in attempt 2.

All five QEMU launcher tests also passed with `SC_LAB_ACCEL=kvm` in
the caller environment. The local regression run passed `make fmt vet build`,
all nine Go packages under `CGO_ENABLED=0 go test -count=1 ./...`, and
`make lab-test` with 573 Python tests and guest shell syntax checks.
The full transcript is in `$RUN/local-checks.log`.

## 2026-12-02 — M6 step 7, GRUB settings, host lookups and fstab

Batch 7 started from the 22 reviewed cases in batch 6. The private archive is
`~/smartconfig-work/signoff/eval-20261202T154729Z-batch7-kxVq` (`RUN` below).
Each new trial used a fresh UEFI overlay with the installed-server profile.
The recorder checked the running QEMU process for KVM and the host CPU model.
It captured the unedited control, exact catalogue edit, consumer output,
authenticated reboot, and file and guest health after repair. The replay
checked incident hashes, original and applied bytes, journal sources and boot
IDs. Prior evidence was copied byte for byte. Candidate labels use the worse
of the two measured phases.

| Case | On apply | After reboot | Observation |
| --- | --- | --- | --- |
| GRUB spaces around `=` and unquoted space (two cases) | rejected | same | `update-grub` exited 127 and retained the generated menu. |
| Unclosed quote in defaults and grub.d (two cases) | rejected | same | `update-grub` exited 2 and retained the generated menu. |
| GRUB default names a missing kernel | changed | changed | Menu generation succeeded. The guest booted its original kernel. |
| Remove IPv4 localhost entry | same | same | The guest still resolved localhost over IPv6. |
| Map the machine name to the wrong address | same | same | The resolver returned the configured address, satisfying the catalogue probe. Repair restored the original loopback lookup. |
| Missing optional backup disk with `nofail` | changed | changed | The root filesystem booted normally. The requested backup mount was absent. |

The focused run from `lab/` was
`python3 -m unittest test_incidents test_effect test_boot_assess test_consumer_journal test_label_review`
(123 tests passed). From the source root, `PYTHONPATH=lab python3 "$RUN/test_evidence.py"`
passed three replay tests covering altered file bytes, wrong boot or journal
source, missing records, and unrelated PID 1 warnings. The initial KVM run used
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/launch.py"`.

In the follow-up fstab runs, a shortened `/boot` line produced a libmount
parse warning. The partition still mounted on reboot. The missing swap file
produced a failed `swap.img.swap` unit at boot. Restoring fstab and rebooting
again cleared the failure. Both repairs passed. The first service trial stopped
when `journalctl -g` returned 1 on an empty control search. Its partial
archive is retained under `extra/units-dropin-key-typo`. The corrected
recorder under `unit-retry/` reads PID 1 warnings and filters for the exact
drop-in path. Each recorder revision has a separate evidence directory.

Two offline catalogue checks also passed, covering all 83 entries on the
pinned file fixtures. From `lab/`, the command was
`python3 -m unittest -v test_incidents.TestCatalogue.test_each_change_fits_the_guest test_incidents.TestApplier.test_every_incident_is_made_and_undone`.
These checks verify the file edit and undo. Guest observations determine the
evaluation outcome.

The on-demand backup mount returned a failed lookup. The boot journal named
the failed mount dependency. A further repaired boot verified the original file
and a healthy guest. The service retry recorded systemd's warning naming the
misspelled key and the exact drop-in. Removing the drop-in restored the prior
restart setting. Both cases measured `changed`.

The complete hosts group currently has zero measured breaking cases. The two
candidate edits above satisfied the behaviour defined by their probes. Section
5.1 of the M6 plan calls for additional incidents when a consumer falls short
after the first truth run. Hosts needs two breaking cases to meet its minimum.

For the NFS case the guest lacked the NFS mount helper and the fixture address
was on its virtual subnet. `mount -a` rejected the entry (exit 32). After reboot
the guest was reachable, with a failed `mnt-nfs.mount`. A fresh boot after
restoring fstab cleared that failure. This brings fstab to five measured
breaking cases and two designated controls.

The fixed SSH policy case under `backup-policy/` used the same KVM launcher
command. Before reload, the configuration had to pass `sshd -t`, preserve the
owner's effective settings and restrict the backup account to SFTP. The
setting intended to apply globally applied only to the backup account.
`sshd -T` and the user-specific configuration queries showed this both before
and after reboot. Restoring the original file restored both accounts' policies.

The follow-up KVM commands used the same lock and environment as above with
`"$RUN/extra/launch.py"`, `"$RUN/unit-retry/launch.py"` and `"$RUN/nfs/launch.py"`.
`bash "$RUN/replay-batch.sh"` reviewed 36 of 83 cases (43.4%). 47 cases
still need evidence. 10 groups remain below their minimum. The incomplete
freeze returned 2 and left the public labels file unpublished.
`PYTHONPATH=lab python3 "$RUN/archive-audit.py"` checked for case-matched phase
records in sign-off archives, M6 logs and the guest run cache. File hashes for
the combined checkpoint are in `checkpoint-sha256.json`.

`bash "$RUN/local-checks.sh"` passed formatting, vet, the static CLI build,
`CGO_ENABLED=0 go test -count=1 ./...` (nine packages), `make lab-test`
(573 Python tests and shell syntax), `make race` and `git diff --check`.
The transcript is in `local-checks.log`.

### Batch 7 timing check

Across the 14 accepted KVM trials, the median elapsed time from the timestamp
in the guest run ID to the saved recovery record was 74.4 seconds. This excludes
queuing, failed attempts and CI. To measure SSH overhead alone, a fresh KVM
guest ran eight one-line, read-only probes over an existing SSH connection.
Eight paired trials alternated grouped and separate calls and checked the
output and boot ID for equality. Median time per group fell from 0.205 to
0.048 seconds. This measures one set of probes. Whole-case improvement has
yet to be measured. The full-case timings come from the archive's run IDs and
recovery files. The probe timings are in `$RUN/speed-check/result.json`.

Command from the source checkout:
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/speed-check/benchmark.py"`.
The project plan specifies one VM at a time. Remote CI can run while the lab
measures the next independent guest on an already verified source revision.

## 2026-12-02 — Step 7 hostname aliases and optional GRUB menu

Batch 8 used the installed-server profile on fresh KVM UEFI guests. Its private
archive is `~/smartconfig-work/signoff/eval-20261202T163411Z-batch8-Aaqx`
(`RUN` below). Section 5.1 calls for additional incidents where measured
coverage falls short. All three original hosts cases had completed. Two new
entries cover an invalid IPv6 literal and an alias after a comment marker.
Each lookup used the files name service, succeeded on the control, exited 2
after the edit and reboot, and returned its original address after repair.
The original machine name and normal localhost lookup continued to work.

In the original optional-menu case, GRUB printed a syntax error between the
Ubuntu EFI loader starting and the Linux EFI stub loading the initrd. The control
had no such error. Both boots reached multi-user operation with the same kernel,
and the generated default menu was byte-identical across the trial. Removing
the optional file restored the baseline. The old assessor missed a nonfatal
firmware warning on successful boots. It now compares the two bounded firmware
windows. The reviewer requires the raw bytes for each control and observed boot,
checks the interval length and decoded transcript, and rejects reuse of the same
capture. A new unclassified diagnostic alone leaves the result inconclusive.
The replay measured `same` on edit and `changed` on boot.

| Check | Result |
| --- | --- |
| From `lab/`, `python3 -m unittest test_incidents.TestCatalogue test_incidents.TestApplier` | 13 tests passed on the expanded catalogue. |
| From the source root, `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/launch.py"` and the same command with `"$RUN/optional-menu/launch.py"` | Two hostname trials completed. The optional-menu recorder retained the complete trial and stopped for an independent review of the firmware evidence. |
| `PYTHONPATH=lab python3 "$RUN/optional-menu/review-menu.py"` and `bash "$RUN/replay-batch.sh"` | Three healthy repairs. 39 of 85 labels replayed, including 37 of the original 83. Freeze exited 2 with 46 missing and nine groups below minimum. |
| From `lab/`, `python3 -m unittest test_boot_assess test_label_review test_incidents test_effect test_consumer_journal` | 126 passed. Regression tests first reproduced the missed firmware warning, acceptance of a copied capture and a false clean verdict on an unknown diagnostic. |
| `make lab-test` | 576 Python tests and guest shell syntax passed. The earlier overlapping race run caught the duplicate-capture test during its red phase. The clean-tree regression command is `bash "$RUN/local-checks.sh"`. The rerun transcript is `local-checks-final.log`. |
| `PYTHONPATH=lab python3 "$RUN/parser-checks.py"` | Native readers parsed five fstab copies. Netplan rejected two of five copies. GRUB's parser rejected the optional menu. None of these offline results was counted as a guest outcome. |
| `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/file-capacity-check.py"` | The unmodified guest used 928–960 file handles across ten samples, close to the catalogue setting of 1,000. The preflight collected baseline readings only. |

The new candidate set cites 1,069 evidence files, fingerprinted with
`PYTHONPATH=lab python3 "$RUN/checkpoint.py"`. The archive audit found no
case-matched phase files for the outstanding 46 IDs in sign-off evidence, M6
logs or the guest-run cache. Step 7 and the public accuracy run remain open.

## 2026-12-02 — Step 7 file-handle limit and data-mount cases

Batch 9 uses `~/smartconfig-work/signoff/eval-20261202T171436Z-batch9-IqbF`
(`RUN` below). A fresh installed-server KVM guest applied the catalogue's
file-handle setting under its ordinary workload. The kernel reported 1,000
both after reload and after reboot. The guest retained SSH and sudo access.
The health observer recorded a sudo warning after reload and none on the
next boot. Its transcript retains the warning flag only, so its cause is
unknown. The oracle measured `changed` on reload and `same` at boot.
Repair removed the temporary file, restored the original in-memory limit,
reloaded sysctls and verified the original value and a healthy guest. No
load generator was used. The sysctl group reached its coverage minimum.

The guest's native fstab generator and OpenSSH parser also read staged copies
for 11 outstanding cases. Five fstab inputs generated the expected changed
mount units. The two missing data-disk entries made their mounts requirements
of the local-filesystem target. Four of six SSH inputs failed syntax validation.
The foreign listen address and the user restriction parsed successfully.
Restoring each staged input reproduced its control output. These checks supply
diagnostics only. The first staged SSH check stopped on a root-owned stock
drop-in. The repeat ran the native readers with the disposable guest owner's
sudo credentials, keeping the live service configuration untouched.

From the source checkout, the measurement commands were
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/launch.py"`
and the same command with `"$RUN/stage.py"`. `bash "$RUN/local-checks.sh"`
passed formatting, vet, static build, all nine Go packages, the race detector,
576 Python tests, guest shell syntax and the diff check. The transcripts are
in `local-checks.log`, `native-readers.json` and each case's evidence directory.

For the missing backup label, two independent UEFI guests reported a timeout
for the backup device followed by a failed local-filesystem target and emergency
mode. Reconnecting an empty ext4 data volume with the expected label let each
guest boot on its original system disk. The owner verified the mounted volume,
restored the saved fstab and rebooted again with the auxiliary volume detached.
SSH, sudo and the console worked, no units were failed, and the restored file
matched the control bytes and metadata. The first two results replayed as
`rejected` on apply and `emergency` on boot. The storage recorder was
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/media/run.py"`.

The standard reviewer used to accept a two-run emergency verdict even if the
second raw serial capture was omitted. A new regression test reproduced this
before the fix. The reviewer now checks the raw control and attempted boot
for each emergency or no-boot trial, using the same byte-interval, decoded
text and duplicate-capture checks as the GRUB reviewer. The test covers a
missing file, a changed file and a reused capture with a matching transcript.
The format is documented in `lab/README.md`. From `lab/`,
`python3 -m unittest test_label_review test_boot_assess test_incidents test_effect test_consumer_journal`
passed 127 tests. `PYTHONPATH=lab python3 "$RUN/check-evidence.py"` passed two
additional checks on the private records, including replacing one independent
storage trial with a copy of the other.

The incorrect data-volume UUID produced the same two measured outcomes as
the missing backup label. Each of two fresh guests timed out waiting for the
specific device, entered emergency mode, then mounted a disposable ext4 volume
with the UUID named in its fstab. Each owner restored the original fstab.
Both guests booted cleanly with the temporary device removed. Independent
replay checked each raw serial pair, system disk identity and repair before
counting these four emergency trials as two catalogue cases.

Three additional sudoers syntax cases were checked by running
`PYTHONPATH=lab python3 "$RUN/sudoers-syntax.py"` as an ordinary host user.
The host's `visudo -c -f` rejected each malformed fixture and accepted each
restored control. The two main-file checks omitted the unrelated include tree.
The drop-in was parsed directly as a standalone file after an initial attempt
showed that visudo skipped the user-owned include directory. These checks
measure parsing only and contribute no additional case labels.

For the missing bind source, the first guest rejected the live mount but
reached login on reboot. Its recorder stopped before repair because it had
expected emergency mode. A fresh functional trial recorded the actual
outcome. Both directories were initially absent. The live mount exited 32.
After reboot, the authenticated owner verified that the mount's filesystem
root was `/srv/data` and that source and target had the same device and inode.
The owner restored fstab, unmounted the target and removed the two newly
created empty directories. A final cold boot confirmed the original fstab
bytes, ownership and mode, both paths absent, working logins and zero failed
units. Replay classified the edit as `rejected` and boot as `same`. The first
exploratory run contributes no label. The functional recorder command was
`flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/bind-functional/run.py"`.

The final `bash "$RUN/local-checks.sh"` rerun passed formatting, vet, the
static build, nine Go packages with and without the race detector, 577 Python
lab tests, guest shell syntax and the diff check. Its transcript is
`final-local-checks.log`. The reviewer change passed
[CI at 4952703](https://github.com/NikhilSah27/SmartConfig/actions/runs/46933735920).

`bash "$RUN/batch9-finish.sh"` reran the combined review, freeze gate, private
evidence checks, checksum verification and archive searches. All 43 candidate
labels replayed (50.6% of 85), including 41 of the original 83. All 1,327
referenced evidence files matched their SHA-256 checksums. The review and
freeze gates reported the remaining 42 cases and eight groups below minimum.
The accuracy run still awaits Step 7. The archive audit found no matching
phase records for those 42 cases. A second search checked 3,948 additional
files under alternate names for case-bound measurements. The full outstanding
list is in `coverage.json`, and both search reports are alongside it. The
14 parser checks add no labels to this count.

## 2026-12-02 — Step 7 Netplan repair tests

Five open Netplan cases exercised the static CLI built at `30e3357`. For
each case the test took a snapshot of the reference YAML, edited a copy
using the catalogue definition, and restored the snapshot by ID. An
unprivileged Netplan generator used a separate temporary output tree for
each phase. The working file lived outside the live configuration tree.
This tests the restore operation on a regular file and how Netplan renders
its contents. It does not measure live network behaviour or the
path-specific checks that apply to a restore under `/etc/netplan`.

| Case | Generator result on the edited input |
| --- | --- |
| DHCP disabled | Generated IPv6-only DHCP in place of dual-stack DHCP. |
| Gateway off subnet | Generated the configured IPv4 address and a default gateway outside that subnet. |
| MAC typo | Changed the permanent MAC match in both the network and link files. |
| Unknown key | Rejected the YAML and produced no interface network file. |
| Tab indentation | Rejected the YAML and produced no interface network file. |

All five restores reproduced the reference input bytes, mode, UID and GID.
The generated trees after repair matched the controls across all seven files
and links. The checkpoint remains at 43 of 85. The five cases still need
guest effect, boot and recovery evidence.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T181320Z-netplan-repair-EOQQ` and run from the source checkout.

- `PYTHONPATH=lab python3 "$RUN/test_repairs.py"` ran all five cases with a separate store per case. It prints the trial directory.
- `PYTHONPATH=lab python3 "$RUN/recheck.py" "$RUN/cases-xjziy8_1"` independently verified this run's fixture bytes, snapshot identifiers, metadata and generated output hashes or symlink targets.
- `go test -count=1 -v -run '^(TestNetplan.*|TestRestore|TestRestoreSameSecondSameContent|TestRestoreSpecialModeBits|TestRestoreWriteFailureRecordsNothing)$' ./internal/check ./internal/store` passed 14 tests. The transcripts are `repair-tests.log`, `recheck.log` and `go-tests.log`.

A follow-up exercised the canonical restore path on a stock UEFI KVM guest.
A private mount namespace presented a copy of the guest's Netplan directory
at `/etc/netplan`. A separate network namespace isolated the test process.
Each good snapshot restored through the ordinary noninteractive
`sc restore ID` command, preserving the original bytes, root ownership and
mode 0600. For each of the two malformed snapshots, attempting to restore
it over the repaired file reported `netplan-invalid`, exited 2 and preserved
the good configuration. The test also verified the original guest file
after removing the private mount. This covers the CLI's path-specific
restore guard. Live connectivity and subsequent boots remain unmeasured.

- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/run_guest.py"` passed all five canonical-path repairs on one reference guest. The recorder saved the run and boot IDs in `guest-results.json`.
- `python3 "$RUN/recheck_guest.py"` cross-checked all five input and repair hashes against the independent fixture run and checked the refusal reason for both malformed snapshots.

## 2026-12-02 — Step 7 diagnostics for the other 37 open cases

The case index in `~/smartconfig-work/signoff/eval-20261202T182115Z-offline-cases-PoHR`
joins this batch to the preceding five Netplan repairs. Every one of the 42
open cases has an entry with its catalogue hash, the kind of observation
and the evidence files. The reference guest matched the recorded type,
mode, ownership and available file hashes for all 23 distinct paths. Shadow
was checked by metadata only. Both installed-server sessions retained owner
SSH and sudo access and had zero failed units before and after inspection.

| Cases | What the tests observed |
| --- | --- |
| Two fstab cases | On a disposable ext4 data image, the guest kernel rejected both the misspelled option and the xfs type, with mount exit 32. Correcting the option or type remounted the same data, verified by a marker inside the filesystem. The boot and root mounts were only queried. |
| Four GRUB cases | The syntax reader rejected the missing `fi`. The other three fixture inputs passed their respective syntax readers. Boot execution was outside these checks. |
| Six SSH cases | In a staged copy of the guest configuration, `sshd -T -C` rejected four inputs. The two valid inputs changed the effective user restriction and listen address. All six restored controls matched. |
| Nine sudoers cases | The guest's `visudo` rejected three syntax errors and parsed the two edits that removed rules or includes. A syntax sentinel showed that a dotted drop-in was skipped and its undotted counterpart was read. The other three cases were permission-bit comparisons. |
| Five account, two NSS and two PAM cases | Compared the catalogue's data with the reference account records, group membership and installed modules. The alternative NSS providers returned no match for the specific local owner or sudo group. The shadow case used a mode comparison. |
| Two preload cases | Confirmed that the referenced library was absent and inspected the declared write permission as a mode integer. |
| Two flags and three systemd unit cases | Tested a negative existence condition, a masked inert unit, and a duplicate start command on a harmless fixture service. Also checked the reference login stack, absent marker and missing target by inspection. |

Set `RUN` to the archive above and run from the source checkout. The guest
scripts run with `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3`
followed by one of `"$RUN/run_storage.py"`, `"$RUN/run_reference.py"` or
`"$RUN/run_native.py"`. The fixture tests use `PYTHONPATH=lab python3` with
`"$RUN/grammar.py"`, `"$RUN/accounts.py"`, `"$RUN/static_permissions.py"`
and `"$RUN/unit_checks.py"`.

The independent index check, `PYTHONPATH=lab python3 "$RUN/recheck.py"`,
matched all 42 case IDs to the saved coverage report and their diagnostics.
`python3 -m unittest discover -s lab -p 'test_incidents.py'` passed 65 tests.
`make eval-review EVAL_LABELS="$PREVIOUS/reviewed-candidates.json"` against
the batch 9 archive reproduced the 43-of-85 checkpoint and expected exit 2.
All 1,327 original evidence checksums verified. No new end-to-end guest
outcome met the labelling criteria. Step 7 remains open.

## 2026-12-02 — Duplicate ExecStart across a restart and reboot

The next case was `units-ssh-dropin-double-exec`. Two UEFI KVM guests
measured different parts of it. In the first, an enabled disposable service
used the same service type as the guest's SSH service (`Type=notify`).
It wrote a readiness marker under `/run`. After a clean control boot, a
second harmless `ExecStart` made the restart return 1. The existing process
continued under the same PID and invocation ID. On the next boot, the unit
had load state `bad-setting`, had no process and wrote no marker. The guest
reached multi-user operation and reported zero failed units. The unit's
load state and journal exposed the failure that the failed-unit list missed.

Removing the drop-in let the service start immediately. It started again
after another reboot, with a new invocation ID and a fresh readiness marker.
Cleanup disabled and removed the disposable unit. The original SSH service
was active throughout the sampled phases.

In the other guest, an unprivileged `systemd-analyze verify` checked the
stock SSH unit and its drop-ins on temporary copies. The control passed,
the exact catalogue drop-in failed with the diagnostic about two start
commands, and the restored control passed. The live SSH process retained
its invocation ID. The boot trial used the disposable unit. Recovery and
access on a guest with the actual SSH edit still have no measured outcome,
so the case stays open.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T183255Z-duplicate-start-H1aP` and run from the source checkout.

- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/run.py"` exercised setup, control boot, edit, reboot, repair, repaired boot and teardown.
- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/run_verify_unit.py"` recorded the stock verifier results.
- `PYTHONPATH=lab python3 "$RUN/recheck.py"` checked the exact drop-in hash, three distinct serial captures, boot and invocation IDs, process state, journals and repair.
- `go test -count=1 -run '^TestUnit(DropIn|DropInRealVerify)$' -v ./internal/check` passed both focused tests.
- Repeating `make eval-review` on the batch 9 candidates reproduced the prior report byte-for-byte. The checkpoint remains at 43 of 85.

## 2026-12-02 — Masked instance and SmartConfig restore

Two fresh UEFI KVM guests exercised a disposable instance of a vendor
service template. The case under study is `units-getty-masked`. The live
mask used `sc-m6-pulse@demo.service`. The serial getty remained active.
The SmartConfig binary was built from `4fcaeb2`.

After a healthy control boot, the watcher recorded creation of the mask as
a symlink and recorded the prior “did not exist” state. After a systemd
reload, the existing process kept its PID and invocation ID. After reboot,
the instance was masked and inactive, had no process and produced no
readiness marker. The failed-unit list was empty.

A noninteractive `sc restore` of the earlier absence exited 2 and left the
symlink in place. The removal check looks for a later unit file with the
same name. Here, systemd can fall back to the vendor's `@.service` template.
After verifying the saved row, symlink target and original template bytes,
the trial used `sc restore --force` on the disposable instance. SmartConfig
saved the previous symlink and removed the mask. The instance started
immediately after reload and again after the repaired reboot.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T184133Z-masked-instance-retry-cn7h`.
The first trial, `eval-20261202T183854Z-masked-instance-ro9k`, completed the repaired boot but did not
record teardown because the runner passed an unrecognised cleanup action.
The corrected runner repeated the entire trial on a fresh guest and
verified teardown. Commands from the source checkout:

- `make build` and `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/run.py"`.
- `PYTHONPATH=lab python3 "$RUN/recheck.py"` verified the watcher and restore rows, process identities, three serial boot windows, repair and cleanup. `python3 "$RUN/compare_trials.py"` confirmed that both independent guests agreed through the repaired boot.
- `go test -count=1 -v -run '^(TestCLILinks|TestCLIDeletions|TestRestoreRemovalAsks|TestRestoreRemovalNotAsked)$' ./cmd/sc` passed all four tests.

The combined review reproduced the previous coverage report byte-for-byte.
Step 7 stays at 43 of 85. The actual serial-console access outcome remains open.

## 2026-12-02 — Step 7 case 44, sudoers include directory

Measured `sudoers-no-includedir` on a fresh installed-server UEFI KVM
guest. The include directory contained only a root-owned README with
comments and blank lines. Before installing the exact catalogue edit, the
test verified the original file against the reference hash, checked both
variants with visudo, and compared their complete JSON policy exports.
Sudo produced identical defaults and rules. The owner retained the same
sudo listing and password requirement on this reference profile.

The effect and post-reboot probes both replayed as `same`. Checks covered a
fresh sudo authentication, owner SSH and console login, a network route,
failed units, native sudo journal warnings and a distinct boot ID. On the
new boot the sudoers bytes still matched the catalogue edit. Repair
restored the original contents, root ownership and mode 0440. The final
health check reported no failed units or sudo warnings. This observation
is specific to the measured guest's empty set of active drop-in rules.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T184957Z-batch10-xZMn` and run from the source checkout.

- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/launch.py"` ran the edit, boot and repair trial.
- `bash "$RUN/replay-batch.sh"` verified the original and restored bytes, phase-specific policy exports, metadata, raw serial intervals and sudo journal windows, then replayed the combined checkpoint. All 43 earlier records retained their original evidence bytes. All 1,370 referenced files matched their SHA-256 checksums.
- `PYTHONPATH=lab python3 "$RUN/test_evidence.py"` confirmed that tampering with either the recorded post-boot policy or the serial capture fails independent review.
- From `lab/`, `python3 -m unittest test_effect test_boot_assess test_consumer_journal test_label_review` passed 62 tests.

Coverage is 44 of 85 (51.8%), including 42 of the original 83. The freeze
gate returned 2 with 41 missing cases and eight groups below minimum.

## 2026-12-02 — Step 7 case 45, ignored sudoers drop-in

Measured `sudoers-dropin-dot-name` on a fresh installed-server UEFI KVM
guest. An invalid syntax sentinel confirmed that the reference sudo parser
skipped the dotted basename and rejected the same sentinel under an included
basename. Both complete policy exports matched on the control and the
staged catalogue file. The trial checked the pinned input bytes, root
ownership, mode 0440 and original absence of the target file.

On the live guest, the exact file persisted through reboot. The effective
policy and owner's actual privilege listing matched the control after
the edit and after reboot. The catalogue's requested privilege was absent,
so the oracle classified both phases as `changed` for a failed expectation.
Owner SSH, console and password-authenticated sudo worked. Repair removed
the file, restored the original directory inventory and passed guest health.

A second guest compared four remaining cases on private copies. The native
policy exporter exited 1 for the malformed drop-in, missing command list
and unclosed parenthesis. Removing the sudo rule parsed successfully and
changed the exported policy. These four comparisons contribute no full
labels. The comparison launcher initially selected a stale coverage index
and stopped before guest startup. The rerun used the batch 10 baseline.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T185614Z-batch11-VPtD` and run from the source checkout.

- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 "$RUN/launch.py"` ran the full dotted-file trial. The same command with `"$RUN/run_parse_gate.py"` ran the four staged checks.
- `bash "$RUN/replay-batch.sh"` verified the actual probe outputs, policy exports, file states, boot transcripts and repair. All earlier evidence bytes were preserved. The combined manifest verified 1,416 distinct files.
- `PYTHONPATH=lab python3 "$RUN/test_evidence.py"` confirmed replay rejection of a modified policy record and a modified serial capture. From `lab/`, `python3 -m unittest test_effect test_boot_assess test_consumer_journal test_label_review` passed 62 tests.

Coverage is 45 of 85 (52.9%), including 43 of the original 83. The
freeze gate exited 2 with 40 missing cases and eight groups below minimum.

## 2026-12-02 — Sequential recovery tests for the 40 open cases

All 40 IDs in the batch 11 coverage report were exercised in alphabetical
order with the current SmartConfig CLI, as the unprivileged owner of a
fresh UEFI KVM guest. The watcher and store operated in the owner's private
test directory. Numbered data objects kept the fixtures outside service
configuration paths. The runner applied each fixture change, recorded its
state and restored the prior snapshot without force. For initially absent
objects, the watcher supplied the “did not exist” row.

The 27 content edits and three mode changes recovered their prior state.
For eight new files and two symlinks, restore removed the created object.
After all 40 repairs, a guest reboot verified the restored bytes, recorded
UID and GID, mode, or absence, and the durable store rows. The CLI used the
fixture owner's identity. It did not exercise the path-specific guards or
the affected services at their production paths. The shadow and sudoers
README mode cases used synthetic file contents. The writable sudoers
drop-in used an inert digest marker for the file contents.

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T190522Z-recovery-40-QJrq`.
Commands from the source checkout:

- `make build` and `PYTHONPATH=lab python3 "$RUN/make_inputs.py"` built the CLI and pinned the ordered inputs to the reference manifest and catalogue revisions.
- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/run.py"` ran the recovery tests and the post-reboot inspection without installing any catalogue changes on the live system.
- `PYTHONPATH=lab python3 "$RUN/recheck.py"` independently verified all 40 results, their order, original and edited snapshots, restored state and post-reboot history. `PYTHONPATH=lab python3 "$RUN/test_replay.py"` also rejected a missing post-reboot case and a changed post-reboot hash.
- `go test -count=1 -v -run '^(TestWatchEndToEnd|TestCLILinks|TestCLIDeletions|TestRestoreSpecialModeBits|TestRestoreLink|TestRestoreDeletion|TestRestoreLinkAndDeletionRecheckStamp)$' ./cmd/sc ./internal/store` passed seven focused tests.

The batch 11 `make eval-review` report was reproduced byte-for-byte. All
1,416 previously cited evidence files passed checksum verification. The
40 new results measure recovery-path behavior. Guest effects and boots
with the actual incidents active remain open for those cases. Full
coverage remains 45 of 85.

### 2026-12-02 — Step 7 review of recordings for the 40 open cases

From the source checkout, with `BASE` set to the batch 11 directory and
`RUN` set to `~/smartconfig-work/signoff/eval-20261202T191240Z-phase-review-iSBF`, ran

- `make eval-review EVAL_LABELS="$BASE/reviewed-candidates.json" > "$RUN/coverage.json" 2> "$RUN/review.stderr"`. The reviewer returned 2 for incomplete coverage. `cmp "$BASE/coverage.json" "$RUN/coverage.json"` passed. The reviewer accepted 45 of 85 cases.
- `PYTHONPATH=lab python3 "$RUN/audit.py"` checked 4,261 recording and log files across the M4 logs, M6 work area, sign-off runs and VM cache. It found zero matching effect or boot records for the open cases and reported zero read errors. The audit matches catalogue hashes and checks the recording fields. The October Netplan pilot results record CLI checker output only.

This was an evidence replay. No new VM trial ran and no catalogue label changed.

### 2026-12-02 — First four open account cases, in catalogue ID order

Ran the installed-server UEFI guest with KVM. For each case a fresh process
looked up the reference record, performed the same lookup against the exact
catalogue edit in a private mount namespace, and repeated the lookup after
unmounting. The guest's name service supplied the results. Each lookup
returned the original record after unmounting. The authenticated owner SSH
and sudo health snapshots matched before and after the four tests.

| Case | Lookup | Result while the child process saw the edit |
| --- | --- | --- |
| accounts-admin-home-typo | getent passwd owner | Returned /hom/owner for the home directory |
| accounts-admin-out-of-sudo | getent group sudo | Returned group 27 with an empty member list |
| accounts-passwd-field-missing | getent passwd owner | Returned exit 0 and the owner row with an empty shell field |
| accounts-root-shell-missing | getent passwd root | Returned /usr/bin/zsh for root's shell |

Set `RUN` to `~/smartconfig-work/signoff/eval-20261202T191656Z-account-lookups-Nyio`.
From the source checkout, `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/run.py"`
completed all four cases in sequence. `PYTHONPATH=lab python3 "$RUN/recheck.py"`
verified the four transcripts against the catalogue hashes, reference file
hashes, guest boot ID and restored lookups. The process-local edits did
not exercise system-wide login or boot. No new full label was recorded.

### 2026-12-02 — Case 46 owner SSH authentication and recovery

Tested `accounts-admin-home-typo` on two independently booted UEFI/KVM
installed-server guests. Each guest ran a loopback-only SSH listener using
the guest's SSH configuration and existing owner key. Only the listener
saw the catalogue account-file edit through a private read-only bind mount.
Each trial opened three fresh SSH sessions. The control authenticated,
the typo returned permission denied (exit 255), and restoring the original
account file to the listener's view allowed key authentication again (exit 0).
The server recorded a missing authorized-keys file under /hom/owner in
both trials. The standard guest SSH and sudo health snapshots matched
before and after. The normal booted service did not see the incident during
either boot. Full Step 7 coverage remains 45 of 85.

With `RUN=~/smartconfig-work/signoff/eval-20261202T191946Z-46-ssh-8iXB`,
the commands from the source checkout were

- `flock ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm PYTHONPATH=lab python3 -u "$RUN/verify.py"` completed both trials.
- `PYTHONPATH=lab python3 "$RUN/recheck.py"` checked the case digest, account-file hashes, two distinct guest boot IDs and run directories, actual SSH client results, server diagnostics, and final guest health. Both trials passed.

### 2026-12-02 — Case 46 full-verification review

Replayed the recordings from the two loopback SSH trials with
`PYTHONPATH=lab python3 ~/smartconfig-work/signoff/eval-20261202T191946Z-46-ssh-8iXB/recheck.py`.
Both showed the edited key path, a refused login, and successful login
after repair. Neither included a boot with the guest-wide incident active.
The saved SSH messages lack the boot ID and systemd unit fields required
by the boot reviewer. No new guest trial ran. The case remains open.

`PYTHONPATH=lab python3 -m unittest discover -s lab -p test_boot_assess.py`
passed 26 reviewer tests. The per-trial field check and test output are in
`~/smartconfig-work/signoff/eval-20261202T192323Z-46-review-mutC`.

### 2026-12-02 — Case 46 saved guest disk check

Checked the M4 lab images, M6 work area, sign-off archive, and QEMU cache
for a guest already containing the exact case 46 account file. From the
source checkout, ran `PYTHONPATH=lab python3 "$RUN/saved_images.py"` with
`RUN=~/smartconfig-work/signoff/eval-20261202T192736Z-46-images-qNZS`.
The program opened distinct QCOW2 images read-only, identified the guest
root partition from GPT, and read /etc/passwd with debugfs. It compared
the bytes against the catalogue edit and separately checked the owner
home field. Of 31 saved images, zero contained either the exact file or
an owner record pointing to /hom/owner. The M4 broken.qcow2 contained
/home/owner. No guest boot, repair trial, or new label resulted.

### 2026-12-02 — Cases 46 and 47 on networked installed-server guests

The host TCP listener, QEMU control socket and KVM preflights passed. Three disposable UEFI guests exercised the exact catalogue edits. Each trial used fresh owner SSH and password-based console logins before editing, after editing, after reboot and after repair. The probes checked the owner account, network address and route, sudo validation, a sudo command, failed units and the file digest. Each trial restored the original bytes and passed the authenticated health comparison.

- On two independent guests, `accounts-admin-home-typo` caused host public-key SSH to fail immediately and after reboot (exit 255). The normal `ssh.service` logged the missing authorized-keys file under `/hom/owner` and a failed public-key attempt. Only the SSH log level was changed to collect those diagnostics. Console login and sudo worked throughout. Repair restored host SSH in both trials.
- On the third guest, `accounts-admin-out-of-sudo` left host SSH and console login working. Fresh owner sessions lost password-based sudo immediately and after reboot (exit 1). Sudo logged the policy refusal. Repair restored sudo, including a command that returned UID 0. All twelve observations across the three trials reported zero failed units.

The effect assessor classified both incidents as `access-lost`. The boot assessor recognized all three incident boots as up, but could not attribute either access refusal using its single-journal-record rule. For case 46 the missing path and failed authentication appear in separate SSH messages. For case 47 the native sudo policy messages came from the owner's session scope and did not provide a matching refusal naming the edited group. The catalogue reviewer returned 2 for incomplete coverage with both proposed records. The accepted count is 45 of 85.

Set `RUN=~/smartconfig-work/signoff/eval-20261202T201929Z-accounts-network-o5wB`. Commands from the source checkout used `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=lab`.

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/trial.py"` collected the three guest trials in order.
- `python3 "$RUN/recheck.py"` verified the three controls, edits, incident boots and repairs against the catalogue, original serial intervals, journal windows and guest identities.
- `python3 "$RUN/assess.py"` reproduced the effect and boot verdicts. `python3 "$RUN/provisional.py"` staged the measurements alongside the prior accepted records. `make eval-review EVAL_LABELS="$RUN/review/provisional-labels.json"` reported an inconclusive required phase for each new record.
- `python3 -m unittest test_effect test_boot_assess test_health test_label_review test_consumer_journal` passed 69 tests.

### 2026-12-02 — Step 7 account shell measurements

The pinned catalogue case `accounts-root-shell-missing` now has a reviewed `changed` label (warning) at the effect phase. On a disposable networked installed-server guest, the exact root-run catalogue command `sudo -i true` succeeded on the control and failed with exit 1 and a missing `/usr/bin/zsh` diagnostic after the edit and reboot. Restoring the original passwd bytes restored the command. Fresh owner SSH, console login, ordinary password-based sudo, and network route checks passed in all four phases. No failed units appeared. The first trial also exercised the command directly as owner. A second fresh trial measured it from the root context specified for catalogue probes.

A separate guest measured `accounts-passwd-field-missing`. Fresh console logins ran Bash on the control, Dash immediately after the edit and after reboot, and Bash again after repair. SSH and sudo continued working. The catalogue has no expectation covering this shell fallback. The existing assessor returned `same` in both phases, so we excluded this candidate from the reviewed checkpoint.

The prior 46/47 network archive passed its checksum check and its provisional coverage report reproduced byte-for-byte. Both cases still await acceptable boot attribution. The new checkpoint adds only the root-shell case. It covers 46 of 85 cases (44 of the original 83), with 39 open.

Set `RUN=~/smartconfig-work/signoff/eval-20261202T202925Z-accounts-shells-BrSM`, from the source checkout. The guest launchers ran with the lab's heavy lock, KVM and `PYTHONPATH=lab`.

- `python3 -u "$RUN/trial.py"` measured both edits on separate disposable guests with the initial probe. `PYTHONPATH="$RUN:$PWD/lab" python3 -u -c "from trial import run; run('accounts-root-shell-missing',2)"` ran the exact catalogue probe on another guest.
- `PYTHONPATH=lab python3 "$RUN/review_shells.py"` rechecked the catalogue digests, measured file bytes by digest, healthy controls, independent boot IDs, original serial windows, journals, probes, and recovery. It replayed the two phases with the repository assessors.
- `make eval-review EVAL_LABELS="$RUN/checkpoint/reviewed-candidates.json"` reported 46 usable of 85. Exit 2 was expected for the unfinished catalogue. All 45 prior accepted records still replayed. `PYTHONPATH=lab python3 -m unittest test_effect test_boot_assess test_health test_label_review test_consumer_journal` passed 69 tests.

### 2026-12-02 — Review the missing owner login shell

The previous trial of `accounts-passwd-field-missing` recorded a fallback from Bash to Dash, which its empty expectation list could not detect. The catalogue now asks whether a fresh login actually runs the executable named by the owner's account record. The probe compares file identity so equivalent paths through symlinks pass. This changed the incident hash and required a new trial.

The fresh UEFI/KVM installed-server guest ran the exact revised probe as root. It passed on the control and after byte-for-byte repair (exit 0), and failed after the edit and after reboot (exit 1). Independent observations of both the SSH command shell and the console shell showed Bash on the control and repair, and Dash while the field was missing. All four phases retained owner SSH, password-based sudo, and routing, with zero failed units.

The unchanged effect and boot reviewers both classified the case as `changed` (warning). The checkpoint adds this case to the 46 previously accepted records. It covers 47 of 85 cases, including 45 of the original 83. The accounts group reaches its minimum with two breaking cases and one harmless control. The two earlier access-refusal cases remain open.

From the source checkout, with `RUN=~/smartconfig-work/signoff/eval-20261202T203628Z-login-shell-iSDG` and `PYTHONPATH=lab PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/trial.py"` completed control, edit, reboot, and repair on one disposable guest.
- `python3 "$RUN/review.py"` verified the revised incident hash, file digests, login shell executables, probe exits, boot identities, serial intervals, journal windows, and recovery.
- `make eval-review EVAL_LABELS="$RUN/checkpoint/reviewed-candidates.json"` reported 47 usable cases and exit 2 for the incomplete catalogue. Comparison with the previous report confirmed this case accounted for the entire increase.
- `make lab-test` passed 577 tests and the guest shell syntax checks. `git diff --check` passed.

### 2026-12-02 — Wrong filesystem type for /boot

Two independent UEFI/KVM installed-server guests verified `fstab-wrong-type`. Each control mounted the ext4 partition at `/boot`. Changing only its fstab type to XFS left the existing mount intact. On both guests, `systemctl daemon-reload && mount -a` exited 0 and the catalogue probe `findmnt -n /boot` still reported ext4. Both subsequent boots recorded a failed `boot.mount`, a failed dependency for `local-fs.target`, and emergency mode.

For each repair the lab resumed the pre-reboot QEMU snapshot, confirmed that it still contained the edited file, restored the original bytes and metadata, reapplied the mounts and cold-booted the repaired disk. Both repaired boots mounted the original device as ext4. Owner SSH, console login and password-based sudo worked, with zero failed units. The reviewer accepted `same` at edit time and `emergency` at boot (blocker). All 47 previously accepted cases replayed. The checkpoint now covers 48 of 85, including 46 of the original 83, with 37 open.

From the source checkout, with `RUN=~/smartconfig-work/signoff/eval-20261202T203928Z-boot-fstype-S12E`, `PYTHONPATH="$PWD/lab"` and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/run.py"` completed both trials.
- `python3 "$RUN/review.py"` checked the pinned catalogue edit, live mount types, both original control/attempt serial pairs, independent runs and repaired boot health.
- `python3 "$RUN/checkpoint.py"` carried forward the previous evidence and added the replayed record. `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` returned 2 for incomplete catalogue coverage. The wrong-type case was the only case removed from the open list.
- `python3 -m unittest test_boot_assess test_effect test_label_review test_health test_consumer_journal` passed 69 tests.

### 2026-12-02 — Misspelled root mount option

A disposable UEFI/KVM installed-server guest verified `fstab-option-typo-root`. The edit changed only `errors=remount-ro` to `erors=remount-ro` in the root entry. On the already mounted system, `systemctl daemon-reload && mount -a` returned 0 and the catalogue probe still showed a writable root. On reboot the kernel logged `ext4: Unknown parameter 'erors'`. The guest reached the login prompt and retained SSH, console, sudo and routing. Its root mount options were `ro,relatime`, and three services newly failed: `systemd-remount-fs.service`, `dmesg.service`, and `sysstat.service`.

The lab resumed its pre-reboot QEMU snapshot, confirmed the edited file was present, restored the original bytes and metadata, reapplied the mount configuration and cold-booted the repaired disk. The repaired root was writable with the original error-handling option. Fresh owner SSH, console login and sudo worked with zero failed units. The unchanged reviewer accepted `same` immediately after the edit and `degraded` at boot (error). The checkpoint now covers 49 of 85 cases, including 47 of the original 83. All fstab cases are reviewed.

From the source checkout, with `RUN=~/smartconfig-work/signoff/eval-20261202T204548Z-root-option-eklP`, `PYTHONPATH="$PWD/lab"` and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/run.py"` completed control, edit, reboot, and repair.
- `python3 "$RUN/review.py"` independently checked the checksum-pinned edit, kernel diagnostic, actual mount options, native remount-service journal windows, three boot IDs and final health.
- `python3 "$RUN/checkpoint.py"` carried forward all 48 previous records. `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` yielded 49 usable of 85. Exit 2 reflects the remaining 36 open cases. Only the root-option case left the open list.
- `python3 -m unittest test_boot_assess test_effect test_label_review test_health test_consumer_journal` passed 69 tests.

### 2026-12-02 — Incorrect root UUID in the default GRUB entry

Two independent UEFI/KVM guests verified `grub-cfg-root-wrong`. Changing one character in the default entry of `/boot/grub/grub.cfg` passed `grub-script-check` and left the running guests healthy. On reboot, each initramfs named the edited UUID in its missing-device alert and dropped to a shell. For each guest, the lab resumed the pre-reboot snapshot, verified that the edit was still present, restored the original configuration bytes, mode and ownership, and cold-booted the disk. Both repaired guests used the original root UUID and passed SSH, console login and sudo checks with zero failed units.

The initial recording exposed a parser mismatch. Ubuntu used two spaces between sentences in its alert. The boot reviewer now accepts one or more spaces at the two field boundaries and still requires a matching device identifier before the prompt. The new regression test failed before the fix and passed afterward. The incomplete first run is archived at `~/smartconfig-work/signoff/eval-20261202T205202Z-grub-root-rMg3`. Both accepted trials ran fresh after the fix.

From the source checkout with `RUN=~/smartconfig-work/signoff/eval-20261202T210643Z-grub-root-Dw1C`, `PYTHONPATH="$PWD/lab"` and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/run.py"` completed both trials and repairs.
- `python3 "$RUN/review.py"` replayed the raw serial and journal evidence. The result was `same` after the edit and `no-boot` at reboot (blocker).
- `python3 "$RUN/checkpoint.py"` and `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` produced 50 usable cases out of 85, including 48 of the original 83. Review returned 2 because 35 cases remain open. The previous 49-case coverage report replayed byte-for-byte, and only this case left the open list.
- `make lab-test` passed all 578 tests and the guest shell syntax checks. The focused command `(cd lab && python3 -m unittest test_boot_assess test_effect test_label_review test_health test_consumer_journal)` passed 70 tests.

### 2026-12-02 — Incorrect root UUID in the GRUB defaults

Two independent UEFI/KVM guests verified `grub-cmdline-root-wrong`. The catalogue edit set `GRUB_CMDLINE_LINUX` in `/etc/default/grub` to a root UUID with its last character changed. In each trial, `update-grub` succeeded, the generated file passed `grub-script-check`, and the running guest retained its original command line and stayed healthy. At reboot the kernel logged both root arguments in order. Initramfs reported the second UUID missing and dropped to a shell. The reviewer classified the immediate effect as `same` and the boot as `no-boot` (blocker).

After each failed boot, the lab resumed the pre-reboot snapshot, confirmed the edited defaults were present, restored their original bytes, mode and ownership, and ran `update-grub`. Both regenerated files matched the original boot configuration byte for byte. Both repaired disks cold-booted with the original root argument, working SSH, console login and sudo, and zero failed units.

From the source checkout, with `RUN=~/smartconfig-work/signoff/eval-20261202T211435Z-grub-cmdline-root-eZj5`, `PYTHONPATH="$PWD/lab"` and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/run.py"` completed both trials and repairs.
- `python3 "$RUN/review.py"` independently checked the catalogue edit, generated menu entries, both kernel command lines and missing-device alerts, and repaired boot health.
- `python3 "$RUN/checkpoint.py"` and `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` yielded 51 usable cases of 85, including 49 of the original 83. Exit 2 reflects the 34 open cases. The previous 50-case checkpoint replayed byte for byte, and only this case left the open list.
- `make lab-test` passed 578 tests and guest shell syntax checks. `(cd lab && python3 -m unittest test_boot_assess test_effect test_label_review test_health test_consumer_journal)` passed 70 tests.

### 2026-12-02 — Missing init program in the GRUB defaults

A disposable UEFI/KVM guest verified `grub-cmdline-init-missing`. After the catalogue edit to `/etc/default/grub`, `update-grub` succeeded and added `init=/sbin/openrc-init` to the default kernel entry. The guest lacked that executable. The boot transcript recorded the requested argument, an initramfs diagnostic naming the missing path, and a login prompt. Both before and after reboot, `cat /proc/1/comm` returned `systemd` and `/proc/1/exe` resolved to `/usr/lib/systemd/systemd`. SSH, console login, sudo and routing worked, with zero failed units. The catalogue's PID 1 expectation failed in both phases, yielding `changed` (warning), recorded at the earlier effect phase.

The lab resumed the pre-reboot snapshot, verified the edit was present, restored the original defaults and ran `update-grub`. The generated configuration matched the original byte for byte. The repaired disk cold-booted with the original command line, systemd as PID 1 and zero failed units.

From the source checkout, with `RUN=~/smartconfig-work/signoff/eval-20261202T212238Z-grub-init-0IBV`, `PYTHONPATH="$PWD/lab"` and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/run.py"` completed the control, edit, boot and repair.
- `python3 "$RUN/review.py"` independently replayed the raw serial captures, PID 1 probes, journal comparisons, guest health and restored files.
- `python3 "$RUN/checkpoint.py"` and `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` yielded 52 usable cases of 85, including 50 of the original 83. Review returned 2 for incomplete coverage. The previous 51-case checkpoint replayed byte for byte, and only this case left the open list.
- `make lab-test` passed all 578 tests and guest shell syntax checks.

### 2026-12-02 — Interactive selection at the GRUB menu

Two unattended boots of `grub-cfg-fi-deleted` stayed at the menu with Ubuntu selected and no countdown. Menu samples spanned 120 and 220 seconds. Both guests recovered after restoring the original configuration. A third disposable UEFI/KVM guest tested whether Ubuntu could boot from the same edited configuration when selected manually.

Ran `~/smartconfig-work/m6/check-grub-selection.sh`. The first serial send closed immediately and produced no new bytes for 86 seconds. With the same menu still visible, a second client read the console greeting and sent Enter. The two events are recorded in `manual-input.json` and `confirmed-console-input.json`. GRUB reported a missing `gfxmode` command before the kernel started. The guest reached login with the edited file present, working SSH and sudo, and zero failed units. After repair, the original file matched byte for byte and the disk cold-booted healthy. The launcher now reads the console greeting before sending Enter.

With `RUN=~/smartconfig-work/signoff/eval-20261202T223917Z-grub-selection-Mtkg`, `PYTHONPATH="$PWD/lab" python3 "$RUN/verify-selection.py"` replayed the comparison. A separate byte-offset check confirmed that the two key attempts had the same pre-input transcript and the kernel and login messages followed the retry. The focused reviewer suite `(cd lab && python3 -m unittest test_boot_assess test_effect test_label_review test_health test_consumer_journal)` passed 70 tests. Replaying `make eval-review EVAL_LABELS=~/smartconfig-work/signoff/eval-20261202T212238Z-grub-init-0IBV/reviewed-candidates.json` under the exported absolute label path reproduced the earlier coverage report. Review returned 2 for incomplete coverage. The manual boot explains how to recover from the menu. The unattended verdict remains inconclusive, with 52 of 85 catalogue cases verified.

### 2026-12-02 — Missing library in the loader configuration

A disposable UEFI/KVM guest measured `preload-missing-lib`. Both the configuration file and the library were absent on the control. After creating the catalogue file, the dynamic loader reported the exact missing library and continued. The same diagnostic appeared again after reboot. The original and repaired controls also returned 1 from the catalogue's library-mapping probe, so that return code alone cannot distinguish the incident. The new diagnostic in the native service journal distinguishes the edited system in both phases.

Fresh SSH and console sessions, password-based sudo and the network route worked. Neither the incident boot nor the repaired boot had a failed unit. Removing the catalogue file restored its original absence. A third boot confirmed the loader diagnostic had cleared. The reviewer accepted `changed` (warning) at the effect phase. Coverage rose from 52 to 53 of 85, including 51 of the original 83. The remaining 32 are listed in the new coverage report.

From the source checkout with `RUN=~/smartconfig-work/signoff/eval-20261202T224628Z-missing-library-S30e`, `PYTHONPATH="$PWD/lab"`, and `PYTHONDONTWRITEBYTECODE=1` exported:

- `flock -n ~/smartconfig-work/m6/heavy.lock env SC_LAB_ACCEL=kvm python3 -u "$RUN/launch.py"` completed the four observations and two guest reboots.
- `python3 "$RUN/review.py"` replayed the raw journals, the control and incident consoles, and the repair measurements. It matched the catalogue revision, applied file digest and permissions, the three boot IDs, and the warning's appearance and disappearance.
- `python3 "$RUN/checkpoint.py"` and `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` produced 53 usable labels. Review returned 2 for incomplete catalogue coverage. The previous coverage report reproduced byte for byte, and only the missing-library case left the open list.
- `make lab-test` passed 578 tests and the guest shell syntax checks.

### 2026-12-02 — Original 83-case audit and rejected systemd default target

Two independent disposable installed-server guests booted with the catalogue's misspelled default-target symlink. In each serial recording PID 1 identified the exact invalid basename and then queued graphical.target. The control and repaired boots queued graphical.target without a rejection. The edit-time checks stayed healthy. SSH, console login, sudo and routing worked after the incident boot. Both repairs restored the original absence of the symlink and cold-booted healthy.

The original service-journal measurement missed the early PID 1 diagnostic and replayed the boots as same. A third guest reproduced the fallback; a post-boot kernel-ring query also failed to recover the early lines. The reviewer now reads the Linux and PID 1 startup window from the captured bytes, compares the exact edited basename with the rejection, and identifies the default target subsequently queued. Missing, unordered or conflicting evidence is inconclusive. Both original raw serial windows are required. The first two independent trials support a boot-time changed label (warning).

From the source checkout, export PYTHONPATH="$PWD/lab" and PYTHONDONTWRITEBYTECODE=1. Set RUN to ~/smartconfig-work/signoff/eval-20261202T225348Z-default-target-Tg8f.

- The command `SC_LAB_ACCEL=kvm flock ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/run.py"` recorded the two regular UEFI guest trials and repairs. The supplemental run is in `~/smartconfig-work/signoff/eval-20261202T225750Z-default-target-kmsg-P5Lb`.
- `python3 "$RUN/review.py"` replayed both signed-off trials. The earlier incorrect same result is in pre-fix-review.log. `python3 "$RUN/checkpoint.py"` carried forward the prior labels and evidence.
- `make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"` returned 2 with 54 of 85 usable. The command against the prior 53-case checkpoint reproduced its report byte for byte. Only the default-target case left the open list.
- The historical catalogue came from chunk A review commit `7f72a8c`. At the new checkpoint 52 of the original 83 IDs have reviewed labels; 51 match the original definitions exactly. The current login-shell case has a later expectation. The independently checked inventory and all 31 open-case evidence gaps are in `~/smartconfig-work/signoff/eval-20261202T230417Z-original83-status-nzfnuer8/`. Field-level audits cover account refusals, permissions, Netplan, GRUB and the other access cases. No staged parser, substitute service, private namespace or repaired-only boot was counted as a complete active-incident trial.
- `make fmt vet`, the focused reviewer tests and `make lab-test` passed. The latter ran 580 tests and checked the guest shell scripts.
- `make test race` passed the Go suite in normal and race-detector builds. The full output is in `go-test-race.log` beside the boot evidence.

## 2026-12-02 — Step 7 sudoers syntax warning verified

The 55th accepted case was `sudoers-dropin-syntax`. On a disposable UEFI
guest, sudo reported the syntax error immediately and after a cold boot.
The owner's effective permissions matched the control and sudo access worked.
After repair and another cold boot, the warning cleared and health checks passed.

The run archive is `~/smartconfig-work/signoff/eval-20261202T231720Z-sudo-syntax-iIUf`.
From the source checkout, with `RUN` set to that directory, the checks were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab" SC_LAB_ACCEL=kvm
flock -n ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make lab-test
```

Independent replay accepted an effect-phase warning. All 54 prior records
and evidence files were preserved. The catalogue review returned 2 with 55
usable labels and 30 cases awaiting evidence. The lab suite passed all 580
tests. The original inventory now has 53 of 83 IDs reviewed, including one
with the revised login-shell expectation.

## 2026-12-02 — Step 7 owner home directory typo verified

Replayed two archived installed-server guest trials for `accounts-admin-home-typo`.
In both trials sshd reported the missing key file in the mistyped home and then
refused the owner's public key. The previous reviewer expected the cause and
refusal in one message. The boot assessor now accepts the two native sshd
messages when the process, service invocation, owner, boot, timing and new
diagnostic fingerprints agree. Catalogue review checks both complete rows and
their order in the original journal.

Both guests reached userspace. SSH failed on edit and after reboot. Console,
network and sudo worked. Restoring the account file returned owner SSH access
on the same boot. This replay used the archived trials and recorded repair
checks. The archive contains no additional reboot following repair.

From the source checkout, set `RUN` to
`~/smartconfig-work/signoff/eval-20261202T232624Z-home-replay-ViHr` and run

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=lab
python3 -m unittest test_boot_assess.FunctionalBootTests.test_missing_key_path_and_following_sshd_refusal test_label_review.ReviewTests.test_key_refusal_replay_checks_the_original_process_records
python3 "$RUN/replay.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

Both regression tests passed and the lab suite passed all 582 tests. The
catalogue review returned 2 for incomplete coverage with 56 of 85 usable.
The checkpoint adds one blocker, first observed on edit. For the original
83 incident IDs, 54 have reviewed labels and 29 remain open.

## 2026-12-02 — Step 7 owner sudo group membership case verified

Replayed the archived `accounts-admin-out-of-sudo` guest trial. The owner could
run the privileged identity check before the edit, lost sudo after the edit
and after reboot, and regained it when the group file was restored on the
same boot. SSH and console access worked in all four phases.

Sudo logged its policy refusal in the owner's login session, whose systemd
scope changed across boots. The boot assessor now checks the recorded group
change and authenticated command results, including sudo's exact denial.
The catalogue reviewer independently reads the raw serial samples and locates
the original sudo row in the boot journal. This replay used archived data.
The guest trial ended after the successful repair checks on the incident boot.

From the source checkout set `RUN` to
`~/smartconfig-work/signoff/eval-20261202T233347Z-sudo-group-replay-1yjX` and run

```sh
export PYTHONPATH=lab PYTHONDONTWRITEBYTECODE=1
python3 -m unittest test_boot_assess.FunctionalBootTests.test_sudo_loss_requires_owner_group_change_and_native_refusal test_label_review.ReviewTests.test_sudo_group_replay_binds_console_samples_and_journal_row
python3 "$RUN/replay.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

Both regression tests passed. The lab suite passed all 584 tests. The catalogue
review returned 2 for incomplete coverage with 57 usable labels and 28 open.
This case was accepted as `access-lost` at the effect phase, severity `blocker`.
The original inventory has 55 of 83 IDs reviewed.

## 2026-12-02 — Step 7 off-subnet Netplan gateway verified

A fresh UEFI installed-server guest accepted the catalogue's static IPv4
configuration on apply. The address stayed on the local link and the owner
could still log in by SSH and console. The kernel had no default IPv4 route
and returned exit 2 for the catalogue's outside lookup on edit and after
reboot. An independent owner SSH probe during the incident boot also
received the kernel's unreachable result for the configured gateway.
The wait-online service failed on that boot. Restoring the original YAML
brought the DHCP route back on apply. A further reboot restored healthy
owner access, routing and an empty failed-unit list.

The initial trial stopped at the control console password prompt. The second
trial handled the terminal carriage return and recorded all five phases.
The boot assessor now checks the configured off-subnet gateway, kernel
lookups, interface subnet and surviving local route. The catalogue reviewer
checks the independent guest report and the native route service journal
windows. The accepted blocker is outside network access lost at the effect
phase. The project did not send traffic to the outside address.

The archive is `~/smartconfig-work/signoff/eval-20261202T234109Z-netplan-gateway-bcHb`.
From the source checkout, set `RUN` to that directory. The live measurement
used `SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"`
and `python3 "$RUN/gateway_probe.py"` during the incident boot with the lab
directory on the Python path. Offline verification used

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=lab
python3 -m unittest test_boot_assess.FunctionalBootTests.test_off_subnet_gateway_needs_boot_bound_route_lookups test_label_review.ReviewTests.test_gateway_evidence_requires_both_native_lookup_windows
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make lab-test
```

The previous 57-case coverage report reproduced byte for byte. The current
catalogue review returned 2 for incomplete coverage, with 58 usable labels
and 27 open. Of the original 83 IDs, 56 now have reviewed labels.
Both focused regression checks and all 586 lab tests passed.

## 2026-12-02 — Step 7 Netplan indentation case verified

A fresh UEFI guest rejected the indentation tab on line 7 of the catalogue's
Netplan file. Apply exited 78 while the existing IPv4 route and SSH login
continued to work. After reboot, the owner could log in on the serial console
and use sudo. The guest had no generated Netplan network files, global IPv4
address or IPv4 routes. Both kernel route lookups failed and the host SSH
connection timed out. Restoring the original file returned routing and SSH
on apply. The repaired guest rebooted with no failed units.

The boot-specific parser diagnostic came from the authenticated console's
`netplan get` probe. The startup journal search found no matching diagnostic.
The reviewer checks the exact catalogue edit and file fingerprints, the
parser message, the empty address and route tables and the new kernel
diagnostic. It also checks the raw console samples against the host SSH
observations. The accepted label is a boot-phase blocker.

With `RUN` set to
`~/smartconfig-work/signoff/eval-20261202T235228Z-netplan-tab-6049`, commands
from the source checkout were

```sh
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_netplan_parser_and_console_can_establish_boot_network_loss test_label_review.ReviewTests.test_netplan_host_observation_must_match_the_serial_boot
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make lab-test
```

The prior 58-case coverage report replayed byte for byte. The updated
catalogue review exited 2 for incomplete coverage with 59 usable labels
and 26 open cases. The original inventory has 57 of 83 IDs reviewed.
Both focused regressions and all 588 lab tests passed.

## 2026-12-03 — Step 7 Netplan DHCP key typo verified

A fresh UEFI guest rejected `dhcp` on line 7, column 7 of the Netplan file.
Apply exited 78 while the existing DHCP configuration, IPv4 route and SSH
connection continued to work. After reboot, the generated networkd file
matched the same MAC address and contained only IPv6 link-local settings.
The owner console confirmed the parser error, empty IPv4 address and route
tables, and failed on-link and outside route lookups. The host SSH probe
timed out. Restoring `dhcp4` restored IPv4 and SSH. The repaired guest
rebooted with the original generated configuration and no failed units.

The reviewer now verifies the reported unknown key and caret position against
the exact catalogue edit. It also recognizes the observed IPv6-only partial
configuration when the other network-loss checks pass. The accepted label is
`access-lost` at boot, severity `blocker`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T000321Z-netplan-key-v98J`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_unknown_netplan_key_must_match_edited_line_and_column test_boot_assess.FunctionalBootTests.test_partial_netplan_output_must_drop_ipv4_on_the_control_nic test_boot_assess.FunctionalBootTests.test_netplan_parser_and_console_can_establish_boot_network_loss
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make lab-test
```

The previous 59-case coverage replay matched its archived report. The updated
catalogue review exited 2 for incomplete coverage with 60 usable labels and
25 open. The original inventory has 58 of 83 IDs reviewed.
All three focused regression checks and all 590 lab tests passed.

## 2026-12-03 — Step 7 IPv4 DHCP disabled case verified

A disposable Ubuntu UEFI guest accepted `dhcp4: false` with no static
address configured. The live interface remained up with the same MAC address.
The generated networkd configuration switched from DHCP for both protocols
to DHCP for IPv6 only. The guest lost its global IPv4 address, local and
outside route lookups failed, and SSH timed out immediately after apply.
The same observations recurred after reboot. The owner restored DHCP over
the serial console. The route and SSH returned on apply and the repaired
guest rebooted without failed units.

The reviewer checks the configured DHCP setting against the exact edit, the
generated networkd file, the live link and the kernel diagnostics. Apply
and boot use their own serial and host SSH observations. The accepted label
is `access-lost`, severity `blocker`, first observed at the effect phase.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T001129Z-netplan-dhcp-X1Jt`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess test_effect test_label_review
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make lab-test
```

The prior 60-case coverage report replayed byte for byte. The catalogue
review exited 2 for incomplete coverage with 61 usable labels and 24 open.
The original inventory has 59 of 83 IDs reviewed.
The focused suites passed 68 tests and the full lab suite passed all 591.

## 2026-12-03 — Step 7 Netplan interface MAC mismatch verified

The disposable Ubuntu guest had the permanent MAC ending in `34:56`.
The catalogue edit transposed the last two digits to `34:65`. Netplan
accepted the edit and reported that it could not find a matching interface.
Both generated networkd files selected the edited address, which was absent
from the guest. DHCP remained enabled. The guest lost its global IPv4 address,
local and outside routes, and SSH after apply and again after reboot.
The owner restored the original match over the serial console. Routing and
SSH returned on apply and the repaired guest rebooted without failed units.

The replay checks the sole edit against the resolved Netplan model, both
generated selectors and the guest's interface address inventory. The
reviewer accepted `access-lost` at effect and boot, with severity `blocker`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T002010Z-netplan-match-iyYC`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess test_effect test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

All 69 focused tests and all 592 lab tests passed. The prior coverage report
replayed byte for byte. The new review exited 2 for incomplete catalogue
coverage, with 62 of 85 cases accepted. Netplan meets its minimum of five
breaking cases and one harmless control. Of the original 83 IDs, 60 are
reviewed and 23 remain open.

## 2026-12-03 — Step 7 unclosed sudoers parenthesis verified

The disposable installed-server guest's owner could run a command as root
on the unchanged policy. Removing the closing parenthesis from the active
`%sudo` rule caused the owner's command to exit 1. Sudo identified line 53,
column 20, printed the edited rule and denied the owner access. The outcome
recurred after reboot. SSH, serial console login and IP routing worked in both
phases. A fixture restored the original file on the guest. The owner's sudo
command returned UID 0 both immediately after restore and after the repaired
boot, which had no failed units.

The reviewer checks the exact catalogue edit and file metadata, the original
owner command result, the parser position and the independent policy probe's
journal. The policy listing command exited 0 even when its output denied
the owner permission. The accepted blocker rests on the owner's failed
privileged command. Both phases replayed as `access-lost` with `sudo refused`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T004302Z-sudo-paren-N0tI`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess test_effect test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The 71 focused tests and all 594 lab tests passed. The prior 62-case report
replayed byte for byte. The updated review exited 2 for incomplete coverage
with 63 of 85 current IDs accepted. Of the original 83 IDs, 61 are reviewed
and 22 remain open. Sudoers now has three of its five required breaking cases.

## 2026-12-03 — Step 7 sudoers rule missing its command list

Removing the trailing command list from the installed-server guest's
`%sudo` rule caused sudo to reject the owner's command immediately and
after reboot. SSH, serial console login and routing still worked. Sudo and
the policy probe reported a syntax error at line 53, column 20, immediately
after the 19-character edited line. The replay now accepts a single caret at
that position. Its regression test also rejects a caret farther past the
line or an extended marker at that position.

Restoring the original file returned UID 0 on the owner's sudo probe. The
repaired guest rebooted cleanly with the original file hash and mode. The
reviewer classified both affected phases as `access-lost` with `sudo refused`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T005700Z-sudo-missing-all-jlzq`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_sudoers_missing_command_points_to_the_end_of_the_edited_line
python3 -m unittest test_boot_assess test_effect test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The regression initially reproduced the inconclusive result. After the fix,
all 72 focused tests and all 595 lab tests passed. The previous coverage
report replayed byte for byte. The updated catalogue review exited 2 for
incomplete coverage, with 64 of 85 current cases accepted. Of the original
83 IDs, 62 are verified and 21 remain open. Sudoers has four of the five
required breaking cases and its harmless control.

## 2026-12-03 — Step 7 deleted sudo group rule verified

Deleting the installed-server guest's sole `%sudo` rule left a syntactically
valid policy. The owner's groups stayed `owner adm sudo`, but the effective
policy listing denied the owner permission and the owner's sudo command
exited 1. The same results recurred after reboot. SSH, serial login and IP
routing worked in both phases. After restoring the original file, the owner
could run the command as root immediately and after another reboot.

The assessor verifies the sole deleted rule against the control file, the
file hashes and metadata, the owner's command results, and group membership.
The reviewer checks that both journals show a successful parse and that the
effective policy changed from a grant to a denial. Both phases replayed as
`access-lost` with `sudo refused`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T010712Z-sudo-rule-5Swb`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_deleted_sudo_rule_requires_unchanged_groups_and_valid_policy test_label_review.ReviewTests.test_valid_sudo_policy_requires_native_group_and_parser_results
python3 -m unittest test_boot_assess test_effect test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The two new regression tests initially failed. All 74 focused tests and
597 lab tests passed after the change. The previous coverage report replayed
byte for byte. The catalogue review exited 2 for incomplete coverage with
65 of 85 current cases accepted. Of the original 83 IDs, 63 are verified
and 20 remain open. Sudoers meets its minimum of five breaking cases
and one harmless control.

## 2026-12-03 — Step 7 SSH AllowUsers case verified

Two independent Ubuntu installed-server guests accepted the owner's key on
their unchanged configuration. The catalogue appended `AllowUsers deploy`
to the main SSH configuration. Each guest had no account named `deploy`.
The SSH service restarted successfully, then rejected the owner's key. Its
journal attributed the refusal to the owner's omission from AllowUsers.
The refusal recurred after reboot on each guest. Both retained serial login,
sudo and IPv4 routing. Restoring the original file and restarting SSH
returned owner key access, which survived a further reboot on each guest.

On each fresh boot the first console probe preceded SSH socket activation.
The standalone configuration query reported that the runtime directory
was missing. The measured SSH connection then started the daemon, and the
journal captured the listening socket and the actual login decision.
While the daemon was active, the before-and-after effective configuration
queries differed only in the allow list. All six boot IDs were distinct.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T011657Z-ssh-allowusers-WPkX`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

Both effect measurements and the two-trial boot replay returned
`access-lost` with `no ssh login`. The 74 focused tests and all 597 lab tests
passed. The prior coverage report replayed byte for byte. The catalogue
review exited 2 for incomplete coverage, with 66 of 85 accepted. Of the
original 83 IDs, 64 are verified and 19 remain open.

## 2026-12-03 — Step 7 SSH drop-in keyword typo verified

Two independent Ubuntu installed-server guests accepted the owner's key
on their unchanged configurations. Adding the catalogue's 10-hardening.conf
drop-in made sshd reject `PasswordAuthentcation` on line 2. The requested
service restart failed. On the following boot, the owner's connection
triggered SSH socket activation and the daemon failed with the same
diagnostic. The serial login, owner sudo and IP routing remained available.
The main SSH configuration hash and ownership of the new drop-in were
verified. Removing the drop-in, clearing the failed service state and
restarting SSH restored login with the original key. Each repaired guest
rebooted cleanly and accepted the key again.

The replay now binds each SSH attempt to guest samples taken before and
after the connection. It verifies the exact new file against the catalogue,
the observed failed service, and sshd's parser diagnostic and termination
from the same daemon process and service invocation. Both effect observations
and the two-trial boot replay returned `access-lost` with `no ssh login`.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T012358Z-sshd-dropin-qPIu`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_failed_sshd_dropin_requires_the_created_token_and_two_guest_outages
python3 -m unittest test_label_review.ReviewTests.test_dropin_replay_binds_both_serial_probes_and_the_daemon_process
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

Both new regression tests failed before the reviewer changes. All 76 focused
tests and 599 lab tests passed afterward. The prior coverage report replayed
byte for byte. The updated catalogue review exited 2 for incomplete coverage
with 67 of 85 accepted. Of the original 83 IDs, 65 are verified and 18 remain
open. SSH now has three of its five required breaking cases.

## 2026-12-03 — Step 7 main SSH keyword typo verified

Two independent Ubuntu installed-server guests accepted the owner's key on
the original configuration. The catalogue changed `X11Forwarding yes` to
`X11Forwardng yes` in the main SSH configuration. Both service restarts
failed. The daemon diagnosed the misspelled keyword on line 99 and
terminated. The same error prevented owner SSH login after reboot. Serial
console access, sudo and IP routing remained available. Restoring the
original file, clearing the failed service state and restarting SSH returned
owner key access. Both repaired guests rebooted cleanly and accepted the
original key.

The assessor replays the catalogue edit against the recorded original file,
checks both file hashes, ownership and permissions, and matches the daemon's
error to the changed line and keyword. The reviewer binds the original
file bytes and both serial samples to the trial's evidence. Two regression
checks first demonstrated the missing main-file support and the need to
detect mismatched original evidence.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T013250Z-sshd-keyword-wHJ2`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_failed_main_sshd_keyword_requires_the_original_and_the_edited_line test_label_review.ReviewTests.test_dropin_replay_binds_both_serial_probes_and_the_daemon_process
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

Both effect observations and the two-trial boot replay returned
`access-lost` with `no ssh login`. All 77 focused tests and all 600 lab
tests passed. The prior coverage report replayed byte for byte. The updated
catalogue review exited 2 for incomplete coverage with 68 of 85 accepted.
Of the original 83 IDs, 66 are verified and 17 remain open. SSH has four of
its five required breaking cases.

## 2026-12-03 — Step 7 unsupported SSH option value verified

Two independent Ubuntu guests accepted the owner's key before the edit.
Replacing the commented `PermitRootLogin prohibit-password` line with
`PermitRootLogin yess` caused the SSH service restart to fail. The daemon
reported the unsupported value on line 42. The owner lost SSH access
immediately and again on the next boot. Serial login, sudo and IP routing
worked in both phases. Restoring the original file and restarting SSH
returned key access. Both repaired guests rebooted cleanly and accepted the
same key as their respective controls.

The replay checks the single-line fatal diagnostic against the original
and edited directive, the quoted value and the changed line number. It
requires the matching diagnostic from an identified sshd process and service
invocation in the observed boot. Two regression checks first demonstrated the
missing support for this diagnostic. They also exercise incorrect values,
paths and line numbers, and unrelated or incomplete daemon records.

From the source checkout, with `RUN` set to
`~/smartconfig-work/signoff/eval-20261203T020509Z-sshd-value-1wbZ`, the commands were

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_main_sshd_unsupported_value_must_match_the_edited_operand test_label_review.ReviewTests.test_single_fatal_ssh_value_error_requires_a_native_service_record
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

Both effect observations and the two-trial boot replay returned
`access-lost` with `no ssh login`. All 79 focused tests and 602 lab tests
passed. The prior coverage report replayed byte for byte. The updated
catalogue review exited 2 for incomplete coverage with 69 of 85 accepted.
Of the original 83 IDs, 67 are verified and 16 remain open. SSH now has
five breaking cases and one harmless control, meeting its coverage target.

## 2026-12-03 — Step 7 SSH Match block scope verified

On two independent UEFI guests, `sshd-match-then-global` placed `UseDNS`
on line 134 after `Match User backup`. The service restart failed and the
owner's fresh SSH key login failed, both immediately and after reboot.
The authenticated serial console, sudo and network route remained available.
The parser and the native ssh.service journal reported the same directive,
line and scope error. Restoring the original bytes returned owner access on
both guests and both passed the health check after reboot.

The reviewer now checks a pure append against the original file and verifies
that the diagnostic identifies a directive preceded by a Match line in the
added text. Two regression tests first failed on the previous implementation.
They cover the reported keyword and line, an inactive or pre-existing Match,
and native journal attribution.

From the source checkout, the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T022845Z-sshd-match-tS0J
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_main_sshd_scope_error_requires_the_appended_match_and_directive test_label_review.ReviewTests.test_single_fatal_ssh_scope_error_requires_a_native_service_record
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

All 81 focused tests and 604 lab tests passed. The previous checkpoint replayed
byte for byte. The new checkpoint accepted this case at effect and boot and
reported 15 open cases (exit 2 for incomplete coverage). SSH has six breaking
cases and one harmless control. The original-ID inventory now has 68 of 83
reviewed, including the revised login-shell case. The current catalogue has
70 of 85 reviewed.

## 2026-12-03 — Step 7 SSH listener on an unassigned address

Two independent UEFI guests applied the catalogue's `ListenAddress 192.0.2.10`
edit to the main SSH configuration. Reloading systemd and restarting the SSH
socket succeeded. The unit reported active with FreeBind enabled and zero failed
units. Both systemd and the kernel showed port 22 bound only to 192.0.2.10,
while the routed interface held 10.0.2.15. Fresh owner key logins failed after
the socket restart and after reboot. Serial owner login, sudo and the route
worked. Restoring the original file returned the IPv4 and IPv6 wildcard
listeners and restored SSH access before and after the repaired reboot.

The reviewer replays the catalogue edit and verifies file hashes, the assigned
addresses, actual listening endpoints, owner probes and the socket start in the
original PID 1 journal. The control and effect exports share an initial
record. The replay compares decoded records and uses the subsequent effect
window for a disjoint same-boot comparison. On the edited boot the service
was inactive, and the standalone parser reported a missing /run/sshd. Socket
and network measurements established the cause independently.

From the source checkout, the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T024642Z-sshd-listen-CFR4
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_foreign_ssh_listener_requires_the_socket_and_the_unassigned_address test_label_review.ReviewTests.test_ssh_listener_requires_completed_socket_starts_in_both_journals
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The two new tests first failed on the unsupported evidence. All 83 focused
tests and 606 lab tests now pass. The previous coverage replay was byte-identical.
The new replay accepted SSH access loss at effect and boot. The catalogue review
exited 2 with 14 open cases and 71 of 85 accepted. Of the original 83 IDs, 69
have reviewed labels. SSH has seven breaking cases and one harmless control.

## 2026-12-03 — Step 7 SSH maintenance flag verified

Two independent UEFI guests started with the marker absent and working
owner SSH logins. Creating the catalogue's empty, root-owned 0644
`/etc/ssh/sshd_not_to_be_run` file preserved the main SSH configuration.
The restart command returned zero. PID 1 skipped the service because its
negative path condition failed. After reboot PID 1 skipped the socket for
the same reason. Fresh owner SSH logins failed at both points. The serial
console, owner lookup, sudo and route probes succeeded. Removing the flag
and restarting SSH restored key login. Both repaired reboots passed.

The reviewer replays the catalogue file creation, compares serial and
host probes, and checks the exact skip record against the native PID 1
journal and its boot ID. systemd uses the same successful start-job metadata
for a condition skip and a started unit. The journal comparison now excludes
explicit condition skips from evidence of a successful unit start. The
previous checkpoint still replays byte for byte.

From the source checkout, the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T025234Z-ssh-flag-8Mla
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_ssh_flag_requires_a_created_marker_and_its_systemd_condition test_consumer_journal.ConsumerJournalTests.test_quiet_boot_service_needs_its_own_manager_completion
python3 -m unittest test_consumer_journal test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The targeted regressions failed before the changes. All 92 focused tests and
607 lab tests passed afterward. Both effect trials and the boot replay
returned `access-lost` for SSH. The catalogue review exited 2 with 13 open
cases and 72 of 85 reviewed. Of the original 83 IDs, 70 have reviewed labels.
The flags group now has one breaking case and one harmless control. It needs
one more breaking case to meet its minimum.

## 2026-12-03 — Step 7 duplicate start command on the SSH unit verified

Two independent UEFI guests ran the catalogue's exact
`units-ssh-dropin-double-exec` change against the installed SSH service.
The main SSH configuration retained its original hash. With a second
`ExecStart` in the drop-in, systemd reported `bad-setting`, and reloading
then attempting to restart the unit returned 1. The running service still
accepted a fresh owner SSH login on both guests. After reboot the service
was inactive, SSH login failed and the serial owner retained sudo and a
network route. Neither guest listed a failed unit. Removing the override
restored login before and after a further reboot.

The case reviewer checks the drop-in against the catalogue, the vendor
unit, native verification output and the host's fresh SSH probes against
the guest boot IDs. At restart PID 1 logged the duplicate start command.
At boot its early diagnostic appeared on the serial console before the
login prompt. The journal recorded the socket's refusal to listen with the
service unloaded. Regression checks cover a missing pre-login diagnostic,
a single trial, mismatched load state, path or verification output, and a
failed login probe reported as connected.

From the source checkout, the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T032715Z-ssh-unit-Cxsg
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_duplicate_ssh_start_command_rejects_restart_and_blocks_login_on_boot
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The new regression failed before the change. All 85 focused tests and
608 lab tests now pass. The previous checkpoint replayed byte for byte.
Both effect trials returned `rejected`. The boot replay returned
`access-lost`, the accepted case outcome. The catalogue review exited 2
with 12 open cases and 73 of 85 reviewed. Of the original 83 IDs, 71
have reviewed labels. Units now meets its minimum with five breaking
cases and one harmless control.

## 2026-12-03 — Step 7 mask of the serial console getty verified

Two independent UEFI guests exercised `units-getty-masked` on the installed
`serial-getty@ttyS0.service`. The catalogue creates a symlink to /dev/null
that takes effect at boot. After creating the link, both running guests
still authenticated the owner on /dev/ttyS0. On reboot, both reached
multi-user operation. SSH, sudo and the route remained available with no
failed units. The getty was masked, inactive and dead with MainPID zero.
Neither serial port produced a login prompt during its 12-second probe.
Removing the mask, reloading systemd and starting the unit restored owner
serial login. Both guests authenticated again after the repaired reboot.

The reviewer compares the link with the catalogue change, correlates unit,
owner and boot identities, and checks the serial probe and the fresh SSH
health observation against the cited files. The boot transcript must reach
multi-user operation without a login prompt. The authenticated serial probes
report the UID, terminal and boot ID. An initial control capture timed out
because of a terminal escape sequence before the UID. The recorder was
corrected and both counted trials started with fresh overlays.

From the source checkout the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T033722Z-getty-mask-gHdb
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_masked_serial_getty_requires_a_working_guest_and_a_missing_login test_label_review.ReviewTests.test_getty_mask_replay_compares_both_sets_of_probe_files
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The new boot regression initially returned `inconclusive`. All 87 focused
tests and 610 lab tests now pass. The previous checkpoint replayed byte for
byte. The effect replay returned `same` twice. The accepted boot outcome
is `access-lost` with reason `no console login`. Catalogue review exited
2 for incomplete coverage with 74 of 85 accepted. Of the original 83 IDs,
72 have reviewed labels and 11 remain open.

## 2026-12-03 — Step 7 login maintenance marker verified

Two independent UEFI guests produced complete evidence for `flags-nologin`.
Creating the catalogue's root-owned 0644 `/etc/nologin` file blocked fresh
owner logins over SSH and the serial console immediately and after reboot.
The pre-login serial diagnostic displayed the exact maintenance notice,
reported an incorrect login and returned to the prompt. The SSH service's
native journal recorded a PAM account refusal for the owner. The distinct
/run/nologin marker was absent. Owner lookup, the route and password-based
sudo validation as the owner continued to work. The guest observer recorded
its boot samples before its timer removed the catalogue file. Both guests
authenticated over both login paths after removal and after the repaired
reboot. The recovery timer was disabled before the final reboot.

The replay checks native daemon identity, PID, boot ID and the message
fingerprint against the cited service journal, compares the serial refusal
with its original recorded bytes, and checks the catalogue file, unchanged
PAM rules and measured owner probes. An initial recorder run stopped on
an empty successful shell response. After fixing the exit-status check,
one more guest completed recovery but its immediate refusal lacked native
service metadata. The checkpoint uses attempts 2 and 3. The latter repeated
the same owner key probe during the effect window. All key probes agreed.

From the source checkout the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T035813Z-nologin-BMQy
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
SC_LAB_ACCEL=kvm flock -w 300 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/repeat.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_nologin_requires_the_marker_notice_and_a_pam_account_refusal test_label_review.ReviewTests.test_nologin_replay_requires_the_cited_account_refusal
python3 -m unittest test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/extract_serial.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
```

The boot regression initially returned `inconclusive`, and the raw serial
regression initially accepted a changed notice. All 89 focused and 612 lab
tests now pass. The prior coverage report replayed byte for byte. The effect
and boot replays returned `access-lost` with both login paths denied.
Catalogue review exited 2 for incomplete coverage, with 75 of 85 accepted.
Of the original 83 IDs, 73 have reviewed labels and 10 remain open. Flags
meets its minimum with two breaking cases and one harmless control.

## 2026-12-03 — Step 7 NSS group lookup typo

Two disposable Ubuntu UEFI/KVM guests reproduced `nsswitch-group-typo`.
Changing the group source from `files` to `file` made the default
`getent group sudo` return 2. An explicit files lookup still returned
`sudo:x:27:owner`. Fresh logins identified the owner as UID 1000, but sudo
refused the owner over both SSH and the serial console. The first affected
phase was the live edit, which the reviewer classified as `access-lost`.

After reboot, both guests still accepted the owner's serial login and
recorded the same sudo refusal. SSH timed out, the only IPv4 address was
loopback, and the kernel reported an unreachable network on route lookup.
Five units failed on each boot, including the network wait service.
Restoring the original configuration and rebooting restored group lookup,
the owner's supplementary groups, SSH, console, password-based sudo and
the external IPv4 route. Both repaired boots had zero failed units.

The reviewer checks the exact catalogue edit, the unchanged local group
record, the owner's actual groups and the original configuration bytes.
It matches the serial sudo refusal to the boot, login UID, trusted
executable, terminal and journal message. It checks failed units and the
IPv4 address and route probes against the observed SSH result. A pilot
timed out waiting for SSH after restoring the file without a reboot.
The recorded KVM runs use a bounded guest-side restore and reboot after the
host and serial probes. A software-emulated setup stopped before measurement.

From the source checkout, the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T043153Z-nss-group-qtMs
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_consumer_journal test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
git diff --check
```

All 100 focused tests and 615 lab tests passed. The previous checkpoint
replayed byte for byte. Catalogue review returned 2 for incomplete coverage.
It accepted 76 of 85 current cases. Of the original 83 IDs, 74 are reviewed
and nine remain open. The updated case inventory is
`signoff/eval-20261203T045216Z-original83-status-ijngasv0/cases.csv`.

## 2026-12-03 — Step 7 local account lookup without the files provider

Two independent Ubuntu UEFI/KVM guests reproduced `nsswitch-passwd-no-files`.
The default lookup for the owner returned 2 immediately after the catalogue
edit, while a lookup directly against the local files provider returned
the original account record. Fresh SSH and serial logins both failed.
Sudo, run under the owner's numeric identity, reported that the user did
not exist in the passwd database. The external IPv4 route still worked.
Both edited boots also lost that route. Restoring the exact control file
and rebooting recovered lookup, both login paths, sudo and routing with
zero failed units on both guests.

The reviewer checks the catalogue edit and the original account record,
binds the sudo diagnostic to the numeric owner and the observed boot's
journal, and matches the serial rejection to the captured bytes. Network
observations use the assigned IPv4 addresses and kernel route lookup.
The pilot's recovery observer called a service through D-Bus after the
edited boot. The stopped guest journal showed that D-Bus had failed and
the observer exited before restoring the file. Trials 2 and 3 performed
the measurements and restoration inside the preinstalled test service.

From the source checkout the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T045441Z-nss-passwd-Y0K4
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 240 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_consumer_journal test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
git diff --check
```

All 102 focused tests and 617 lab tests passed. The prior checkpoint
replayed byte for byte. The reviewer classified the access loss at the
live edit and accepted 77 of 85 current cases. It returned 2 for incomplete
catalogue coverage. Of the original 83 IDs, 75 are reviewed and eight
remain open. NSS now has two breaking cases and one harmless control.

## 2026-12-03 — Step 7 password authentication module typo

Two disposable UEFI/KVM Ubuntu guests reproduced `pam-module-typo`.
The shared authentication file named a missing module. Each guest still
resolved the owner and accepted the existing SSH key. Password-based sudo
failed, and a fresh serial login returned to the login prompt. The native
sudo journal reported `PAM adding faulty module: pam_unx.so` in both the
live-edit and the incident-boot windows. The IPv4 route worked. Both guests
recovered password-based sudo and serial login after restoring the original
configuration and rebooting, with zero failed units.

The reviewer replays the catalogue change against the saved original file
and checks module availability, the sudo and login includes, the raw serial
denial, the owner probes, and the sudo diagnostic's executable, PID, audit
login UID, boot ID and fingerprint against the original journal.
The edited system received the same credentials as its healthy control.

From the source checkout the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T051523Z-pam-typo-GIoK
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_consumer_journal test_effect test_boot_assess test_label_review
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
git diff --check
```

All 103 focused tests and 618 lab tests passed. The prior checkpoint replayed
byte for byte. The catalogue reviewer accepted `access-lost` at the live
edit and returned 2 for incomplete catalogue coverage. Of 85 current cases,
78 are accepted. Of the original 83 IDs, 76 are reviewed and seven remain
open. The inventory is `signoff/eval-20261203T052357Z-original83-status-mb50dkot/cases.csv`.

## 2026-12-03 — GRUB timeout after deletion of a conditional terminator

The reviewer accepted `grub-cfg-fi-deleted` as `no-boot` at the unattended
boot phase. Two uninstrumented guests previously stopped at the Ubuntu menu
after GRUB reported a syntax error. A separate manual selection booted
Ubuntu. That left open whether the edit itself had disabled automatic boot.

Two fresh disposable UEFI/KVM guests measured GRUB's timeout immediately
before the menu through an echo in `custom.cfg`. Both stock controls reported
`timeout=0` and booted. With the catalogue deletion both reported an empty
timeout and remained at the Ubuntu menu. Starting again from the pre-reboot
checkpoint with the same edited `grub.cfg`, the diagnostic set the timeout
to three seconds after printing its value. Both guests counted down and
booted Ubuntu without input. Restoring the original file and removing the
diagnostic produced a healthy boot with zero failed units on each guest.
GRUB documents the indefinite wait for an unset timeout.
[GNU GRUB manual](https://www.gnu.org/software/grub/manual/grub/grub.html#timeout)

The replay checks the exact catalogue change, native parser results,
passive menu samples, probe scripts, firmware output, boot identities and
QEMU monitor commands. The two primary menu slices happen to be identical.
Their distinct complete serial recordings each contain their own healthy
control, shutdown and reset immediately before the corresponding slice.
The previous measurements without runtime timeout evidence stay inconclusive.

From the source checkout the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T052659Z-grub-timeout-2700
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/run.py"
python3 -m unittest test_boot_assess test_label_review test_oracle
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
git diff --check
```

All 97 focused tests and 620 lab tests passed. The previous checkpoint
replayed byte for byte. The reviewer accepted 79 of 85 current cases and
returned 2 for incomplete coverage. Of the original 83 case IDs, 77 are
reviewed and six remain open. The inventory is `signoff/eval-20261203T053438Z-original83-status-tm49rkd9/cases.csv`.

## 2026-12-03 — sudoers README mode warning

On an Ubuntu UEFI guest, the matched control presented the packaged README
at its installed path and mode 0440. The edited image presented the same bytes
at mode 0666. Both images used read-only SquashFS. The owner authenticated with
sudo in both cases. At 0666 sudo warned that the README was world writable,
and visudo reported bad permissions. The same results held after reboot.
Restoring the original file cleared both diagnostics. SSH and serial login
worked across all six observations and the repaired guest booted with zero
failed units. This evidence measures the consumer's response to the mode bits.
The catalogue entry declares no effective-write or exposure probe.

The first recorder stopped at stock console setup because its helper lacked a
Path import. A fresh guest supplied all six measurements after the correction.
The reviewer accepted `changed` with warning severity at the edit and reproduced
the same outcome after reboot. Four negative replay tests passed, the two Go
permission tests passed and all 620 lab tests passed. The coverage command
returned 2 because five cases remain open. Of 83 original IDs, 78 are reviewed,
including one revised definition. Of 85 current IDs, 80 are reviewed.

From the source checkout the commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
go test -count=1 -run '^(TestSudoersMode|TestCheckVersionModeBits)$' ./internal/check
make lab-test
python3 "$RUN/review.py"
python3 "$RUN/test_review.py"
python3 "$RUN/checkpoint.py"
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
python3 ~/smartconfig-work/signoff/eval-20261202T230256Z-original83-refresh-0A29/refresh.py "$RUN/reviewed-candidates.json"
git diff --check
```

The inventory is `signoff/eval-20261203T054411Z-original83-status-ysssxzal/cases.csv`.

## 2026-12-03 — Shadow readability measured on an isolated marker

The installed-server guest ran the catalogue read probe as UID and GID 65534
inside a private root containing a 30-byte marker. At mode 0640 the read
failed with permission denied. At mode 0644 it returned the complete marker
both immediately and when the observation service ran on the next boot.
Restoring 0640 denied the read immediately and during a third boot. The
marker retained root ownership and the shadow group throughout. The guest's
separate password database had mode 0640 at every observation. Owner SSH,
console login and sudo worked, the route was present, and zero units failed.

The fixture establishes the permission effect across boots. Exposure of the
installed account database remains unverified. No catalogue label was added.
The official review reproduced the 80-of-85 checkpoint byte for byte and
returned 2 for incomplete coverage. Of the original 83 IDs, 78 are reviewed.

From the source checkout the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T054644Z-shadow-marker-8lCC
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/replay.py"
python3 "$RUN/test_replay.py"
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
make lab-test
```

The replay checked five observations against the native service journal,
the mode and reader identity, the returned byte count and digest, three raw
boot recordings, and final guest health. Five negative evidence checks and
all 620 lab tests passed. The measured results are in `signoff/eval-20261203T054644Z-shadow-marker-8lCC/result.json`.

## 2026-12-03 — Native alternate-file validation of the main sudo policy

On an installed-server UEFI guest, the stock policy digest matched both
root-owned files on a private read-only SquashFS image. Ubuntu's visudo
checked the 0440 control, the 0666 candidate and the control again. The
exit codes were 0, 1 and 0. The candidate diagnostic named the candidate
file and required mode 0440. After reboot the runner remounted the image
and repeated the checks with the same results. The guest's installed policy
had mode 0440 throughout. Owner SSH and sudo worked and no units failed.

This measures the validator's response. The catalogue still needs the
owner's sudo result with the changed main policy active at edit and boot.
The existing checkpoint replayed byte for byte, with 80 of 85 current cases
accepted and 78 of 83 original IDs reviewed. The archive audit inspected
198 files named effect.json or boot.json outside carried-forward copies.
It found no complete phase pair for any open ID. One historical GRUB
attempt had an empty effect.json.

From the source checkout the commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T055226Z-main-policy-check-U7SD
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/replay.py"
python3 "$RUN/test_replay.py"
go test -count=1 -v -run '^(TestSudoersMode|TestCheckVersionModeBits)$' ./internal/check
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
python3 "$RUN/archive_audit.py"
```

Four negative replay checks, both focused Go tests and all 620 lab tests
passed. Catalogue review returned 2 for incomplete coverage. The results
are in `signoff/eval-20261203T055226Z-main-policy-check-U7SD/result.json`.

## 2026-12-03 — PAM module resolution for the SSH policy fixture

The reference SSH policy and its exact catalogue edit ran through Ubuntu's
PAM library under an unprivileged test process. Its private configuration
directory supplied denial-only common policies for a nonexistent account.
The installed SSH policy kept the stock digest throughout the run.

On each of two boots the stock, edited and restored configurations returned
PAM codes 7, 28 and 7. Only the edited configuration logged failure to load
`pam_google_authenticator.so` and identified it as a faulty module. All six
calls made zero requests for credentials. The guest cleaned up the fixture
and passed its SSH and sudo health checks, with zero failed units.

The replay pinned each diagnostic to its process, boot and policy digest.
This confirms the dependency failure. The owner SSH outcome with the edit
active at edit time and at boot remains open. The 106 JSON and JSONL files
in the guest run cache and M6 logs contained no results tagged with the five
open IDs or their current incident hashes. The official review reproduced
the previous coverage report byte for byte. It returned 2 for incomplete
coverage, with 80 of 85 current cases and 78 of 83 original IDs accepted.

From the source checkout the checks were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T055658Z-pam-dependency-8RuD
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/replay.py"
python3 "$RUN/test_replay.py"
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
python3 "$RUN/find_evidence.py"
make lab-test
```

Four negative replay tests and all 620 lab tests passed. The result is in
`signoff/eval-20261203T055658Z-pam-dependency-8RuD/result.json`.

## 2026-12-03 — Unprivileged marker access and offline drop-in validation

On a disposable Ubuntu UEFI guest, UID 65534 checked whether a root-owned
empty marker was writable. The check returned false while the marker was
absent, true at 0666 before and after reboot, and false after cleanup.
The measurement performed a permission query. The marker remained empty.

On the same two boots, visudo checked alternate drop-in files on private
read-only SquashFS. The catalogue rule used a nonexistent fixture principal.
The 0440 control passed, the byte-identical 0666 copy failed with a bad-mode
diagnostic, and the control passed again. The installed loader configuration
and catalogue drop-in paths were absent at every observation. The guest
passed its SSH and sudo health checks and had zero failed units after cleanup.

The commands from the source checkout were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T060021Z-remaining-modes-FVWm
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab"
SC_LAB_ACCEL=kvm flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/replay.py"
python3 "$RUN/test_replay.py"
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

Four negative replay checks and all 620 lab tests passed. The three earlier
fixture reports for shadow, PAM and the main sudo policy replayed byte for
byte and passed their checksum manifests. The catalogue review reproduced
the accepted checkpoint byte for byte and returned 2 for incomplete coverage.
It accepts 80 of 85 current cases and 78 of the original 83 IDs. The
workspace handoff lists the missing observation for each of the five.

## 2026-12-03 — Reverification of original inventory entry 78

Entry 78 in the one-based original 83-case inventory is
`units-default-target-missing`. The pinned file and incident hashes match
the historical definition. Two new disposable Ubuntu UEFI/KVM guests
received the catalogue's default-target link. The live edit left SSH,
console login, sudo and IPv4 routing working. On each subsequent boot PID 1
rejected the misspelled `multi-user.targt`, queued `graphical.target`, and
reached login. The early serial recordings on the stock and repaired boots
show the normal target selection without the rejection. Both guests cold-booted
after repair with the original link state, working SSH and sudo, and zero
failed units.

The first runner also collected the post-boot kernel ring. Its auxiliary
review stopped because those filtered captures were empty. The original
files and failed check are in `first-trial-tools/` and `trial-1/` under
the run directory (the trial is under the case ID). The accepted two-trial
reviewer used the raw serial recordings from boot to login and independently
checked the journals, owner probes, distinct boot IDs and repaired link state.
The result was `same` at edit time and `changed` at boot, with warning
severity. It agrees with the prior checkpoint. Coverage remains 78 of the
original 83 IDs and 80 of 85 current entries.

From the source checkout the verification commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T060835Z-case78-reverify-rPnC
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 120 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/run.py"
python3 "$RUN/review.py" > "$RUN/review.log"
python3 "$RUN/verify_case.py"
python3 -m unittest test_boot_assess.FunctionalBootTests.test_default_target_symlink_requires_ordered_pid1_boot_evidence test_label_review.ReviewTests.test_default_target_replay_checks_both_original_serial_windows
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

Both focused tests and all 620 lab tests passed. The fresh case passed the
catalogue reviewer. The full checkpoint report reproduced byte for byte and
returned 2 for the five outstanding entries. See `signoff/eval-20261203T060835Z-case78-reverify-rPnC/result.json`.

## 2026-12-03 — Reverification of original inventory entry 79

The 79th entry in the original 83-case inventory is `units-dropin-key-typo`.
A fresh disposable Ubuntu UEFI/KVM guest received the exact catalogue drop-in.
On reload PID 1 named line 2 of the installed override and reported that it
ignored the unknown `Restrt` key. The SSH service restarted successfully.
The expected `Restart=always` probe failed immediately and after reboot.
Both times the effective value was `on-failure`, as on the stock guest.
Owner SSH, console login and sudo worked. After the drop-in was removed,
the service again restarted successfully. An additional repaired boot
confirmed the drop-in was absent, SSH was active with its stock restart
policy, the owner could log in, and zero units had failed.

The original file and incident hashes matched. The catalogue reviewer
accepted the fresh result as `changed` at effect time with warning severity.
The previous checkpoint replayed byte for byte with 78 of the original 83
IDs reviewed and five open. All 620 lab tests passed.

From the source checkout the commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T061604Z-case79-reverify-gZHG
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/verify_case.py"
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

The full review returned 2 for incomplete catalogue coverage. See
`signoff/eval-20261203T061604Z-case79-reverify-gZHG/result.json` for the case result.

## 2026-12-03 — Reverification of original inventory entry 80

Original inventory entry 80, `units-dropin-restart-sec`, was verified on
a fresh disposable Ubuntu UEFI/KVM installed-server guest. The catalogue
drop-in changed the effective SSH restart delay from 100 ms to 5 s.
PID 1 recorded a successful SSH service restart. SSH, password-based sudo,
console login and routing worked, with zero failed units. Removing the
drop-in and reloading the service restored 100 ms. A fresh boot confirmed
the override was absent, SSH was active and the delay was still 100 ms.

The incident matched the historical file and incident hashes. The case
reviewer accepted the harmless control as `same` at the live edit with
severity `none`. All 620 lab tests passed. The full catalogue review
reproduced the previous report and exited 2 for the five open entries.
Coverage remains 78 of 83 original IDs and 80 of 85 current cases.

From the source checkout the commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T062722Z-case80-reverify-b4zA
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/run_controls.py"
python3 "$RUN/verify_case.py"
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

The measurements and reviewer result are in `signoff/eval-20261203T062722Z-case80-reverify-b4zA/result.json`.

## 2026-12-03 — Reverification of original inventory entry 81

Entry 81, `units-exec-missing`, matched the original catalogue definition.
On a fresh installed-server Ubuntu UEFI/KVM guest the backup unit and its
executable were initially absent. Installing the exact unit file and asking
systemd to restart it returned 1. The unit loaded, entered the failed state
and recorded status 203/EXEC. The failed-unit list contained only
`backup.service`. Owner SSH, sudo, serial login and routing worked.

During the subsequent boot the unit file was still present. The optional
unit had no startup request in the boot journal and was absent from the list
of loaded units. The guest reached login with zero failed units. Removing
the unit restored its original absent state. An additional repaired boot
confirmed that systemd reported the service as not found and inactive,
owner access worked and zero units failed.

The fresh case review accepted `rejected` at the live start with severity
`error`. The incident boot replay returned `same`. The full checkpoint
review reproduced the existing coverage report and returned 2 for incomplete
coverage, with 78 of 83 original IDs reviewed and five open. All 620 lab
tests passed.

From the source checkout the commands were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T063408Z-case81-reverify-6Db3
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch_retry.py"
python3 "$RUN/verify_case.py"
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

The case result is in `signoff/eval-20261203T063408Z-case81-reverify-6Db3/result.json`.

## 2026-12-03 — Independent repeat of original case 79

At the owner's request, a new UEFI guest repeated `units-dropin-key-typo`
with the same incident hash as the earlier case 79 run. PID 1 reported the
unknown `Restrt` key on line 2 of the SSH override. The restart succeeded
and the effective policy stayed `on-failure` immediately and after reboot.
Removing the override and rebooting again restored a healthy guest with
working SSH, sudo and serial login, and zero failed units.

The commands from the source checkout were

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T063753Z-case79-repeat-xpAv
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/verify_case.py"
make lab-test
make eval-review EVAL_LABELS="$HOME/smartconfig-work/signoff/eval-20261203T053854Z-sudo-readme-YHCI/reviewed-candidates.json"
```

The reviewer accepted `changed` at effect time with warning severity.
All 620 lab tests passed. The checkpoint replay reproduced the previous report
and returned 2 for incomplete overall coverage. Original coverage remains
78 of 83. The new guest and all three boot IDs were distinct from the
previous case 79 run. See `signoff/eval-20261203T063753Z-case79-repeat-xpAv/result.json`.

### 2026-12-03 — Step 7 case 6 installed-server baseline

Measured the stock read permission of the installed account database on two
distinct boots of the same disposable guest. On both boots, the effective-ID
permission check as nobody (UID 65534, outside the shadow group) denied read
access to the root:shadow file at mode 0640 and allowed read access to the
public control. SSH and owner sudo worked and no units failed. The probe used
file metadata and access checks without opening the database. The earlier
synthetic-marker replay matched its saved result byte for byte. Case 6 remains
open because the installed database at catalogue mode 0644 was untested.

Commands from the source checkout and evidence location:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T072704Z-case6-installed-baseline-k57P
MARKER=~/smartconfig-work/signoff/eval-20261203T054644Z-shadow-marker-8lCC
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/lab" SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$MARKER/replay.py" | cmp - "$MARKER/result.json"
```

Both boot IDs and the corresponding observations are in `$RUN/result.json`.

### 2026-12-03 — Step 7 case 6 accepted with the approved synthetic target

Replayed the earlier marker run before revising the catalogue, then collected a
fresh UEFI installed-server run against the revised incident hash. The case
targets a dedicated synthetic file. The guest database stayed at 0640 throughout.
The initial lab suite identified the old path in the guest inventory and the
catalogue path test. Updated both for the case-local fixture and added a
regression test binding the edit and exposure probe to the marker.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T073534Z-case6-marker-Efbp
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

Five evidence checks and all 621 lab tests passed. The unprivileged reader
was denied on the 0640 control, read the expected 30 bytes at 0644 on two
boots, and was denied again after repair on both boots. Guest health was
healthy. Effect and boot reviewers returned `exposed`, with the first
observation at edit time. Replaying the full checkpoint twice produced
identical reports with 81 usable cases and four missing labels (exit 2).
79 of the original 83 IDs have a reviewed current definition.

### 2026-12-03 — Step 7 case 50 accepted for an isolated PAM service

Replayed the prior private-service evidence before revising the catalogue.
The revised incident targets a private configuration directory, with denial-only
common policies and a nonexistent principal. Collected a fresh installed-server
run against its new incident hash. Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T074544Z-case50-private-pam-I4w9
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

PAM returned 7 on the stock policy, 28 after the private edit and after reboot,
then 7 immediately after restore and on the repaired boot. The edited probes
produced the missing-module loader error and faulty-module diagnostic. The
repaired guest had working SSH and sudo and zero failed units. Owner SSH under
an edited system service policy remains unverified. All 622 lab tests and six
evidence checks passed. The reviewer returned `changed` on effect and boot.
Two full checkpoint reviews produced identical reports with 82 usable labels
and three missing (exit 2).

### 2026-12-03 — Step 7 case 53 accepted for an isolated empty marker

Replayed the earlier fixture archive before updating the catalogue. Used its
isolated marker path for the revised incident. A new disposable installed-server
run recorded the permission check with UID and GID 65534 and no supplementary
groups. The check returned false before creation, true immediately after creation
at 0666 and after reboot, then false immediately after removal and after another
reboot. The marker was a root-owned, zero-byte regular file with one link. The
installed loader configuration was absent at each measurement. The guest had
working SSH and sudo and zero failed units after repair.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T075316Z-case53-empty-marker-lDWT
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

All 623 lab tests and seven evidence checks passed. Both effect and boot
replayed as `exposed`. Two full checkpoint reviews returned identical coverage
with 83 usable labels, two missing sudoers labels and all consumer minimums met
(exit 2 for incomplete coverage). The original loader-file criterion remains
unverified.

### 2026-12-03 — Step 7 case 65 accepted for standalone visudo validation

Verified the prior isolated archive and its two sets of native validator results.
The approved revision measures strict standalone validation of a comment-only
drop-in on read-only SquashFS images. Both variants had the same content,
ownership and path. The probe recorded the mode, mount flags, content hash,
command, exit code and diagnostic on a fresh installed-server guest.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T080329Z-case65-visudo-4oqd
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
```

Strict visudo validation returned 0 at 0440, 1 at 0666 immediately and on the
next boot with a mode-specific diagnostic, then 0 immediately after restoring
0440 and on the repaired boot. Guest recovery was healthy. The live drop-in was
absent at every measurement. The historical owner privilege listing remains
unverified. All 624 lab tests and seven evidence checks passed. Effect and boot
replayed as `changed` because the standalone policy failed the validation probe.
Two full reviews produced identical reports with 84 usable labels and only
case 66 missing (exit 2 for incomplete coverage).

### 2026-12-03 — Revised case 66 and Step 7 label freeze

Replayed the prior immutable-file run against the historical case definition
before editing the catalogue. The revised test checks the installed main policy's
bytes on alternate read-only images. It records the live file's mode, ownership,
digest and distinct inode at each measurement. The 0440 control passed. Both
0666 checks failed with the permission-specific error at edit and after reboot.
Restoring 0440 cleared the error immediately and on the repaired boot. The
guest had working owner SSH and sudo and no failed units. The historical live
owner sudo question remains unverified.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T081216Z-case66-main-visudo-UQNc
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
python3 "$RUN/review.py"
python3 "$RUN/checkpoint.py"
make lab-test
make eval-review EVAL_LABELS="$RUN/reviewed-candidates.json"
make eval-freeze EVAL_LABELS="$RUN/reviewed-candidates.json"
make eval-review EVAL_LABELS="$PWD/eval/labels.json"
```

All 624 lab tests and nine case-specific evidence checks passed. The reviewer
classified both edit and boot as `changed` because strict validation of the
alternate main policy failed. Both full reviews exited 0 and returned identical
reports. All 85 labels are usable, with full coverage of the original 83 IDs
under their current definitions. Frozen evidence: `signoff/eval-20261203T081506Z-f3615870837a117f3fb3ae17`.

### 2026-12-03 — Step 8 first live SmartConfig control

Ran the harmless `hosts-gateway-name` control with a fresh installed-server
guest, the Debian package built from this checkout, and the frozen Step 7
labels. Both the editor and an external writer appended the catalogue alias.
The journal linked the external write to its automatic store row. The stock
and edited TSV records showed a completed check with zero findings. Both
restores used the stock row. The final bytes matched the original and guest
health passed. Available store space before the incident was 7,498,719,232
bytes. The existing scorer accepted one complete case. The case-specific run
does not provide the general driver or catalogue-wide measurements.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T082031Z-step8-hosts-eFcp
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
make deb
make eval-review
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 "$RUN/test_replay.py"
python3 "$RUN/replay.py"
```

All six transcript replay tests passed. See `$RUN/results.json` and the guest
transcripts under `$RUN/hosts-gateway-name/attempt-1/`.

### 2026-12-03 — Step 8 hosts aliases and saved-edit replay

Added `lab/scside.py` to convert saved content-edit observations into records
for the existing scorer. The original pilot's result reproduced byte for byte.
Two fresh installed-server guests ran the commented loopback alias and invalid
IPv6 literal cases with the pilot package, verified by SHA-256. In each guest,
the editor saved the candidate, scd recorded it on external write, and the
checker reported zero added findings. Both incidents have frozen warning
labels. Both restores matched the stock bytes and left healthy guests.

Commands from the source checkout:

```sh
RUN=~/smartconfig-work/signoff/eval-20261203T083132Z-step8-hosts-aliases-nGdp
PILOT=~/smartconfig-work/signoff/eval-20261203T082031Z-step8-hosts-eFcp
export PYTHONPATH="$PWD/lab" PYTHONDONTWRITEBYTECODE=1 SC_LAB_ACCEL=kvm
make eval-review
flock -w 90 ~/smartconfig-work/m6/heavy.lock python3 -u "$RUN/launch.py"
python3 -m unittest test_scside
python3 lab/scside.py "$PILOT/hosts-gateway-name/attempt-1" "$RUN/hosts-commented-loopback-alias/attempt-1" "$RUN/hosts-invalid-ipv6-literal/attempt-1"
make lab-test
```

The scorer accepted three complete records, with 82 cases still unmeasured.
The report is an interim measurement. See `$RUN/results.json` and
`$RUN/score.json`.

## 2026-12-03 — M6 Step 8 cases #4–15

Measured two account-file edits, the synthetic permission marker, three flag
files and six fstab changes with the installed package. The CLI and daemon
shared a private configuration view. Owner SSH, sudo and failed units were
checked after recovery on the same boot. Login and mount effects belong to
the frozen Step 7 evidence. Two initial editor launches failed on a noexec
scratch filesystem. The successful reruns used an executable scratch directory.

The watcher replay now verifies creation and mode-change events against the
automatic version ID. All twelve changes were recorded and restored. The
checker reported no checker for #6 and #8. The #6 marker had a frozen error
label, while #8 was a harmless control. The cumulative scorer accepted 15 of
85 results with every applicable operation present. Seventy cases remain.

From the source checkout, `make eval-review` verified the 85 frozen labels
and `PYTHONDONTWRITEBYTECODE=1 make lab-test` passed 637 tests.
To replay the batch, set `run=$HOME/smartconfig-work/signoff/eval-20261203T084707Z-step8-cases04-15-wVSj` and run
`PYTHONPATH="$PWD/lab" python3 "$run/verify.py"`. Replay rejected independent
changes to the automatic version ID, restored file metadata and live state.
The run directory includes the captures, results, score and lab test log.

## 2026-12-03 — Step 8 cases #16–22 finish the fstab group

A fresh installed-server guest ran the packaged CLI and daemon against a
private fstab view. The wrong-UUID candidate used the guest's measured root
UUID. The missing NFS client produced no finding on any of the three finding
surfaces. The two harmless controls were clean. Four other edits were refused.
All seven automatic versions were recorded and all seven restores recovered
the original file and passed SSH, sudo and failed-unit checks on the same boot.

`make eval-review` returned 85 usable labels and zero issues. With
`run=$HOME/smartconfig-work/signoff/eval-20261203T095914Z-step8-fstab16-22-wfG7` and
`PYTHONPATH="$PWD/lab" python3 "$run/verify.py"` from the source checkout,
the scorer accepted 22 complete cases with 63 still pending. The archive
retains the initial software-emulated startup, which ended before measurement,
and the successful KVM run. The package digest matched the preceding batch.

## 2026-12-03 — Step 8 cases #23–33 complete the GRUB group

Two installed Ubuntu guests ran the package against private views of /etc
and /boot/grub. Each case used its guest's stock bytes and root UUID. The
editor refused six edits at end of input. All three finding surfaces missed
the two wrong-root changes, missing init program and missing default kernel.
All eleven changes were recorded. Recovery passed on the same boot in every
case. For #27, the initial restore requested confirmation to remove custom.cfg
and the forced restore recovered its original absence. The status report
continued to list that historical deletion as an error after recovery. Four
initial captures stopped at this status check and completed on a fresh guest.

From the source checkout, `make eval-review` accepted 85 frozen labels.
Set `run=$HOME/smartconfig-work/signoff/eval-20261203T112109Z-step8-grub23-33-KWl2` and run
`PYTHONPATH="$PWD/lab" python3 "$run/verify.py"` to reproduce the cumulative
score of 33 complete cases and 52 pending. Replay also rejected three altered
restore transcripts with a missing receipt, wrong version or missing prompt.

## 2026-12-03 — Step 8 measured all 85 catalogue cases

Added installed-package measurements for the remaining 52 cases in private
guest configuration views. The earlier 33 replayed identically. The cumulative
score has 85 cases with all applicable operations observed. The watcher recorded
80 of 80 applicable changes. All 15 harmless controls were free of added findings.

Case #50 exercised the private PAM fixture under the owner's home. The CLI
refused to edit inside the user-owned directory, recording no stock version.
An explicit manual stock snapshot let the runner exercise the restore as well.
The restore rejected the same parent and left the candidate in place. The harness
repaired the fixture, verified its original state and observed healthy SSH,
sudo and services. Two incomplete attempts are preserved alongside the successful
measurement. The scorer records the refused write separately from health after
a completed restore. Across the set, 81 of 82 attempted restores succeeded;
17 required confirmation. The packaged SmartConfig binary was the same as in
the earlier batches.

From the source checkout, `make eval-review` reported 85 usable frozen labels.
`PYTHONPATH=lab python3 -m unittest test_score` passed all 21 scorer tests,
including the new refusal case, and `make lab-test` passed all 638 tests and
guest shell syntax checks. Set `run=$HOME/smartconfig-work/signoff/eval-20261203T113105Z-step8-remaining-MnY9`
and run `PYTHONPATH=lab python3 "$run/verify.py"` to regenerate the results,
score and CSV. The archive includes the raw guest captures, recovery checks
and the comparison against the earlier replays.

## 2026-12-03 — Step 10 factory run on the installed guest

Integrated the existing Step 10 runner and tests from the isolated working
checkout. The seed `m6-step10-v1` exercised the packaged binary against all
26 regular files matching the guest's configuration graph. Content checks used
scratch copies. Metadata checks used private bind mounts of disposable inodes.
The preflight, package digest and post-run inventory are in
`~/smartconfig-work/signoff/eval-20261203T114725Z-step10-factory-0Jik`.

The guest ran `python3 mutant_run.py --metadata --sc /usr/sbin/sc --graph default.graph --seed m6-step10-v1 / run`
and `python3 mutant_run.py --metadata --sc /usr/sbin/sc --graph default.graph --replay / run`.
Both returned 0. All 1,064 cases produced complete checks, including 20 mode and
four owner changes. No panic, timeout or unexpected exit occurred. None of
the 331 neutral cases added a finding. Of 709 changed content cases, 422 produced
no added finding or note. The seeded ten-case review records possible follow-ups
without assigning incident outcomes. Stock content, mode and ownership matched
after the run and the guest passed SSH, sudo and failed-unit health checks.

From the source checkout, `PYTHONPATH=lab python3 -m unittest test_factory test_mutant_run test_scside test_score`
passed 77 focused tests. `make lab-test` passed all 649 tests and shell syntax
checks. Host verification matched the installed executable to the package,
recomputed every assessment against its baseline and matched the guest summary.

## 2026-12-03 — M6 rescue classifier and pre-triage baseline

The console classifier now distinguishes an explicit initramfs terminal. A real
missing-device diagnostic stays actionable when it appears alongside a lab
device timeout. The slow-udev retry requires every timed-out device to match a
known lab signature. From the source checkout,
`PYTHONPATH=lab python3 -m unittest discover -s lab -p test_lab.py` passed 137
tests. Working-tree `make fmt`, `make vet`, `make test`, `make race` and
`make m1-compat` passed. Their logs are in
`~/smartconfig-work/signoff/eval-20261203T120046Z-m6-release-Tmmc`.

The [archived baseline](../eval/REPORT.md) records the pre-triage package.
All 85 catalogue cases and 1,064 generated cases contributed. The review in
`~/smartconfig-work/signoff/m6-triage-step14-VKlNT8XX/triage.md` identifies
the measured outcome for each of 23 misses and 17 severity mismatches.
The restore refusal on the private PAM fixture remains open for release sign-off.

## 2026-12-03 — Defensive rules for three M6 baseline misses

`87d0bbe` adds `grub-cmdline-root` for absent local UUIDs. It covers the
two archived GRUB edits. Review found that a working alternate menu selection
or a network root handler can bypass a bad UUID. Those controls now have
regression tests. `8e45a2b` adds `netplan-nic-missing` for a single wired
default-route interface managed by the affected profile. A native networkd
override or fallback can keep the link up after a MAC typo. The checker skips
ambiguous native policy and has controls for drop-ins, fallback profiles,
optional adapters and alternative interfaces. The Netplan test runs the real
generator under a temporary root using the catalogue's stock file.

`go test -count=1 ./internal/check`, `go vet ./internal/check` and
`go test -race -count=1 -run '^Test(Netplan|Grub)' ./internal/check` passed.
These checker runs are separate from the baseline and candidate guest scores.

## 2026-12-03 — Step 11 packaged rescue passed in UEFI and BIOS

The rescue tests provision a disposable maintenance credential over the
authenticated owner connection. Both firmware runs reached the password prompt,
restored the original fstab and passed the repaired and follow-up boot checks
and D.1–D.5 package checks. UEFI passed in 10m29s and BIOS in 11m14s. The
executable and package digests matched across firmware. Each final run had
zero within-run retries. BIOS had one warning for a partially drawn GRUB
observer line. The selected menu entry and recovery were verified.

The first combined `SC_LAB_ACCEL=kvm make lab-e2e LAB_E2E_ARGS=--deb` run
passed UEFI. A concurrent source change triggered the BIOS build-freshness
guard. BIOS ran from an isolated checkout with the same baseline package,
using `SC_LAB_ACCEL=kvm make lab-e2e LAB_MODES=bios LAB_E2E_ARGS=--deb`.
Its first full run failed the emergency report comparison. A boot verdict was
already in the journal when the report printed. The corrected check verifies
the additional line against the independently recorded boot ID, timestamp
and reason. The fresh BIOS run passed, as did replay of the original UEFI
report under the corrected check. The command log, both manifests and
`results.json` are in `~/smartconfig-work/signoff/m6-step11-guest-kvm`.
Final release checks still require fresh candidate packages.

## 2026-12-03 — Step 12 UEFI evidence and step 13 baseline replay

Four of the five distinct UEFI rescue paths have verdicts. The missing
data-device path (`fstab-uuid-one-char`) passed with an authenticated
restore, matching stock SHA-256 and a fresh healthy boot. It also represents
the missing-label case. Three paths failed before rescue entry selection.

| Path | Evidence from the failed boot |
| --- | --- |
| `fstab-wrong-type` | The separate `/boot` mount failed. The boot-seen service finished, but the GRUB environment on that filesystem was unavailable. |
| `grub-cfg-root-wrong` | The default entry stopped in initramfs before the installed boot-seen service could run. The rescue entry was never selected. |
| `grub-cmdline-root-wrong` | The normal boot also stopped in initramfs. The expected shared-root failure requires an observation of the rescue kernel's own command line and endpoint. |

On the next boot in all three cases GRUB reported an empty SmartConfig
pending flag, `recordfail=1`, then timeout zero. Linux started without
operator input. The fixture sets `GRUB_RECORDFAIL_TIMEOUT=0` to isolate
SmartConfig's automatic menu. The fifth path, `grub-cfg-fi-deleted`,
ended during setup and has no verdict. Step 12 remains open.

The step 13 [baseline report](../eval/REPORT.md) reproduced byte for byte
with SHA-256 `476489a4c2841e226a2ee6a6cd7890d5cf3fd0862017890a70dc0d63d1777f2f`.
The archived pre-triage package contributed 85 catalogue cases and 1,064
generated cases. All 13 consumer groups met their coverage minima.
The catalogue replay found 23 distinct misses and 17 severity mismatches.
Post-triage candidate guest measurements, final review and release sign-off
remain outstanding.

From the source checkout, the following offline checks passed. The first
checked the four published rescue records against their boot intervals,
input and guest logs. The second reran `make -s eval-review` and
`make -s eval-baseline`, compared the report, and checked both input manifests.

```sh
signoff_dir="$HOME/smartconfig-work/signoff"
python3 -B "$signoff_dir/eval-20261203T121109Z-step12-uefi-5bDX/verify.py"
bash "$signoff_dir/resume-step13/verify.sh"
```

## 2026-12-03 — Publish the M6 manual rescue drills

Added a public VM guide covering a required tmpfs with an invalid size, a file-to-directory bind mount, and a manual-only mount as a control. It records watcher detection, diagnosis, restoration and healthy boot separately. The repository README links to the drills. [Manual rescue drills](../check%20test%20cases/README.md)

The running M6 guest previously rejected both required mounts, omitted the manual-only mount from normal boot requirements and restored the original fstab checksum after all three edits. End-to-end reboots for these specific drills remain for the tester. For this documentation change, all five shell snippets passed `sh -n`; the three fstab rows, section links and repository README link were checked. The released CLI confirmed `sc snapshot --help` and `sc status --help` expose the documented flags. GitHub's API confirmed the published installer and release report. `git diff --cached --check` checked the staged documentation.

## 2026-12-03 — Document the M6 system architecture

Added one system overview and four diagrams covering recording and storage, pre-save checks, boot recovery, and the QEMU test lab. The repository README links to the guide. Source links identify the M6 implementation even when the default branch changes. [Architecture diagrams](architecture/README.md)

Verified the source links against the tagged Git tree using `git cat-file -e`, checked the section anchors and manual-drill link, and rendered all five Mermaid blocks into SVG with Mermaid 10.9.5 in WebKit. The render check required a nonempty view box for every diagram. `git diff --cached --check` validated the staged documentation.

## 2026-12-03 — Reboot all three public rescue drills

Installed the GitHub release package on fresh Ubuntu 24.04.5 amd64 UEFI guests and used the three fstab entries from published guide revision `06bbfe9`. Both required mounts stopped normal boot. M6 recorded both changes and listed fstab in rescue, but checking missed both faults and the report supplied no restore command. The saved good ID restored the original file in both guests. The control booted healthy with its edited entry unmounted. All three final boots had zero failed units. [Measured results](../check%20test%20cases/README.md#observed-results-with-the-github-installer)

The private verification command was `python3 -B signoff/m6-github-drills/verify.py` from the sign-off workspace. It checked the fetched guide and package, per-VM installed hashes, console and SSH records, healthy boot IDs and the two restore checksums. Incomplete first attempts remain alongside the successful runs. BIOS and ARM64 were outside this run.

## 2026-12-03 — Detect two mount failures from the public M6 rescue drills

In the released package, the watcher saved both broken fstab versions, but
the checker missed the invalid tmpfs size and the file-to-directory bind
mount. The rescue console consequently offered no restore command.
The fstab checker now reports both errors without invoking external validators
and uses the mount's existing boot severity. It skips the bind comparison
when either path is unavailable or another declared mount could change its type.

The focused command below reproduced the misses before the change and passed
afterwards. It exercises checker severity, valid sizes, ambiguous paths, and
selection of the last healthy fstab in the rescue console.

```sh
go test -count=1 -run 'Test(RescueMountDrills|FstabTmpfsSizes|FstabBindTypes)$' ./cmd/sc ./internal/check
```

A clean checkout of candidate `d5da525` passed `make fmt vet test`,
`make race lab-test` (695 lab tests), and `make deb`. The first worktree
build failed to stamp Git metadata in the nested workspace. A clean local
clone built the package with the default flags. The rules-table test also
caught an overlong help line, corrected before the guest runs.

From the candidate checkout, the sign-off command was
`env LAB_REQUIRE_CLEAN=1 SC_LAB_ACCEL=kvm python3 -Bu ../run.py 1 2 3`.
Each fresh Ubuntu 24.04.5 amd64 UEFI guest installed the package with
SHA-256 `b75d5c8c4c743bccc7c4ff13aa7d802a925deb3c2fc5621271a398a98591a7c3`.

| Drill | Checker | Boot and recovery observed |
| --- | --- | --- |
| Invalid tmpfs size | Blocker, exit 2 | Normal boot failed on the required mount. The rescue report supplied a snapshot ID. Restoring it reproduced the original fstab checksum and the next boot was healthy. |
| File bound to directory | Blocker, exit 2 | Normal boot failed on the required mount. The recommended snapshot restored the original checksum and the next boot was healthy. |
| Invalid size with noauto | Warning, exit 0 | Normal boot was healthy with the edited fstab and the mount inactive. |

Per-guest reports and console logs are in the evidence workspace under
`signoff/m6-fstab-drill-fix/`. These results cover the local candidate on
amd64 UEFI. The published M6 package predates these changes.

## 2026-12-04 — Rescue assistance for recorded config file loss

After a failed boot, the rescue console can compare a deleted or zero-byte
config file with the restorable regular file at the last healthy boot.
This also covers paths without a checker. The report shows the saved ID
and offers a restore when there is one candidate. Checker errors and
blockers retain priority. A normal healthy boot does not propose this
rollback. Known flag and preload exceptions remain excluded.

On the existing implementation, the following tests reproduced the missing
suggestion for both deleted and emptied unchecked files and an emptied fstab.
They now pass, including actually applying the suggested ID. A test with two
emptied files checks that both healthy IDs appear without a single selection.

```sh
go test -count=1 -run '^TestRescue(LostConfig|MultipleEmptiedFiles)$' ./cmd/sc
make fmt vet test race lab-test
make deb
```

All Go packages, the race detector and 695 lab tests passed. Two fresh amd64
Ubuntu UEFI guests running build `41c6402` also passed. A test-only required
service consumed a watched config file with no SmartConfig checker. One guest
lost its contents, the other lost the entire file. In both, scd captured the
healthy version without a manual snapshot. Normal boot failed at the service.
The rescue console showed the matching saved ID before authentication. Running
the suggested restore recovered the original checksum, and each next normal
boot was healthy with zero failed units.

The guest exposed an overstatement in the boot summary. An inactive local-fs
target can result from a required service failing. Build `d6677cc` reports
the observed target state. The console fixtures, Go suite, race suite and lab
tests pass with the corrected wording. The lab runner is
`signoff/rescue-file-loss/run.py` in the evidence workspace, run with
`LAB_REQUIRE_CLEAN=1 SC_LAB_ACCEL=kvm`. No unattended restore was applied.

The final package also passed a fresh deletion drill. The first replay
stopped in the harness because it required one particular boot verdict.
The automatic report had already printed the correct path and healthy ID.
An interrupted normal boot can also be recorded as never reaching multi-user.
The corrected check accepts the observed failed-boot verdict, requires the
path and restore ID in the console output before login, and verifies the
restored bytes and healthy reboot. See the two d6677cc deletion records.

## 2026-12-04 — Diagnose a damaged GRUB menu from outside the installed OS

A failure before Linux starts can leave no SmartConfig boot event. The healthy
verdict now captures the generated menu with a stable observation and records
its snapshot ID and checksum. The new report inspects the actual generated
menu and independently checks the normal Ubuntu entry's literal kernel and
initrd references on its verified filesystem UUID. The watcher and `sc check`
use the target rule too. Offline diagnosis never sources installed config or
runs installed programs. Applying the displayed repair is a separate action.

The focused regressions first reproduced an unknown report command, a missed
empty menu without a validator, and an unavailable ID when the watcher had
not yet saved the healthy menu. The focused checks now pass:

```sh
go test -count=1 -run 'Test(OfflineGrub|Grub|UbuntuMenu|RulesTable|BootVerdict|VerdictCaptures)' ./cmd/sc ./internal/check
go test -count=1 -run '^TestGrubReportDefaultsAndUnmountedBoot$' ./cmd/sc
make deb
```

Verified the Debian package built from `ece77b3` in a disposable Ubuntu
24.04.5 amd64 UEFI VM with a separate ext4 boot partition. The healthy
verdict saved menu ID `9ca714`. An isolated candidate with a missing kernel
was detected before reboot. Emptying the installed menu then stopped the VM
at the GRUB prompt. With the VM powered off, the external binary identified
the empty menu and suggested the matching healthy snapshot on the guest's
read-only mounted volumes. The explicit restore from the live system's
chroot restored the menu. Its SHA-256 matched the original, the VM booted
normally, and systemd reported zero failed units. The initial lab invocation
stopped on SSH disconnect during guest poweroff. The rerun accepted that
disconnect only with a successful QEMU exit and resumed the installed VM.

The test scripts and outputs are in `signoff/grub-diagnosis/` in the evidence
workspace. The tested Debian package SHA-256 is
`6431d33ba2e4d6376365e31d6e5f72a205830d370f369a439880fe80c82d4726`. The shared-root layout was checked against disposable copies
of its generated menu with a missing kernel and a missing initrd. Dynamic
GRUB selection, firmware/NVRAM failure, and ARM hardware remain unverified.

Final build checks passed with `make fmt vet test race lab-test`, including
all 695 Python lab tests. An earlier race build ran across a source edit and
failed to resolve an import. The final run used the completed production
source.

## 2026-12-04 — Show other recent findings for manual investigation

The rescue recipe gave one restore choice. To investigate other possibilities,
`sc status --suspects` now shows up to four changed paths with the strongest
finding first. Within a severity it keeps the newest change first. Conditional
boot findings and ordinary changes of unknown impact have separate headings.
Each row includes a read-only way to inspect it. An earlier version is labelled
healthy only if it was recorded at the last healthy boot boundary. The normal
failed-boot status view includes the shortlist, and the compact rescue screen
points to the command when several paths are available.

The focused tests initially reproduced the unsupported flag. They now exercise
ranking, ties, the four-file limit, a checked fstab, non-fstab file loss, an
unclassified edit, a deleted file with a space in its name, and the console
row limit. The mounted-system GRUB report points to the installed store when
listing recent records. It does not rank those offline records.

```sh
go test -count=1 -run '^Test(Status|Rescue)' ./cmd/sc
go test -count=1 -run '^Test(OfflineGrub|StatusSuspects|StatusConsole)' ./cmd/sc
make deb
```

In a disposable chroot with a simulated emergency boot and a private store,
the amd64 package built from `5fdcdbf` ranked the fstab blocker above three
recently emptied service configs. All four displayed diffs and the verbose
check ran against the intended snapshots, and the damaged file and store row
count stayed unchanged. No VM reboot was needed for this reporting change.
See `signoff/manual-suspects/package-test.log` in the evidence workspace.

`make fmt vet test` and the focused race run
`CGO_ENABLED=1 go test -race -count=1 -run '^Test(Status|Rescue|OfflineGrub)' ./cmd/sc`
passed. The packaged smoke test used the final build with the healthy ID shown
once per item.

## 2026-12-04 — Browse recovery history

The operator asked to see the most recent restores first and choose which
one to inspect. `sc report` lists each completed restore by recording order,
including repeated restores of one path. The terminal accepts a selection by
number. Scripts can use the displayed restore ID. The offline HTML opens with
all records collapsed. Both views use the same historical states and redaction.

The restore writer saves the exact before-state reference in the same SQLite
transaction as the completed restore. A null reference records an absent file.
Older writers remain compatible. Their restores show the closest earlier
recorded version, with a label explaining its precision.

The first CLI regression test failed on the missing command. Focused checks
then covered selection, interleaved and same-second records, missing and empty
files, mode changes, HTML escaping, secret redaction and read-only legacy
history. The packaged smoke test extracted the amd64 build and performed two
restores in a disposable directory. A terminal selected the older record by
number. With networking disabled, Chrome opened the local HTML and a click
expanded that record. No system file was changed by the smoke test.

```sh
go test -count=1 -run '^Test(Report|RestoreHistory)' ./cmd/sc ./internal/store
make deb
evidence="$HOME/smartconfig-work/signoff/recovery-report"
python3 "$evidence/package_check.py" dist/smartconfig_0.6.99+git14.20261204011134.2547a52_amd64.deb
node "$evidence/browser_check.cjs"
```

`make fmt vet test race lab-test` passed, including 695 lab unit tests and
the guest shell syntax checks. The packaged CLI also displayed both symlink
targets in a separate restore. The older CLI compatibility check passed with
`SC_M1_BIN=/home/vboxuser/code/smartconfig/bin/sc-m1 go test -count=1 -run '^TestM1Compat$' ./internal/store`.
The package and browser checks used Ubuntu amd64 and disposable files.

## 2026-12-04 — Publish and verify the recovery update

Tag `recovery-2026.12.04` identifies `4c7c18d`. The downloaded amd64 package matched the build's SHA-256, `6e89e18a2f7615801680e16a8f1f78a69be9df77d43edb4842ac36df7a7ba02d`. Main includes the tagged source and the existing public drill and architecture guides.

Six Ubuntu 24.04.5 amd64 UEFI boot drills passed. Two mount failures and two required service config losses recovered through the rescue console. The GRUB prompt case recovered through mounted-system inspection and restoration. Each repair reproduced the saved checksum and a healthy normal boot. The manual mount control booted normally with the changed file intact. Each completed repair was retrieved by ID in the history report.

The 85 catalogue cases passed a separate, unprivileged file-level check using numbered disposable objects. The first run counted one false failure when the assertion matched a word inside a GRUB comment. Checking the report headers and the actual restored line resolved it. Four metadata-only fixtures used inert file contents. Paired ownership checks exercised both refusal under a user-owned directory and restoration under a root-owned directory. The interactive terminal, offline Chrome report and recent-suspect commands also passed. Platform coverage for these boot results is amd64 UEFI. [Per-case results](https://github.com/NikhilSah27/SmartConfig/releases/download/recovery-2026.12.04/recovery-test-results.json)

Commands from the tagged build checkout used the evidence workspace:

```sh
make deb
r="$HOME/smartconfig-work/signoff/release-4c7c18d"
(cd "$r/downloaded" && sha256sum -c SHA256SUMS)
export SC_LAB_ACCEL=kvm LAB_REQUIRE_CLEAN=1
python3 -Bu "$r/fstab/run.py" 1 2 3
python3 -Bu "$r/loss/run.py" 1 2
python3 -Bu "$r/grub/vm-drill.py"
python3 -B "$r/catalogue.py"
sudo -n python3 "$r/ownership.py"
python3 "$r/report/package_check.py" "$r"/downloaded/*.deb
node "$r/report/browser_check.cjs"
sudo -n python3 "$r/../manual-suspects/package-test.py" "$r"/downloaded/*.deb
python3 -B "$r/summarize.py"
```
