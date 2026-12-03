# Evaluate SmartConfig

[M6 release evaluation](M6_RELEASE.md) · [Earlier candidate](CANDIDATE.md) · [Pre-triage baseline](REPORT.md)

The M6 catalogue measures what happens when a single configuration change takes
effect on an Ubuntu 24.04 server. The guest's configuration, consumer output,
boot observations and recovery determine its label. A separate run applies the
same case to the installed SmartConfig package and records what the editor,
watcher, checker and restore command do. Generated mutants exercise checker
robustness and neutral edits. Only catalogue cases have measured service
outcomes. [Baseline report](REPORT.md) · [M6 evaluation plan](../docs/M6_PLAN.md).

## Reproduce the published baseline

From the source checkout, run these as your normal user with Python 3.12.
The first two commands work from a checkout alone. The last three use the
archived evidence under `~/smartconfig-work/signoff/`. Set `EVAL_SIGNOFF` to
the directory containing the same archives if you keep them elsewhere.

```sh
python3 -B lab/incidents.py check eval
make lab-test
make eval-review
make eval-baseline
make -s eval-baseline | diff - eval/REPORT.md
```

`eval-review` verifies the pinned guest identity, catalogue hashes, evidence
checksums and oracle observations against the archived controls. It returns
nonzero for a missing archive or unusable label. `eval-baseline` reads the frozen
labels, the cumulative catalogue records and the recorded stock and mutant TSV
results. It checks the input hashes, recomputes the score and emits the report
on standard output. Neither command starts a guest or measures the current
checkout's binary.

The report names the three archive directories. The raw files that support
each truth label are listed in that ID's `evidence` array in `labels.json`,
relative to the frozen truth archive. In the catalogue archive, `cases.csv`
lists every measured surface and restore decision. In the factory archive,
`factory/attempt-1/mutants.json` includes the seed, graph and executable hashes,
stock inventory, TSV observations and per-mutant assessment. The installed
guest also regenerated its mutant inventory during its own replay.

## Verify the release truth gate

Run `make eval-truth` from a clean candidate checkout with the pinned lab image
provisioned. The command verifies the published label checksums and observations,
then starts an installed-server UEFI guest. It checks owner SSH, password-verified
sudo, failed services and the multi-user target before and after one normal
guest reboot. The two boot IDs must differ. The command prints the path to
`control.json` in the sign-off directory. That file identifies the candidate,
firmware and guest. Use `EVAL_TRUTH_ARGS="--mode bios"` to select BIOS. Stale
labels require new observations of the affected cases.

## Measure the candidate package

From a clean candidate revision on a provisioned lab machine, run the
three catalogue cases covered by the new GRUB and Netplan rules.

```sh
make eval EVAL_ARGS="--case grub-cfg-root-wrong --case grub-cmdline-root-wrong --case netplan-mac-typo"
```

The target builds the Debian package and measures it in a fresh UEFI guest.
The observer exercises the package commands on private file views and checks
guest health before and after each case. The frozen label supplies the
consumer outcome. The runner checks the revision again after collection. It prints the path
to `summary.json`. For this three-case run, `PARTIAL` with
`requested_complete: true` exits zero and records measurements for all three.
Read `results.json` for rule IDs, severities and changed lines on each
measured surface. `score.json` gives aggregate counts. Complete coverage is required for a pass. A measured restore failure or a
disqualifying finding on a designated harmless control can establish a failure
while other cases are still pending. Without `--case`, the runner requests all
42 currently supported cases out of 85 and exits nonzero for `PARTIAL`.
Check `requested_unmeasured` for requested cases that need another attempt.
An empty list means all requested cases have records.

Revision `19a653b` measured those 42 cases, including one successful retry.
Two supplemental sysctl file-creation cases on the same package brought its
total to 44. The standard runner does not accept those two IDs. Revision
`895617d` passed S1 on its own package and S2 with two healthy control boots.
The combined evaluation replays the standard and supplemental captures,
deduplicates case IDs, and pairs each measured case with its frozen baseline.
The standard runner covers 42 distinct cases and supplemental runs supply
43 additional IDs.
All 15 harmless controls stayed clean. The confirmed restore refusal in
case #50 failed the original S3 criterion. The combined replay covers all 85 cases, including native-path editor, watcher,
checker and restore measurements for the final eight. The candidate report lists
the outcomes and identifies the evidence archive. [Candidate report](CANDIDATE.md)

The later review runner at `b98dba4` records the verified case IDs and the
final revision check when collection is interrupted. Its verdict stays
`INCONCLUSIVE`. The runner shipped at `895617d` can leave per-case files
after an interruption and does not include those checkpoint fields in its
summary. A complete capture of a refused restore requires both the ownership
diagnostic and evidence that the package left the file as it found it.

## Verify the amended case #50 criterion

The paired check installs the candidate package on a fresh UEFI lab guest.
It snapshots and changes two private copies of the frozen PAM fixture.
In the user-owned home it checks the exact refusal and file state.
Under root-owned ancestors it checks the package's restore receipt, the
original bytes, UID, GID and mode 0600. Independent SSH, sudo and service
probes verify guest health on the same boot. Run from the source tree with
a built candidate checkout and its Debian package.

```sh
python3 -B lab/restore_pair.py --source "$candidate" --deb "$deb" --output "$new_directory"
python3 -B lab/restore_pair.py --source "$candidate" --deb "$deb" --output "$new_directory" --replay
```

For `895617d`, the dated addendum combines this check with the original
85-case comparison and the generated checks. The original comparison still
reports 81 successful catalogue restores in 82 attempts. The companion is
scored separately. [Acceptance criteria](../docs/M6_PLAN.md#11-acceptance-and-sign-off) · [Run record](../docs/CHANGE_AND_TEST_LOG.md#case-50-restore-sign-off-amendment)

## Replay the corrected candidate comparison

The local branch `m6-eval-895617d` identifies the tested code. Its clean
build checkout, Debian package, executable and frozen labels are under
`~/smartconfig-work/signoff/m6-root-correction-DQQPEQUD/source/` in
`dist/`, `bin/sc` and `eval/labels.json`. The local review branch
`m6-evaluation-review` at `4aeff4e` contains the later observer changes.
The final candidate report and release review are in the canonical working
checkout under `eval/CANDIDATE.md` and `docs/reviews/2026-12-03-m6.md`.

Keep the sign-off directories in their original relative layout. The replay
scripts and most candidate captures are in `signoff/m6-final-895617d/`.
They also read earlier candidate captures under `signoff/m6-s2-895617d/`,
the pre-triage incident and generated-input archives, and the reviewed UEFI
observer under `signoff/step12-uefi-menu-replay-mrpBSuIM/`. The per-case
map at `m6-final-895617d/combined/source-per-case.json` lists capture paths
relative to `signoff/`. Rescue replay reads the corresponding private run
directories under `~/.cache/smartconfig-lab/runs/`.

From `~/smartconfig-work`, replay the recorded observations and compare the
regenerated page to the copy in the source checkout.

```sh
python3 -B signoff/m6-final-895617d/rescue/matrix.py replay both
python3 -B signoff/m6-final-895617d/factory/run_factory.py --verify signoff/m6-final-895617d/factory/installed-qcboah3x
python3 -B signoff/m6-final-895617d/update-report.py
cmp signoff/m6-final-895617d/candidate-report.md ~/code/smartconfig/eval/CANDIDATE.md
```

The rescue replay checks the original private run directories named in the
receipts. Its process exit describes whether it verified the requested
evidence. Each row reports the product result. The factory verifier recomputes
its receipt from the raw stock and generated-input checks. The catalogue replay checks
the package and label hashes, verifies each installed capture, deduplicates
repeated cases and scores the matching baseline IDs. The report gives the
release verdict separately. [Candidate comparison](CANDIDATE.md)

## Run a failed-boot rescue check

`python3 -B lab/rescue_eval.py inventory` lists the five distinct paths and
the six frozen failed-boot cases they cover. On a prepared lab machine,
`make build` builds the CLI. For example,
`python3 -B lab/rescue_eval.py fstab-wrong-type --mode uefi` boots the package
in a fresh overlay, records the healthy starting point, observes the failure
and selects the rescue entry. A successful repair requires the stock file
hash and a healthy reboot. Use `--mode bios` for the same path under BIOS.

Each run prints the location of `rescue-eval.json`. A shared invalid root
UUID can prevent the rescue kernel itself from mounting root. The runner marks
this path `EXPECTED_FAILURE` only when the rescue kernel's own command line
and initramfs diagnostic corroborate it. Both `PASS` and `EXPECTED_FAILURE`
exit 0. Read the recorded status when counting successful repairs. Exit 1 is
a measured product failure and exit 3 is inconclusive.

## Read a catalogue case

Each `incidents/<consumer>/<id>.json` describes the target path, a change, when
the consumer applies it, the suspected cause, the repair and the author's
initial severity guess. Controls use `harmless: true`. The measured outcome
can disagree with the guess. `guest.json` describes the pinned image,
installed file metadata and guest facts. `guest/` holds the corresponding
stock content used by the catalogue tests. [Harmless mount option example](incidents/fstab/fstab-noatime.json).

Read each case's current path and probes. Six original IDs received revised
criteria for the login shell, shadow permission marker, private PAM service,
empty preload marker and two standalone sudoers policies. For example, the
preload marker demonstrates whether an unprivileged account can write an empty
file. Its label describes that measured exposure. [Fixture definition](incidents/preload/preload-world-writable.json).

Catch rates compare findings added by the change to those on stock. A recorded
watcher version can have zero added findings. The editor applies to eligible
content edits and creations. Metadata changes are assessed by the watcher,
on-disk check and restore where applicable. The watcher can record link changes
without a checker reading the target. The scorer excludes inapplicable
operations from each denominator. Restore health requires a completed restore
and evidence of healthy SSH, sudo and services. [Surface rules](../lab/incidents.py) · [Scorer](../lab/score.py).

## Add a case and collect its evidence

1. Start in the affected consumer directory. Use a unique ID that matches the
   filename, an absolute guest path, one plausible change, an `applies` action,
   a cause, a repair and a guess. Use an `expect` probe when a partial change or
   fallback can otherwise look healthy. Use an `exposure` probe for observable
   permission changes. Keep stock fixtures and metadata consistent with
   the disposable guest. [Format and allowed operations](../lab/incidents.py).
2. Run `python3 -B lab/incidents.py check eval` and `make lab-test`. The first
   checks IDs and schema. The tests also exercise the edit, its applicability
   and guest fixture assumptions.
3. Collect the consumer measurements in a disposable installed-server lab guest.
   Record the unchanged control, applied change, effect and boot observations,
   and recovery. Boot failures and SSH-only lockouts require corroborating
   causal evidence and repeated observations. Keep each result with the source
   files used by the oracle. [Lab guide](../lab/README.md) · [Observation and retry criteria](../docs/M6_PLAN.md).
4. Review a candidate with `make eval-review EVAL_LABELS=/path/to/run/labels.json`.
   After review, `make eval-freeze EVAL_LABELS=/path/to/run/labels.json`
   archives the cited evidence and publishes `eval/labels.json`. Changing a
   truth-relevant part of a case requires new evidence for that case. Freezing
   labels publishes only the truth dataset.
5. Measure the package on each applicable surface against stock and confirm
   recovery on the guest. Archive those records with the executable identity
   and fresh factory results before reporting a new score. The dated replay
   above reproduces the first baseline. Candidate sign-off also needs controls
   on a clean tree, the package E2E run and the distinct rescue paths in both
   firmware modes. [Acceptance criteria](../docs/M6_PLAN.md).
