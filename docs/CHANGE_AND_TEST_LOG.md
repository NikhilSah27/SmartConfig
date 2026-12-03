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

## 2026-12-03 — Publish the M6 manual rescue drills

Added a public VM guide covering a required tmpfs with an invalid size, a file-to-directory bind mount, and a manual-only mount as a control. It records watcher detection, diagnosis, restoration and healthy boot separately. The repository README links to the drills. [Manual rescue drills](../check%20test%20cases/README.md)

The running M6 guest previously rejected both required mounts, omitted the manual-only mount from normal boot requirements and restored the original fstab checksum after all three edits. End-to-end reboots for these specific drills remain for the tester. For this documentation change, all five shell snippets passed `sh -n`; the three fstab rows, section links and repository README link were checked. The released CLI confirmed `sc snapshot --help` and `sc status --help` expose the documented flags. GitHub's API confirmed the published installer and release report. `git diff --cached --check` checked the staged documentation.

## 2026-12-03 — Document the M6 system architecture

Added one system overview and four diagrams covering recording and storage, pre-save checks, boot recovery, and the QEMU test lab. The repository README links to the guide. Source links identify the M6 implementation even when the default branch changes. [Architecture diagrams](architecture/README.md)

Verified the source links against the tagged Git tree using `git cat-file -e`, checked the section anchors and manual-drill link, and rendered all five Mermaid blocks into SVG with Mermaid 10.9.5 in WebKit. The render check required a nonempty view box for every diagram. `git diff --cached --check` validated the staged documentation.

## 2026-12-03 — Reboot all three public rescue drills

Installed the GitHub release package on fresh Ubuntu 24.04.5 amd64 UEFI guests and used the three fstab entries from published guide revision `06bbfe9`. Both required mounts stopped normal boot. M6 recorded both changes and listed fstab in rescue, but checking missed both faults and the report supplied no restore command. The saved good ID restored the original file in both guests. The control booted healthy with its edited entry unmounted. All three final boots had zero failed units. [Measured results](../check%20test%20cases/README.md#observed-results-with-the-github-installer)

The private verification command was `python3 -B signoff/m6-github-drills/verify.py` from the sign-off workspace. It checked the fetched guide and package, per-VM installed hashes, console and SSH records, healthy boot IDs and the two restore checksums. Incomplete first attempts remain alongside the successful runs. BIOS and ARM64 were outside this run.
