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
