# Worklog

What we are doing now, and a dated log of what is done. Updated and pushed
after every step. For the full history, decisions and recovery guide see
[PROJECT_LOG.md](PROJECT_LOG.md).

## Now

**Where things stand (2026-12-03):**

- **M6 is complete.** All 17 steps closed on `c2a1f81` (local tag `m6`). The release replay verified 85 cases, 1,064 generated inputs, the paired #50 restore and all ten firmware outcomes. The private evidence is under `signoff/m6-release-c2a1f81/`. [Release evaluation](../eval/M6_RELEASE.md)
- **M1 to M5 are done and tagged.** M5's tag `m5` is on `8f91158`.
- **This VM runs the package,** `smartconfig` `0.5.99+git75…9f017ab`
  (the round's build). Its scd runs from `/usr/lib/systemd/system`,
  with `sc` in `/usr/sbin`.
- **The M5 follow-up round is done** (2026-10-23, your word: "yes it
  counts, write done"). **"done" for the M6 session:** M6's steps 4
  onward may use the lab, and its commits may land here. All nine steps
  are built, reviewed and signed off on `9f017ab`: the lab's `--deb` run
  in both modes, `accept-m2/3/4` as root with the package over 0.5.0,
  and the reboot with its read-only check, all PASS (log, 2026-10-16
  and 2026-10-23).
- **The round, as it ran** (your call, 2026-10-09, "do the M5
  follow-up round"; your four picks, all on the recommended answer). The
  plan is in [MILESTONES.md](../MILESTONES.md), "M5 follow-ups (the
  round of 2026-10-09)": nine steps in chunks I to L (the store,
  restore and checks, secrets, apt), one step at a time, each chunk
  closed by a review. The sign-off runs at the end each wait for your
  OK. **Chunk I (steps 1-2) is done and reviewed**
  ([reviews/2026-10-09-m5-followups-chunk-i.md](reviews/2026-10-09-m5-followups-chunk-i.md),
  fixes `9d43980`). **Chunk J (steps 3, 4, 5, 5a and `8b98817`) is
  done and reviewed**, and its 13 findings fixed
  ([reviews/2026-10-12-m5-followups-chunk-j.md](reviews/2026-10-12-m5-followups-chunk-j.md);
  your picks for J1, J6 and J7, 2026-10-12, all on the recommended
  answer). **Chunk K, step 6 is on main** (`47d35a5`, 2026-10-16:
  secret files shown hidden; M6 step 2's `sc check --tsv` can build on
  it). Step 7 is on main too (`1d6671a`, `--show-secrets` as root).
  **Chunk K is done and reviewed**
  ([reviews/2026-10-16-m5-followups-chunk-k.md](reviews/2026-10-16-m5-followups-chunk-k.md);
  your picks for K1 and K7, 2026-10-16, both on the recommended answer).
  **Chunk L is built:** step 8 (`ea50fad`, the apt hook) and step 9
  (`9a40d4e`, the lab's `--deb` checks the upgrade's rows). **Chunk L
  is done and reviewed**
  ([reviews/2026-10-16-m5-followups-chunk-l.md](reviews/2026-10-16-m5-followups-chunk-l.md);
  L1 high, all six fixed). **All nine steps of the round are built and
  reviewed.** The handoff, now history: `~/smartconfig-work/M5FU-RESUME.md`.
- **Earlier M6 checkpoints.** All 13 initial commits are on main. Step 2 adds
  `sc check --tsv` for the evaluation runner. Step 4 adds authenticated guest setup and
  read-only boot evidence. Step 5 is complete. The owner accepted the
  access-loss transcripts and harmless exposure fixture alongside the live
  UEFI service tests. Step 6 passed the archived boot replays, QMP snapshot
  experiment and authenticated reboot check. At the step 15 checkpoint, 16 of 17 steps were complete (0–15).
  Step 7 froze 85 reviewed labels, including all 15 designated harmless controls.
  The frozen set passed archive replay and met every consumer coverage minimum.
  All 83 original IDs have reviewed current definitions. Six use revised criteria
  for the login shell, shadow marker, private PAM service, empty preload marker,
  standalone sudoers drop-in and standalone main sudoers policy.
  Step 8 measured all 85 cases against the installed package. The watcher recorded
  all 80 applicable changes. Of 82 restore attempts, 81 recovered stock and passed
  guest health checks. In #50 the parent ownership check refused the write. The
  harness repaired the private PAM fixture and verified guest health. All 15 harmless
  controls were clean. Step 10 checked 1,064 generated cases across 26 guest files.
  All 331 neutral cases were clean. The guest replay matched the original run.
  Step 11 passed the packaged rescue scenario in UEFI (10m29s) and
  BIOS (11m14s). Both authenticated, restored stock and verified healthy boots
  on the same package. The independent boot ledger resolved the BIOS report
  timing difference, and the corrected check also passed on the original UEFI
  evidence. Step 12 measured all five UEFI paths. The missing
  data-device path recovered. The separate boot-mount failure and both
  root-UUID paths failed at the automatic menu. The damaged-menu case reached
  rescue and listed the changed GRUB file but gave no stock restore instructions.
  The [step 13 baseline](../eval/REPORT.md)
  reproduced byte for byte from the 85 catalogue cases and 1,064
  generated cases measured on the pre-triage package. A review identified 23 distinct misses and 17 severity mismatches.
  Two new checker rules cover the two GRUB root UUID cases and the single-uplink
  Netplan MAC typo. On a clean evaluation revision (`19a653b`), all three
  changes produced blockers across edit, watcher and check. All 42 supported
  catalogue cases have verified candidate measurements, including one case
  retried on a fresh guest. Six designated controls stayed clean. The watcher
  recorded all 42 changes and all 42 restores recovered stock and passed guest
  health checks. Two supplemental private sysctl cases also replayed on the same
  package and frozen labels. That brought the first candidate to 44 of 85 before the root suite caught a snapshot defect.
  Candidate `19a653b` passed the S1 packaged tests in UEFI and BIOS. S1 failed
  on the root Go suite when a changed symlink target was reported stable.
  After the fix, clean revision `895617d` passed S1, including all nine Go packages
  as root and packaged recovery in UEFI and BIOS. S2 passed on the same clean
  revision. All 85 frozen labels verified and a fresh UEFI guest completed two
  healthy boots. Step 14 replayed the standard runner and supplemental captures
  on the corrected revision for all 85 frozen cases. The editor refused 35 of 55
  eligible adverse edits, up from 32 on the baseline. The watcher recorded all 80
  in-scope changes and 81 of 82 restores recovered stock with a healthy guest. All three
  targeted edits were refused. All 15
  designated controls were clean. The 1,064 generated checks also replayed,
  with zero added findings across all 331 neutral inputs. All 23 baseline
  misses have dispositions. The owner accepted the remaining severity
  disagreements and the two proposed SSH and sudo rules as M6 limits.
  The final eight ran at their configured paths in a private view on an installed
  guest. Six edits were refused, eight changes recorded and eight restores verified.
  In the original ten S4 combinations, one passed, five failed and four were inconclusive.
  Step 15 is complete. Three reviewers verified the catalogue and factory,
  the rescue verdicts, and the implementation against the release instructions.
  Review corrected factory receipt verification, the catch-rate and line
  agreement tables, and the paths needed to reproduce the results. Step 16 was open at that checkpoint. [Final review](reviews/2026-12-03-m6.md#step-15-final-review)
  **Case #50 passed the amended S3 criterion on `895617d`.** The installed
  package refused the user-owned destination, preserved the changed fixture
  and restored stock bytes and metadata on the root-owned companion. SSH,
  sudo and services were healthy. The original S3 verdict was FAIL.
  The original S4 run had five failed and four inconclusive combinations.
  A new package from `c2a1f81` exposes GRUB's menu on early boot failure
  and adds stock restore guidance. **S4 is complete on this package.** Eight
  scenarios restored stock and booted healthy. Both firmware modes confirmed
  the expected shared-root limitation. The BIOS syntax retry used host observer
  `a31b39f`. Case #50 also passed its paired check on this package. The earlier revision supplied the S1–S3 evidence then available. [S4 verification](CHANGE_AND_TEST_LOG.md#packaged-s4-rescue-repairs) [Restore sign-off addendum](CHANGE_AND_TEST_LOG.md#case-50-restore-sign-off-amendment)
  [Candidate results](../eval/CANDIDATE.md) · [Release review](reviews/2026-12-03-m6.md) · [Change and test log](CHANGE_AND_TEST_LOG.md)
- **M7 (`sc why`, a local model) is not planned yet.** It needs your
  decisions first: the runtime, the model and its licence, packaging, and
  an exception to the one-binary and dependency rules.

Where each milestone stands: [MILESTONES.md](../MILESTONES.md). A
progress dashboard as it was on 28 Sep (M1):
[visuals/progress.html](visuals/progress.html).

**The review of the whole plan (2026-10-09, after M5)** checked every
plan, roadmap and overview doc and the M6 draft. The write-up is
`~/smartconfig-work/project-review-2026-10-09.md`. It found three things:
- **Docs that were wrong after M5.** They are fixed (log, 2026-10-09).
- **Work that no milestone owns.** It is listed in MILESTONES, "Open,
  with no milestone yet". The items with the most at stake are now the
  M5 follow-up round. The rest wait for your decision.
- **Errors in the M6 draft.** They are fixed in draft 2.

**Still waiting for you:**

- [x] **The M5 follow-up round's sign-off** (MILESTONES, "Then, each with
  your OK"). All PASS on `9f017ab`: `make lab-e2e LAB_E2E_ARGS=--deb` in
  both modes (log, 2026-10-16); `accept-m2`, `accept-m3` and `accept-m4`
  as root and the new package installed on this VM; the reboot and its
  read-only check (log, 2026-10-23). It counts (your word, 2026-10-23).

- [ ] What happens to the rest of "Open, with no milestone yet" in
  MILESTONES: LVM/LUKS, applied markers, ACLs, extra roots, the user
  scope file, restores into user-owned directories, and the smaller
  items.
- [x] The M6 review recorded the following severity questions. The owner accepted the measured limits on 3 December 2026. [Review dispositions](reviews/2026-12-03-m6.md)
  - `grub-default-syntax` is a blocker, but a broken `/etc/default/grub`
    makes `update-grub` fail and keep the old menu. The danger comes
    later, when a kernel is removed.
  - The M6 pilot's "first rule" case (`init=`) falls back to
    `/sbin/init`; only a bad `root=` breaks the rescue entry.
- [ ] [M5_PLAN.md](M5_PLAN.md) questions 1-5 and 7: dpkg-deb or nfpm,
  `/usr/sbin`, purge, the hand install, the package's name, the
  command's name. `m5` went out on the recommended answers; say if one
  should turn round. The plan itself is not approved.
- [ ] The license (M5 question 6): "Decide later" (your answer,
  2026-10-09). It matters before M7, whose model has a licence of its
  own, and before any wider release.
- [ ] A ruleset on main (roadmap question 7: none exists) and host
  details (question 13).
- [ ] On the host: 4 vCPUs and the VMSVGA graphics controller (black
  screens after login, log 2026-10-03).
- [ ] On the host: why this VM stands still for minutes at a time. In
  the lab runs of 2026-10-06 it did for 167 and 318 s (UEFI) and 384 s
  (BIOS, which cost that run its verdict), then 250, 364, 400, 400 and
  265 s back to back (the BIOS rerun: about 24 minutes in which the VM
  barely ran, `signoff/lab-e2e-22383a0/bios-stall-5-1.txt`). On
  2026-10-05 it also went down without a shutdown three times, and once
  more on 2026-10-06 at about 11:30 UTC, idle (`last -x`: crash). It
  crashed twice more after 2026-10-09 21:57 UTC, and the first crash
  damaged this repo's `.git` (log, 2026-10-11). Sleep
  or power saving on the host is the first thing to look at. M6's long
  lab runs depend on this. On 2026-10-15 it froze three times, 1, 16
  and 9 minutes after boot, twice with the guest idle: look at
  `VBox.log` after a freeze (Guru Meditation, `VERR_`, paused), the
  green turtle (Hyper-V), and the vCPUs (log, 2026-10-16).
- [ ] A VirtualBox snapshot of this state. M2 to M5 are installed on
  this VM, and restoring an older snapshot undoes them; the code is safe
  on GitHub.
- [ ] Whether to soak 0.5.0 for 24 hours: read-only checks once this VM
  has run 24 h on it (uptime, scd restarts, memory, log volume,
  unexplained rows). No build since M2 has had a 24-hour soak.

Done (kept for reference): the reboot of this VM on the package
(2026-10-09; the read-only check passed on its first two boots), and
this VM's `/usr/sbin/policy-rc.d` (your answer, 2026-10-09, "Move it
aside": it is `/var/backups/smartconfig/policy-rc.d.image`, sha256
`7a5c733d…`; to put it back, `sudo mv` it to `/usr/sbin/policy-rc.d`).

## Earlier "Now" notes (M2 to M5)

What "Now" said while each milestone was built, kept as written; the
log below has the details.

**M2 plan approved** (2026-09-28, "start M2, all my picks"): every
recommendation in [M2_PLAN.md](M2_PLAN.md) section 16 and in
[NEXT_STEPS.md](NEXT_STEPS.md) holds.

**Overnight run, starting 04:30 IST (23:00 UTC) on 28 Sep, unattended:**

1. Setup from the roadmap answers: CLAUDE.md edits (question 8), local git
   hooks against secrets (6), CI (5), a supported Go checked with govulncheck
   (9), `make race` (4).
2. M2 steps 1 to 16 in plan order, one step at a time, each with its tests,
   checks, commit, worklog line and push; chunk reviews as the plan says.
3. Only in the repo and in throwaway `SC_HOME`s. No install of the watcher,
   no reboot, nothing written to `/etc`, `/boot` or the real store.
4. It stops, and writes why here, at the acceptance run and the sign-off
   runs (they need the VM snapshot and your OK), or when the plan says
   "stop and ask".
5. Planning and design agents run on Fable; work that needs several agents
   (chunk reviews, checks) runs as ultracode workflows.

**Now: M3 is being built** ([M3_PLAN.md](M3_PLAN.md), approved 2026-10-03,
"great go ahead": all 7 recommendations of its section 14, which also
passes gate G1, scd may run validators as root). 16 steps in five chunks,
one at a time. Done: step 1 (`45df7da`). Step 2 (`95da13b`). Step 3 (`b665691`). Step 4 (`efc2ce3`): chunk A is built and reviewed
([reviews/2026-10-03-m3-chunk-a.md](reviews/2026-10-03-m3-chunk-a.md),
fixes `a2e325f`). Step 5 (`afa9403`). Step 6 (`5f6068b`). Step 7 (`c997865`): chunk B is built and reviewed
([reviews/2026-10-03-m3-chunk-b.md](reviews/2026-10-03-m3-chunk-b.md),
fixes `a946f6f`). Chunk C (steps 8-11) is built: four agents built the checkers in
separate worktrees, Claude reviewed and integrated each; reviewed
([reviews/2026-10-03-m3-chunk-c.md](reviews/2026-10-03-m3-chunk-c.md),
fixes `41c87bf`). Timing-bound tests made robust (`5b1d5a5`). Step 12 (`580e1d1`). Step 14 (`7ccb3d9`).
Step 13 is in (`a73dfde`, `2e4d4ee`) and the acceptance script is
committed, not run (`2ff038b`). Chunk D is reviewed
([reviews/2026-10-03-m3-chunk-d.md](reviews/2026-10-03-m3-chunk-d.md),
fixes `2fb037e`, plan change C8). Step 15, the docs, is in (see the log).
**M3 is built. Now: the sign-off runs** (plan section 11; your call,
2026-10-03: close the M2 soak now and sign off, on the snapshot you
already have). S1, S2 and S3 are done, and S4's final review is
closed ([reviews/2026-10-03-m3-final.md](reviews/2026-10-03-m3-final.md),
fixes `297fbc7`, `bb31f3e`, plan change C9, 8 follow-ups in MILESTONES).
`accept-m3` passes on the fixed build. **M3 is done: tag `m3`**
(2026-10-03); the fixed build runs as scd.

**Now: M4 is being built** ([M4_PLAN.md](M4_PLAN.md), approved
2026-10-04, "approved": all 7 recommendations of its section 10). 13
steps in five chunks, one at a time. Done: steps 1-3, chunk A built and reviewed
([reviews/2026-10-04-m4-chunk-a.md](reviews/2026-10-04-m4-chunk-a.md),
fixes `49a0a5b`). Done: steps 4-6, chunk B built and reviewed
([reviews/2026-10-04-m4-chunk-b.md](reviews/2026-10-04-m4-chunk-b.md),
fixes `40288d8`, plan change C4). Done: steps 7-10, chunk C built and reviewed
([reviews/2026-10-04-m4-chunk-c.md](reviews/2026-10-04-m4-chunk-c.md),
fixes `683678a`, plan change C5). Step 11, the QEMU lab (`lab/`,
`make lab-e2e`), is committed (`9f29ea5`, with its one product fix
`55d2bde`). The step 11 check on `618e4e9`: UEFI passed; BIOS did not in
three runs, none of them a fault of sc (log, 2026-10-05), and the last
one needed a lab fix (`bec333b`). The second round (on `225e2d6`) gave
no verdict either: UEFI stalled before GRUB, and this VM went down
during BIOS (log, 2026-10-05). The lab now retries such a stall
(`152ecbe`). **The step 11 check passed** on `56f5359`: `make lab-e2e`
PASS, UEFI and BIOS, clean tree, with boot 5, no retries (log,
2026-10-05). **The chunk D review is closed** (2026-10-06;
[reviews/2026-10-05-m4-chunk-d.md](reviews/2026-10-05-m4-chunk-d.md),
plan change C6). Two reviewers: 1 high (narrow), 10 medium, 13 low,
5 cleanups, none of which changed the PASS on `56f5359`. Fixes
`3115b71` (sc: the 60 s limit, the hangup flag, the login hint),
`9d3df9e` (lab: verdict classes, teardown, the cache); from the runs
of the fixes `1d25037` and `c70d886` (sc: the console writer's turn,
a host pause as one slice), `64911f4` and `0ccba27` (lab: the second
command line, a SHUTDOWN not lost); the mutation tests `fcb1b6d` and
`a371738` (326 lab tests). `make lab-e2e` on `22383a0`: UEFI PASS
(24m29s, 0 retries) and, in a bios-only rerun of the same tree, BIOS
PASS (45m14s, 2 lab retries, both the host's pauses); both with boot 5
and `dirty=no`. Open items are in the write-up; the host's pauses are
yours (below). A check-in every 30 min resumes work after a usage
limit (your ask); no VM is up. **Step 12 is in** (`3e72281`):
`scripts/accept-m4.sh` (`make accept-m4`), the non-boot parts as root,
nothing real written; checked as a user, not run as root yet. Its run
is part of sign-off S1 (with all checks and `make lab-e2e`) and needs
your OK. **Step 13 is in** (`b722bf4`): the docs (README "When the
machine does not boot", MILESTONES, PROJECT_LOG, CLAUDE.md; see the
log). All 13 steps are built. **The chunk E review is closed**
([reviews/2026-10-06-m4-chunk-e.md](reviews/2026-10-06-m4-chunk-e.md),
plan change C7): 1 high (the README's GRUB password recipe), 4 medium,
12 low, 6 cleanups, all fixed. Fixes `654ee7f` (sc status: the undo is
the newest blocker before a newer error; the menu promise only while
its flag is set) and `4b91d97` (accept-m4.sh: the runtime units stay
loaded, so step 2 can read their journal; the real store read-only; a
bad verdict; more). **M4 is built and reviewed.** **Sign-off S1
passed** (your OK, 2026-10-06 14:22 UTC, "yes start S1"; log): all
checks, `make accept-m4` as root PASS (`19f2200`), and `make lab-e2e`
PASS in both modes on `2c58f8b`, one `sc` build (`cafca1512050`):
BIOS 44m18s and UEFI 37m19s, no retries, boot 5, clean tree. On the
way: an ovmf update made the lab's reference image stale, and `make
lab-image` was found gone since `9d3df9e` (back in `b9761a9`).
**Sign-off S2 passed** (your OK and your snapshot, 2026-10-06 19:45
UTC, "took the snapshot"; log). The M4 build (`cafca1512050`, the one
S1 tested), the two boot units, the drop-ins and `42_smartconfig` are
installed on this VM, `update-grub` has run; the reboot's verdict ok,
flag clear, 23.5 s, sc off the critical chain, the menu hidden, `sc
status` healthy. You reset the two boots after it (a black desktop;
your answer). **Sign-off S3 passed** (your OK and a fresh snapshot,
2026-10-06 21:05 UTC, "Yes, taken — go"; your "s3 done" and two
photos, 2026-10-07 06:27 UTC; log): the bad line in `/etc/fstab` (row
`053fdf`, scd: blocker); two failed boots, both verdict bad, each with
the login screen up over emergency mode (on a desktop gdm takes the
screen, so the way in is the next boot's menu); the rescue boot with
the report above "Press Enter" (your photos); your `sc restore fb5cf4`;
and the boot after it: verdict ok, flag clear, `/etc/fstab` back
(sha256 `9d71ab60…`), `sc status` healthy, exit 0. New on a desktop,
for S4 (log): a red `[FAILED] grub-initrd-fallback.service` right above
the report (Ubuntu's unit, which cannot write grubenv on the read-only
root), `sc boot seen` twice in each failed boot (harmless here), and
the README's "stops in emergency mode". **S4: the final review is
closed** (your OK, 2026-10-07 06:45 UTC, "go ahead with S4";
[reviews/2026-10-07-m4-final.md](reviews/2026-10-07-m4-final.md), plan
change C8): three reviewers, 2 high, 6 medium, all fixed, and 13 low
(`69ea585` … `d9c8817`, log); the rest is the M4 follow-up list in
MILESTONES. A lab run on `87c6636` was stopped at your word (09:31 UTC)
and does not count (log). **S4 is closed and M4 is done: tag `m4`**
(your OK, 2026-10-07 13:20 UTC, "yes, go ahead after it passes"; no
snapshot, your call; log). `make lab-e2e` on `59203a3`, clean tree,
one `sc` build (`1dce09f5ff12`): UEFI PASS (19m35s) and, in a BIOS-only
rerun of the same tree after a `[lab]` ssh timeout, BIOS PASS (19m59s);
no retries, boot 5. `accept-m4` as root PASS on that build, and that
build is installed on this VM (`sc`, both units, `42_smartconfig`,
`update-grub`; the S1 build is kept as `sc-2c58f8b`). The annotated tag
`m4` is on `59203a3` and pushed. No VM is running.
(The reboot check of that install is folded into the follow-ups' one,
below: no reboot came between.)

**Now: M5, the package** (your call, 2026-10-07: M5 starts after the
follow-ups either way). The plan, for your read: [M5_PLAN.md](M5_PLAN.md);
its questions run on the recommended answers until you say otherwise.
Its steps, drafted in `~/smartconfig-work/fu-scratch/wt-m5`, land one at
a time, each with its checks, CI and a worklog line. **Where it stands
(2026-10-09):** steps 1-8 built and reviewed
([reviews/2026-10-08-m5.md](reviews/2026-10-08-m5.md)); of the sign-off
(step 9), the lab's `--deb` run passed in both modes on `8f91158`, and
this VM runs that package (installed over the hand install, rebooted,
upgraded; log, 2026-10-09), and the remove and the install again
passed (2026-10-09, after your policy-rc.d answer: moved aside).
**M5 is done: tag `m5`** on `8f91158` (2026-10-09; your answer "Decide
later" on the license tagged it on the package the lab tested). This VM
runs 0.5.0, built at the tag. The cleanup is done (log). Next: M6.

**The M3 and M4 follow-ups: done and signed off** (2026-10-08). Chunks
F, G and H, each reviewed. `make lab-e2e LAB_E2E_ARGS=--grub-password`
on `643cec3` (clean, `sc` `22a34f3df9b3`): UEFI PASS (29m19s, 1 retry)
and, in a BIOS-only rerun of the same tree after host stalls cost two
runs their verdicts, BIOS PASS (24m21s, 2 retries); run files in
`~/smartconfig-work/signoff/lab-e2e-643cec3/`. As root (Claude, your OK
of 2026-10-07): `accept-m2`, `accept-m3` and `accept-m4` PASS on
`d686341` with that build (`accept-m4` fixed there: the hardened test
units ran `sc` from `/home`, which `ProtectHome=` hides), then that build
installed: scd `Type=notify` (startup rescan 413 ms), the three units
enabled, `systemd-analyze verify` clean, `grub-script-check` ok, the
rescue entry in `grub.cfg`, `sc status` exit 0, no failed units; the
`59203a3` build kept as `/var/backups/smartconfig/sc-59203a3`. Log
`~/smartconfig-work/signoff/signoff-fu-20261008T035149Z-d686341.log`.
**At the next session after a reboot** (yours to start: a reboot ends
this session): the first boot with the follow-ups' units. Read-only:
its verdict ok, the flag clear, `sc-boot-seen` and `sc-boot-ok` done
under their sandbox, scd active (`Type=notify`), `sudo sc status` exit
0, no failed units; log them.

**The M3 and M4 follow-ups, as planned** (your call,
2026-10-07: "if you have finished everything from v1 to v4 then only
start the M5 plan", then "All follow-ups"). Every open item of the M3
and M4 follow-up lists and the actionable "Open from the reviews" notes
in MILESTONES, one at a time, each with its tests, checks, commit,
worklog line, push and CI; where an item has a real choice, you pick.
Out: M4 follow-up 8 (LUKS, a non-goal), and the items that are yours
(below). Order, severity first, in three chunks, each closed by a
review:
- **Chunk F, M3's checkers (done 2026-10-07, reviewed:
  [reviews/2026-10-07-m3-followups-chunk-f.md](reviews/2026-10-07-m3-followups-chunk-f.md),
  fixes `cfb704e`):** M3 1 (unit drop-ins, the one medium),
  2 and 3 (sshd: `ListenAddress`, a drop-in with its main file), 4 (raw
  lines for `-v`), 5 (Ctrl-C or SIGTERM to `sc check`), 7 (a check's row
  lookup), 8 (cosmetics).
- **Chunk G, `sc status` and restore (done 2026-10-07, reviewed:
  [reviews/2026-10-07-m4-followups-chunk-g.md](reviews/2026-10-07-m4-followups-chunk-g.md),
  fixes `0a55306`):** M4 1 (a restore under an
  unmounted `/boot`), 2 (a file replaced by a symlink), 9 (a torn verdict
  line), 7 (cosmetics); the notes: the mount hint for `/usr/local` and
  `/boot`, SIGHUP before `signal.Notify`, edits recorded after the
  healthy boot's row, the report held until `sc` returns. Your picks
  (2026-10-07): M4 1 refuses (nothing written, "mount it first"); the
  verdict waits for scd's startup rescan (scd `Type=notify` once the
  rescan is done, `sc-boot-ok` after it); the console prints its header
  at once and the changes when ready; the early SIGHUP stays a
  documented limit. M4 4 (soft-reboot, chunk H) is documented as a
  limit (systemd 255 has no soft-reboot count).
- **Chunk H, boot units, GRUB and the lab (done 2026-10-08, reviewed:
  [reviews/2026-10-07-m4-followups-chunk-h.md](reviews/2026-10-07-m4-followups-chunk-h.md),
  fixes `a1c1228`):** M4 3 (`GRUB_TOP_LEVEL`),
  4 (soft-reboot), 5 (the units' hardening, the test knob), 6 (the test
  gaps); the notes: lab check 1.8, the GRUB password recipe in the lab,
  the lab's own items, the `cmd/sc` flake.
- **Then:** all checks, `make lab-e2e` in both modes, `accept-m2`,
  `accept-m3` and `accept-m4` as root (`accept-m2` too, as `scd.service`
  changed) and one install of the new build, the reboot and its
  read-only check; then M5. Your calls (2026-10-07): Claude runs these
  itself, with sudo ("Permissions are granted to you"); a step that
  still needs you (auto mode refusing sudo) is skipped, written under
  "Still waiting for you" with what is left, and the work goes on; after
  the follow-ups M5 starts either way.
  The install puts in `scd.service` too (`Type=notify` since `32cc097`):
  `sc` first, then the unit, `daemon-reload`, `restart scd`.

**M2 follow-ups done; the soak (S6) runs** (2026-10-03). M2 is done
(tag `m2`). All 8 follow-ups from the final review are in (log,
2026-10-03), and the build of `b6ab3cc` runs as scd since 14:27 UTC (the
`m2` binary is kept as `sc-m2`). Earlier that day the VM came back from
the pre-S5 snapshot; the `m2` install, the `apt upgrade` and the
post-upgrade manifest were redone (S5's results stand, log 2026-10-02).

**The soak (S6) is closed** (your call, 2026-10-03, after 5.6 h instead
of 24; log). It passed on what it saw. Next: your VM settings and snapshot, then the M3 plan
for your approval. The soak check, once scd has run about 24 h on this
build: uptime, restarts, memory, log volume,
unexplained rows, and `/etc` against `manifest-post-s5apt.txt` in
`/var/backups/smartconfig`. (Kernel 7.0.0-38 has run since 2026-10-05.)
To remove the watcher: README "Watch every change"; keep the
store (`sc-m1` still reads it; copying `changes.db.m1-backup` back would
drop every M2 row). One thing at a time: no review runs while the next
step is built (your call, 2026-09-30).

Done at the tag: `m1` on `df1a378` (pushed); backups in
`/var/backups/smartconfig` (binary `sc-m1`, store, `/etc` and `/boot/grub`,
manifest and checksums), verified; recovery guide points to `sc-m1`.

**Decisions already made for M2** (2026-09-27, "go with your picks"):

1. Scope: all of `/etc` minus the exclude list; the tiers only decide how
   loudly to alert.
2. Symlinks: supported in M2 (needed for systemd enable, disable and mask).
3. Deleted and newly created files: recorded in history.
4. SSH host private keys: fingerprint, mode and owner only, no content.
5. Outside `/etc`: `authorized_keys` files and `/boot/grub`; not whole
   `.ssh` folders (they hold private keys).
6. The two M1 fixes go first, as a small M1 follow-up.

## Log

### 2026-09-27

- **M1 built and accepted.** Store, CLI, Makefile, smoke test; acceptance run
  passed as root. Commits `690ab95` to `020c205`.
- **Visual docs.** System map, narrated films; fixed two playback bugs.
  `847e14a`, `994f16c`.
- **Published.** README, branch `main`, public repo
  https://github.com/NikhilSah27/SmartConfig, GitHub Pages site
  https://nikhilsah27.github.io/SmartConfig/. `f5d81bc`.
- **Full check from a fresh clone:** tests, vet, gofmt clean, static binary,
  root smoke PASS, all Pages URLs load.
- **Project log and recovery guide.** `2980474`.
- **Exploratory test of `sc`:** 35 real-world checks (bad inputs, setuid
  restore, deleted files, immutable files, corrupt blobs, 8 parallel
  snapshots). No bugs; two test-script mistakes corrected.
- **M2 research:** what the watcher must watch, ignore and beware of,
  researched on this VM by 16 agents, key claims re-tested.
  [M2_WATCHLIST.md](M2_WATCHLIST.md), `9df9dd3`.
- **logrotate and sc's temp files:** confirmed logrotate reads
  `.<name>.sc-tmp-*` in `/etc/logrotate.d`; tested `~`, `.dpkg-tmp` and
  `.swp` suffixes and none avoids it. Impact is one skipped duplicate stanza
  if logrotate runs during a restore's few milliseconds. Left as is.
- **M1 fix 1:** `ReadWithMeta` now opens with `O_NOFOLLOW|O_NONBLOCK` and
  requires the opened file to be the one lstat saw. New test reproduces a
  swapped file, a symlink and a FIFO; it fails on the old code (read the
  wrong file, followed the symlink, blocked on the FIFO). `c720f22`.
- **M1 fix 2:** `store.Restore` now inserts its row, renames the file while
  holding the write lock, then commits (rolled back if the write fails). A
  watcher that sees the rename and takes the lock finds the restore row
  instead of an unexplained change. Tests pause inside the restore to prove
  it and fail on the old order. `ec15ece`.
- **Full check after both fixes:** gofmt, vet, all tests as user and as root,
  static build, `sudo ./scripts/smoke.sh` PASS, `/etc/hosts` unchanged.
- **Next-steps roadmap** published as [NEXT_STEPS.md](NEXT_STEPS.md): what
  to do now, the path from plan approval to "M2 done" (five reviewed chunks,
  reboot test, 24-hour soak with a real apt upgrade), what comes after, and
  13 questions. A critic's corrections are applied.
- **Research outputs saved** from `/tmp` to `~/smartconfig-work/` on the VM,
  because `/tmp` is wiped at every boot.
- **Review of the M1 fixes:** three reviewers plus two skeptics per finding.
  13 of 14 findings confirmed, none breaking M1 as used today. Decisions per
  finding in [reviews/2026-09-27-m1-fixes.md](reviews/2026-09-27-m1-fixes.md).
- **M2 plan** drafted three ways, judged by two judges, merged, checked by a
  critic (1 blocker, 6 major fixed) and published as [M2_PLAN.md](M2_PLAN.md)
  for approval.
- **R2-1:** write transactions now always end: COMMIT retried while readers
  are busy, explicit ROLLBACK, a connection that cannot be cleaned is
  discarded. Two new tests; a mutation check reproduced the reviewer's bug
  (an uncommitted row visible in the same process). `c5b693e`.
- **R2-4:** `sc snapshot` now compares with the latest row under the write
  lock, so a snapshot taken during a restore no longer records a spurious
  extra row. The new test fails on the old code. `09a7dbd`.
- **R2-2:** a restore now writes and syncs its temp file before taking the
  database lock and holds the lock only for the rename; the directory sync
  can no longer hang on a FIFO. Three new tests; the FIFO test hangs with the
  old code. `1e6e91a`.
- **R2-3:** a restore now records the previous state, inserts its own row
  and renames the file under one lock; a failure records nothing, a
  concurrent restore can no longer make "previous state" stale, and errors
  say whether the file changed. Three new tests, all failing on the old
  code. `c0d3839`.
- **R2-5:** "is a symlink, refusing" is now reported only when the path
  itself is a symlink; a loop further up the path keeps its real error.
  `a517893`.
- **Full check after round 2:** everything clean, including the race
  detector and the root smoke run.
- **Stress comparison** (12 parallel writers, 180 snapshots and 180 restores
  per run, 2 runs per version): now 1 snapshot and 1 restore failure in 360
  each, fewer than before fix 2 (3 and 3). A script bug in the first run
  (a missing id after a failed first snapshot) was found and fixed before
  these numbers.
- **Review of round 2:** 15 findings, all confirmed, grouped into 8 issues.
  The main one (U1) is a regression from R2-3 and is fixed first in round 3.
  [reviews/2026-09-27-m1-fixes-round2.md](reviews/2026-09-27-m1-fixes-round2.md)
- **R3-3:** a panic inside a write transaction now rolls it back; only a
  restore (whose rename comes before the commit) retries COMMIT, so other
  commands no longer hold SQLite's lock for 30 s. `3277111`.
- **R3-1:** the undo point (pre-restore row) is committed before the file
  is touched again, so a failed or interrupted restore can be undone;
  a stamp check under the lock keeps concurrent restores accurate; restore
  timestamps are taken under the lock. The error after a failed commit names
  the saved id. New tests fail on the round-2 code. `e7420bb`.
- **R3-2:** `sc snapshot` records what is on disk when it commits (re-reads
  if the file changed meanwhile) and takes its timestamp under the lock.
  `f944a1c`.
- **R3-4:** Ctrl-C or SIGTERM during `sc` now removes prepared temp files,
  prints one line and exits 1; tested with the real binary. `f4a0948`.
- **R3-5:** review doc corrected (the directory sync follows a symlinked
  directory on purpose) and a test pins it. `41dd177`.
- **Full check after round 3:** everything clean; stress 1/360 snapshot and
  0/360 restore failures under 12 simultaneous writers.
- **Final gate review** (round 3 fixes plus all of M1 against its spec):
  18 findings, all low except one missing test; no data loss. Round 4 fixes
  the ones that break CLAUDE.md rules.
  [reviews/2026-09-28-m1-gate.md](reviews/2026-09-28-m1-gate.md)
- **R4-1:** Ctrl-C and friends now stop `sc` at a safe point with a truthful
  one-line message; SIGHUP is handled, SIGQUIT prints no stack trace, and
  signals a script ignores stay ignored. Tested in-process and with the real
  binary; the binary tests fail on the round-3 handler. `4be4bb7`.
- **R4-3:** a file replaced while being read is now retried instead of
  failing the snapshot or restore. `423e9dc`.
- **R4-2:** tests for the M1 spec clauses the gate review found untested (special mode
  bits, restore guards, id formula, output formats). Mutation checks now
  catch a dropped setuid bit and a removed guard. `348ec67`.
- **R4-4:** MILESTONES.md now lists M1's hardened behaviour and its known
  limits. `2dee5bb`.
- **Full check from a fresh GitHub clone after round 4:** all clean; stress
  2/360 snapshot, 0/360 restore failures.
- **Review of the round-4 signal handling:** 7 findings, all confirmed, no
  data loss. Round 5 fixes them.
  [reviews/2026-09-28-m1-signals.md](reviews/2026-09-28-m1-signals.md)
- **R5-1:** signals, second version. A second Ctrl-C can no longer hide a
  replaced file, Ctrl-C stops shell loops again (sc ends by the signal), no
  line can contradict a finished result, and no stop signal prints a stack
  trace. Six real-binary tests, two mutation checks. `151b7fd`.
- **Verified R5-1 with the reviewers' own scripts:** double Ctrl-C after
  the rename now reports the saved id (3/3), a late signal no longer hides
  the result, SIGABRT/SIGTRAP print one line and leave no temp file.
- **Final check at the tag** from a fresh GitHub clone: all clean. Stress
  under 12 writers: failures are rare and only the safe "database is
  locked (file not changed)", the same as round 4 (noise between runs).
- **Tagged `m1`** on `df1a378` and pushed the tag.
- **Backups** in `/var/backups/smartconfig` (root only): `sc-m1`, the
  store, `/etc` and `/boot/grub`, manifest and checksums. Verified: the
  archive has 3145 entries including fstab and grub.cfg; `sc-m1` reads the
  real store.
- **Progress page facts** gathered by 4 agents from git, the reviews, the
  tests and the docs; two doc mistakes fixed (`ec9a58a`).

### 2026-09-28

- **Independent fact check of the progress page** (3 agents: text, charts,
  links; 356 checks, every link opened). They raised 30 notes (some the same
  problem seen by two agents, one needing no change); every real problem was
  fixed before publishing. The main ones: the page said "severity falling"
  (medium findings per round were 1, 2, 0, 2), "no finding was rated high" (a
  reviewer rated one high; only the skeptics did not), "each fix came with a
  failing test" (R4-2 and R4-4 did not), "exact permissions" (sc restores mode
  and owner, not ACLs or xattrs), "symlinks are never followed" (only the file
  itself; symlinked parent directories are left to M2), and it did not say the
  reviewers were AI agents. Two similar overclaims in this log (R3-1, R4-2)
  are corrected too.
- **Progress page published:** [visuals/progress.html](visuals/progress.html),
  live at https://nikhilsah27.github.io/SmartConfig/visuals/progress.html.
  Renders without errors at desktop and phone width; all three charts'
  tooltips work.
- **M2 plan approved** with all recommendations; the answers are recorded
  in M2_PLAN.md and NEXT_STEPS.md. Overnight work scheduled for 04:30 IST
  (23:00 UTC).

### 2026-09-28 night (unattended)

- **Secret hooks (question 6):** local `pre-commit`, `commit-msg` and
  `pre-push` hooks refuse the private denylist (kept outside the repo, mode
  0600) and the shapes of crypt hashes (`$6$`, `$y$`), private keys, `psk=`
  values and GitHub tokens. Tested with 11 cases, including a commit that
  bypassed the commit hooks being refused at push. The hooks are local and not
  in the repo.
- **`make race` (question 4)** `2a915c1` and **the CLAUDE.md edits (question
  8)** `f4c79be`.
- **Go 1.26.8 (question 9)** `20330e4`: govulncheck v1.8.0 found 3
  standard-library vulnerabilities with Go 1.22.2 (2 reachable on Linux) and
  none with 1.26.8. The recovery guide no longer sets `GOTOOLCHAIN=local`.
- **Slow disk tonight:** a synchronous 4 KB write takes 25 to 340 ms (normally
  a few ms), worst while big builds run, so the whole suite runs 20 to 30
  times slower. Two timing tests failed as root because of it, identically on
  Go 1.22.2.
- **Tests count COMMIT attempts instead of timing them** (`9a746c3`)
  (`TestSnapshotDoesNotRetryCommit`, `TestInterruptAfterRenameStopsRetries`),
  so a slow disk cannot fail them. Mutation checks: with the retry bugs put
  back, both fail (6 attempts, want 1).
- **Signal fix: one line even when a second Ctrl-C races the result**
  (`270b095`). The slow disk exposed a real M1 race: after a first Ctrl-C the
  restore printed "interrupted (file not changed)", and a second Ctrl-C before
  sc exited printed another line. Now the first to claim the end prints, the
  other stays silent, and a finished command also claims it. A new real-binary
  test holds sc open after its line (a hook built only with `-tags sctest`,
  absent from the shipped binary) and fails with two lines without the fix.
- **M2 step 1** `a1a6419`: history is ordered by insert order (rowid), not by
  the wall-clock timestamp, so a clock stepping back cannot make an older row
  the newest. Two new tests (store and `sc log`) fail on the old queries.
  Checks clean as user, race and root.
- **After-rename signal test made deterministic** `cb7a635`: it missed its
  window 5 of 5 times on tmpfs (so probably on a CI runner's fast disk too); a
  pause built only into the signal tests' binary now makes it catch the window
  on the first try.
- **M2 step 2** `34da00e`: `sc init` creates `changes.db` mode 0600 and
  tightens an existing 0644 one; the journal gets the same mode.
  Mutation-checked. Checks clean as user, race and root.

### 2026-09-30

- The overnight run stopped part way through step 3; its uncommitted code
  was reviewed, finished and checked here.
- **M2 step 3** `69e8f9b`: schema version 1 adds `kind` and `target` and
  the index `changes_path_seq`, migrated in one IMMEDIATE transaction;
  an M1 database with rows is copied to `changes.db.m1-backup` (0600)
  first; a newer schema or a WAL store is refused with one line. The
  concurrent-first-open test now holds all 4 opens until each has read
  version 0, so it races on every run. Mutation checks: 6 of 6 guards
  caught. Checks clean as user, race and root. The real store is not
  touched (gate G1).
- **Chunk A (steps 1-3) done**, waiting for its light review.
- **VirtualBox snapshot `m1-frozen` taken** (you, 2026-09-30).
- **CI pushed** `3e266cc` after you added the `workflow` scope to the token:
  gofmt, vet, tests as user and root, race, static build, on every push
  to main and every pull request.
- **Chunk A review closed**
  ([reviews/2026-09-30-m2-chunk-a.md](reviews/2026-09-30-m2-chunk-a.md)):
  one reviewer, every finding reproduced before fixing.
  - **D1 (high), fixed `ee0ddea`:** the step 3 backup read `changes.db`
    with a second descriptor, whose close dropped the process's SQLite
    locks; with several processes opening an M1 store at once, 13 of 20
    failed mid-migration and an index could be corrupted. The copy now
    comes through SQLite itself. After: 0 of 80 failed, integrity ok. Two
    new tests use real processes and fail on the old code.
  - **D3 (low), fixed `397877a`:** a symlink at the backup's name no
    longer counts as a backup.
  - **Test gap, `b3d3f8e`:** a store upgraded by a newer sc while this one
    waits for the lock is refused, not set back.
  - **D2 accepted:** a never-migrated M1 store on a read-only disk cannot
    be read by the new sc; the real store is migrated at sign-off S2, well
    before the M4 rescue path. Goes into the M2 known limits.
  - Checks clean as user, race and root; the new tests pass 20 of 20.
- **M2 step 4** `7ba575b`: new package `internal/scope` with the glob language
  of plan 7.2 (`**`, `*` with leading dots, classes, escapes, braces);
  every pattern validated at compile time. Mutation checks: 14 of 14
  caught, two after adding cases. Checks clean as user, race and root.
- **M2 step 5** `b5ad961`: the default scope (plan 7.3, embedded), `Recorded`,
  `Tier`, `FingerprintOnly`, login homes. Against this VM's real `/etc`
  and `/boot/grub` (read-only listing): 323 watched directories, 1,143
  files, 234 links, tiers 342/119/66/850, fingerprint-only exactly
  machine-id and the three host keys; the same as the plan's prototype.
  Mutation checks: 24 of 24 caught. Checks clean as user, race and root.
- **Scope change** `78b8cc7`, your call after reviewing the excluded list:
  `/etc/alternatives` recorded (firewall families at tier 3), TLS private
  keys, credstore and PPP secrets fingerprint-only at tier 2. On this VM:
  327 directories, 1,147 files, 380 links. The new tests fail 14 times on
  the old scope.
- **Journey and deviations recorded:** [JOURNEY.md](JOURNEY.md) tells how
  the project started, the path chosen and why; M2_PLAN.md Appendix C lists
  every change since the plan was approved (C1-C7).
- **Chunk C review closed**
  ([reviews/2026-09-30-m2-chunk-c.md](reviews/2026-09-30-m2-chunk-c.md)):
  one reviewer, every finding reproduced first. No leak for the named
  secret paths, no panics, glob matches plan 7.2.
  - **D1 (medium), `80bc523`:** `ssh-keygen -A` writes a private host key
    as `NAME.XXXXXXXXXX` first; that name is now fingerprint-only.
  - **D2 (medium), `310bc1f`:** systemd generator and run-parts
    directories added to block D, so scripts they run (`foo.disabled`,
    `sedAbC123`) are recorded.
  - **D3-D6 (low):** deep paths decided at the first excluded directory
    (8 s to under 1 ms), paths cleaned where a wrong answer would store a
    secret, `\**` and `[**]` accepted. Test gaps closed.
  - Plan Appendix C gains C8. Checks clean as user, race and root.
- **Scope change C9** `1aca688`, your call on the review's two questions:
  `~/.ssh/rc`, `~/.ssh/environment` and `/etc/ssh/sshrc` recorded at
  tier 2; dropbear host keys, WireGuard, apt auth and LUKS key files
  fingerprint-only. None exist on this VM today.
- **M2 step 6** `4034618`: `fsutil.ReadState` reads files and symlinks
  through the parent directory without following any symlink, refuses
  directories, FIFOs, sockets, devices and big files without opening
  them, and says whether the path changed during the read;
  `SymlinkAtomic` and `RemoveFile`. `sc snapshot` now also refuses a file
  in a symlinked directory. M1 fsutil tests unchanged. Mutation checks:
  15 of 15 caught; the new tests found a trailing-slash bug while the
  step was written. Checks clean as user, race and root; builds for
  arm64 too. Plan note C10 (API reuse).
- **M2 step 7** `5e9bb25`: rows have kinds (file, link, digest, deleted);
  `Record` batches up to 50 observations with dedup, stamp re-check under
  the lock, proof-of-absence rows and computed intents; `Snapshot` is
  built on it, so `sc snapshot` records symlinks as links and
  fingerprint-only paths as digests. A writer killed mid-transaction
  after a cache spill leaves only committed rows. Mutation checks: 19 of
  20 caught, one equivalent. Checks clean as user, race and root. Plan
  note C11 (computed intents only for watcher rows).
- **M2 step 8** `83c706c`: restore handles links (atomic symlink, owner set
  first) and deletions (removes the file after a pre-restore row); it
  refuses fingerprint-only paths, digest rows and unsafe directories
  (symlinked, missing, or owned by another user) before writing
  anything. A watcher recording during a restore adds no row after it.
  Mutation checks: 15 of 16 caught, one equivalent. Checks clean as
  user, race and root.
- **M2 step 9** `3a3dcf5`: the CLI understands row kinds: link and
  fingerprint lines in `sc snapshot`, link/deleted/digest in `sc log`,
  link targets in `cat` and `diff`, and the four restore lines of plan
  5.6. No command shows a fingerprint-only path's content. Mutation
  checks: 12 of 12 caught. Checks clean as user, race and root.
- **M2 step 10** `d388381`: `make m1-compat` builds `sc-m1` from the `m1` tag
  without touching the checkout and proves it still reads a migrated
  store, restores file rows, refuses every new row kind with one line
  and changes nothing. The test fails when pointed at the M2 binary, so
  it tells them apart. Checks clean as user, race and root.
- **Chunk B (steps 6-10) done**, waiting for its review.
- **Chunk B review closed**
  ([reviews/2026-10-01-m2-chunk-b.md](reviews/2026-10-01-m2-chunk-b.md)):
  two reviewers, every finding reproduced first.
  - **D1 (medium, found by both), `cae8992`:** a fingerprint-only file
    reached through a symlinked directory (`/proc/self/root/etc/machine-id`)
    was stored with its content; the rule now also checks the resolved path.
  - **D2-D5 (low):** kind-change intents, swap races now retried, control
    characters quoted in output, more 64-bit architectures build.
  - Ten test gaps closed; each reported mutation now fails a test.
  - A lesson: one commit briefly held a failing test because `go test` was
    piped through `tail`, which hid its exit status. It was fixed before
    any push; checks now run with `pipefail`.
  - Checks clean as user, race and root; `make m1-compat` passes.
- **M2 step 11** `e410264`: new package `internal/watch` with the inotify
  layer (syscall package only): nonblocking instance whose `Close`
  unblocks `Read`, directory-only watches that refuse symlinks, and an
  event parser. Mutation checks: 9 of 9 caught; 5 runs in a row pass.
  Checks clean as user, race and root.
- **M2 step 12** `e6b1c32`: the watcher. Two inotify readers, one debounced
  worker recording through the store with the stamp check, proof of
  absence for "did not exist", a startup rescan with "while not
  watching" and a one-line baseline summary, log lines without content,
  panic recovery, the single-instance lock and the SC_HOME-in-a-root
  refusal. Writer matrix and structural tests pass; 5 runs in a row and
  the race detector clean. Mutation checks: 17 of 20 caught, 3
  equivalent; one test was found not to test what it claimed and fixed.
  Plan note C12.
- **M2 step 13** `836a2a9`: overflow (a real kernel overflow in the test),
  periodic and rate-limited rescans, root changes (passwd, late roots, a
  root moved away and back), the watch limit, the free-space floor,
  user-file limits, the dirty-set bound, store-error backoff, and
  `TestKillDuringBaseline`. The race detector found a real race in the
  worker's wait computation; fixed. One race-mode run of the whole suite
  failed in `internal/watch` with output not kept; the next 9 race runs,
  5 normal runs and the root run passed. The chunk D review is asked to
  look for flakiness. Mutation checks: 14 of 14. Plan note C13.
- **Chunk D (steps 11-13) done**, waiting for its full review.
- **Chunk D review closed**
  ([reviews/2026-10-01-m2-chunk-d.md](reviews/2026-10-01-m2-chunk-d.md)):
  three reviewers (concurrency, events, security), every finding
  reproduced first.
  - **Security (high), `1beb8f3`:** as uid 1000, a user could make the
    root watcher store a root-only file through a directory named
    `authorized_keys` and a symlink swap. Nothing below `.ssh` entries is
    recorded now, and the watcher never reads through a symlink below a
    root. The attack is a permanent root-only test.
  - **Events and concurrency, `962a118` and `3cbbd2d`:** an endless
    "moved" loop, a crash on a moved directory over the dirty bound, new
    directories left unwatched by a racing rescan, missing deleted rows
    when paths change type, rescan loops on busy hosts, and a hang after a
    panic. All fixed with tests that fail when the fix is reverted.
  - Checks clean as user (5 watcher runs), race (2 runs) and root.
- **M2 step 14** `39ae262`: `sc watch` with `--root`, `runContext`, exit 0 on
  SIGTERM (the real binary is tested), journald priority prefixes only
  when `JOURNAL_STREAM` names stderr. Mutation checks: 6 of 6. Checks
  clean as user, race and root.
- **M2 step 15** `833a899`: `scripts/scd.service` (plan 9) with
  `TestUnitFile`, and `scripts/accept-m2.sh` (plan 12, 19 steps, `make
  accept-m2`). The acceptance run has not been run: it is yours.
- **M2 step 16** `51a4b0a`: README (sc watch, install by hand, scope),
  CLAUDE.md layout, PROJECT_LOG (rescue binary, resume prompt).
- **Chunk E (steps 14-16) done**, waiting for its review.
- **Chunk E review closed**
  ([reviews/2026-10-01-m2-chunk-e.md](reviews/2026-10-01-m2-chunk-e.md)):
  two reviewers. The acceptance script, started as this worklog said
  (`sudo make accept-m2`), would have restored root's own
  `authorized_keys` under nested sudo, and could stop itself with `kill
  -STOP 0`: both fixed `e865164` before it was ever run. `sc watch`: SIGPIPE
  no longer kills it silently, SIGHUP rescans instead of stopping, fatal
  lines are logged at err `d56237f`. Docs warn that the M2 `sc` upgrades an
  M1 store on first use `0bdf909`. Plan note C14. Checks clean as user (5
  watcher runs), race and root; `make m1-compat` passes.

### 2026-10-02

- **M2 sign-off S1, checks and acceptance** (on `d20ae38`, your OK):
  gofmt, vet, `go test ./...` as user and as root, `make race` all clean;
  `file bin/sc` says statically linked; `make m1-compat` passes.
  `make accept-m2` PASS, all 19 steps (baseline 14 s after the restart,
  `integrity_check` ok). Its test paths, runtime unit and scratch store
  were gone afterwards.
- **M2 sign-off S1 closed:** `sudo ./scripts/smoke.sh` PASS. `/etc/hosts`
  is back byte for byte (same sha256, 0644 root:root), no scratch store
  left.
- **M2 sign-off S2 closed, the real store** (your yes):
  1. Backups in `/var/backups/smartconfig` present; `store-m1.tar` lists,
     `sc-m1` runs. New: `manifest-pre-s2.txt` and `sha256-pre-s2.txt`,
     `/etc` and `/boot/grub` just before the install.
  2. Rehearsal on a copy: the 4 rows keep their ids, `changes.db.m1-backup`
     made, integrity ok, user_version 1; `sc-m1` still reads the migrated
     copy. The real store was untouched; the copy was deleted.
  3. Installed `bin/sc` from `595b440` (sha256 `a0bee866…f307`, static)
     to `/usr/local/sbin/sc` and `scripts/scd.service`;
     `systemd-analyze verify` clean; `systemctl enable --now scd`.
     Journal: watching `/etc`, `/boot/grub`, 2 `.ssh` dirs (329
     directories); baseline 1530 first seen, 0 changed, 0 deleted, 6.9 s;
     no warnings, 0 restarts, 21 MB.
  4. Real store after: 1534 rows (1142 file, 381 link, 7 digest auto rows
     plus the 4 M1 rows with their ids), integrity ok, journal mode
     delete, 7.1 MB; `changes.db.m1-backup` kept; `sc-m1` reads it.
  5. `/etc` against the manifest: only `scd.service` and its
     `multi-user.target.wants` link are new; nothing else changed.
- **M2 sign-off S3 closed, the owner scenario** (after your snapshot;
  run by Claude, nano driven through a pty so it writes as nano does):
  1. nano adds a comment line to `/etc/ssh/sshd_config` (written in
     place, same inode), no `sc` typed: one row, `T2 changed (fa203e)` at
     journald warning; `sc diff 868df4` shows the old version.
  2. `chmod -x /etc/grub.d/41_custom`, then `+x`: two mode-only rows,
     `mode 0755->0644` and back, T1, content unchanged.
  3. `systemctl mask rsync.service` (disabled, inactive), then unmask: a
     `did not exist` row, a link row `created` (`sc cat` prints
     `/dev/null`), then `deleted`; T1.
  4. `systemctl stop scd`, a comment line added to `/etc/hosts`, start:
     `baseline: 0 first seen, 1 changed` (400 ms), the row says `changed
     while not watching`, T3 at notice.
  5. `sc restore` of both files with scd running: a pre-restore and a
     restore row each, no journal line and no automatic row in the next
     8 s. Both files back byte for byte (`/etc/hosts` sha256 as before),
     `sshd -t` ok.
  After: `/etc` against `manifest-pre-s2.txt` differs only by the scd
  unit and its link; integrity ok, 1545 rows (11 new, all expected);
  scd active, 0 restarts, no err lines.
- **M2 sign-off S4 closed, the reboot test** (Claude scheduled the reboot
  with `systemd-run --on-active=30 systemctl reboot`, your OK):
  - Shutdown clean: scd stopped in under a second, `reboot.target`
    reached.
  - **Incident on the first boot after it (not scd, as far as the logs
    show):** the boot itself was normal (graphical.target at 10.0 s; scd
    baseline 0/0/0 done at 7 s and silent afterwards). You logged in at
    24 s; the desktop then stayed black. The journal shows the GNOME
    desktop-icons extension (DING) relaunched 10 times in about 35 s (once
    on a normal boot), no reason logged, no gnome-shell crash. You reset
    the VM at about 60 s (journal cut mid-stream, "uncleanly shut down"
    on the next boot). The next boot was fine. Nothing scd touches
    changed: `/etc` against `manifest-pre-s2.txt` differs only by the scd
    unit, its link and `cups/subscriptions.conf{,.O}` (rewritten by cupsd
    at 22:15, excluded by `default.scope` line 87). Side result: the store
    was open under a running scd at the hard reset and is intact
    (integrity ok, 1545 rows).
  - Checks on the good boot: 16.2 s to graphical.target (14.6 s and
    10.0 s on the two boots before); scd is not in `critical-chain`, 116
    ms in `blame` (the exec only); nothing is ordered after it except
    `shutdown.target` and `multi-user.target`. scd active, 0 restarts,
    25 MB; baseline 0 first seen, 0 changed, 0 deleted (3.1 s).
- **M2 sign-off S5 closed, failure paths** (after your snapshot; scripts
  and logs in `~/smartconfig-work/signoff/`):
  - **Kill during the startup rescan.** scd stopped, `/etc/hosts` edited
    and `/etc/sc-s5-test.conf` created, page cache dropped, scd started
    and `kill -9`ed right after its `watching` line, before its baseline
    line. systemd restarted it 10 s later (`NRestarts=1`). The killed
    instance had already committed the new file as `first seen`; the new
    one recorded `/etc/hosts` as `changed while not watching` and nothing
    twice (2 new rows). Undone afterwards (`sc restore`, `rm`).
  - **The apt upgrade, your "all 31":** 25 upgraded, among them kernel
    7.0.0-38 (not booted yet), gnome-shell, apparmor, Xorg; 6 mesa
    packages are phased (10%) and held back by apt. Across `/etc` and
    `/boot/grub` it changed only `/boot/grub/grub.cfg` (manifest diff), and
    scd recorded it once (`cc5cff`). No burst, so the kill could not
    land in one.
  - **Kill during a dpkg burst instead:** `logcheck-database` (190
    conffiles under `/etc/logcheck`, no maintainer scripts, no service)
    installed, then purged with `kill -9` after the first change line.
    Install: 190 `did not exist` plus 190 `created` rows, each newest row
    matches the disk. Purge: killed after 100 of the 190 deletions; the
    restart recorded the other 90 as `deleted while not watching`:
    exactly 190 rows, every newest row matches the disk, no two identical
    automatic rows in a row, integrity ok, `NRestarts=2`. `/etc` is the
    same as after the upgrade (the 3 other files in `/etc/logcheck`
    belong to rsyslog, gpg-agent and cracklib-runtime).
  - Static check of acceptance step 18 on the real unit: no unit is
    ordered after or bound to `scd.service`.
  - Test-script lesson: `journalctl -f | grep -m N` only ends when
    journalctl writes again, so after a one-second burst it hung until
    its timeout and the first kill never fired. The scripts now poll.
  - For M3: a file created while scd is down is a `first seen` row, which
    gets no journal line of its own (plan 6, 7.6); if scd is killed
    before its baseline summary, not even the count is logged. The row is
    in the store. The existence-flag alerts deferred to M3 (plan 15)
    should cover this case.
- **M2 sign-off S6 deferred** (your call: short on time). It needs no time
  from you: scd keeps running in normal use, and the soak checks run at
  the start of the next session on whatever it has run by then.
- **M2 sign-off S7, fresh clone:** `git clone` from GitHub at `49c6d13`:
  gofmt, vet and `go test ./...` clean, `bin/sc` statically linked. CI
  green on the same commit (user, root, race, static build).
- **M2 final review closed**
  ([reviews/2026-10-02-m2-final.md](reviews/2026-10-02-m2-final.md)): three
  reviewers (security, integrity, operations). No high-severity finding;
  every finding reproduced first, one only partly.
  - **Medium, fixed `9cee575`:** a user renaming `~/.ssh` in a loop
    held back every rescan except the startup one.
  - **Medium, docs:** fixed in step 17.
  - **Medium, deferred:** a system file rewritten constantly is not
    rate-limited (no such writer on this VM).
  - **Low, fixed `3349449`:** snapd's `user/*.wants/snap.*` links are now
    excluded.
  - **Low, deferred:** the rest, listed under "M2 follow-ups" in
    MILESTONES.
  - Checks clean as user, root and race; `go test -count=5
    ./internal/watch/...` passes; the scope test against this VM's real
    `/etc` listing passes.
- **M2 step 17:** MILESTONES (M2 done, M2 notes, follow-ups, Current: M3),
  README (status, `sudo journalctl`, retention, how to remove the watcher),
  PROJECT_LOG (status, VM state, recovery guide now points at
  `/usr/local/sbin/sc` with `sc-m1` as fallback), NEXT_STEPS (2.4 ticked,
  soak deferred). Tag `m2`.
- **`m2` installed:** `/usr/local/sbin/sc` replaced by the build of tag
  `m2` (sha256 `03fbc30d…`, static; was `a0bee866…` from `595b440`), scd
  restarted: baseline 0 first seen, 0 changed, 0 deleted (2.2 s),
  integrity ok, 2121 rows, 15 MB. CI green on `112bceb` (tag `m2`).

### 2026-10-03

- **VM rolled back to the pre-S5 snapshot, then 3 hard resets** (found
  by Claude in the journal; nothing in the repo changed):
  - The VM resumed at 00:01 UTC from the live snapshot of 22:22 UTC
    (clock jump, NIC and USB reset in that boot's journal). It was the
    snapshot taken for S5, so the VM's disk and memory went back to before
    S5; "Now" lists what that undid.
  - Right after the resume rtkit reported its canary thread starving; the
    log stops at 00:02:28 and the VM was reset.
  - The next two boots were normal up to login (scd baseline 0/0/0 in 2.3
    and 3.7 s, graphical.target at 12 and 17 s, password accepted), then
    the desktop stayed black and the VM was reset again. The desktop
    session's journal of both boots was lost (0 lines). The boot after
    them is fine.
  - Same picture as the first boot after S4. scd is not implicated: idle
    before each login, 0 restarts, 25 MB, about 2 s CPU. What the logs do
    show: every boot has kernel `clocksource: Long readout interval`
    warnings (the host holds the vCPUs off for up to 5.6 s), several have
    rtkit starvation; 9 vCPUs on an i7-13700HX host; GNOME on Wayland with
    software rendering (VirtualBox graphics adapter, no 3D). Suggested on
    the host, before the soak: 4 vCPUs and the VMSVGA graphics controller.
  - After: store integrity ok, 1545 rows; `/etc` and `/boot/grub` match
    `manifest-pre-s5.txt` except `cups/subscriptions.conf{,.O}` (cupsd,
    excluded).
- **`m2` reinstalled** (your yes): built at tag `m2` in a clean checkout,
  sha256 `03fbc30d…`, the same binary as before the rollback; installed to
  `/usr/local/sbin/sc`, scd restarted: baseline 0 first seen, 0 changed,
  0 deleted (555 ms), 0 restarts, 13 MB; store integrity ok, 1545 rows.
- **Clock 6 h 24 min behind, fixed:** the VM was paused for about 6.4
  hours during the session (61 min of uptime against 7.4 h of real time).
  No guest-additions service resyncs the clock on resume, and timesyncd's
  next poll was up to 34 min away; apt refused the mirror's index as
  "not valid yet". `systemctl restart systemd-timesyncd` stepped it to
  07:32 UTC (GitHub's Date header agrees). Commits `f592ece` and
  `cc5e620` carry committer times 6 h 24 min early.
- **`apt upgrade` rerun** (your yes; the same 31 as your "all 31"): 25
  upgraded, 8 new (kernel 7.0.0-38, not booted yet), 6 mesa packages held
  back by phasing. Across `/etc` and `/boot/grub` only
  `/boot/grub/grub.cfg` changed, recorded once (`862cd3`, T1).
  `manifest-post-s5apt.txt` and `sha256-post-s5apt.txt` saved again in
  `/var/backups/smartconfig`. scd 0 restarts, 11 MB; store integrity ok,
  1546 rows.
- **M2 follow-up 1, startup race, fixed `5b57aaf`:** New checked SC_HOME
  against every root, login `.ssh` roots too. A user who swapped `~/.ssh`
  for a symlink to a directory holding SC_HOME, between the lstat and that
  check, failed the start (reproduced with a test hook); 5 such failures
  in 10 min leave the unit failed (`StartLimitBurst=5`). Now New checks
  only the scope's roots; the startup rescan skips such a `.ssh` with a
  log line, as later rescans already did. New test
  `TestSSHRootSwappedAtStartup`. Build, gofmt, vet, `go test ./...` as
  user, and `internal/watch` and `cmd/sc` as root: clean. Not installed:
  scd still runs the `m2` build.
  - `make race` is flaky on this VM, with and without the change:
    `TestRescanUnderBusyEvents` ("3 rescans for one request") failed in 1
    of 3 full race runs of the watch package on the parent commit and 3 of
    7 with the change, and never alone (6 of 6 pass each way);
    `TestUserFileLimits` timed out once in 7, never alone (8 of 8 each
    way). Load on a CPU-starved VM; CI is the reference.
- **M2 follow-up 2, a root moved away, fixed `bd8fad9`:** a rescan marked
  stored paths only under usable roots, so after `mv ~/.ssh ~/.ssh.old`
  its files kept present rows, and a new `~/.ssh` gave `changed` rows
  with no `deleted` row first. A login root that is missing, a symlink or
  not a directory is now kept as gone: the rescan marks its stored paths
  and the worker reads them below it (absent, or the symlink refused).
  Moved away while watching: `deleted (found by rescan)`; a new `.ssh`
  then gives `created`. While scd is down: `deleted while not watching`.
  A scope root that is gone still gets no rows, since a separate `/boot`
  may only be unmounted (mount tracking is M4); a root that only fails
  with another error (an NFS home's `EACCES`) is not taken as gone.
  New tests `TestLoginRootGone`, `TestRootGoneAtStartup`.
  - A user renaming their `.ssh` in a loop now gets a `deleted` and a
    `created` row per file, about one pair a minute (the `created` row
    waits `UserFileGap`): at most 4 files per login, no new objects. The
    general rate limit is follow-up 8.
  - Checks: build, gofmt, vet, `go test ./...` as user, `internal/watch`
    and `cmd/sc` as root; the root tests 5 times under race: clean.
    `make race`: only the known `TestRescanUnderBusyEvents` flake (4
    rescans this time). Not installed.
- **M2 follow-up 3, directory swap, fixed `c0cfe77`:** `renameat2(RENAME_EXCHANGE)`
  of watched directories a and b gives MOVED_FROM a, MOVED_TO b,
  MOVED_FROM b, MOVED_TO a. The second MOVED_FROM removed, by path, the
  watches MOVED_TO b had just added for a's old directory, so it and its
  subdirectories stayed unwatched until the hourly rescan. A directory
  moved away is now walked again when another directory is found at its
  name. New test `TestDirExchange` (raw `renameat2`, amd64 and arm64:
  the syscall package has no wrapper, and `x/sys` would be a new
  dependency): edits in both swapped trees come from events, no rescan.
  Checks: build, gofmt, vet, `go test ./...` as user, `internal/watch`
  and `cmd/sc` as root, the test 5 times under race, `make race`: all
  clean. Not installed.
- **M2 follow-up 4, stale watch after an overflow, fixed `465b30d`:** when an
  overflow lost a directory's move away and a new directory was made at
  its name, the rescan watched the new one and left the old one's watch
  filed under the same name. A name created in the old directory then
  entered the new one's listing, and a later file of that name was
  recorded `first seen` instead of `did not exist` and `created`
  (reproduced). `walk` now removes another watch it finds under the name
  it watches. The review's other symptom (a subdirectory moved away in
  the old directory unwatching the new one's) was already covered by
  `c0cfe77`'s re-walk. New test `TestOverflowDropsStaleWatch` (a real
  overflow; also checks that every watch is its path's). Checks: build,
  gofmt, vet, `go test ./...` as user, `internal/watch` and `cmd/sc` as
  root, the test 5 times under race, `make race`: all clean. Not
  installed.
- **M2 follow-up 5, listings only grew, fixed `d76a295`:** a walk merged
  every name of the old listing into the new one (to keep names an event
  added while it listed), so names of files removed long ago stayed, and
  a file made later under such a name lost its proof of absence: `first
  seen` instead of `did not exist` and `created` (reproduced). A name
  from the old listing is now kept only if it is still there (`lstat`,
  only for names the new listing lacks); one that exists is never
  dropped, since a rename over it would then look like a create. New test
  `TestWalkTrimsListing`; `TestProofOfAbsence` and the writer matrix
  still pass. Checks: build, gofmt, vet, `go test ./...` as user,
  `internal/watch` and `cmd/sc` as root, the proof tests 5 times under
  race, `make race`: all clean. Not installed.
- **M2 follow-up 6, orphan objects of home files, fixed `2a8b686`:** `Record`
  stores a new object before its transaction finds the path moved, and
  keeps it. The home-file limit counted rows only, so a user who kept
  rewriting a file in their `.ssh` got about ten retries 50 ms apart
  (the `Quiet` of the tests), each leaving an object of up to 64 KiB,
  before every row: reproduced, 11 tries in 1.5 s. A new object stored
  for a home file whose record finds it moved now counts like a row, so
  the retry waits `UserFileGap`: 1 try. Such orphans are still kept
  (nothing is pruned in M2); they are now bounded like rows. New test
  `TestUserFileOrphansLimited`. Checks: build, gofmt, vet, `go test
  ./...` as user, `internal/watch` and `cmd/sc` as root, the user-file
  tests 5 times under race, `make race`: all clean. Not installed.
- **M2 follow-up 7, stale restore temp files, done `7463e5d`:** `kill -9`
  during `sc restore` can leave `.<base>.sc-tmp-<random>` next to its
  target, and the scope excludes those names, so nothing said so. A walk
  now logs one older than 10 minutes once per run, at warning: `stale
  temp file PATH (written TIME), left by an interrupted sc restore; not
  recorded, remove it`. Reported, not removed: it may hold the only copy
  of what the restore was writing, a fresh one may be a restore at work,
  and a removal in `/etc` is the admin's call. MILESTONES no longer says
  the watcher clears them. New test `TestStaleTempReported`. Checks:
  build, gofmt, vet, `go test ./...` as user, `internal/watch` and
  `cmd/sc` as root, the test 5 times under race: clean.
  - `make race` failed in `TestRescanUnderBusyEvents` (a 30 s wait timed
    out; "7 rescans" on a rerun). Alone under race, back to back, it
    failed 4 of 4 and then 2 of 4 on `6c1f306` (before today's
    follow-ups) and exactly the same on this commit: the VM's CPU
    starvation (pressure up to 13% this hour), not the changes. CI passes
    it. Worth making less timing-bound before M3.
- **M2 follow-up 8, your picks** (asked with three options each): rate
  limit "20/h, then 1 per 5 min"; digest ids "random id" (over a keyed
  hash or leaving them); install "after follow-up 8".
- **M2 follow-up 8a, digest ids, fixed `4ec437a`:** a digest row's id was
  the first 6 hex of sha256(path, ts, fingerprint) and the journal prints
  it, so a journal reader could test guesses at a short fingerprint-only
  secret (reproduced: the id followed the formula). Digest rows now get 6
  random hex digits with the same uniqueness check; file, link and
  deleted rows keep the formula (M1 ids still reproduced), and existing
  rows keep their ids. Plan 5.2 updated, change C15. New test
  `TestDigestIDRandom`. Checks: build, gofmt, vet, `make m1-compat`,
  `internal/store` and `cmd/sc` as root: clean.
  - The VM was paused again (about 2 h, uptime against the clock) and has
    run about twice as slow since: the watch package's timing-bound tests
    (`TestOverflow`, `TestOverflowDropsStaleWatch`,
    `TestRescanUnderBusyEvents`) timed out in `make test` and `make race`
    at CPU pressure up to 15%. Run back to back at normal load, the whole
    watch package passes on `6c1f306` (37.8 s) and on this code (44.9 s,
    8 more tests), and `TestOverflow` alone passes 10 of 10 on both at
    0.6 s. `gnome-shell` averages over half a CPU (software rendering).
- **M2 follow-up 8b, rate limit, done `064bf68`** (your pick): every change of
  a system file got a row, so one rewritten every second meant about
  86,000 rows, objects and journal lines a day. Each system file now has
  a row budget: 20 rows, one more earned every 5 min. With none left the
  next row waits, then records the newest state with ` (rate-limited)`;
  the first wait logs `PATH changes constantly: recording it at most
  every 5 min, the newest state` at warning. Budgets back to full are
  dropped at each rescan, so the next flood warns again. `.ssh` files keep
  their 60 s rule; restore rows are not counted (written by `sc`). A file
  rewritten without pause now gets about 300 rows a day. Plan 6.3 and
  C16, README, MILESTONES updated. New test `TestPathRateLimit`; the test
  setup gives other tests a budget of 1000 (`TestRestoreWhileWatching`
  changes one file 20 times and waited 5 min for the 21st row).
  `accept-m2.sh` checked by reading: no file gets more than a few
  watcher rows (its restores are `sc` rows; its 20,000 chmods run while
  scd is stopped). Checks: build, gofmt, vet, `go test ./...` as user,
  `internal/watch`, `internal/store` and `cmd/sc` as root, `make race`:
  all clean. Not installed.
- **All M2 follow-ups are done.** Next: install the new build (your pick:
  once, after 8), then the soak check (S6).
- **New build installed** (your pick: once, after follow-up 8): the build
  of `b6ab3cc` (M2 plus follow-ups 1-8; static, sha256 `396f84cb…`, clean
  tree) to `/usr/local/sbin/sc`; the `m2` binary kept as
  `/var/backups/smartconfig/sc-m2` (sha256 `03fbc30d…`). Unit unchanged
  since `m2`, store schema unchanged (`user_version` 1). scd restarted:
  baseline 0 first seen, 0 changed, 0 deleted (368 ms), 0 restarts, 13 MB;
  integrity ok, 1546 rows. The `m2` build's run before it (about 7 h, 2 of
  them paused): 4.5 s CPU, 12.7 MB peak, 0 restarts, one row
  (`grub.cfg`, the upgrade). PROJECT_LOG: VM state and recovery guide now
  name the new build and `sc-m2`.
- **M3 starts with its plan** (your "lets do m3"; asked with options):
  order M3 before M4, plan drafted by Claude in the session. The soak
  keeps running on the build of `b6ab3cc`. The VM settings (4 vCPUs,
  VMSVGA) and the snapshot are still open on your side.
- **M3 plan drafted** ([M3_PLAN.md](M3_PLAN.md)): `sc edit`, `sc check`,
  checks in scd after a recorded change, a built-in file graph; no store
  change; 16 steps in five chunks. Probed on this VM first (fabricated
  files in `~/smartconfig-work/m3plan/`; the real `/etc` only read), which
  changed the design: a stock system already fails some validators (pwck
  exit 2, 8 of 121 udev rule files), so only findings an edit adds are
  blamed on it; `netplan generate --root-dir` still asks for a
  daemon-reload, so the generator binary is used; `findmnt --verify`
  accepts a misspelt option and reports a missing disk as an error even
  with `nofail`, so our rules set the severity. Waiting for you: the 7
  questions in section 14.
- **M3 plan approved** ("great go ahead"): all 7 recommendations (scope,
  both checker sets, scd runs validators, "save anyway" prompt, no store
  change, one review per chunk plus a final one, sign-off after the soak
  check). Step 1 starts.
- **M3 step 1, `check: findings, rules, runner`, `45df7da`:** new package
  `internal/check`. `Finding` and `Severity`; the rules table (empty: each
  checker adds its rules with its step); `Runner`, the one place that
  starts a validator (fixed tool directories, never $PATH; argument list,
  no shell; `LC_ALL=C` and a fixed PATH; stdin /dev/null; 10 s timeout
  that kills the process group; 64 KiB output cap; a missing tool is a
  result, not an error); `Scratch`, the private copy under
  `$SC_HOME/tmp`. Found while testing: `os/exec` reports a leftover
  child only when the tool exits 0, so the group is killed after every
  run. A mutation (kill the tool only, not its group) fails
  `TestRunTimeoutKillsGroup`. Checks: build, gofmt, vet, `go test ./...`
  as user, the package as root and 3 times under race, static: clean.
- **M3 step 2, `check: file graph`, `95da13b`:** `default.graph` and its
  parser (`check`, `apply`, `mode` lines; first match wins), with the
  scope's glob language exported as `scope.Glob`. The built-in graph
  holds only its header until the checkers arrive; `TestDefaultGraph`
  then requires sample paths per checker that the scope records and that
  are not fingerprint-only. Plan change C1 (your OK): no `with` line,
  since M3 checks only the file that changed. Checks: build, gofmt, vet,
  `go test ./...`, both packages under race: clean.
- **M3 step 3, `check: fstab`, `b665691`:** `Checks.Check` (graph lookup,
  scratch copy, sorted findings) and the fstab checker: sc's own rules on
  every line, then `findmnt --verify --tab-file` on the scratch copy.
  Six rules with explanations. Severities follow what
  `systemd-fstab-generator` does (probed, plan A14, change C2): blocker
  only for a local filesystem without `nofail`/`noauto`; `/`, swap and
  network filesystems are errors; `nofail`/`noauto` lines warnings.
  Tests: 19-line fabricated fstab against a fake machine; findmnt outputs
  captured here as golden files (user and root); a hanging findmnt; the
  real findmnt where installed. Checks: build, gofmt, vet, `go test
  ./...`, the package as root and twice under race, static: clean.
- **M3 step 4, `check: baseline diff`, `efc2ce3`:** `Added(before, after)`
  gives what an edit added: a finding is the same when its rule, severity
  and text are, wherever its line moved; the same finding once more, or
  with a higher severity, is added. `Worst`. 11 cases. Checks: build,
  gofmt, vet, `go test ./...`: clean. Chunk A (steps 1-4) is built; its
  review is next.
- **M3 chunk A review closed**
  ([reviews/2026-10-03-m3-chunk-a.md](reviews/2026-10-03-m3-chunk-a.md)):
  one reviewer, 10 findings, each reproduced and fixed in `a2e325f`. Three
  were high: the baseline diff hid a newly broken line when the file
  already had a bad one; a UUID in the wrong letter case passed; findmnt's
  word on devices sc cannot look up was dropped. Also: false blockers on
  working type and option spellings, stdout and stderr read apart, a
  validator that did not really run is now a note, and leftovers are
  killed while the tool is still a zombie. Plan change C3. Checks: build,
  gofmt, vet, `go test ./...`, the package as root and 3 times under
  race, static: clean.
- **M3 step 5, `sc check`, `afa9403`:** the command of plan 6.1: a table
  (severity, file, line, rule, one sentence), `-v` for explanations and
  the validators' own lines, exit 2 for a blocker or an error. No
  argument: every regular file the graph has a checker for
  (`Graph.Files`); an id checks that saved version. What could not be
  checked is a `note:` line. Plan change C4: a user without write access
  to `$SC_HOME` gets a private scratch directory, so a readable file is
  checked without sudo. Tried read-only on the real `/etc/fstab` as a
  user (scratch in a temp `SC_HOME`): no problems, one note (not root,
  types not compared). A test found a crash on a pattern with no fixed
  directory (`**/name`); fixed before the commit. Checks: build, gofmt,
  vet, `go test ./...`, `check` and `cmd/sc` as root, race on the new
  tests, `make m1-compat`: clean.
- **M3 step 6, `store: Replace`, `5f6068b`:** a file and its row written in
  one commit under the write lock (restore's commit, now shared as
  `commitWrite`), for `sc edit`. Saves the state before unless the newest
  row holds it; one row of the new origin `edit`; a new file gets a `did
  not exist` row first; `ErrFileChanged` when the path is no longer the
  version read; the restore refusals apply. Tests: rows, modes, undo by
  restore, the three races, refusals, 20 rounds against a running watcher
  (no extra row), and `sc-m1` lists and restores an edit row. Checks:
  build, gofmt, vet, `go test ./...`, `store` and `cmd/sc` as root,
  race on `store` and the watcher test, `make m1-compat`: clean.
- **Your call:** "use multiagent if possible if that can be done
  accurately, not necessary". Chunk C's checkers (sudoers, sshd, units,
  grub, plain rules) are independent: they are built by parallel agents
  in separate worktrees after step 7, and integrated, checked and
  committed here one at a time. Shared code stays in the session.
- **M3 step 7, `sc edit`, `c997865`:** the command of plan 6.2. The editor
  opens a copy; the result is checked against the old content and only
  what the edit added counts; a new blocker or error is explained and
  asked about (edit again, save anyway, quit; end of input quits, exit
  2); saved through `store.Replace` with the file's mode and owner. One
  `sc edit` at a time (a lock); a file that changed on disk meanwhile is
  not written and the edited version is kept under `$SC_HOME/tmp/kept-*`;
  copies an interrupted `sc edit` left are removed by the next one.
  Tests drive it with a script as editor: clean save, unchanged, quit,
  end of input, edit again, save anyway, warning only, an old blocker not
  blamed, new file, changed on disk, refusals, the lock, a failing or
  missing editor, an editor with arguments. Checks: build, gofmt, vet,
  `go test ./...`, `store` and `cmd/sc` as root, race on the new tests
  and `store`, static: clean. Chunk B (steps 5-7) is built; its review
  is next.
- **M3 chunk B review closed**
  ([reviews/2026-10-03-m3-chunk-b.md](reviews/2026-10-03-m3-chunk-b.md)):
  one reviewer, 10 findings, all fixed in `a946f6f`. Two were high and lost
  the user's work: `sc edit` deleted the edited copy when the save
  failed, and a Ctrl-C from inside the editor killed sc and orphaned the
  editor. Now the copy is kept after any failure and its path printed,
  and SIGINT/SIGQUIT are the editor's while it runs. Also: `sc check`
  exits 1 when a file could not be read; ids as `sc cat` takes them; a
  `deleted` row before a creation after an unrecorded deletion; 80-column
  lines. Plan change C5. Checks: build, gofmt, vet, `go test ./...`,
  `store`, `check` and `cmd/sc` as root (one timeout of the M2 test
  `TestWatchSIGHUPRescans` under load; 8 of 8 alone), race on the new
  tests, `make m1-compat`: clean.
- **M3 step 9, `check: sshd`, `4a3451c`** (parallel agent, reviewed and
  integrated here): `sshd -t -f` on the scratch copy. One `sshd-invalid`
  blocker per line of this file sshd names; the text names the keyword,
  never the value; a problem in an included file is a note; deprecation
  notices with exit 0 are nothing. A `HostKey` line naming a key that does
  not exist, when sshd has no other, is a finding (the server would not
  start; the agent's choice, kept). No host key a user may read, a
  missing `/run/sshd` or a missing file is a note, never a clean run. 20
  golden outputs from OpenSSH 9.6p1 on fabricated files. Checks: gofmt,
  vet, the package as user and as root (the real-sshd test included) and
  under race, static: clean. Step 8 (sudoers) follows when its agent
  reports.
- **sshd test fix, `d4ad4e9`:** CI's root pass failed `TestSshdReal`: on
  a runner where ssh.service never ran there is no `/run/sshd`, and sshd
  (as root) rightly does not finish, which the checker reports as a note.
  The test assumed the dev VM's `/run/sshd`; it now expects the note
  there. Checked as root with `/run` hidden in a private mount namespace.
- **M3 step 8, `check: sudoers`, `c588cdd`** (parallel agent, reviewed and
  integrated here): `visudo -c -f` on the scratch copy; one
  `sudoers-syntax` finding per message about this file, text of ours
  (never the line): syntax errors and an alias defined twice are
  blockers, a bad Defaults option or a missing include an error, unused
  or undefined aliases warnings. Problems in included files and anything
  visudo could not read are notes. `sudoers-mode`, changed in review:
  error only where sudo ignores the file (root does not own it, others or
  a non-root group may write it, per sudoers(5)); any other mode than
  0440 is a warning (sudo reads it, only `visudo -c` complains). Note
  from the agent: sudo 1.9.15 recovers from a syntax error by dropping
  the rest of the line; the explanation says so. Checks: gofmt, vet, the
  package as user, as root and as root without `/run`, under race: clean.
- **M3 step 10, `check: systemd units and grub`, `ff952e7`** (parallel
  agent, reviewed and integrated here): `systemd-analyze verify` on the
  scratch copy (keeps the unit's name): a skipped line is
  `unit-unknown-key` (warning), a missing Exec command `unit-exec-missing`
  (error), anything that stops the unit loading or starting `unit-syntax`
  (error); other units' problems and failed man lookups are ignored.
  `/etc/default/grub` with `sh -n` and `grub.cfg`/`custom.cfg` with
  `grub-script-check`: blockers at the line named. Checked as root here
  too (the agent could not): clean.
- **M3 step 11, `check: plain rules`, `7aeb144`** (parallel agent,
  reviewed and integrated here): `nsswitch-no-files`, `preload-missing-lib`,
  `flag-nologin`, `flag-sshd-not-to-be-run`, `hosts-no-localhost`, each
  reading the file as glibc 2.39 does (the agent read glibc's sources).
  Changed in review, on the agent's own warning: `systemd` alone is not a
  local source for `passwd:` (it gives root and nobody, not /etc/passwd);
  my brief had it wrong. Left for later, from the agent: a bad action in
  any nsswitch line makes glibc reject the whole file.
- Chunk C as a whole: gofmt, vet, `go test ./...` as user, the check
  package as root, as root without `/run`, and under race: clean.
- **M3 chunk C review closed**
  ([reviews/2026-10-03-m3-chunk-c.md](reviews/2026-10-03-m3-chunk-c.md)):
  one reviewer, 8 findings, fixed in `41c87bf` except one cleanup. Two were
  high: harmless systemd remarks (`User=nobody`) were reported as "the
  unit does not load" (new `unit-notice` warning), and a bad nsswitch
  action, which makes glibc reject the whole file, went unnoticed (new
  `nsswitch-invalid` blocker; 13 cases checked against glibc 2.39 by
  bind-mounting fabricated files in a private mount namespace). Also:
  sudoers names sudo skips, the mode of a saved version, the walk depth
  of brace patterns. `sc check` with no argument now checks what scd
  records (10 files here; snapd's generated units are left out, as in
  M2). Plan change C6. Checks: build, gofmt, vet, `go test ./...`, the
  check package as root and under race: clean.
- **Timing-bound tests, `5b1d5a5`:** `TestRescanUnderBusyEvents` generated
  files without end, so a slow worker hit the dirty bound for real and its
  (correct) rescans failed the test; it now makes 60 files, below the
  bound, and a mutation that counts rescan marks still fails it (15
  rescans). The overflow tests and `TestWatchSIGHUPRescans` get 60 s
  upper bounds (a full kernel queue to work through; sc watch's 10 s
  rescan gap). Watch package: three race runs in a row clean; `make
  race` clean.
- **M3 step 12, `watch: check after a recorded change`, `580e1d1`:** after an
  automatic file row, the worker queues the path for one checker
  goroutine (a bounded set, 100 paths) and never waits. The checker
  compares the newest content with the content before the first queued
  change and logs only what was added (`T1 /etc/fstab: check: blocker
  RULE, line N: SENTENCE (ID)` at err; errors at warning; warnings at
  notice; 5 lines at most), and `check: ok again` when a reported file is
  clean. No validator output reaches the journal. Not checked: deleted,
  link and digest rows, restore and edit rows, the startup baseline. A
  full queue drops the path with one line. Tests: the lines and their
  priorities, no repeat, ok again, quiet cases, a slow validator does
  not hold up rows, the queue bound (3 times, and under race). Checks:
  build, gofmt, vet, `go test ./...`, `watch` and `cmd/sc` as root,
  `watch` under race: clean. Not installed (gate G2).
- **M3 step 14, `sc scope`, `7ccb3d9`** (built while the step 13 agents
  work; no shared files): explains a path, one property a line: recorded
  or not and the deciding scope line (or the excluded directory above
  it, sc's own directory, or outside every watched directory), tier and
  its line, fingerprint-only and its line, checker and when a change
  applies. Uses the machine's scope (login `.ssh` roots, SC_HOME left
  out). `scope.Explain` is tested to agree with `Recorded`, `Tier` and
  `FingerprintOnly`. Scope lines go on their own line (80 columns).
  Checks: build, gofmt, vet, `go test ./...`, the new tests as root:
  clean.
- **`sc check --as PATH FILE`, `c53180f`** (plan change C7): checks a
  candidate as if it were at PATH, before it is copied there; rules about
  the file on disk at PATH do not apply. It lets the acceptance run give
  every checker fabricated content as root with the real validators,
  without writing a broken fstab, sudoers, netplan or passwd anywhere.
- **M3 step 13a, `check: netplan and udev`, `a73dfde`** (parallel agent,
  reviewed and integrated here): netplan merges the file with the
  machine's other netplan files in a scratch root and runs netplan's
  generator with `--root-dir` (traced as root here: it starts only
  `systemctl is-system-running` and writes only under the scratch root);
  `netplan-invalid` blocker, texts never repeat a value (Wi-Fi
  passwords). The Runner takes the generator's full path from a
  one-entry list. udev: `udevadm verify --no-style`, `udev-invalid`
  (error) and the new `udev-notice` (warning). Checks: gofmt, vet, the
  package as user, as root and under race: clean. Step 13b (passwd,
  group, sysctl) follows when its agent reports.
- **M3 step 13b, `check: passwd, group and sysctl`, `2e4d4ee`** (parallel
  agent, stopped at the usage limit before it reported; its worktree
  survived). It had left one mutation of its own self-check applied in
  `sysctl.go`: restored from its backup, and the mutation confirmed to
  fail a test; its temporary capture test removed. Reviewed here without
  its report: pwck/grpck run read-only on the copy and a made-up shadow
  file (the real hashes are never read; traced as root: no writes, no
  lock), severities from glibc's parsing, missing home directories are
  no finding, quoted lines never reach a finding; `passwd-root`,
  `passwd-shell-missing`. sysctl `--dry-run` traced as root: no writes.
  The real passwd, group, sysctl.conf and sysctl.d files check clean.
  Checks: gofmt, vet, the package as user, as root and under race.
- **`scripts/accept-m3.sh`, `2ff038b`:** committed now that every rule it
  names exists; its step 1 (`sc check --as`, all checkers) passes as a
  user. The rest needs root and writes a test unit under
  `/etc/systemd/system`: sign-off S1, with your OK.
- **Chunk D review closed, `2fb037e`**
  ([reviews/2026-10-03-m3-chunk-d.md](reviews/2026-10-03-m3-chunk-d.md),
  plan change C8). One reviewer agent, 10 findings, each reproduced or
  tested here first.
  - `passwd-root` was a false blocker on stock Ubuntu: nss-systemd
    supplies root when no line does. Shown with a fabricated passwd
    bind-mounted in a private mount namespace: `getent` gives uid 0 and
    sudo still works. It is now a warning there; a root line with another
    uid stays a blocker.
  - netplan: an error that may come from a file sc could not read is a
    note.
  - `sc check --as` no longer waits on a FIFO.
  - `sc scope` checks the roots with lstat, as scd does.
  - scd's checker validates each version once, and still checks the new
    version when the old one fails.
  - The sysctl finding did not reproduce on procps 4.0.4.
  - Cleanups: `Explain` is built on `decide`; one no-login list and one
    `PathError` helper.

  Checks: gofmt and vet clean; all tests pass as a user, as root and
  under race. A stray `sc` binary from `go build ./cmd/sc` got into the
  fix commit; it was taken out before the push, and `/sc` is now
  ignored.
- **M3 step 15, docs.**
  - README: M3 status; `make accept-m3`; a new section, "Check before
    it breaks", with `sc check` (`<id>`, `--as`, `-v`, exit codes),
    `sc edit`, `sc scope`, what each checker runs, and scd's check
    lines. The example output comes from a made-up fstab.
  - MILESTONES: the current state, and M3 notes with their deliberate
    limits.
  - CLAUDE.md: `accept-m3.sh` added to the layout.

  Every relative link resolves.
- **M2 sign-off S6 closed after 5.6 h** (your call: finish M3 now). scd
  on the `b6ab3cc` build from 14:27 to 20:04 UTC:
  - Health: 0 restarts, 16 MB of memory (21.6 MB peak), 8.9 s of CPU.
  - Journal: 2 lines, the start and the baseline (0 first seen,
    0 changed, 0 deleted, 368 ms). Nothing at warning or above.
  - Store: integrity ok, 1546 rows, the same as after the S5 upgrade.
    No new row and none unexplained.
  - `/etc` and `/boot/grub` against `manifest-post-s5apt.txt`: only
    `cups/subscriptions.conf{,.O}` changed (cupsd rewrites them; the
    scope leaves them out).

  Not covered: `apt-daily-upgrade` did not run (skipped: the VM reports
  no AC power), and the deliberate `apt upgrade` was S5's rerun, before
  this build. A longer run and an apt run under scd come with M3's
  install.
- **M3 sign-off S1 passed** (your OK: "close soak now, sign off").
  - Checks: `make build fmt vet m1-compat` on `36fa076`; the tests last
    passed as a user, as root and under race on `2fb037e` (only docs
    changed after); CI green.
  - `sudo ./scripts/accept-m3.sh`, with the real scd stopped:
    - First run: steps 0-3 passed, step 4 failed on a script bug. After
      a piped answer, sc edit's "saved" line follows the prompt on the
      same line, and the script's grep wanted it at the start of a line.
      Fixed in `6db9415`, which also makes `fail()` print its newlines.
    - Second run: **PASS**, all 6 steps. Every validator was found and
      run as root. `sc check` on the real system: no problems in 24
      files. scd's check line and "ok again" for the test unit; sc edit
      through quit, edit again and save anyway with exactly 2 rows;
      `sc scope`. The real fstab, sudoers, sshd, grub, nsswitch, hosts,
      passwd, group, sysctl, netplan and sudoers.d files are unchanged.
    - After each run the test unit, the runtime unit and the scratch
      directories were gone. The real scd started again with a baseline
      of 0 first seen, 0 changed, 0 deleted.
- **M3 sign-off S2** (your yes). The M3 build of `468c633` (Go code as in
  `2fb037e`; sha256 `8e96663f…`) is installed as `/usr/local/sbin/sc`.
  The b6ab3cc build it replaces is kept as
  `/var/backups/smartconfig/sc-b6ab3cc` (sha256 `396f84cb…`); to roll
  back, install it again and restart scd. The unit file did not change.
  scd restarted at 20:15:47 UTC: baseline 0 first seen, 0 changed,
  0 deleted (1.1 s), 16 MB.
  - `sudo sc check`: no problems found in 24 files, exit 0. There is
    nothing to review.
  - As a user: no problems in 19 files, exit 1. Five files only root may
    read (grub.cfg, a 0600 netplan file, sudoers and two drop-ins) each
    get a note, and so do three checks that were incomplete without root
    (fstab types, the netplan merge, sshd's host keys).
- **M3 sign-off S3, the owner scenario, passed** (your yes; Claude ran
  the editors from a script).
  - fstab: `sudo sc edit /etc/fstab`, where the editor adds a data disk
    with a mistyped UUID (made up). sc showed `fstab-source-missing` as a
    blocker on the new line, with its explanation (a 90 s wait, then
    emergency mode with root locked), and the prompt. Answering `q`
    gave "not saved" and exit 2. fstab kept its sha256 (`9d71ab60…`), no
    row was added and no copy left behind.
  - sshd: `PermitRootLogn no` appended in place to the real
    `/etc/ssh/sshd_config`, as nano saves. Within about 1 s scd logged
    the row (`c89eb3`, T2) and `check: blocker sshd-invalid, line 132`
    at err. `sudo sc check` showed the same, exit 2. `sc restore 2043f5`
    put the file back: sha256 `64325541…` as before, 0644 root:root,
    `sshd -t` clean, `sc check` clean, ssh.service never restarted.
  - Seen here, for the final review: scd says nothing after a restore
    (restore rows are not checked, plan section 7), so no "ok again".
    It also still holds sshd_config as failing, so an unrelated later
    change would log "ok again" at that point.
- **M3 sign-off S4: final review closed**
  ([reviews/2026-10-03-m3-final.md](reviews/2026-10-03-m3-final.md),
  plan change C9).
  - Three reviewer agents, each in its own clone: security, checker
    correctness against the real tools, and operations.
  - Two high findings, both fixed in `297fbc7`:
    - fstab bind, image and swap-file sources were never looked for.
    - An emptied or admin-less passwd, group or sudoers file passed,
      though each locks Ubuntu's owner out (shown with sudo in a private
      mount namespace).
  - Fixed in `297fbc7` and `bb31f3e`: 6 of 7 medium findings, among them
    a relative `SC_HOME` giving a false clean and a timed-out validator
    giving "ok again"; plus 7 low ones and a cleanup, among them "ok
    again" at a restore (the S3 gap).
  - Eight items go on the follow-up list in MILESTONES, the largest a
    checker for unit drop-ins.
  - Checks: gofmt and vet clean; all tests pass as a user, as root and
    under race; `make m1-compat` passes; CI green.
  - `accept-m3.sh`, with cases for the new rules, passed again as root
    on `bb31f3e` with scd stopped and started again around it.
  - `sc check` as root on the real system: no problems in 24 files.
- **M3 done, tag `m3`** (your yes: "install and tag"). The fixed build
  (code of `bb31f3e`, sha256 `cf5ba078…`) is installed as
  `/usr/local/sbin/sc`; the S2 build is kept as
  `/var/backups/smartconfig/sc-m3pre`. scd restarted at 21:25 UTC:
  baseline 0 first seen, 0 changed, 0 deleted, 14 MB. `sudo sc check`:
  no problems in 24 files. The annotated tag `m3` is on `c253cfd` and
  pushed.

### 2026-10-04

- **M4 boot research done** (QEMU, TCG, Ubuntu 24.04 cloud image,
  root locked; your call "QEMU research, then plan"). Results:
  - The rescue recipe `ro fstab=no systemd.unit=rescue.target
    SYSTEMD_SULOGIN_FORCE=1`, from a generated GRUB entry, gives a root
    shell with a read-only root in about 40 s. It also works under
    Secure Boot.
  - The static sc reads the store there. A hot journal blocks the read
    (SQLITE_READONLY_ROLLBACK) until the store is copied to /run.
  - `sc restore` after a remount fixed a bad fstab, and the next boot
    was healthy (an end-to-end script passed in 408 s).
  - Ubuntu's sulogin opens a root shell in emergency mode although root
    is locked. Checked here too: util-linux 2.39.3-9ubuntu6.6 changelog,
    `sulogin-lockedpwd.patch`.
  - recordfail brings the menu back only for failures that never reach
    multi-user. boot-complete.target is unused on Ubuntu.
  - The agent was cut off twice, by the usage limit and by a dropped
    connection, and resumed with its context both times. The lab was
    moved out of /tmp, which Ubuntu empties at boot, to
    `~/smartconfig-work/m4lab`, its overlays rebased onto relative
    paths.
- **M4 plan drafted** ([M4_PLAN.md](M4_PLAN.md)): 13 steps in five
  chunks, no store schema change (boot verdicts in `$SC_HOME/boots`, so
  sc-m1, sc-m2 and sc-m3 keep reading the store), and an automated
  QEMU owner scenario (`make lab-e2e`). Waiting for your approval.
- **M4 plan approved** (your "approved": every recommendation of its
  section 10). Building starts with step 1.
- **M4 step 1, "Ubuntu's emergency mode gives a root shell"** (commit
  below).
  - Rule explanations corrected (fstab-source-missing, sudoers-no-rules,
    group-no-admin), with a test against "no shell" claims; it fails on
    the old texts.
  - PROJECT_LOG's recovery guide rewritten: Enter at "Press Enter for
    maintenance" first, then the lab's rescue arguments, `init=/bin/bash`
    last; the backup binaries listed as they are now.
  - docs/README and JOURNEY corrected.
  - The "without SmartConfig" film rewritten to the real 24.04 screen (a
    shell that tells nothing, a blind fix); it loads in headless Chrome
    with its chapters built.
  - Checks: gofmt, vet and tests clean.
- **M4 step 2, the store on a read-only root.**
  - Opened with `mode=ro` where `access(2)` says sc may not write. Every
    write returns "remount it read-write first".
  - A hot journal is read from a repaired private copy (`/run` for root),
    and the store is untouched. Tested by chmod as a user with the
    existing crash helper; a mutation gives the lab's error 776. Checked
    by hand with a SIGKILLed Python writer: one note line, the committed
    rows, and a self-repair once writable.
  - Plan change C1: an older schema on a read-only root is an error, not
    read through old columns.
  - Checks: gofmt, vet, tests as a user, as root and under race, and
    m1-compat clean.
- **M4 step 3, scratch fallback for `sc check`.**
  - With `$SC_HOME` and `$TMPDIR` read-only, the copies go to `/run`
    (root) or the runtime directory, then `/dev/shm`, and are removed.
    With none writable, one line names the places tried.
  - Plan change C2: no "own rules only" check without any scratch
    directory, since several checkers write companion files first.
  - Checks: gofmt, vet and tests clean; cmd/sc and store pass as root
    and under race.
- **M4 chunk A review closed**
  ([reviews/2026-10-04-m4-chunk-a.md](reviews/2026-10-04-m4-chunk-a.md),
  fixes `49a0a5b`).
  - One medium finding: a repaired store copy or a scratch directory
    outlived a signal or a broken pipe (`sc log | head` left a full copy
    in /run per run). They are now tracked private directories, removed
    on signals and swept after an hour, and SIGPIPE is caught.
  - Low findings: four surviving mutations and no root coverage, now
    tested (including a read-only bind mount in `unshare --mount`);
    migrations on the copy; a journal race; messages; the copy's
    location; two film lines.
  - Also: a watcher test's 5 s wait (a flake under a loaded root pass)
    is now 60 s.
  - Checks: tests pass as a user, as root and under race, and
    m1-compat passes.
- **M4 step 4, boot verdicts.**
  - `internal/boot` keeps `$SC_HOME/boots` (seen and verdict lines,
    append-only, trimmed past 1 MiB). The hidden `sc boot seen` and
    `sc boot verdict` ask systemctl through the M3 runner.
  - On this VM, as a user with a throwaway home, the verdict is "ok",
    with failed-units=2 (whoopsie).
  - Plan change C3: failed units are counted, not decisive; otherwise
    every boot here would be "bad" and keep the menu showing.
  - Checks: gofmt, vet and tests clean; boot, cmd/sc and store pass as
    root and under race.
- **M4 step 5, the boot units.**
  - `scripts/sc-boot-seen.service` runs early, outside `local-fs.target`,
    so a boot that fails on a disk is still seen. It waits only for the
    store's filesystem (`RequiresMountsFor`): the lab prototype's
    `Before=local-fs.target` would write under a separate `/var`'s mount
    point.
  - `scripts/sc-boot-ok.service` runs after `multi-user.target`.
  - `systemd-analyze verify` is clean for both. They are not installed;
    that is sign-off S2.
- **M4 step 6, `sc status`.**
  - It shows this boot, the last healthy boot, the boots that failed
    since, and scd's state (read from /proc, never its lock).
  - It lists the files changed since the last healthy boot with the
    problem each change added, and gives the undo commands for the
    newest blocker; in the rescue boot, with remount and reboot.
  - `--console` caps time at 10 s and output at 20 lines, but judges
    every change, a fix found while testing.
  - Store.Rows and Store.AsOf.
  - Checks: tests pass as a user, as root and under race.
- **M4 chunk B review closed**
  ([reviews/2026-10-04-m4-chunk-b.md](reviews/2026-10-04-m4-chunk-b.md),
  fixes `40288d8`, plan change C4). The reviewer also booted the units
  in a throwaway QEMU guest.
  - One high finding: `sc-boot-seen`'s 10 s timeout killed it on slow
    boots, so the failed boot left no trace. It no longer holds up
    sysinit and gets 90 s.
  - Medium: the healthy boot after a fix still reported failure; the
    console's time cap could drop a blocker; the console did not fit
    80x25.
  - Low: eleven more, fixed or deferred (the scd rescan race).
  - The ten surviving mutations are now tested.
  - Checks: tests pass as a user, as root and under race.
- **M4 step 7, `scripts/42_smartconfig`.** It adds the "SmartConfig
  rescue" GRUB entry: the newest kernel with an initrd, root= as
  10_linux gives it, and the lab's rescue arguments. It also adds the
  `smartconfig_pending` menu flag. btrfs and ZFS roots get no entry.
  Tested on fabricated `/boot` trees; `grub-script-check` accepts the
  output.
- **M4 step 8, the menu flag.** `sc boot seen` sets
  `smartconfig_pending=1` in grubenv, and a healthy verdict unsets it.
  It is left alone where grubenv is not GRUB's 1024-byte block, such as
  a separate /boot that is not mounted yet. Tested with a fake and with
  the real `grub-editenv`.
- **M4 step 9, the rescue drop-in.** `scripts/smartconfig-rescue.conf`
  goes into `rescue.service.d` and `emergency.service.d` and runs `sc
  status --console` before the shell. `systemd-analyze verify` accepts
  both services with it.
- **M4 step 10, the `+i`/`+a` precheck.** `sc restore` and `sc edit`
  refuse an immutable target, or one in an immutable or append-only
  directory, before writing anything, and name the `chattr` to run.
  Tested as root with chattr.
  - Checks: tests pass as a user, as root and under race, and m1-compat
    passes.
- **M4 chunk C review closed**
  ([reviews/2026-10-04-m4-chunk-c.md](reviews/2026-10-04-m4-chunk-c.md),
  fixes `683678a`, plan change C5).
  - The review: 11 lab boots, UEFI and BIOS; nothing high or medium; 8
    low findings and 5 cleanups.
  - The fixes were then checked by a four-agent adversarial workflow
    (ultracode). It refuted one fix (the console could still overflow
    80x25) and raised 18 smaller issues; all are fixed in the same
    commit.
  - The step 11 design workflow, run alongside, found one more bug: in
    the emergency drop-in, `sc status` said "normal" because only the
    service is activating there. Fixed.
  - Deferred: multipath `root=`, a whole-boot ordering test.
  - Checks: tests pass as a user, as root and under race; sc builds for
    six architectures.

### 2026-10-05

- **M4 step 11, the QEMU rescue lab** (`9f29ea5`). `lab/` runs the M4
  owner scenario in a VM under TCG, for UEFI and BIOS: a healthy boot,
  an fstab edit, the broken boot, GRUB's menu and the rescue entry, `sc
  status --console` and `sc restore` in the rescue shell, the healthy
  boot after. Dev only: no sudo, no KVM, not in CI. `make lab-image`
  once, then `make lab-e2e`; `make lab-test` runs its 157 unit tests.
  - Built from the design workflow's spec by agents in a worktree, then
    hardened against false PASSes by an ultracode workflow (9 risks, each
    fix checked by undoing it).
  - Runs on the uncommitted tree (not sign-off): UEFI PASS twice (40m,
    32m), BIOS PASS (30m) after four lab fixes its earlier runs found.
  - Product finding, fixed first (`55d2bde`): on BIOS the console getty
    can start next to `emergency.service` and hang up the console; `sc
    status --console` then died by SIGHUP and the report was lost. It now
    drops SIGHUP in sc's own handler (not SIG_IGN, which the commands
    it runs would inherit; that leak failed `TestWatchSIGHUPRescans`
    first). The lab now fails 2.5 if `sc: interrupted by hangup` shows.
  - The local secret-scan hook read the lab's raw serial captures as
    binary and skipped the commit's added lines. It now reads them as
    text (`grep -a`); both commits were scanned again and are clean.
  - Checks: tests pass as a user, as root and under race; `make
    lab-test` passes.
- **M4 step 11 check, first round (`618e4e9`): UEFI PASS, BIOS not yet.**
  - `618e4e9` came first, from a BIOS run that ended INCONCLUSIVE at
    1.0: ssh lost the reboot command (exit 255) and the lab gave up. It
    now asks the guest and sends the command once more only when no
    reboot is queued.
  - UEFI on `618e4e9`: PASS in 30m51s, no retries, clean tree, with
    boot 5; boot 2 ended as outcome a.
  - BIOS run 1: cut off at 1.5 by a signal when the session ended.
    Nothing to read from it.
  - BIOS run 2: INCONCLUSIVE in 40m22s. Every check up to 4.6 passed,
    with boot 2 as outcome b (`goal3=multi-user`, which sign-off needs
    once). In boot 5 the guest kernel stopped at `smpboot: x86: Booting
    SMP configuration:` for 18 minutes, before any userspace; the lab
    gave up after 900 s (5.1, [lab]). The same step took 0.1 s in the
    boots before it. A TCG stall, seen once; the lab does not retry it,
    and that is left so unless it comes back.
  - BIOS run 3: FAIL in 36m05s, at 2.5 alone ("no report above 'You are
    in emergency mode'"); boot 5 passed. The report was on the console,
    whole and right. About 5 s later the serial getty's hang-up ended
    the emergency shell before its first line: the console had the
    report, then a login prompt, and no shell. The lab looked for the
    report only above the shell's line.
  - Lab fix (`bec333b`): with no shell line in boot 2, 2.5 takes the
    block above the login prompt and holds it to the golden as
    strictly; a wrong report or none is still an [M4] failure. Three
    tests from that run's console text; that run's whole boot 2,
    replayed, now gives 2.5 a note and no failure.
  - For the chunk D review: in that ending the owner sees the report
    and a login prompt, not a root shell, so its commands need a login
    and `sudo` first. It is Ubuntu's race (plan A2), and sc's report
    came through; whether the report or the README should say so is
    open.
  - Checks: `make lab-test` passes (166 tests). No Go file changed.
- **M4 step 11 check, second round (`225e2d6`): no verdict; the lab now
  retries a stall (`152ecbe`).**
  - UEFI: INCONCLUSIVE in 16m59s at 1.1. Boot 0 passed (0.1 to 0.7). In
    boot 1 the firmware started shim, and the console then stood still
    for 596 s with no line of GRUB's (it took 0.5 s in the run that
    passed). A lab stop, not a fault of sc: GRUB never reached its
    configuration.
  - BIOS: cut off at 0.3, four minutes in. This VM went down at about
    17:15 UTC without a shutdown (`last` says crash) and came back at
    17:18. The same happened at 04:54 (BIOS run 1 of the first round)
    and at 06:00. A whole `make lab-e2e` needs the VM up for over an
    hour.
  - That is the second stall in four whole runs, so it is no longer
    left alone. Neither run says whether QEMU's CPU spun or the host
    was paused.
  - Lab change (`152ecbe`): a stall is a [lab] retry, once per boot,
    only where sc has no part in the boot yet: before GRUB ran its
    configuration (no observer line, no menu for a whole
    `BUDGET_MENU`), or in the kernel before `Run /init` in a boot that
    should reach a login prompt. Anywhere else it stays INCONCLUSIVE.
    Each stall leaves `evidence/stall-*.txt` (QEMU's CPU time over
    5 s, its registers twice, the gaps in the lab's own running), so
    the next one says what stood still.
  - Found on the way: x.1 held a retried attempt to `style=[hidden]`.
    After a reset later than GRUB, Ubuntu's recordfail is still 1 and
    no style is set, so a retry after a panic would have failed x.1
    as [M4] on UEFI. It now expects `style=[]` there (sc's flag block
    must change nothing without the flag).
  - Checks: `make lab-test` passes (174 tests); the failed run's boot 1,
    replayed, is a stall retry; the registers command and the CPU time
    reader were tried against this QEMU. No Go file changed.
- **M4 step 11 check, third round (`56f5359`): `make lab-e2e` PASS.**
  - UEFI: PASS in 15m18s, no retries, `dirty=no`, with boot 5. Boot 2
    ended as outcome b (`goal3=multi-user`, which sign-off needs
    once). One warning, 2.5: scd was already running when the report
    was made.
  - BIOS: PASS in 25m02s, no retries, `dirty=no`, with boot 5. Boot 2
    ended as outcome a. Two warnings, 3.1 and 4.1: no observer line on
    the VGA screen, as the design expects where the menu wipes them.
  - No stall, so the new retry did not run. The new gap notes did: in
    the BIOS run the lab's own process stood still four times, for 19,
    233, 16 and 126 s, all in boot 5, and the guest's console jumped
    by the same lengths. So what looked like a TCG stall is, at least
    here, this whole VM not running on its host. Longer pauses of the
    same kind would explain the 10 and 18 minute stops of the earlier
    rounds; those runs had no gap notes, so that is not shown. The
    UEFI run had no gap and took 15 minutes.
  - Evidence kept in `~/smartconfig-work/signoff/lab-e2e-56f5359/`
    (result, log, ledger, mux log per mode) and the run's own log
    beside it.
- **M4 chunk D review: fixes, their check, two more fixes; paused.**
  - Two reviewers: the checks and verdicts, and the machinery with the
    Go fix. Fixed in `3115b71` (sc: `status --console` stops itself
    after 60 s, since systemd ends the rescue unit, shell and all, at
    90 s; the hangup flag set earlier; a login hint in the emergency
    report) and `9d3df9e` (lab: ssh loss and host pauses never an [M4]
    result, product faults never INCONCLUSIVE, one-shot signals, the
    cache must be the lab's, one lab per user, the recordfail rule by
    attempt).
  - `make lab-e2e` on `85e9f59`: FAIL, both modes, no retries.
    UEFI 3.6: the rescue report on ttyS0 ended mid-row; sc gave each
    console one 2 s write. BIOS 3.4: the rescue kernel's first
    "Command line:" lost one byte on serial ("oot=UUID="), after the
    host stood still 379 s; its second print was whole. The host was
    loaded by the test agents beside the run.
  - `1d25037`: a console keeps its turn while it takes bytes or its
    queue drains (5 s stalled, 10 s at most). `64911f4`: the lab reads
    the kernel's second command line where the first lost a byte;
    `check_decision`'s bios notes were lost (found by a test agent).
  - Checks on `64911f4`: tests as a user, as root and under race;
    `make lab-test` (196).
  - Not run yet: `make lab-e2e` on the fixed tree.
- **M4 chunk D review: the scenario tests are in (`fcb1b6d`).**
  - The review's mutations of `lab/e2e.py` (a check's condition removed
    or loosened; 261 on the fixed code, 115 of the first 158 had
    survived `make lab-test`) now all have a test: `execute()` end to
    end with the VM and the flow stubbed (exit codes, NOTRUN, the
    ledger, teardown, the summary line); one fault at a time in every
    check from 0.5 to 5.1, on the text and facts of the passing run of
    `56f5359`; the glue (`boot()`'s flag and limits, `flow()`,
    `wait_healthy_end`, `panicked`, `wait_for`, `wait_ssh`, the
    preflight). `lab/test_e2e.py` only, +1873 lines; `make lab-test`
    196 -> 283, three runs in a row, 12 s each; `go test ./cmd/sc/` ok.
  - One test failed against `64911f4`: `test_wait_for_and_panics`
    expected a Retry from a panic and got None. `64911f4` had given
    `FakeRun` a `wait_for` of its own (the fake console then had no
    `expect`), which shadowed the real `E2E.wait_for` the test drives.
    The new tests give `FakeCon` an `expect`, so that override is
    removed and both tests run the real method; each still fails when
    its code path is broken (the panic branch; the second command line).
  - Mutations after, on `fcb1b6d` (`scratch-a/mutate.py -j 6 --fast`
    on copies of clone-a): 260 killed, 0 survived. The 261st,
    "check_cmdline ignored", no longer applies: `64911f4` rewrote that
    text.
  - Still to do: the machinery tests (clone-b), then `make lab-e2e`.
- **M4 chunk D review: the machinery tests are in (`a371738`).**
  - The review's mutations of `lab/vm.py`, `lab/console.py`,
    `lab/serialmux.py` and the guest scripts (`clone-b/.rv/mut.py`:
    123 Python, 23 shell, of which 68 and 13 had survived) all have a
    test now: 123 of 123 and 23 of 23 killed on `a371738`. The one
    shell mutant that still passed, "hashes-after cached", added a bare
    `:` and changed nothing; it is replaced by the block dropped.
  - Covered with stand-ins (never a QEMU, a download or the real cache;
    `SC_LAB_CACHE` and `XDG_RUNTIME_DIR` point at temp dirs): the pinned
    image, the key, the reference image (three 0444 files, the qcow2
    last, a failed `qemu-img check`, the kernel pin, panics retried),
    QEMU as a child (own session, `PR_SET_PDEATHSIG`, quit then
    SIGKILL) with a stand-in script, Qmp on a fake unix-socket server,
    `SSH_OPTIONS`, `SeedServer` on 127.0.0.1, `running_qemu`'s uid,
    `render_seed`, `fill_template`, `classify_boot`, `parse_menu`,
    `pick`, `report_block`, `expect`, the mux's send timeout and wait;
    `install.sh`'s step rcs and not-root refusal, `facts.sh`'s timeout
    per part (the mode's limit), a part's stdin, a failing `sc cat`.
    `lab/test_lab.py` and `cmd/sc/unit_test.go` only, +998 lines;
    `make lab-test` 283 -> 325, three runs in a row, 15 s each;
    `go test ./cmd/sc/` ok; gofmt and vet clean.
  - Seen on the way, not of this step: `test_the_first_signal_is_the_
    only_one` (from `9d3df9e`) is load-bound. With four CPU burners
    beside it, 3 of 20 runs had the child hang past the 60 s limit
    (SIGHUP twice, SIGTERM once); once, with `go test` beside
    `make lab-test`, the SIGINT case ended "SystemExit 143" with no
    teardown. The same child script run directly under the same load:
    0 hangs in 120. Not understood yet; `make lab-test` alone passes.
    Also `test_the_loop_measures_its_wakes` (from `152ecbe`) failed
    once in the repo, right after a `go test` loop: it expects the
    late wake to measure exactly "0.2 s". One `go test ./cmd/sc/` of
    14 failed right after three `lab-test` runs; its output was not
    kept, and 13 later runs passed. In the repo after the merge:
    `make lab-test` three runs in a row ok (22 s), `go test ./cmd/sc/` ok.
- **M4 chunk D review: `make lab-e2e` on `fc47ea3` FAILed; two fixes.**
  (Log: `~/smartconfig-work/signoff/lab-e2e-20261005T233510Z-fc47ea3.log`;
  runs `20261005T233511Z-uefi-fc47ea3`, `20261006T001025Z-bios-fc47ea3`.)
  UEFI INCONCLUSIVE at 5.2 only; BIOS 5.2 the same and 2.5 FAIL. Every
  other row passed, boot 2 outcome b, no retries.
  - 5.2, both modes, the lab (`0ccba27`): the guest powered off, QEMU
    sent SHUTDOWN (qmp.log +2110.886) and exited 0, the lab said "no
    SHUTDOWN after poweroff (QEMU exited)" at once. The QMP reader runs
    the listeners before an event is in `events`; e2e's listener is
    `mux.mark`, which since `9d3df9e` drains up to 1 s, and the serial
    loop was reconnecting (marks.log: SHUTDOWN#24 at +2111.96). In that
    second `wait_event`'s abort (QEMU not alive) returned None. Now an
    abort waits for the reader's EOF (5 s at most) and looks once more.
    Test: a fake QMP sends SHUTDOWN and closes under a slow listener with
    abort true; it failed on the old code. `make lab-test` 326, three
    runs; `go test ./cmd/sc/` ok.
  - bios 2.5, sc (`c70d886`): no line of the report on ttyS0 in boot 2.
    Boot 2's journal (the kept disk booted once through an overlay,
    TCG, deleted after) shows the host pause: no entry between
    monotonic 107.868 and 118.201, both guest clocks jumped 10.3 s
    (mux.log "+545.63 gap 10.0 s"), and emergency.service's job began
    at 107.825, so `sc status --console` ran across it. `writeConsole`
    measured the stall in wall-clock time; the slice over the pause,
    with ttyS0's queue busy with systemd's flood, counted as a 10 s
    stall and ttyS0 was given up with nothing written (tty1 took the
    report, so no stdout fallback). Ruled out on a pty: Write gives
    `ErrDeadlineExceeded`, not EAGAIN, and the old writer waited the
    whole 5 s. Now each slice counts at most `consoleStep` (500 ms)
    towards stall and turn: one pause is one slice. Test
    `TestWriteConsoleHostPause` failed on the old writer (0 of 1260
    bytes). `make build fmt vet test race`, the root pass, `make
    lab-test` ok. Not changed: the report text, the goldens.
  - Seen on the way: a Type=idle unit is active (start-pre) from its
    first moment, so "Started emergency.service" on serial dates the
    unit's start, not the ExecStartPre's end (probe with a transient
    user unit). systemd's own status lines after 126.9 (guest) are in
    the journal but not on ttyS0 in that boot; not understood, not
    needed for the fix. Next: step 2 again, `make lab-e2e` on `c70d886`.

### 2026-10-06

- **M4 chunk D review closed: `make lab-e2e` PASS on `22383a0`, both
  modes; write-up and plan change C6.**
  - Run 1 (log `~/smartconfig-work/signoff/lab-e2e-20261006T011750Z-22383a0.log`):
    UEFI PASS in 24m29s, 0 retries, `boot2=b goal3=multi-user`, boot 5,
    `dirty=no`, through host pauses of 167 and 318 s. BIOS INCONCLUSIVE
    at 5.2 only: the lab's `cat boot_id` over ssh timed out (180 s)
    across a 384 s host pause; every [M4] row passed.
  - Run 2, `LAB_MODES=bios` on the same tree (log `...T020514Z-22383a0-bios.log`):
    BIOS PASS in 45m14s, 2 lab retries, `boot2=b goal3=multi-user`,
    boot 5, `dirty=no`. Boot 3: a menu-missed retry. Boot 5: the first
    real stall retry, the kernel at `smpboot` for 900 s;
    `evidence/stall-5-1.txt` shows mux gaps of 250, 364, 400, 400 and
    265 s and a 5 s CPU sample spanning 265 s: the host stopped this
    VM for most of 24 minutes. Neither retry is sc's. Both runs on the
    same commit and the same `sc` (`a0502d6461db`); evidence in
    `~/smartconfig-work/signoff/lab-e2e-22383a0/`.
  - Write-up `docs/reviews/2026-10-05-m4-chunk-d.md`: the 29 findings
    and item 6 with their fix commits, the three verification runs,
    the mutation work (261 of 261 scenario, 123 of 123 and 23 of 23
    machinery, the `check_decision` notes bug), and the open items:
    the host's pauses, an ssh retry across a pause, systemd's lines
    missing on ttyS0, the mux's 1 s drain, two load-bound tests, one
    unkept `go test` failure, `facts.sh` pipe statuses (B14), the
    hangup window before `signal.Notify` (B5), and the README's and
    the registry's stale "2.5 is a W in c".
  - Plan change C6 (`docs/M4_PLAN.md`): the 60 s limit of
    `sc status --console`, the console writer's turn (5 s stalled,
    10 s at most, a host pause one slice), the login line in the
    emergency report, the hangup flag from `main`; replaces C4's "no
    time cap" and chunk C's 2 s write.
  - Docs only, no code; a check-in every 30 min resumes work after a
    usage limit; no VM. Next: step 12, `scripts: accept-m4.sh`, not
    built yet (build it in the repo with its checks; its run as root
    needs the user's OK, sign-off S1).
- Follow-up to the chunk D write-up: its open item on the stale 2.5
  text is fixed (`4ce59a3`: `lab/README.md` and the registry text in
  `lab/e2e.py` say F in every outcome, as `check_emergency_report`
  does; `make lab-test` 326 ok three runs, `go test ./cmd/sc/` ok).
  This worklog's "Now" corrected: step 12 is not built yet, and the
  30-minute check-in does run.
- **M4 step 12: `scripts/accept-m4.sh`** (`3e72281`), `make accept-m4`:
  the parts of M4 that need no reboot, as root on this VM, bin/sc on a
  throwaway `SC_HOME`, nothing real written. The two boot units as
  runtime units with a copy of grubenv bound over the real one (seen and
  the flag, then this boot's verdict, which must be ok, and no flag);
  `sc status` and `--console` on a made-up fstab with a missing disk,
  recorded from a private mount namespace; restore's chattr +i/+a
  refusals; a read-only store on a tmpfs and a copy with a hot journal;
  `grub-mkconfig` on copies of `/etc/grub.d` with and without
  `42_smartconfig`, in private mount namespaces; `sc status` on the real
  store; the real files' checksums. Checked as a user: `bash -n`, the
  status, read-only and hot-journal sections against bin/sc (boots lines
  written by hand, the fstab row made in a test database: unprivileged
  user namespaces are off on Ubuntu 24.04), the grub.cfg checks on this
  machine's kernel and root, both runtime units through `systemd-analyze
  verify`, `make build fmt vet test`. Not run as root: that is S1 and
  needs the user's OK. This VM had gone down again before this session
  (about 11:30 UTC, idle, `last -x`: crash); the check-in was recreated.
- **M4 step 13: the docs** (by the 30-minute check-in, after step 12).
  - README: M4 in the status; `make accept-m4`, `lab-test` and `lab-e2e`;
    a section "When the machine does not boot (M4)": what the rescue
    path gives, the rescue report as the lab's UEFI run of `22383a0`
    printed it, what to type, the emergency-mode login prompt and the
    rescue shell's quiet console (chunk D item 6), the install by hand
    and its removal, `sc status`'s exit codes, sc on a read-only root,
    the chattr refusal, where it does less, and the security note with
    a GRUB superuser recipe (`--unrestricted` on 10_linux's default
    entry only), marked as not tested in the lab yet.
  - MILESTONES: the M4 line and "Current"; M4 notes with the plan, the
    reviews, deliberate limits and what is open from the reviews.
  - PROJECT_LOG: last updated, status, the lab cache and scratch rows,
    this VM's state (kernel 7.0.0-38, BIOS, the M3 build as scd, the
    backups; M4 not installed), a recovery section for the rescue entry
    beside the one without it, the resume prompt.
  - CLAUDE.md: `internal/boot` and the scripts in the layout.
  - Docs only: links checked, no test reads these files.
- **M4 chunk E review closed** (steps 12-13; started by the 30-minute
  check-in, `6ce3263..8f071ed`). Two read-only reviewer agents, no root,
  no QEMU: A on `accept-m4.sh`, B on the docs. Reports in
  `~/smartconfig-work/review-m4e/` (their harness refused the file
  writes; the session saved the returned text unchanged). Write-up
  [reviews/2026-10-06-m4-chunk-e.md](reviews/2026-10-06-m4-chunk-e.md).
  - 1 high: the README's GRUB password recipe would stop every boot at
    the password prompt with a saved or "Advanced options" default,
    `GRUB_SAVEDEFAULT`, `GRUB_DISABLE_SUBMENU` or ZFS, and its check did
    not show which entry boots. Now: use it only with `GRUB_DEFAULT=0`
    alone, check the one marked line, do not reboot otherwise, how to
    undo; the conffile prompt; what the password closes.
  - A product bug (B4, medium): with an older fstab blocker and a newer
    error, `sc status` gave the undo for the error's file. `654ee7f`:
    the newest blocker, else the newest error (plan 3.1), and the menu
    promise only while its flag is set (B8); "60 s" for "1m0s".
  - The script (A1, medium): the runtime oneshots are unloaded once they
    finish, so step 2 would have failed on an empty journal read on the
    real run. `4b91d97`: `RemainAfterExit=yes`, plus the real store read
    read-only in a namespace (A2), grubenv compared byte for byte, the
    made units checked, os-prober off through `/etc/default/grub.d`, a
    sturdier cleanup, exact initrd, wider checksums, a bad verdict with
    a fake systemctl (2b).
  - Docs: what the rescue boot does not mount, S2/S3 on this VM, the
    5-file count (C7), the menu "after a failed boot", the removal's
    directories, stale lines.
  - Plan change C7. Checks: gofmt, vet, `go test ./...` as a user and as
    root, `make race`, `make lab-test` (326); the new tests fail on the
    old code; the script's new parts replayed as a user.
  - Not run: `accept-m4.sh` as root, and `make lab-e2e` on the fixed
    build: both are S1, which needs the user's OK.
- **CI was red** on most pushes since `c70d886` (2026-10-06 00:15 UTC),
  unnoticed: every red run failed only
  `test_an_event_sent_before_qemu_exits_is_not_lost_to_abort` (lab,
  from `0ccba27`), in CI's root pass. The test asked whether QMP had
  closed right after `wait_event` returned the SHUTDOWN, which can be
  before the reader reads EOF: a race in the test, not in the lab.
  Reproduced here 1 in 25 beside four CPU burners; `0a1b71f` asks after
  the reader's EOF: 0 in 25 under the same load, `make lab-test` 326 ok,
  CI green on `0a1b71f`. Lesson: check `gh run list` after each push.
- **M4 sign-off S1 started** (your OK: "yes start S1").
  - Checks on this build: gofmt, vet, `go test ./...` as a user and as
    root, `make race`, `make lab-test` (326), CI green (`0a1b71f`), and
    `make m1-compat`.
  - `make accept-m4` as root on `19f2200`: **PASS**, the script's first
    root run (`~/smartconfig-work/signoff/accept-m4-20261006T142311Z-19f2200.log`).
    The boot units took 19 and 35 ms; this boot's verdict is ok
    (`failed-units=0`); the bad verdict kept the flag; `sc status` and
    `--console` gave the blocker and `sc restore` of the good version;
    the chattr refusals; the read-only and hot-journal stores;
    `42_smartconfig` under `grub-mkconfig` adds only its part, and this
    machine's grub.cfg is what grub-mkconfig makes today; this machine's
    store, read-only: no problem in its 3 newest files, exit 0. Nothing
    left behind (no runtime unit, mount, work dir or private dir; the
    real grubenv has no flag).
  - `make lab-e2e` starts on the commit of this entry.
- **M4 sign-off S1 passed.**
  - `make lab-e2e` on `2c58f8b` (clean tree, `sc` `cafca1512050`):
    BIOS **PASS** in 44m18s (0 retries, boot2=b, boot 5). UEFI was
    INCONCLUSIVE at P.5 in 1 s: `ovmf` was upgraded by apt at 06:34 UTC
    today (2024.02-2ubuntu0.9 to 0.10), after the reference image was
    made, and the lab refuses another firmware under the old variables.
  - `make lab-image` did nothing: the chunk D fixes (`9d3df9e`) had
    dropped its rule, and plain provision would have kept the image
    anyway (its name does not depend on the firmware). So, without a
    commit (one build for both modes): `vm.py provision --force`, 216 s,
    then UEFI alone on the same commit: **PASS** in 37m19s (0 retries,
    boot2=b, boot 5). Evidence in
    `~/smartconfig-work/signoff/lab-e2e-2c58f8b/`; logs
    `lab-e2e-20261006T142402Z-2c58f8b.log` and
    `lab-e2e-20261006T151513Z-2c58f8b-uefi.log`.
  - `b9761a9`: the `lab-image` rule back, with `LAB_FORCE=1` for an
    ovmf update, in P.5's advice and the lab README; checked by running
    it and `make lab-test`.
  - Next: S2, with your OK and your fresh VirtualBox snapshot.
- **M4 sign-off S2: installed; the reboot is next** (your OK and your
  snapshot, 19:45 UTC, "took the snapshot").
  - Before (`~/smartconfig-work/signoff/pre-s2-20261006T194841Z.txt`):
    boot `2c1e65ee`, up since 19:37 UTC; the boot before it ended at
    17:38 UTC without a shutdown (`last -x`: crash), whether your
    power-off for the snapshot or the host is yours to say. BIOS, GPT.
    Boot times of the last seven boots 12.4 to 33.7 s (this one 28.8 s).
    grubenv empty, `GRUB_DEFAULT=0`, hidden menu, timeout 0; no failed
    units. New in `/var/backups/smartconfig`: `sc-m3` (`cf5ba078`, the
    build scd ran since M3), `manifest-pre-m4s2.txt` and
    `sha256-pre-m4s2.txt` (`/etc` and `/boot/grub`).
  - Installed with the README's commands: `bin/sc` as built for S1
    (`cafca1512050`, `2c58f8b`, clean; no code or script change since),
    scd restarted on it (baseline 0/0/0); both units enabled,
    `systemd-analyze verify` clean; both drop-ins; `42_smartconfig`,
    `update-grub` exit 0, `grub-script-check` ok. grub.cfg: the default
    is still entry 0, Ubuntu; "SmartConfig rescue" last, on
    7.0.0-38 with `ro fstab=no systemd.unit=rescue.target
    SYSTEMD_SULOGIN_FORCE=1`; the menu block only under
    `smartconfig_pending=1`.
  - After: `/etc` and `/boot/grub` against the manifest differ by
    exactly grub.cfg, `42_smartconfig`, the two units, their two links
    and the two drop-ins with their directories; scd recorded each.
    `sudo sc status`: no healthy boot recorded yet, exit 0.
- **M4 sign-off S2: the reboot and its checks** (evidence
  `~/smartconfig-work/signoff/post-s2-20261006T203734Z.txt`).
  - The reboot: `systemd-run --on-active=120 systemctl reboot`, clean
    shutdown at 19:54:39 UTC (boot `2c1e65ee`).
  - **The S2 boot (`276489a3`): ok.** Verdict ok (local-fs active, no
    emergency or rescue, 0 failed units), grubenv empty after it.
    23.5 s to "Startup finished" (graphical.target at 22.6 s
    monotonic), inside the 12.4-33.7 s of the seven boots before.
    `sc-boot-seen` done at 5.2 s; `sc-boot-ok` starts after
    multi-user.target, 0.6 s.
  - **It ended without a shutdown:** its journal ends 7 s after gdm's
    greeter came up (19:55:02), nobody logged in (`last -x`). The next
    boot (`75d27954`): verdict ok, 38.1 s; you logged in at 19:57:44 and
    DING (desktop icons) started 24 times in 90 s (2 on a normal boot),
    the black-desktop symptom of M2's S4; the journal ends 19:59:23, no
    shutdown (`last -x`: crash). The boot after it (`94783975`, now):
    verdict ok, 37.6 s, DING 2, you logged in at 20:30.
  - Not sc, as far as the evidence goes: both ends came after their
    boot's ok verdict, and the DING loop happened before M4 (M2 S4,
    2026-10-02). Neither left the menu flag: `grub-editenv` fsyncs
    grubenv (strace on a copy: `O_TRUNC`, write 1024, `fsync`), so each
    ok verdict was on disk before the reset.
  - Boot time on this boot: sysinit.target's critical chain is
    apparmor and snapd.apparmor, not sc; `sc-boot-seen` 847 ms,
    `sc-boot-ok` 521 ms, scd 107 ms in `blame`. graphical.target came
    at 22.6, 37.4 and 36.7 s monotonic on the three boots (12.1 to
    33.6 s on the six before); the extra in the last two is
    plymouth-quit-wait (13.7 s) and NetworkManager, after an unclean
    end each.
  - `/etc` and `/boot/grub` against `manifest-pre-m4s2.txt`: the S2
    files only, and `cups/subscriptions.conf{,.O}` (cupsd; out of
    scope, as in M2's S4). scd running, 0 restarts; `sc status`: last
    healthy this boot, nothing changed since, exit 0. No failed units.
  - The two resets were yours (your answer: "yes"), after a black
    screen. The menu was hidden on every boot by the config: sc's flag
    cleared by each ok verdict, and Ubuntu's recordfail cleared by
    `grub-common.service` at 10.2, 15.3 and 14.7 s, before each reset
    (as in the lab, A6); you reported no menu.
  - **S2 passed.**
- **M4 sign-off S3: the bad line is in; the failing boot is next** (your
  OK and your fresh snapshot, 21:05 UTC, "Yes, taken — go").
  - Before (`~/smartconfig-work/signoff/pre-s3-20261006T210624Z.txt`):
    boot `94783975` ok, grubenv empty, `/etc/fstab` 446 bytes, sha256
    `9d71ab60…`, the same as its newest row `fb5cf4`; `sc status`
    healthy, exit 0. Checked first on a copy: `sc check --as
    /etc/fstab` gives the blocker, exit 2.
  - The edit at 21:06:29 UTC, as root, the lab's line and method
    (appended; the plan's owner uses nano, the writer does not matter
    to the rescue path): line 10, `UUID=3f6c1e2a-9b7d-4c1e-8f2a-5d6e7f8a9b0c
    /mnt/backup ext4 defaults 0 2`, sha256 `1ab60193…`. scd at once:
    row `053fdf`, "check: blocker fstab-source-missing, line 10"; `sc
    status` lists it and the undo `sc restore fb5cf4`, exit 2. No
    daemon-reload: the owner reboots.
  - Next: the reboot (`systemd-run --on-active=120 systemctl reboot`);
    you drive the console.
  - Since (2026-10-07 05:58 UTC; read as the user, no root, so no
    verdicts and no system journal yet;
    `~/smartconfig-work/signoff/pre-s3-rescue-20261007T055831Z.txt`):
    two boots after `94783975` (ended 21:09): `928e5ac3` (21:16 to
    01:20, then gone without a shutdown, `last -x`: crash, the host
    again) and `f11e5522` (05:41). grubenv `smartconfig_pending=1`;
    `/etc/fstab` still the bad one (sha256 `1ab60193…`); `sc status`:
    this boot `f11e5522` (emergency), root read-write, scd running;
    `systemctl is-system-running`: maintenance; the desktop came up all
    the same (both boots). No rescue boot yet.
  - Next: you boot "SmartConfig rescue" from the menu, run the report's
    commands, then Ubuntu; then the checks as root.
- **M4 sign-off S3: the rescue boot and the restore; S3 passed** (your
  "s3 done" and two photos, 2026-10-07 06:27 UTC; checks as root,
  `~/smartconfig-work/signoff/post-s3-20261007T062818Z.txt`, photos in
  `~/smartconfig-work/signoff/s3-photos/`).
  - The failed boots (`928e5ac3`, `f11e5522`): verdict bad both
    (`local-fs=inactive emergency=active`, newest row 1566, the bad
    edit). Each waited 90 s for the missing disk (the device timed out
    at 92.4 and 93.9 s), reached emergency.target at 95.2 and 94.8 s,
    and started gdm about 1.5 s later: on this desktop the login screen
    comes up over the emergency shell and the report printed there (the
    tty1-versus-gdm question of plan section 7: gdm). 1 min 42 s and
    1 min 40 s to "Startup finished". `f11e5522` ended with a clean
    reboot at 06:14:05.
  - The menu came up by itself, no key pressed, before the rescue boot
    and again after it (your answer, 2026-10-07: "yes, the menu came up
    by itself both times").
  - The rescue boot (`7ce2c935`, your photos): "SmartConfig rescue" from
    the menu, and the report above "Press Enter" as in the README: this
    boot (rescue), root read-only; last healthy `94783975`; failed since
    2 boots, "a mount failed, emergency mode"; scd not running; `053fdf`
    blocker fstab-source-missing, line 10; the five commands; "The menu
    shows once more". You ran `mount -o remount,rw /` and `sc restore
    fb5cf4`: "restored /etc/fstab from fb5cf4 (mode 0644 root:root),
    previous state saved as 8f7c6e"; then the rest. As designed it has
    no seen line and no verdict (`/var/lib` read-only), and no journal
    (volatile on a read-only root); `last -x` has its shutdown.
  - The boot after (`8438a7f4`, Ubuntu's entry by its command line):
    verdict ok at 9.9 s (`local-fs=active`, newest row 1568, the
    restore), grubenv empty after it, 9.95 s to "Startup finished", no
    failed units, `is-system-running` running. `/etc/fstab` 446 bytes,
    0644 root:root, sha256 `9d71ab60…` (= `fb5cf4`). `sc log
    /etc/fstab`: `8f7c6e` pre-restore (518 bytes, the bad file) and
    `c8c9bd` "restored from fb5cf4". `sc status`: healthy this boot,
    nothing changed since, exit 0. scd running, 0 restarts; `sc` still
    `cafca151…`.
  - The clock: each boot of this VM starts minutes behind (this one
    8.5 min: the kernel at 06:11:25, NTP set 06:20:45 at 47 s), and the
    rescue boot has no network to fix it, so its rows say 06:13. sc does
    not mind: the line between "came up with" and "changed since" is the
    row id in the verdict, not a time.
  - New on a desktop, not seen in the lab; for S4:
    - A red `[FAILED] Failed to start grub-initrd-fallback.service`
      right above the report (photo). Ubuntu's unit is in
      `rescue.target.wants` on this install (not in the lab's cloud
      image) and runs `grub-editenv … unset initrdfail`, which cannot
      write on the read-only root. Harmless: the boot after ran it ok.
      The README's rescue section could say to expect it.
    - `sc boot seen` ran twice in each failed boot (2.3 and 5.0 s; two
      seen lines in `boots`), once in every normal boot and in the lab's
      failed boot. sysinit.target waited 90 s for local-fs there; a
      second start job for it in that window starts the finished oneshot
      again. Harmless here: both before the verdict, and `sc status`
      counts boots by id ("2 boots"). Whether the unit wants
      `RemainAfterExit=yes` is for the final review.
    - The README says such a boot may "stop in emergency mode" and prints
      the report there; on a desktop the login screen comes up over it,
      the mount missing (`maintenance`). The next boot's menu is the way
      in, as plan section 8 says ("M4 does not depend on emergency
      mode"); the README could say so.
  - **S3 passed.** Next: S4 (final review, docs, tag `m4`), with your OK.
- **M4 sign-off S4: the final review** (your OK, 06:45 UTC, "go ahead
  with S4"). Write-up
  [reviews/2026-10-07-m4-final.md](reviews/2026-10-07-m4-final.md); the
  reports in `~/smartconfig-work/review-m4final/findings-{a,b,c}.md`.
  - Three reviewer agents in their own clones of `81319d8`: A boot
    integration, B the rescue-time CLI and its data, C security and the
    docs. Read-only here, no QEMU; the S2 and S3 journals read as root.
  - 2 high (B), both reproduced and fixed:
    - `69ea585`: a stopped sole console held `sc status --console`, and
      the shell, past systemd's 90 s (the fallback write to stdout,
      the same console, had no limit). Now stdout only when no console
      opens, and one 80 s deadline for every write.
    - `4a8f7b4`: an fstab first seen after the line (scd's baseline,
      no healthy boot yet) was "new", and the undo moved it aside;
      without a healthy boot a blocker in the oldest row listed was
      missed. Now new only with proof of absence, else compared with
      the first version, else "fix it by hand".
  - 6 medium, fixed:
    - `8c6f30e` (A1, C2): "exit" in the rescue shell after the remount
      gave an "ok" verdict that cleared the flag and hid the next
      undo. Both units now need a command line without `fstab=no`. A
      whole-boot `systemd-analyze verify` test came with it.
    - `580edca` (A2): the rescue entry keeps the default entry's options
      but `quiet splash` (a `nomodeset` was lost).
    - `734b670` (B3, B4): a deleted flag file is no error; no store in
      rescue says to mount `/var`, not `sc init`.
    - C1, C3: docs, below.
  - 13 low, fixed:
    - `580edca` masks Ubuntu's grub-initrd-fallback in the rescue boot:
      S3's red FAILED line.
    - `03ec9ca`: a boot with a verdict is not seen again; the flag is set
      before the seen line, and by a bad verdict; the boots file ends a
      torn line before the next, skips one unended, and refuses a
      symlink.
    - `d9c8817`: the 60 s stop removes the `/run` copies; the undo's
      paths are shell-quoted.
  - S3's three desktop observations:
    - The double seen was a sound card's transaction while sysinit waited
      90 s; harmless.
    - The FAILED line is masked now.
    - The login screen over emergency mode is documented, with the
      reboot to the menu.
  - Docs (C1, C3 to C13):
    - README, PROJECT_LOG, docs/README: the desktop case and ssh; the
      rescue shell asks for root's password if root has one; "exit"
      ends nothing well; the rescue boot's journal; the lab's 40 s; the
      30 s; `grep -s`; removal order.
    - MILESTONES: status, C1 to C8, follow-ups 1-9.
    - M4_PLAN: sections 0, 3.4, 5 and 6, and plan change C8.
  - Checks on each commit: gofmt, vet, `go test ./...` as a user and as
    root, `make race`, `make lab-test` (326) where the lab or scripts
    changed, `make m1-compat`. Every new test fails on the code before
    its fix. CI green on each.
  - Not run yet:
    - `make lab-e2e` on the fixed tree (next, no sudo).
    - `accept-m4` as root, the install, the tag: your word.
- **Paused at your word** ("stop and save the state", 09:31 UTC).
  - `make lab-e2e` on `87c6636` (log
    `~/smartconfig-work/signoff/lab-e2e-20261007T091132Z-87c6636.log`,
    run `~/.cache/smartconfig-lab/runs/20261007T091134Z-uefi-87c6636/`)
    stopped by SIGTERM to its process group after 20 min, in UEFI mode:
    INCONCLUSIVE, "interrupted (signal, exit 143)" at 3.5.
  - Before that, 41 rows passed, 0 failed. Among them: 0.5, the rescue
    entry with the default entry's options and the mask; 1.x, the
    healthy boot with both changed units; 2.x, the failing boot; 3.2,
    the rescue kernel with `fstab=no`. Not a sign-off run; it is to be
    rerun.
  - Stopped: the 30-minute check-in job and the run's waiter. QEMU is
    gone. The reviewers' clones and reports stay in
    `~/smartconfig-work/review-m4final/`.
- **M4 sign-off S4 closed; M4 done, tag `m4`** (your OK, 13:20 UTC,
  "yes, go ahead after it passes"; then "i don't need snapshot, go
  ahead" and "don't wait start the work. Approved").
  - Session start, 13:10 UTC: up 10 min (boot `c95d3ab6`); HEAD and
    `origin/main` both `59203a3`, clean; no QEMU; CI green.
  - `make lab-e2e` on `59203a3`, detached, `LAB_REQUIRE_CLEAN=1` (log
    `~/smartconfig-work/signoff/lab-e2e-20261007T131334Z-59203a3.log`):
    - UEFI **PASS**, 19m35s, boot2=a, boot 5, 0 retries, `dirty=no`, sc
      `1dce09f5ff12` (run `20261007T131337Z-uefi-59203a3`).
    - BIOS INCONCLUSIVE at 0.4 after 3m14s: `[lab]` ssh exit 255 while
      `install.sh` ran (24.2 s; the lab's ssh gives up after about 15 s
      without an answer). The guest's console was quiet at its login
      prompt, no panic or reboot. This VM's desktop was busy in that
      minute (Chrome: WebGL and H.264 encoding in the journal). Not sc
      (run `20261007T133312Z-bios-59203a3`).
    - BIOS-only rerun of the same tree, no commit between (log
      `lab-e2e-20261007T133745Z-59203a3-bios.log`): **PASS**, 19m59s,
      boot2=a, boot 5, 0 retries, `dirty=no`, the same sc (run
      `20261007T133747Z-bios-59203a3`).
    - Both modes took about 20 min, against 37 to 45 min on 2026-10-06.
    - Evidence: `~/smartconfig-work/signoff/lab-e2e-59203a3/` (both
      modes, and the inconclusive BIOS run as `bios-inconclusive-*`).
  - Step 3, run by you: Claude Code's auto mode refused sudo to Claude,
    so you ran `sudo sh ~/smartconfig-work/signoff/step3-m4-59203a3.sh`
    (log `step3-m4-20261007T142427Z-59203a3.log`). It runs
    `scripts/accept-m4.sh` itself, not `make accept-m4` (which rebuilds
    `bin/sc`), and checks before and after it that HEAD is `59203a3`,
    the tree is clean and `bin/sc` is `1dce09f5ff12`.
    - A first try (14:21 UTC) stopped at that clean-tree check, before
      anything ran: root's git does not read the user's
      `~/.config/git/ignore`, which ignores `.claude/settings.local.json`.
      The script now runs git as the user.
    - `accept-m4`: **PASS**, exit 0. Step 7 noted that this machine's
      grub.cfg was not what grub-mkconfig made today (the S1
      `42_smartconfig` was still installed); step 8: healthy, exit 0.
    - Before: boot `c95d3ab6`, scd pid 903 with 0 restarts, both units
      enabled, grubenv empty, no failed units, `/usr/local/sbin/sc` the
      S1 build `cafca151…`. New in `/var/backups/smartconfig`:
      `sc-2c58f8b` (that build), `manifest-pre-m4inst.txt` and
      `sha256-pre-m4inst.txt` (`/etc` and `/boot/grub`).
    - Installed with the README's commands, each exit 0, then
      `update-grub`.
    - After: `/usr/local/sbin/sc` is `1dce09f5ff12`; scd restarted on
      it (pid 13382, 0 restarts); both units enabled, `systemd-analyze
      verify` clean; `grub-script-check` ok. grub.cfg: Ubuntu still
      entry 0, "SmartConfig rescue" last, on 7.0.0-38 with
      `systemd.mask=grub-initrd-fallback.service ro fstab=no
      systemd.unit=rescue.target SYSTEMD_SULOGIN_FORCE=1`; grubenv empty.
    - `/etc` and `/boot/grub` against the manifest: exactly grub.cfg,
      `42_smartconfig` and the two units (the drop-ins were already
      these). scd recorded the four. `sudo sc status`: healthy, exit 0.
      No failed units.
  - The annotated tag `m4` is on `59203a3`, the commit the installed
    build was made from, and pushed.
  - The next boot is the first with the new units and rescue entry; its
    verdict is read at the next session.
- **Your call: all M3 and M4 follow-ups before the M5 plan** ("if you
  have finished everything from v1 to v4 then only start the M5 plan";
  asked which, "All follow-ups"). M1 and M2 have nothing open (M2's 8
  follow-ups are in; its soak was closed by you); M3 has 7 follow-ups
  open, M4 9 and 8 review notes. The order and the chunks are in "Now".
  Out: M4 follow-up 8 (LUKS, a non-goal) and your own items.
- **M3 follow-up 1, unit drop-ins, done `1246469`** (chunk F). A new
  checker, `unitdropin`, for `/etc/systemd/system/NAME.d/*.conf`.
  `systemd-analyze verify` loads NAME by name, with a scratch directory
  first on `SYSTEMD_UNIT_PATH`, where the candidate takes the place of
  the drop-in of the same name (probed on this VM, systemd 255: the
  scratch copy wins, and a trailing ":" keeps the stock path).
  - The drop-in's own lines are its findings. A finding about the unit
    as a whole counts only if a second run, with the drop-in empty, does
    not give it too: a second `ExecStart=` without the empty one before
    it is the drop-in's; a problem the unit had before is not.
  - Found while probing: for an alias (`sshd.service.d` on Ubuntu)
    systemd names the unit `ssh.service`, so the alias is followed
    through the unit path's symlink; a template's drop-in is said twice
    (template and instance), now one finding. `verify` checks only the
    first command of each `Exec…` list (systemd's limit): an added
    `ExecStartPre=` after one with `-` is not looked at.
  - No unit of that name: `unit-dropin-orphan` (warning). A prefix
    drop-in (`foo-.service.d`) gets a note, not a check.
  - Tests: `TestUnitDropIn` (11 cases, a fake verify that answers by
    the drop-in's size), `TestUnitAlias`, `TestUnitDropInRealVerify`
    (journald, real systemd). 8 mutations of the new code, each caught.
    `accept-m3.sh` has three new cases (run as a user here with this
    build: as expected; as root at the end, with your run).
  - Checks: gofmt, vet, `go test ./...` as a user and as root, `make
    race`, `make m1-compat`. The M4 rescue drop-ins on this VM check
    clean with the new build.
- **M3 follow-up 2, sshd `ListenAddress`, done `e9133ca`** (chunk F). A new
  rule of sc's own, `sshd-listen-missing` (warning): a `ListenAddress`
  whose literal address no interface here has. `sshd -t` binds nothing
  and passes it.
  - Probed on this VM: Ubuntu 24.04 starts sshd through `ssh.socket`,
    which has `FreeBind=yes`, so the bind does not fail at boot; SSH just
    takes no connections there, and none at all when that is the only
    address. The review's "gone at the next boot" holds for an sshd that
    binds for itself.
  - Host names are not looked up; wildcards and loopback are skipped. A
    machine with no address but loopback (the rescue boot, no network)
    gets nothing.
  - Tests: `TestSshdListen` (12 cases), `TestSshdListenReal` (every
    address of this machine, then 192.0.2.7). 11 mutations, each caught;
    the one that first survived (`Unmap`) got a case.
  - The first full run failed `TestRulesTable`: the explanation had six
    lines (at most five, for the console). Shortened; all checks then
    passed: gofmt, vet, `go test ./...` as a user and as root, `make
    race`, `make m1-compat`.
- **M3 follow-up 3, an sshd drop-in with sshd_config, done `ef2989d`** (chunk
  F). `sshd -t` now reads the drop-in where sshd does: in a scratch copy
  of `sshd_config` whose `Include` names a scratch copy of the drop-in
  directory (the candidate in place of its namesake).
  - Probed with OpenSSH 9.6 on this VM: `AuthorizedKeysCommand` in a
    drop-in with its user in `sshd_config` was a false blocker alone and
    is clean now. A `Match` a drop-in leaves open ends with the drop-in,
    and a second `Subsystem sftp` passes: no 9.6 setting makes another
    file's line fail, so that path is tested with a fake sshd.
  - The drop-in's own lines are its findings; a line-less refusal or
    another file's line counts only when a second run with the candidate
    empty does not give it. Alone, with a note, when `sshd_config` does
    not include it, a file cannot be read, or another file stops sshd.
  - Tests: `TestSshdTogether` (real sshd on fake `/etc/ssh` trees, 9
    cases), `TestSshdTogetherOther`; 9 mutations, each caught.
  - Checks: gofmt, vet, `go test ./...` as a user and as root, `make
    race`, `make m1-compat`.
- **CI red once, on `6fb78f0`, fixed in `762909e`.** CI's root pass
  failed `TestSshdTogether`: its runner has no `/run/sshd`, so `sshd -t`
  as root adds a note to a clean run, and the case that falls back to
  the drop-in alone is one. This VM has `/run/sshd`; a reproduction in
  a private mount namespace was refused by Claude Code's safety check, so
  CI was the test: green on `762909e`.
- **A time limit that runs out before the validator starts is a
  timeout, `56c5d31`.** The race pass of follow-up 4's checks failed
  `TestSudoersVisudoBroken` ("run visudo: context deadline exceeded"):
  with other tests running alongside, more than its 200 ms passed before
  the start, and exec refuses a done context. Now that is a `TimedOut`
  result, a note like any timeout; `TestRunTimeoutBeforeStart` (1 ns)
  gave the error before. Checks are run alone from now on.
- **M3 follow-up 4, notes and the validators' words, done `c77b060`**
  (chunk F). A note is sc's sentence; what a validator said behind it
  (which may quote a file) is `Report.Said`: `sc check -v` prints it,
  without `-v` a line says `-v` shows it; `sc edit` prints it under the
  note. About 15 notes changed in 9 checkers.
  - The drop-in checks' second runs say nothing into `Said`; the sshd
    together check keeps the first run's lines only when it keeps its
    result (a test with a fake sshd says them once).
  - Tests: `notesSaid` in the check tests (the old notes' raw text is
    asserted as said lines), `TestCheckCLISaid`, `TestEditSaid`; 8
    mutations, each caught (one only after a test was extended).
  - Checks: gofmt, vet, `go test ./...` as a user and as root, `make
    race` (uncached), `make m1-compat`.
- **CI red on `84747b8` (follow-up 4), fixed in `a43a7bf`.** CI's root pass:
  when the sshd check inside `sshd_config` needed no second run, sshd's
  words behind a note ("did not finish checking", no `/run/sshd` on the
  runner) were not handed to `Said`. A real bug, which this VM cannot
  show (it has `/run/sshd`); `TestSshdTogetherSaid` (a fake sshd) failed
  before the fix. The check package passed as a user, as root and under
  race; CI is the full check.
- **M3 follow-up 5, a stop signal and the validator, done `aca4ab5`**
  (chunk F). The validator has its own process group, which a Ctrl-C at
  the terminal does not reach, and sc ended by the signal without its
  cleanups: a hung validator ran on, its scratch copy stayed an hour.
  `check.Stop` kills every validator group not yet reaped and removes
  every scratch directory; sc's signal handler calls it where it removes
  its temp files (scd at its second signal only). A group leaves the set
  before it is reaped, so its id cannot be another's.
  - Tests: `TestSignalStopsValidator` (SIGINT and SIGTERM to `sc check`,
    a fake findmnt with a child: both gone, no scratch, sc dies by the
    signal within 3 s), `TestStop` (running, scratch, started after).
    4 mutations, each caught. Full checks passed.
- **M3 follow-up 7, scd's check reads two rows, done `8923fd7`** (chunk F).
  `checkPath` listed the path's whole history (0.1 s at 20,000 rows) to
  find two rows. `Store.Around` gets them by index search: the change by
  its id (found while writing it: ids are unique, a UNIQUE index, so the
  old loop's handling of a repeated id was never needed), and the row
  before the first queued change through `AsOf`. `TestPathQueryPlans`
  asserts both SQLite plans (no scan, no sort); `TestAround`; 5
  mutations, each caught. Checks: gofmt, vet, `go test ./...` as a user
  and as root, `make race` (uncached), `make m1-compat`.
- **M3 follow-up 8, two cosmetics, done `c4c4b2b`** (chunk F; all of chunk F's
  follow-ups are now in: 1-5, 7, 8; 6 was done in M4).
  - `/etc/default/grub`: dash puts an unterminated quote at the end of
    the file, past its last line. sc now names the line that leaves a
    quote open read on its own (with the next line's quotes read as one
    file, the mistake seems a line later), unless the next such line
    closes it (a value over two lines). The real dash's test: line 2,
    not 4. "end of file unexpected" goes on the last line.
  - `/etc/fstab`: the captured findmnt output shows a heading per line
    in the file's order (two "none" for two swap lines), not one per
    mount point: the k-th heading is the k-th line when each has one;
    else a message naming one line's source picks it.
  - Tests: `TestShQuoteOpen`, `TestFstabHeadings`; 7 mutations, each
    caught. Full checks passed.
  - Next: the chunk F review (two reviewers), once CI is green.
- **The chunk F review runs** (two reviewers, clones of `4f90bbc` in
  `~/smartconfig-work/review-m3fu-f/`): A the `internal/check` changes, B
  the CLI, signals, scd's checker, `accept-m3.sh` and the docs. No code
  change until it is closed. Your picks for chunk G and M4 4 are in "Now".
- **The chunk F review is closed**
  ([reviews/2026-10-07-m3-followups-chunk-f.md](reviews/2026-10-07-m3-followups-chunk-f.md),
  fixes `cfb704e`). Two reviewers on `4f90bbc`: A (`internal/check`) 8
  findings, one high: a drop-in for a template alias (`autovt@.service.d`,
  getty@'s alias on Ubuntu) was not checked, so the autologin drop-in
  without its `ExecStart=` reset passed; B (the CLI, signals, scd, docs)
  nothing high, the worst a stop signal that left a scratch copy when
  `sc check` had more files (8 of 20 runs). All fixed, with a test each
  (each failing tests the reviewers wrote reran first); 28 of 30 fixes,
  undone one at a time, made a test fail (two are reasoned only, named in
  the write-up). Full checks passed (race uncached).
  - Next: chunk G (`sc status` and restore), with your picks in "Now".
- **M4 follow-up 1, restore under an unmounted mount point, done `0d22229`**
  (chunk G, your pick: refuse). `sc restore` writes nothing when the
  path is under the deepest `/etc/fstab` mount point that the mount
  table does not list (a separate `/boot` in the rescue shell), and says
  `mount /boot` first, exit 1; without an fstab or a mount table it goes
  ahead. Tests: `TestRestoreUnmountedMount` (refused, file unchanged;
  mounted, restored), `TestUnmountedMount` (the deepest point, escaped
  names, no mount table). Full checks passed.
- **M4 follow-up 2, a checked file now a symlink, done `17f4a34`** (chunk G).
  `sc status` calls it an error ("now a symlink to X, not checked") with
  the healthy version's restore; a link that was a link stays as it was.
  `TestStatusFileNowLink`, which fails without the change. Full checks
  passed.
- **M4 follow-up 9, a torn verdict line, done `4adc132`** (chunk G). The
  next append ends a fragment a crash left with " #torn", and `Read`
  skips it: a verdict cut in its row id can no longer pull the healthy
  boot's line back. Old boots files have no mark and read as before.
  The new case in `TestReadTornLines` failed before. Full checks passed.
- **M4 follow-up 7, the cosmetics, done `284c381`** (chunk G). The console's
  rows have their date (the lab's goldens and test reports too); the
  row -1 healthy boot has its own title; `sc check` and `sc status` make
  no `$SC_HOME/tmp`; a WAL store on a read-only root gets sc's own
  "sc needs delete" (a copy was tried and dropped: sc refuses WAL
  anyway); `FS_IOC_GETFLAGS` is only for the ports sc builds for (mips
  and sparc were never built: the review's case cannot happen). Tests
  for each; `make lab-test` 326 and the full checks passed.
- **The rescue mount hint, done `845b395`** (chunk G; the chunk E review's
  note). `sc status` puts `mount <point>` in its undo when the file is
  under an unmounted mount point of fstab (a separate `/boot`), as `sc
  restore` now refuses there. `TestStatusUndoMounts`. Full checks
  passed (a first run's root pass used the system's Go 1.22, as the path
  to the toolchain was taken outside the repo; rerun right).
- **The console header first, done `7fdb494`** (chunk G, your pick for the
  chunk C review's note). A rescue report not ready after 2 s shows its
  header (This boot, Last healthy, Failed since, scd), then the rest or
  the stop. Not at once, as asked: a report in time stays one write,
  which other console lines cannot cut, and the M4 lab matches it whole;
  a hung one still shows the header long before the 60 s stop.
  `TestConsoleStatusHeaderFirst`. Full checks passed.
- **The verdict waits for scd's rescan, done `32cc097`** (chunk G, your
  pick for the chunk B review's note). scd is `Type=notify` and sends
  `READY=1` once its startup rescan is recorded and logged; `sc-boot-ok`
  is ordered after `scd.service`. scd spells out systemd's default
  dependencies but the target's `After=`, so boot does not wait for the
  rescan; a rescan that hangs fails the start after 5 minutes. An older
  `sc` under this unit would never be ready: the README says to install
  `sc` first. `TestReadyAfterBaseline`, `TestSdNotify`, the unit tests.
  Full checks passed; the first run's root pass lost one fake
  `systemd-analyze` to a VM pause (11.6 s against the 10 s limit, 3 of 3
  reruns pass), so fake machines get a minute, `b7a89e6`.
- **Soft-reboot and the early SIGHUP documented, `2ae67e8`** (chunk G, your
  picks: M4 follow-up 4 and the chunk D note stay as limits). The README
  says a soft-reboot is the same boot to sc (systemd 255 has no count of
  them), so a failure in it brings no menu; the SIGHUP window (3 to 5 ms
  before `signal.Notify`) was already said in `main`, and the rescue
  shell starts even if the report dies. Docs only. Chunk G's items are
  all in; next, its review.
- **The chunk G review, closed: [reviews/2026-10-07-m4-followups-chunk-g.md](reviews/2026-10-07-m4-followups-chunk-g.md),
  fixes `0a55306`.** Two reviewers in clones of `0fcabd1`: A (boot integration)
  found 2 medium real-machine bugs (scd never ready while a startup path
  is held back: under the free-space floor or with a store error systemd
  restarted it every 5 minutes and each verdict waited 5 minutes; READY
  before a startup path an event touched), 2 that would have failed the
  sign-off (accept-m2 step 18 on `sc-boot-ok`'s `After=scd.service`; lab
  2.5 when the getty comes between a slow report's header and its rest),
  the late header and a torn line at a trim. B (status and restore) found
  low ones: a covered mount taken as mounted, nested mount points, a
  symlinked mount point, the console's symlink row without "error", the
  row -1 boundary's label, fstab blocking its own undo, a file mount
  point, two titles, and test gaps. All fixed, each with a test; 22 of 22
  fixes undone one at a time fail a test. Full checks passed (the race
  pass once lost `test_the_loop_measures_its_wakes`, the load-bound lab
  test chunk D noted, a chunk H item; the rerun passed). Chunk G is
  done; chunk H is next. `accept-m2` joins the sign-off runs
  (`scd.service` changed).
- **M4 follow-up 3, `GRUB_TOP_LEVEL`, done `af23c2e`** (chunk H). The rescue
  entry boots the kernel `GRUB_TOP_LEVEL` names, as `10_linux` puts it
  first, when it has an initrd; else the newest with one, and a word on
  stderr. `TestGrubScriptTopLevel` (fails without the change). Full
  checks passed.
- **M4 follow-up 5, the units' hardening, done `8c5cc40`** (chunk H). Both
  boot units: `NoNewPrivileges=yes`, `ProtectHome=yes`; `sc-boot-seen`
  also `PrivateNetwork=yes` (`sc-boot-ok` asks systemd over its socket).
  Ubuntu's sysinit units (`systemd-resolved`, `-timesyncd`, `nftables`)
  set up such namespaces this early. `42_smartconfig` takes no
  `SC_GRUB_BOOT`; the tests rewrite its `boot=/boot` line. Checked by
  `systemd-analyze verify` and `TestBootUnits`; that a broken boot still
  gets its seen line with them is for the lab run after chunk H. Full
  checks passed.
- **M4 follow-up 6, the test gaps, done `270c3c5`** (chunk H). `TestBootUnits`
  refuses `sc-boot-seen` ordered after `sysinit.target`/`basic.target`
  and any binding or conflict on `sc-boot-ok`;
  `TestStatusConsoleCapWarnings` pins the 5-file cap with room to spare
  and no undo for warnings. Each of the six mutations (four unit lines,
  the cap, the undo's severity) and the row -1 fallback's fails a test.
  Full checks passed.
- **Lab check 1.8, done `f0bf189`** (chunk H; the final review's A8).
  `facts.sh normal` prints `sc-boot-seen`'s `Before=` (`seen-before`);
  1.8 fails on a target in it but `shutdown.target`, or an unread one.
  This VM's installed unit: `grub-common.service shutdown.target
  sc-boot-ok.service grub-initrd-fallback.service`. Lab tests for each
  case; undoing the check fails one. Full checks and `make lab-test`
  passed.
- **The lab's items (chunk D), done `b092a79`** (chunk H). A read over ssh
  that ran out of time while the host stood still runs once more; a
  mark does not wait out its drain while serial reconnects; `facts.sh`'s
  filtered parts keep the command's status; the wake test takes any late
  wake. Explained, no change: systemd's lines missing on ttyS0 (v255
  turns its console output off once a `Type=idle` unit stops waiting
  while a unit has the console: `emergency.service` and its shell). Not
  reproduced: the signal test's hang (0 of 135 runs beside four CPU
  burners). A test for each change, each failing without it. Full
  checks and `make lab-test` passed (a first run stopped at `gofmt` on
  the test's stubs).
- **The GRUB password recipe in the lab, done `818dace`** (chunk H; the
  chunk E note). `--grub-password` adds checks 6.1-6.5 after boot 5: the
  README's recipe scripted as root (one `--unrestricted` line,
  Ubuntu's), the default boot asks for nothing, the rescue entry from
  the menu asks for the user and the password (serial in UEFI, the VGA
  screen and qcodes in BIOS) and boots with them (`fstab=no`, its shell
  reboots), Ubuntu from the menu asks for nothing and is ok. Lab tests
  for the recipe's judging, the two prompts and the summary tag; full
  checks and `make lab-test` passed. Then `make lab-e2e
  LAB_E2E_ARGS=--grub-password` on `818dace` (clean tree), log
  `~/smartconfig-work/signoff/lab-e2e-20261007T212317Z-818dace.log`,
  run files in `signoff/lab-e2e-818dace/`: **PASS** both modes, UEFI
  27m03s (outcome b), BIOS 26m06s (outcome a), 0 retries, `grubpw=yes`.
  It also ran chunk H's hardened boot units through the broken boot 2
  (seen line and menu as before) and the new check 1.8 (seen's
  `Before=` has no target but `shutdown.target`). The README now says
  the lab runs the recipe.
- **The `cmd/sc` flake, found and fixed `e37758b`** (chunk H; the chunk D
  note). A hunt (`~/smartconfig-work/fu-scratch/h7/hunt.sh`: three
  `make lab-test`, then `go test ./cmd/sc/`, ten times) failed at once,
  because it ran under `nohup`: SIGHUP ignored is inherited, sc keeps an
  ignored hangup (by design), and `TestConsoleStatusOutlivesHangup`,
  `TestWatchSIGHUPRescans` and the lab's signal test (via
  `TestLabPython`) failed every time. The earlier unkept failure fits
  that. `TestMain` un-ignores SIGHUP in the test process, so children
  start with the default; the lab test's child resets it. Under `nohup`
  those tests pass now, and the hunt then ran 10 of 10 clean. Full
  checks passed. Chunk H's items are all in; next, its review.
- **The chunk H review, closed: [reviews/2026-10-07-m4-followups-chunk-h.md](reviews/2026-10-07-m4-followups-chunk-h.md),
  fixes `a1c1228`.** Two reviewers in clones of `100da93`, no high finding
  and no sign-off false pass. A (GRUB script, units, tests): the units'
  comments (the early-namespace precedent was wrong; `PrivateNetwork=`
  keeps file-system sockets), a blocklist test that let ordering and
  sandbox keys through, `.old` kernels. B (the lab): four medium ones in
  the `--grub-password` stage, each a failure in the wrong class (a
  prompt in 6a/6c a [lab] timeout, 6a's verdict not awaited before the
  flag, a retried 6c expecting a menu, 6.4's waits outside `ran_out`),
  and low ones (a dead VGA watch, 1.8's docstring, `facts.sh` dropping
  output, 11 surviving mutations, the README). All fixed with tests;
  28 of 28 fixes undone one at a time fail a test. Full checks and
  `make lab-test` passed. Chunk H is done; next, the sign-off runs:
  `make lab-e2e LAB_E2E_ARGS=--grub-password`, then `accept-m2`,
  `accept-m3`, `accept-m4` and the install as root.
- **The sign-off lab run on `526f14b`: INCONCLUSIVE twice, not yet
  passed** (2026-10-08). `make lab-e2e LAB_E2E_ARGS=--grub-password`,
  logs `~/smartconfig-work/signoff/lab-e2e-20261008T000839Z-526f14b.log`
  and `lab-e2e-20261008T005326Z-526f14b.log`. No [M4] failure. UEFI lost
  its verdict both times to the host (ssh exit 255 during host stalls of
  12-181 s; then a slow-udev retry and no kernel in 600 s; this VM had
  about 0.6-1 GB free, no swap, load 16-25, snapd busy). BIOS failed
  **both times at the same place**: 6.2's `cat
  /proc/sys/kernel/random/boot_id` over ssh, exit 255 after about 31 s,
  right after 6.1 (the recipe and `update-grub`). In `818dace` the same
  step passed; this looks systematic, not load: next, read that run's
  serial and ssh logs (`~/.cache/smartconfig-lab/runs/*bios-526f14b`),
  fix, rerun. Waiting on it: the root steps
  (`~/smartconfig-work/signoff/signoff-fu-526f14b.sh`: accept-m2/m3/m4
  and the install; its WANT is this build) and the reboot. The M5 plan
  draft is in `~/smartconfig-work/fu-scratch/m5/M5_PLAN.draft.md`.
- **The lab's ssh tolerates a silent guest, `1cadd8c`.** Why bios lost 6.2
  twice: right after the recipe's `update-grub`, ssh to the busy guest on
  the loaded host got no answer to 3 keepalives (`ServerAliveInterval=5`,
  15 s) and gave up, exit 255, its message hidden by `LogLevel=ERROR`;
  the path itself is the same as in `818dace` (which passed), so this
  is the environment. `ServerAliveCountMax=12` (60 s; each call keeps its
  own timeout), and `boot_id` (a read) runs once more after ssh's own
  failure. Lab tests for both, each failing without its change. Full
  checks and `make lab-test` passed. Next: the sign-off lab run again.
- **M5 started: the plan, for your read, in
  [M5_PLAN.md](M5_PLAN.md)** (your call, 2026-10-07: M5 starts after
  the follow-ups either way). Its questions take the recommended answers
  until you say otherwise: dpkg-deb, not nfpm (no new dependency);
  `/usr/sbin/sc`; the store kept on purge; the hand install's known
  copies moved aside; the package named `smartconfig`.
- **The follow-ups signed off** (2026-10-08): the lab (`643cec3`, both
  modes, `--grub-password`), `accept-m2/m3/m4` as root and the install
  (`d686341`, the same `sc`); details in "Now". The root steps ran from
  this session with your OK; auto mode allowed them this time.
- **M5 step 1, `sc version`, done `50e1128`.** `sc version` prints the
  package version, the commit (Go's own stamp, `-dirty` for a changed
  tree) and Go's version. `scripts/version.sh`: `0.N.0` at the tag `mN`,
  else `0.N.99+git<commit time>.<sha7>`, from the commit alone (the
  lab's P.2 builds again and compares); `make build` passes it with
  `-X main.version`. `TestVersion`, `TestVersionScript` (a git repo of
  its own: no tag, at `m4`, after it). Full checks passed.
- **M5 steps 2 and 3, `/usr/sbin/sc` and `make deb`, done `9c25edd` and
  `7f70233`.** The units, the rescue drop-in, the README, the lab and
  `accept-m4` name `/usr/sbin/sc` (Q2's recommended answer). `make deb`
  builds `dist/smartconfig_<version>_amd64.deb` with `dpkg-deb
  --root-owner-group` (Q1: no new tool): `sc` in `/usr/sbin`, the units
  and drop-ins in `/usr/lib/systemd/system`, `42_smartconfig` a conffile,
  docs, control and md5sums; reproducible (two builds of a commit match).
  `TestBuildDeb`. Full checks, `make lab-test` and `make deb` passed. The
  hand install on this VM is unchanged until the package replaces it.
- **M5 steps 4 and 7, the maintainer scripts, done `e710ce2`.** `postinst`,
  `prerm`, `postrm` as `dh_installsystemd` writes them (enable, mask,
  purge), scd restarted on every configure (start would leave a hand
  install's old scd running), `update-grub` on install and remove, the
  flag unset on remove, the store kept on purge and said (Q3). `preinst`
  on a first install moves the README's hand install aside as
  `NAME.dpkg-old` (Q4), disabling its units first. Tests: each script's
  calls on install, upgrade, a unit the owner disabled, a failing
  `update-grub`, remove and purge; the takeover with a foreign unit left
  alone. Full checks passed (twice: the restart came from rereading the
  takeover, after the first run).
- **M5 step 5, CI builds the package, done `922e5cc`.** CI fetches the
  tags, runs `make deb`, prints its control and contents, and keeps it as
  the `deb` artifact (2.7 MB; the upload action pinned by commit, as the
  others). The plan gains Q6: the license its copyright file names.
- **M5 step 6, the lab's `--deb`, done `7c4e466`.** The lab installs the
  package of the tree in its clean guest (`dpkg -i`), holds 0.4 to the
  package's own files, runs the M4 scenario on it, then D.1 (a later
  build over it: scd restarted, store and boots kept), D.2 (`dpkg -r`:
  sc gone, no rescue entry, flag unset, store kept) and D.3 (`dpkg -P`:
  `42_smartconfig` gone, store kept and said). `42_smartconfig` now adds
  nothing without `sc` (a removed package leaves it, a conffile).
  Tests: `install.sh`'s deb mode, D.1-D.3 against canned answers (each
  failure), 0.4's package variant, the tags; the GRUB script without
  `sc`. Full checks and `make lab-test` (350) passed. Next: `make
  lab-e2e LAB_E2E_ARGS=--deb`, both modes.
- **The lab's `--deb` run on `1c5850f`: UEFI PASS, BIOS INCONCLUSIVE; a
  lab fix, `7bbaa82`** (2026-10-08). `make lab-e2e LAB_E2E_ARGS=--deb`,
  log `~/smartconfig-work/signoff/lab-e2e-20261008T050330Z-1c5850f-deb.log`,
  run files in `~/smartconfig-work/signoff/lab-e2e-1c5850f/`. UEFI passed
  everything, `deb=yes` (24m06s): 0.4 to 0.7 on the package's own files,
  the M4 scenario on it, D.1 (the `+lab1` build over it, scd restarted),
  D.2 (`dpkg -r`) and D.3 (`dpkg -P`). BIOS lost its verdict at 1.1, a
  [lab] error: the reboot gave its two guest RESETs 13 ms apart, but the
  host stood still 2.5 s while QMP's reader marked the serial log for the
  second, past the 2 s wait, and it came as a reset of its own. Fixed: a
  QMP round trip after the wait. Tests for it; full checks and `make
  lab-test` (353) passed. Found while reading for M5 step 8: the plan's
  step 7 also asks for the takeover of a hand install in the lab, which
  only `TestDebPreinstHandInstall` covers. Next: that, as D.4.
- **M5 step 7b, the takeover in the lab (D.4), done `4df3912`.** After
  the purge, the lab puts in the README's hand install up to M4 from the
  `m4` tag's own files (the package's `sc` in `/usr/local/sbin`, scd
  running from it), then `dpkg -i` of the package: each of the 7 files
  must be `NAME.dpkg-old`, not executable, and named; scd restarted from
  `/usr/sbin/sc`; the units from `/usr/lib`, enabled; the drop-ins from
  `/usr/lib` only; one rescue entry; `sc` in root's PATH `/usr/sbin/sc`.
  A hand install that does not come up is a [lab] error. `--deb` now
  needs the `m4` tag in the clone. Tests for each check (each undone
  fails one), `stage_hand`, `stage_debs`. Full checks and `make lab-test`
  (356) passed. Next: step 8, the README.
- **M5 step 8, the README, done `d222530`.** README "Install (M5)": `make
  deb`, `apt install`, `sc version`; the first verdict at the next boot,
  a failed `update-grub`, an upgrade, the takeover of a hand install,
  remove and purge (the store kept). The hand-install and removal blocks
  of the watcher and the rescue path point to it; the Layout lists name
  the package's scripts. Full checks passed. Next: the M5 review (two
  reviewers), then the sign-off.
- **The lab's `--deb` run on `82e4168`: PASS, both modes** (2026-10-08).
  `make lab-e2e LAB_E2E_ARGS=--deb`, log
  `~/smartconfig-work/signoff/lab-e2e-20261008T062524Z-82e4168-deb.log`,
  run files in `~/smartconfig-work/signoff/lab-e2e-82e4168/`. UEFI 27m01s,
  BIOS 32m59s, no retries, `dirty=no`, `deb=yes`: the M4 scenario on the
  package, D.1-D.3, and D.4 for the first time (all 7 hand files aside,
  scd from `/usr/sbin/sc`, one rescue entry). BIOS chained its five double
  RESETs in time; the new QMP round trip was not needed this run. Next:
  the M5 review.
- **The M5 review is closed** (2026-10-08):
  [reviews/2026-10-08-m5.md](reviews/2026-10-08-m5.md). Two reviewers in
  clones of `82e4168`: A on the package (with the real dpkg on a fake
  root), B on the lab's `--deb` mode. Two highs, both fixed: a remove and
  install again lost the rescue entry (preinst took the package's own
  `42_smartconfig` for a hand install), and the lab never showed
  postinst's `update-grub` (install.sh ran its own). The fixes:
  - the takeover on a first install only, with `abort-install` (`5e9f1e3`);
  - the version's commit count (`8284709`);
  - Installed-Size (`9ab3586`);
  - [M5] FAILs counted as FAILs (`37207e9`);
  - the lab's D.x hold the store, the tree and postinst's `update-grub`, plus D.5,
    a remove and install again (`99d91ba`);
  - `accept-m4` step 7 (`8cd9c8d`);
  - the docs (`84f9959`).

  Not code fixes: A6, `DPKG_ROOT`, is plan C6; A11, the name clash with
  Ubuntu's `sc` spreadsheet, is plan question 7, for you. Full checks and
  `make lab-test` (364) passed; every mutation the reviewers saw survive
  now fails a test. Next: the sign-off, `make lab-e2e LAB_E2E_ARGS=--deb`
  on the fixed tree, then the install on this VM.
- **M5 sign-off, the lab: PASS on `4b34d12`, both modes** (2026-10-08).
  `make lab-e2e LAB_E2E_ARGS=--deb`, log
  `~/smartconfig-work/signoff/lab-e2e-20261008T084346Z-4b34d12-deb.log`,
  run files in `~/smartconfig-work/signoff/lab-e2e-4b34d12/`. UEFI
  29m36s, BIOS 30m04s, no retries, `dirty=no`, `deb=yes`: the M4
  scenario on the package (0.5 now holds postinst's own `update-grub`),
  D.1-D.5. `make deb` here gives the lab's package byte for byte
  (`781246c8c6b6`).
- **M5 sign-off, this VM: installed, two problems found** (2026-10-08,
  as root, your OK of 2026-10-07). Script
  `~/smartconfig-work/signoff/signoff-m5-4b34d12.sh`, log
  `signoff-m5-20261008T094446Z-4b34d12.log`. `apt-get install` of the
  package over the follow-ups' hand install: the takeover is right
  (all 7 files `.dpkg-old`, not executable; the units from `/usr/lib`,
  enabled; the drop-ins from `/usr/lib`; one rescue entry; `dpkg
  --verify` clean; rows kept; no new failed unit; backups in
  `/var/backups/smartconfig`: `sc-d686341`, `manifest-pre-m5.txt`,
  `sha256-pre-m5.txt`, `failed-pre-m5.txt`). It stopped on:
  1. scd not restarted: this VM's `/usr/sbin/policy-rc.d` answers 101 to
     everything (`deb-systemd-invoke` says so), so the hand scd ran on
     its moved-aside `sc`. Restarted by hand (`systemctl restart scd`):
     now `/usr/sbin/sc`, `Type=notify`, baseline in 589 ms. The lab's
     image has no policy-rc.d.
  2. `sudo sc status` exits 2 after the takeover: it lists the hand
     install's `/etc/systemd/system` units and drop-ins as "error:
     deleted" (the package's own units under `/usr/lib` stand in for
     them) and suggests `sc restore` of a drop-in, which would undo the
     takeover. Until the next healthy boot only, but wrong advice.

  Not run yet: the remove and the install again (they wait on the
  policy-rc.d, under "Still waiting for you"). Next: fixes for both (a
  postinst that says when scd still runs another `sc`; `sc status` not
  calling a deleted `/etc` override with a unit or drop-in of the same
  name under `/usr/lib` an error), the lab holding `sc status` after the
  takeover, then the rest of the sign-off.
- **The sign-off's two problems, fixed: `8bd34c3`, `d81e2d5`** (docs
  `a47df47`; plan C7, C8). postinst says when scd was not restarted (its
  MainPID the same, or none while enabled) and prerm when scd still runs
  after the stop, each with the command; policy-rc.d is still honoured.
  `sc status` does not call a deleted unit or drop-in of
  `/etc/systemd/system` an error when one of the same name in a later
  unit directory stands in (`deleted; /usr/lib's in use`); a mask is
  none. Tests for each, each undone fails one; on this VM's store the
  fixed `sc status` exits 0 (as root, read only). Full checks passed. The
  lab's guest has no policy-rc.d, and its hand install is not there at a
  healthy boot, so neither shows in the lab: this VM is where they are
  checked. Next: the lab's `--deb` run on this tree, then this VM: an
  upgrade to it (postinst's note under the policy-rc.d), with the remove
  and install again still waiting on the policy-rc.d.
- **The reboot check: PASS** (2026-10-09, read only, as root; dump
  `~/smartconfig-work/signoff/post-m5-reboot-20261009T170300Z.txt`). The
  first boots with the M5 package (`4b34d12`) and the follow-ups' units.
  This VM went down twice without a shutdown: its journal stops at
  2026-10-08 10:57 UTC (that killed the lab's BIOS run on `8f91158` at
  21m29s, no verdict; UEFI had passed) and again 2026-10-09 06:50 UTC,
  about a minute into the next boot. Both boots since then, `b9b41a6b`
  and `8d0112f3`: verdict ok (`failed-units=0`), the flag clear,
  `sc-boot-seen` and `sc-boot-ok` done (`ProtectHome=yes`,
  `NoNewPrivileges=yes`), scd active from `/usr/sbin/sc`
  (`Type=notify`, baseline 2.0 s), `sudo sc status` exit 0, no failed
  units, as before M5. Startup 13.7 s; sc is not on the critical chain.
  `sc boot seen` ran twice in `b9b41a6b`, harmless (as in S3). Next: the
  BIOS rerun of the lab's `--deb` run on `8f91158`, then the upgrade on
  this VM.
- **M5 sign-off, the lab: PASS on `8f91158`, both modes** (2026-10-09).
  `make lab-e2e LAB_E2E_ARGS=--deb`, one `sc` build (`4fa140edc6fb`),
  `dirty=no`, `deb=yes`, boot 5, D.1-D.5 PASS. UEFI 30m00s, no retries
  (2026-10-08, log `lab-e2e-20261008T100457Z-8f91158-deb.log`); its BIOS
  run died with this VM at 21m29s, so BIOS ran again alone on the same
  commit (checked out detached): PASS, 22m19s, 1 lab retry (a 2.0 s gap
  between VGA polls before boot 3's menu), boot 2 outcome b (log
  `lab-e2e-20261009T171037Z-8f91158-deb-bios.log`). Run files in
  `~/smartconfig-work/signoff/lab-e2e-8f91158/`. `make deb` here gives
  the lab's package byte for byte (`c8d176d1c042`).
- **M5 sign-off, this VM: the upgrade to `8f91158`, all checks pass**
  (2026-10-09, as root; script
  `~/smartconfig-work/signoff/signoff-m5-upgrade-8f91158.sh`, log
  `signoff-m5-upgrade-20261009T173440Z-8f91158.log`). `apt-get install`
  of that package over `4b34d12`'s. With this VM's policy-rc.d, postinst
  now says so: "smartconfig: scd was not restarted (does
  /usr/sbin/policy-rc.d forbid it?): sudo systemctl restart scd", and scd
  kept its old pid until that restart (now `/usr/sbin/sc`,
  `Type=notify`). 22 checks ok, among them `dpkg --verify` clean, the
  units and drop-ins from `/usr/lib`, `systemd-analyze verify`,
  `grub-script-check`, one rescue entry, no flag, rows kept (1586),
  `sc status` exit 0 (the takeover's deleted `/etc` units are no error
  now), no new failed unit. From `4b34d12` to `8f91158` only `sc status`
  and the maintainer scripts changed, no boot unit or boot path, so the
  reboot check above stands for this build. Left of M5's sign-off: the
  remove and the install again on this VM, which wait on your
  policy-rc.d answer; then the tag `m5`.
- **PROJECT_LOG and MILESTONES brought up to M5** (2026-10-09, docs
  only). PROJECT_LOG's dev VM table had the M3 hand install: it now has
  the package (`8f91158`, `dpkg --verify` clean), scd from
  `/usr/lib/systemd/system` running `/usr/sbin/sc`, the rescue path from
  the package, the policy-rc.d, and the builds kept in
  `/var/backups/smartconfig` (`sc-d686341`, `sc-59203a3`, `sc-2c58f8b`
  new in the list); its recovery steps start from `/usr/sbin/sc`.
  Checked read only on this VM: `/etc/fstab` and `/etc/hosts` still the
  originals, `sudo sc status` exit 0, no failed unit. MILESTONES says
  where M5 stands. Still waiting: your policy-rc.d answer, for the
  remove and install again.
- **M5 sign-off, this VM: the remove and the install again, all checks
  pass** (2026-10-09, as root, after your answer: policy-rc.d moved
  aside to `/var/backups/smartconfig/policy-rc.d.image`; script
  `~/smartconfig-work/signoff/signoff-m5-reinstall-8f91158.sh`, log
  `signoff-m5-reinstall-20261009T180716Z-8f91158.log`). The package of
  `8f91158` (`c8d176d1c042`), the one the lab passed. `apt-get remove`:
  prerm stopped scd itself (0.5 s, no note), dpkg `rc`, `/usr/sbin/sc`,
  the units and the drop-ins gone, the three units masked, no rescue
  entry, no flag, `grub-script-check` ok, the store, the conffile and the
  hand install's seven `NAME.dpkg-old` kept, no failed unit: 25 checks
  ok. `apt-get install` again: no takeover (not a first install),
  postinst restarted scd itself (no note), `dpkg --verify` clean,
  `42_smartconfig` the package's, then the 17 installed checks, `sc
  status` exit 0 among them: 22 ok. scd's startup rescan found the one
  file changed while it was stopped (`/boot/grub/grub.cfg`, postrm's
  `update-grub`, row `0677f5`), and it recorded postinst's `update-grub`
  as it ran (`207478`); rows 1586 to 1588. Against the manifest from
  before M5 only the takeover, the `wants/` links now to `/usr/lib`, the
  package's `42_smartconfig` and churn of cups and snap; no mask is
  left. The remove took 2m26s: four `daemon-reload`s of 4-6.5 s and
  about 1m45s of `update-grub` on a busy VM (load 4.9; motd-news,
  packagekit, apt-daily started meanwhile; no gap over 22 s in the
  journal). With this, plan step 9 is done: the lab in both modes, the
  install over the hand install, the reboot, an upgrade, the remove and
  the install again. Next: the tag `m5` on `8f91158`.
- **M5 is done: tag `m5`** (2026-10-09, annotated, on `8f91158`, the
  commit the lab passed; pushed). Checked first in a clone at the tag:
  `make deb VERSION=0.4.99+git95.20261008095800.8f91158` gives the tested
  package byte for byte (`c8d176d1c042`, `sc` `4fa140edc6fb`), and `make
  deb` there gives 0.5.0 (`0087c1219e54`, twice), whose files, modes and
  owners are the same; only `control`'s Version, the changelog's first
  line, `sc`'s version string (the same size) and so `md5sums` differ.
  Found on the way: a build in a `git worktree` stamps no vcs info into
  `sc` (`go version -m`: `(devel)`, no `vcs.revision`, even with
  `-buildvcs=true`), so it is not the clone's bytes; the lab and `make
  deb` here run in the checkout, where it is stamped. Then this VM, as
  root (script `~/smartconfig-work/signoff/signoff-m5-release-0.5.0.sh`,
  log `signoff-m5-release-20261009T182604Z-0.5.0.log`): `apt-get install`
  of 0.5.0 over the tested build, postinst restarted scd itself (no
  policy-rc.d now), `sc version` `0.5.0 (8f91158122ad, go1.26.8)`, `dpkg
  --verify` clean and the 17 installed checks ok, `sc status` exit 0
  among them, rows kept (1588). MILESTONES and PROJECT_LOG say M5 is
  done. Next: the cleanup, then M6 (its plan, for your read).
- **The M5 cleanup** (2026-10-09). The worktrees
  `~/smartconfig-work/fu-scratch/wt-m5` and `wt-revg` are removed:
  `wt-m5`'s drafts (`3f4c8fb` and the wip commits before it; main has the
  steps as they landed) stay reachable as the local ref
  `refs/archive/wt-m5`, not pushed; `wt-revg` was at `0fcabd1` (in main),
  and its four untracked probe tests from the chunk G review are copied
  to `fu-scratch/revg-probes/`. `dist/` keeps three builds: `4b34d12`'s
  (the first install here), `8f91158`'s (the one the lab passed) and
  0.5.0 (the tag); the eight older builds are gone (each is rebuilt
  from its commit, in a clone).
- **The review of the whole plan, and the docs fixed** (2026-10-09).
  - **Your asks:** "check the whole project plan and the errors", then
    "fix all whatever are wrong".
  - **How it was checked:** three read-only agents (the docs, the open
    work, the M6 draft and M7). Each claim was checked before it was
    used, and two were dropped. The write-up is
    `~/smartconfig-work/project-review-2026-10-09.md`.
  - **README:**
    - M5 is done.
    - It said "other secrets are kept as fingerprints only", but
      `/etc/shadow` and the network files with Wi-Fi keys are stored with
      their content.
  - **MILESTONES:**
    - the soak lines;
    - the reason for the Go pin;
    - the `sc log` escaping limit, fixed in `c56fe24`;
    - `/usr/local`;
    - new sections: "M5 notes", and "Open, with no milestone yet", the
      work the M3 plan's "later" never gave a home.
  - **docs/README:** what comes next, the four plans, and the visuals'
    dates.
  - **PROJECT_LOG:**
    - the permission mode is `auto`;
    - the store is 0600;
    - 1,587 rows (`sc log`, the header not counted).
  - **The M5 plan's status:** done, and not approved.
  - **NEXT_STEPS:** marked as M1's roadmap for M2, with four lines
    corrected.
  - **JOURNEY:** M3 to M5 in brief, and where we are.
  - **This "Now":** the earlier "Now" blocks moved under "Earlier 'Now'
    notes", and the waiting list brought up to date.
  - **The four visuals:**
    - a dated status note at the top of each;
    - the system map's "nfpm";
    - the films' "not built yet".
  - **The lab's README and CLAUDE.md:** the lab's unit tests do run in
    CI, through `TestLabPython`.
  - **Comments:** the Makefile's version format, and `restore.go`'s note
    on the dirfd restore.
  - **Not changed:** the published claude.ai copies of the visuals.
  - **Next:**
    - sshd's apply text for socket-activated ssh (a small product fix);
    - the M6 draft's revision, outside the repo.
- **sshd's apply text names ssh.socket** (2026-10-09, your OK, "go
  ahead with the sshd fix").
  - **The problem:** on Ubuntu 24.04 ssh is socket-activated.
    `sshd-socket-generator` writes sshd_config's `Port` and
    `ListenAddress` into `ssh.socket` at `daemon-reload`. So a new port or
    address needs `systemctl daemon-reload`, then
    `systemctl restart ssh.socket` (openssh-server's README.Debian).
    `default.graph` said only `systemctl restart ssh`.
  - **The fix:** the text now names both. A new test,
    `TestDefaultGraphSSHApply`, failed on the old text first.
  - **Checks:** fmt, vet and `go test ./...` clean; the build is static.
  - **Not yet on this VM:** it runs 0.5.0, which has the old text. The
    next package carries the new one.
- **The M5 follow-up round, planned** (2026-10-09). You asked "do the M5
  follow-up round", and picked:
  - **retention:** a manual `sc prune`;
  - **restore:** it checks and asks;
  - **secrets:** hidden when shown;
  - **apt:** its changes are tagged.

  The plan is in MILESTONES, "M5 follow-ups (the round of 2026-10-09)":
  nine steps in chunks I to L.

  Fixed on the way: the installer's network file is
  `/etc/cloud/cloud.cfg.d/90-installer-network.cfg` (recorded with its
  content, tier 4). MILESTONES' open list named it under
  `/etc/netplan/`.
- **M5 follow-up 1, `sc status` and the free-space floor** (2026-10-09,
  chunk I).
  - **What it does:** under scd's 256 MiB floor, `sc status` adds two
    lines: `Store: only N MiB free under <home> (scd's floor: 256 MiB);`
    and that scd holds back changes that need new content until there is
    room.
  - **Where it doesn't:** not on the rescue console, and the exit status
    is the same.
  - **One number:** the floor is now `watch.DefaultFloorBytes`, used by
    scd and by `sc status`.
  - **Tests:** `TestStatusStoreUnderFloor`: under, at the floor, statfs
    failing, the console. Four mutations (no call, `>=` to `>`, no
    console guard, the wrong directory) each failed it.
  - **Checks:** fmt, vet and `go test ./...` clean.
  - **README:** says so.
  - **Next:** step 2, `sc prune`.
- **M5 follow-up 2, `sc prune`** (2026-10-09, chunk I).
  - **What it deletes:** the automatic rows recorded before the cutoff
    (`--older-than`, 90 days by default), then the stored versions no row
    uses that are over an hour old.
  - **What it keeps:**
    - each file's newest row;
    - each file's version at every boot in the boots file (what
      `sc status` compares with);
    - every manual, edit, restore and pre-restore row.
  - **How it runs:** it says what would go and asks; end of input or any
    other answer deletes nothing, and `--yes` does not ask. If the boots
    file cannot be read, nothing is pruned.
  - **Safety:**
    - the rows commit first, and the blobs go after, under the write lock;
    - `Record` and `commitWrite` (restore, sc edit) put their blob again
      under the lock;
    - the hour's grace covers older writers;
    - no `VACUUM`, because it would renumber the rowids.
  - **Commits:** `store` and `sc prune`, each with its tests.
  - **Tests:**
    - prune in the gap of a `Record` and of a `Restore`;
    - sc-m1 on a pruned store (`make m1-compat`);
    - 9 store mutations and 6 CLI mutations, each failed a test (one
      survivor first: a test was strengthened).
  - **A bug caught on the way:** `99999999999999h` overflowed into range,
    and is refused now.
  - **Checks:** fmt, vet, `go test ./...` and `make race` clean.
  - **On a copy of this VM's store:**
    - 90 days: nothing to prune;
    - 1 h: 27 rows and 11 versions, deleted;
    - `sc status` was still right after it.
  - **Next:** the chunk I review (one reviewer), then chunk J.
- **Chunk I reviewed and fixed** (2026-10-09).
  - **The review:** one reviewer in its own clone of `cef26b5`, 11
    findings, two high:
    - I1: prune went by when a version was recorded, so the undo of a
      change made an hour ago could go;
    - I2: it deleted the rows `sc status` and the rescue report compare
      with when no boot line kept them.
  - **Proof:** 7 of the reviewer's tests failed on `cef26b5`. On the fixes
    6 pass. The 7th replays a writer of an earlier release; `sc prune`
    now refuses while scd runs one.
  - **The fixes,** `9d43980`:
    - a version goes only once a newer row replaced it before the cutoff;
    - each path's first row is kept;
    - no prune until a healthy boot with a row is recorded;
    - an explicit `sc snapshot` is a manual row;
    - no prune while scd runs a replaced `sc`;
    - the plan is read with no lock, rows deleted in batches of 1000,
      blobs in locked batches of 500 (600k rows: a writer waited
      156 ms, was SQLITE_BUSY);
    - a signal at the prompt ends sc, and Prune stops between batches;
    - unremovable blobs are skipped and counted;
    - 80-column lines;
    - temp leftovers reclaimed.
  - **The reviewer's I3 fix, narrowed:** applied to every manual
    observation, it gave `sc edit` a duplicate "before" row, against M3's
    rule (`TestReplaceWhileWatching`).
  - **Mutations:** 18 run, 17 killed; the survivor is equivalent.
  - **Checks:** fmt, vet, `go test ./...`, `make race` and
    `make m1-compat` clean.
  - **Write-up:** `docs/reviews/2026-10-09-m5-followups-chunk-i.md`.
  - **Next:** chunk J, step 3, the restore check.
- **M5 follow-up 3, the restore check** (2026-10-09, chunk J, `a4571cb`).
  - **What it does:** before `sc restore` writes a file with a checker,
    it checks the version against the file as it is now, as `sc edit`
    does.
  - **When it asks:** if the version adds a blocker or an error, it lists
    them and asks. End of input or any answer but y means nothing is
    written, exit 2; `--force` skips the check.
  - **When it doesn't:** a version that adds nothing (the rescue report's
    healthy one) restores as before, with the same one line. A check that
    cannot run only notes it on stderr. On a read-only root, only sc's
    own rules run.
  - **Signals:** `mutating` is set only for the write.
  - **Not checked:** links, deletions and digest rows.
  - **Tests:** `restorecheck_test.go`:
    - ask, refuse, y, `--force`, the healthy version;
    - a path with no checker;
    - an absent file;
    - an error-only version;
    - a blocker the file has already.
  - **Mutations:** 7 run, 6 killed; the survivor (the no-checker
    shortcut) is equivalent.
  - **Lab and acceptance:** `lab/e2e.py`'s read-only refusal check and
    the acceptance scripts' restores are unaffected: their versions add
    nothing, or have no checker.
  - **Checks:** fmt, vet and `go test ./...` clean.
  - **Next:** step 4, `/etc/default/grub.d/*.cfg`.
- **M5 follow-up 4, `grub.d` checked** (2026-10-09, chunk J, `dc6c3da`).
  - **Why:** update-grub sources `/etc/default/grub.d/*.cfg` after
    `/etc/default/grub`, and the cloud image keeps its GRUB settings
    there. sc checked only `/etc/default/grub` (the M6 pilot's G08).
  - **The fix:** the graph's shsyntax line now has both, so `sh -n` and
    sc's own rules run on each.
  - **Tests:** `TestShSyntaxGrubD` (an unclosed quote, spaces around `=`;
    names update-grub does not source are not checked), and
    `TestDefaultGraph` with a `grub.d` sample. Both failed before the
    fix.
  - **Checks:** fmt, vet and `go test ./...` clean.
  - **Next:** step 5, `sc help <unknown>`.
- **M5 follow-up 5, `sc help <unknown>`** (2026-10-09, chunk J, `943207e`).
  - **What changed:** sc has its own help command. An unknown topic, or
    words left over after one, is an error: one line and exit 1, as an
    unknown command is. Cobra's version printed the usage and exited 0.
  - **Tests:** `TestHelpUnknown`: help of a command, `--help`, and
    `help help` still exit 0. Both mutations (no leftover check, cobra's
    help back) failed it.
  - **Checks:** fmt, vet and `go test ./...` clean.
  - **Next:** the scd mode-only check, taken in from the M6 session's
    finding, then the chunk J review.
- **M5 follow-up 5a, scd's mode-only check** (2026-10-09, chunk J, `2584d47`).
  - **Where it came from:** the M6 session found it (`m6/M6-RESUME.md`).
  - **The bug:** with no check of the version before in memory, scd
    checked that version with the file's mode on disk now, which is the
    new mode. So a mode-only change of a sudoers file (a drop-in made
    world-writable, which sudo ignores) added nothing and was not
    reported.
  - **The fix:** `check.CheckVersion` takes a row's mode and owner, and
    `sudoers-mode` judges those.
  - **Tests:**
    - `TestCheckModeOnlyChange` (scd: chmod 0666 after the start gives
      the error line) failed before the fix;
    - `TestCheckVersionMode`;
    - 3 mutations, each failed a test.
  - **Checks:** fmt, vet, `go test ./...` and `make race` clean.
  - **Next:** the chunk J review.
- **The restore check, by the mode it writes** (2026-10-09, chunk J,
  `8b98817`).
  - **The gap:** `sc restore`'s check judged the version by the file's
    mode on disk now, but a restore writes the row's mode and owner. A
    world-writable sudoers drop-in put back over a 0440 one gave no
    question.
  - **The fix:** the version is checked with `check.CheckVersion` and
    its row's mode and owner.
  - **Tests:** `TestRestoreChecksMode` failed before the fix.
  - **Checks:** fmt, vet and `go test ./...` clean.
  - **Next:** the chunk J review (steps 3, 4, 5, 5a and this).
- **The crash after `f48e3c0`, and the repo's repair** (2026-10-11).
  - **What happened:** this VM went down without a shutdown at about
    22:05 UTC on 2026-10-09, minutes after `f48e3c0` was pushed, and
    again before the boot of 2026-10-11 20:51 UTC (`last -x`: crash).
  - **What it broke:** the 10 loose objects written last were empty,
    HEAD's commit among them, so every git command failed. `FETCH_HEAD`
    was empty, and the reflogs and this file's last entry ended in NULs.
  - **Nothing was lost:** `main` was `origin/main`, and the working tree
    matched a fresh clone except for this file's NUL tail.
  - **The repair:** the empty objects were moved aside and `git fetch`
    brought them back. This file was checked out again, and the NULs
    were stripped from the reflogs. `git fsck` is clean. The `.git`
    from before is in `~/smartconfig-work/fu-scratch/crash-20261009/`.
  - **The M6 clone** (`~/smartconfig-work/m6/smartconfig`) was not
    hit: `git fsck` is clean and its two commits are there.
  - **Next:** the chunk J review.
- **The chunk J review** (2026-10-12).
  - **The first run** died in a crash of this VM before it reported. Its
    work is in `~/smartconfig-work/review-m5fu-j/run1-crashed/`.
  - **The second run** reported J1-J13
    (`~/smartconfig-work/review-m5fu-j/findings.md`), none high. Each
    finding was read in the code, and its 14 failing review tests failed
    again here.
    - Medium: J1, the undo a rescue report prints can ask, and exits 2
      without a terminal; J2, `sc status` and `sc check <id>` judge a
      version without its mode; J3, `NAME=$NAME word` and `NAME+=` pass
      the grub.d check.
    - Low: J4-J10. Cleanup: J11-J13.
  - **Your picks** (2026-10-12, all on the recommended answer):
    - J1: sc restore never asks for the version a rescue report names,
      the path's version at the last healthy boot.
    - J6: sc restore and sc prune ask only when stdin and stdout are
      terminals; else they refuse, name `--force`, and exit 2.
    - J7: a removal that `sc status` would call "error: deleted" asks,
      unless `--force`.
  - **Next:** the fixes, one step at a time, then the write-up.
- **Restore's refusals before its check** (2026-10-12, the chunk J
  review's J5, J4 and J11).
  - **J5:** sc restore checked the version and asked before Restore's
    own refusals ran. A read-only store, a fingerprint-only path or a
    directory that became a symlink was asked about, and a yes was then
    refused; the symlink's refusal read differently with `--force`.
    `store.RestoreRefusal` now runs those refusals first, in Restore's
    order (Restore runs the same code).
  - **J4:** a check cut short (a validator out of time) restored without
    a word. Its notes now go to stderr, one line each.
  - **J11:** whether a path is checked is now known before a scratch
    directory is made, so a file no checker reads needs none.
  - **Tests:** `TestRestoreRefusalsFirst`, `TestRestoreNotFullyChecked`
    and `TestRestoreNoCheckerNoScratch` each failed before the fix.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix1.log`).
  - **Next:** J6, the question only at a terminal.
- **Questions only at a terminal** (2026-10-12, the chunk J review's J6,
  your pick).
  - **The gap:** sc restore's question read whatever stdin was and wrote
    to stdout. `sc restore X > file` waited with its prompt in the file,
    and in a `while read id; do sc restore $id; done < list` loop it took
    the next line for its answer. sc prune's question did the same.
  - **The fix:** both ask only when stdin and stdout are terminals
    (`TCGETS`). Without one they read nothing, write nothing, name the
    flag that does not ask (`--force`, `--yes`) on stderr, and exit 2.
    `--help` and the README say so.
  - **Tests:** `TestRestoreNoTerminal` and `TestPruneNoTerminal` failed
    before the fix; `TestIsTerminal` (a buffer, a pipe and /dev/null are
    not terminals, a pseudo-terminal is).
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix2.log`).
  - **Next:** J1 and J7, what sc restore asks about.
- **What sc restore asks about** (2026-10-12, the chunk J review's J1
  and J7, your picks).
  - **J1:** the undo a rescue report prints, `sc restore GOOD`, asked
    when GOOD had an error the file now lacked, or when the file was now
    missing or a link (all of GOOD's problems counted as added); without
    a terminal it then exited 2. The README said it asks nothing.
    - **The fix:** the version sc status's undo names, the path's row at
      the last healthy boot whose row is known, booted healthy: sc
      restore writes it with no check and no question. Both find it with
      `healthyLine`, which status's boundary code became. Any other
      version is checked as before.
    - **The comment** that said a link at the path is refused by Restore
      was wrong (Restore replaces it); it now says what happens.
  - **J7:** restoring a "did not exist" or deleted row of a checked file
    removed it with no question, and sc status then called the path
    "error: deleted".
    - **The fix:** a removal that sc status would call an error asks, as
      a version that adds an error does: a file a checker reads, but not
      a flag file, ld.so.preload, or a unit a later unit directory
      stands in for. `--force` does not ask.
    - **Scripts:** `accept-m2.sh`'s removals are of `/etc/sc-accept.d/`
      files, which no checker reads, and every lab restore is of the
      rescue version.
  - **Tests:** `TestRestoreRescueUndoNotAsked` and
    `TestRestoreRemovalAsks` failed before the fix.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix3.log`).
  - **Next:** J2, sc status and sc check judge a version by its row's
    mode.
- **sc status and sc check, by the row's mode** (2026-10-12, the chunk J
  review's J2).
  - **The gap:** follow-up 5a and `8b98817` taught scd and sc restore to
    judge a version by its row's mode and owner, but not sc status or
    `sc check <id>`. A sudoers drop-in made world-writable, which sudo
    then ignores, was "no problem found" in the rescue report (no undo,
    exit 0), and `sc check` of that row exited 0, while scd logged an
    error and sc restore asked.
  - **The fix:** `statusProblem` checks the row and the version it is
    compared with by their own rows' mode and owner (`CheckVersion`),
    and so does `sc check <id>` for a file row. `sc check --as` still
    judges no mode: its file is not installed with its own.
  - **Tests:** `TestStatusAndCheckJudgeRowMode` failed before the fix.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix4.log`).
  - **Next:** J8, scd's check of the version after a change.
- **scd's check after a change, by the row's mode** (2026-10-12, the
  chunk J review's J8).
  - **The gap:** follow-up 5a judged the version before a change by its
    row's mode, but the version after was still checked with the mode on
    disk when the checker got to it, and that result was remembered by
    content alone. A chmod between a content row (0440) and its check
    put the error line on the content row, and the chmod's own row said
    nothing.
  - **The fix:** the version after is checked with `CheckVersion` and its
    row's mode and owner, and the checker remembers a result by content,
    mode and owner.
  - **Tests:** `TestCheckAfterByRowMode` failed before the fix.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix5.log`).
  - **Next:** J3 and J9, the grub rules.
- **The grub rules** (2026-10-12, the chunk J review's J3 and J9).
  - **J3:** the two ways a grub.d drop-in appends wrongly passed the
    check: `GRUB_CMDLINE_LINUX_DEFAULT=$GRUB_CMDLINE_LINUX_DEFAULT
    nomodeset` (a value with `$` was never judged) and
    `GRUB_CMDLINE_LINUX_DEFAULT+=" nomodeset"` (bash's, not sh's). dash
    runs `nomodeset`, or the whole `+=` word, as a command, and
    update-grub stops. Both are now blockers; a value of plain
    characters, `$NAME` and `${NAME}` is judged.
  - **J9a:** `GRUB_TIMEOUT=0 GRUB_TIMEOUT_STYLE=hidden` sets both, but was
    a blocker. Assignments in a row are now fine; a word after them that
    is not one is still a blocker.
  - **J9b:** a name with a leading dot (`grub.d/.50-old.cfg`) was checked,
    though sh's `*.cfg` skips it. The graph now gives no checker to a
    name with a leading dot that only a wildcard matched, in every
    directory: sh, glob(3), systemd, udev and sudo all skip such names.
    The scope still records them. netplan's own note for a dot-file is
    now the graph's "no checker reads this file".
  - **Tests:** `TestShAssignments` (6 cases more, each checked with dash
    as before), `TestShSyntaxGrubD` and `TestGraphHiddenNames` failed
    before the fix. `TestNetplanDotFile` now expects no checker (the
    first full run caught it:
    `~/smartconfig-work/fu-scratch/checks-j-fix6-run1-netplan-fail.log`).
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix6.log`).
  - **Next:** J10, `sc help <command> <word>`.
- **sc help <command> <word>** (2026-10-12, the chunk J review's J10).
  - **The gap:** follow-up 5 made a word after a command an error, but
    the message called the command unknown: `sc help restore abc123`
    said `unknown command "restore abc123"`. `sc help help` had lost
    cobra's text on what it is for.
  - **The fix:** an unknown topic is still `unknown command`, exit 1; a
    command sc has, then a word it does not know, says `restore has no
    command "abc123" (see: sc help restore)`, exit 1. `sc help help`
    says what it does.
  - **Tests:** `TestHelpUnknown` (the new messages, `sc help boot seen`,
    and the `-h` line of a command's help, which the review's mutation
    H2 showed nothing pinned) failed before the fix.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix7.log`).
  - **Next:** J13, the tests the review's mutations showed missing.
- **The tests the review's mutations showed missing** (2026-10-13, the
  chunk J review's J13).
  - **The gap:** mutations of restore's answers, its newline and
    explanation, a check that fails, no scratch directory, the read-only
    root, the row's uid and gid, a warning that asked, sudoers' setgid,
    sticky and gid bits, scd's version before by gid, and the help flag
    survived the whole suite.
  - **The tests:** the reviewer's passing tests are kept
    (`TestRestoreAnswers`, `TestRestoreCtrlCAtQuestion`,
    `TestCheckVersionModeBits`, and its guards and no-scratch tests as
    `TestRestoreUnchecked` and `TestRestoreCheckCannotRun`). New:
    `TestRestoreChecksOwner` and `TestCheckRowOwners` (rows recorded with
    an owner a test cannot give a file), `TestRestoreWarningNotAsked`,
    `TestRestoreRemovalNotAsked`, `TestStatusBeforeByRowMode`,
    `TestCheckRestoreModeOkAgain`, and `atTerminal` with one end a file.
  - **Mutations:** the review's 32, anchored on the fixed code, and 27 for
    the fixes: all 59 killed, R10 by the full suite's signal tests
    (`~/smartconfig-work/fu-scratch/j-mut/`: the runner `mutate.py`,
    `results-pass3.txt`, `results-pass4-R10-full.txt`).
  - **Checks:** `make build fmt vet test race lab-test m1-compat` clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix8.log`).
  - **Next:** the write-up of the chunk J review, MILESTONES, and the
    stale comments (J12).
- **CI red on `4ab3489`, and the fix** (2026-10-13).
  - **What failed:** CI's root pass, `TestRestoreCtrlCAtQuestion`: it
    looked for sc's private scratch directory under `TMPDIR`, but as root
    sc makes it in `/run` first. The test came from the review, which ran
    only as a user; the local checks did too.
  - **The fix:** the test's helper child puts the scratch directory where
    the test says, as root or not.
  - **Checks:** `make build fmt vet test race lab-test m1-compat`, and the
    root pass locally (`sudo -n` works here), clean
    (`~/smartconfig-work/fu-scratch/checks-j-fix8b.log`).
  - **Next:** the write-up of the chunk J review, MILESTONES, and the
    stale comments (J12).
- **The chunk J review's write-up, and J12** (2026-10-13).
  - **The write-up:** `docs/reviews/2026-10-12-m5-followups-chunk-j.md`:
    J1-J13, none high, all fixed; the two things left as they were (a
    link row over a checked file asks nothing; a version over a link or
    a missing file is compared with nothing).
  - **J12:** the comments on `mutating` and on the signal contract say
    that a restore or prune is a mutating command only past its question.
    MILESTONES: chunk J closed, its items say what restore does now, and
    Open items 3 and 11 are done; the link row joins the Open list.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-j-fix9.log`).
  - **Next:** chunk K, step 6: secrets in the scope, stored and shown
    hidden.
- **Chunk K, step 6: secret files, stored, shown hidden** (2026-10-15
  to 16, `47d35a5`).
  - **The scope:** a new verb, `secret GLOB`: `/etc/{shadow,gshadow}`,
    NetworkManager's system-connections, netplan and the installer's
    `90-installer-network.cfg`. Their content is stored as before.
  - **What is hidden** (`internal/redact`): shadow's and gshadow's
    password field (the lock marks `!` and `*` stay), key=value and
    `key: value` pairs whose key names a secret (not `-flags` or
    `-type`), a keyfile's `[*secrets]` sections, YAML values on the
    lines after a secret key, and PEM private-key bodies.
  - **Where:** `sc cat` (`<hidden>`), `sc diff` (`<hidden N>`, one
    numbering for both sides, so a changed password shows; a change only
    in blanks next to a hidden value is said, not called equal), a note
    on stderr for both, and what a validator said about such a file in
    `sc check -v`, `sc edit` and `sc restore`. `sc scope` names the line.
    `sc restore` writes the real content.
  - **Two VM freezes:** the build was done on 2026-10-15, and its first
    checks died in the freezes of 16:55 and 17:15 UTC (journal: the guest
    idle or nearly; the host stopped running it). The work was intact
    (no empty objects, no NULs), and is also kept as
    `~/smartconfig-work/fu-scratch/k6/wip-step6-*.patch`.
  - **The commit:** the local secret scan refused it on the tests' made-up
    values (`hunter22`, a fake PEM body, the marker after `psk=`) and a
    comment naming the PEM header; its denylist of real values found
    nothing. You committed it with `--no-verify` (2026-10-16).
  - **Not run:** the redaction of this VM's real `/etc/shadow` as root
    (auto mode refused reading it); the unit tests cover each format.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-k6.log`,
    run 2).
  - **Next:** step 7, `--show-secrets` as root.
- **Chunk K, step 7: `--show-secrets`, as root** (2026-10-16, `1d6671a`).
  - **What:** `sc cat`, `sc diff` and `sc check` take `--show-secrets`.
    As root, secret files are shown as stored, and what a validator said
    as it said it. Anyone else is refused before anything is read
    (`sc: --show-secrets needs root`, exit 1). `sc edit` and `sc restore`
    have no such flag and keep hiding. The stderr note on hidden values
    now names the flag.
  - **Tests:** `TestShowSecrets` (refused as a user for all three; shown
    as root; the next run hides again). Four mutations (the flag ignored
    by cat/diff, by check's lines, no root check, the check inverted):
    all killed.
  - **Checks:** `make build fmt vet test race lab-test m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-k7.log`).
  - **Next:** the chunk K review (steps 6 and 7), one reviewer.
- **The chunk K review** (2026-10-16): K1-K13, in
  `~/smartconfig-work/review-m5fu-k/findings.md`.
  - **What it found:** K1 (high) is about 40 more files that hold
    passwords or keys, stored and shown in full (fstab's CIFS options,
    sssd, wpa_supplicant, cloud-init, VPN, mail relays, LDAP and Kerberos
    secrets, Let's Encrypt keys, copies of shadow). K2-K4 (medium) are
    forms of netplan and NetworkManager files whose values still show.
    The rest are low or cleanup.
  - **Verified:** its 16 failing `TestReview*` fail again
    (`review-m5fu-k/scratch/verify-main-session.log`), and K1's paths
    were checked with `sc scope`.
  - **Your picks** (2026-10-16, both on the recommended answer):
    - K1: widen the secret list and keep the content stored. A file in a
      known format hides its values; a file that is only a secret is
      hidden whole; `sc restore` can still put any of them back.
    - K7: `sc diff` marks values as in both versions, old or new, with no
      numbers, so it no longer tells which values are equal.
  - **The fixes, in order:** (1) redact: K2-K5, K8, K10; (2) scope: K1;
    (3) diff: K7, K6; (4) K9, K11, K12, K13; (5) the write-up.
- **Chunk K fix 1: redact, K2-K5, K8, K10** (2026-10-16, `7d8fec1`).
  - **How:** each rule finds the spans to hide in the line as it is, and
    overlapping spans are replaced once, so no rule reads another's
    marker (K5's value that begins with the marker's text).
  - **What it hides now:** netplan's JSON-style flow, quoted values
    continued at any indentation, `? key` / `: value`, a flow mapping's
    value on the next line (K2); a one-line private key (K3); vpnc keys
    with blanks, `mka-cak`, `802-1x.pin` (K4); PGP key blocks (K5). A
    key in a comment leaves nothing open (K10).
  - **Validator lines (K8):** a value under 8 bytes is hidden only where
    it stands alone; values are also matched unquoted and unescaped.
  - **Changed:** a blank after a hidden value is kept, so `sc diff`
    shows a change in it (`TestCatDiffSecrets` now says so).
  - **Tests:** the review's cases, adapted so the repo's local secret
    scan passes them (short made-up values, PEM headers put together).
    15 mutations of the new code, all killed
    (`~/smartconfig-work/fu-scratch/k-mut/fix1.py`, `fix1-results.txt`).
  - **Checks:** `make build fmt vet test race lab-test m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-k-fix1.log`).
  - **Next:** fix 2, K1: the wider secret list.
- **Chunk K fix 2: the wider secret list, K1 and K11** (2026-10-16,
  `c404bd1`).
  - **Your pick:** widen, keep the content stored, so `sc restore` can
    still put any of these back.
  - **secret lines** now cover copies of shadow, all of `/etc/cloud`,
    `/etc/fstab`, ifupdown, wpa_supplicant, sssd, nslcd, swanctl,
    OpenVPN, msmtp, ssmtp, MySQL's `debian.cnf`, Samba and Let's
    Encrypt.
  - **hide lines** (a new verb): files that are only a secret are shown
    with every line hidden: LDAP's `*.secret`, `rsyncd.secrets`,
    `krb5.keytab`, `ipsec.secrets`, `sasl_passwd`, exim's
    `passwd.client`, `authinfo`, `chrony.keys`, BIND's keys, OpenVPN's
    key and auth files, Let's Encrypt's private keys, `opasswd`.
  - **redact:** shadow's rule for any file named after it, and a crypt
    hash in shadow's place in any secret file; `key value` lines;
    OpenVPN's inline key blocks; more key names (authtok, token, ...pass,
    ...pw, ..._private). A cloud-init `chpasswd:` mapping is hidden whole.
  - **K11:** the test helper puts back the rule it replaced.
  - **Tests:** 20 mutations, all killed
    (`~/smartconfig-work/fu-scratch/k-mut/fix2.py`, `fix2-results.txt`).
  - **Checks:** `make build fmt vet test race lab-test m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-k-fix2.log`).
  - **Next:** at your ask ("make several agents to fix all these
    faster"), fix 3 (K7, K6), K9 with K13, and K12's tests are built by
    three agents in clones of their own; each lands here as its own
    commit.
- **Chunk K fixes 3 and 4, by three agents** (2026-10-16, `0df7f46`,
  `a5078a6`).
  - **How:** at your ask, three background agents, each in its own clone
    of `c16f948` (pushing disabled, no sudo), each leaving a patch
    (`~/smartconfig-work/k-fix/`: briefs, patches, notes). Claude read
    each patch, applied it here, ran the checks and committed.
  - **Fix 3, K7 and K6** (`0df7f46`): `sc diff` marks a value
    `<hidden>` when the other version hides it too, else `<hidden, old>`
    or `<hidden, new>` (`redact.Sides`); one note for each path that hid
    anything.
  - **Fix 4, K9, K12, K13** (`a5078a6`): `sc scope` says what holds for
    a path scd does not record if `sc snapshot` saves it; `sc cat --help`
    and the README warn that `sc cat ID > FILE` writes markers; tests for
    the review's surviving mutations, 81 of 82 killed (the survivor is
    unreachable).
  - **Two leaks the K12 tests found,** fixed here: a YAML line that is
    only a flow sequence was taken for a keyfile section; a private key's
    body that begins on its BEGIN line was shown. A YAML key may follow
    `[` too. Four mutations of these, all killed.
  - **Checks:** `make build fmt vet`, the tests and the race pass with a
    40-minute timeout (the agents' runs hit go test's 10 minutes under
    their shared load), `lab-test`, `m1-compat` and the root pass, clean
    for each (`~/smartconfig-work/fu-scratch/checks-k-fix3.log`,
    `checks-k-fix4.log`).
  - **Left:** the lab's and `accept-m4.sh`'s `sc cat` sha checks of
    `/etc/fstab` assume it has no secret option (true here and in the
    lab); chunk L, which reworks the lab's `--deb` mode, settles it.
- **The chunk K write-up** (2026-10-16):
  `docs/reviews/2026-10-16-m5-followups-chunk-k.md`. K1-K13, one high,
  all fixed. MILESTONES: chunk K closed, step 6's list as it is now.
  **Chunk K is closed.** **Next:** chunk L, step 8 (the apt hook).
- **Chunk L, step 8: the apt hook** (2026-10-16, `ea50fad`).
  - **The package** ships `/etc/apt/apt.conf.d/50smartconfig`, a second
    conffile: `DPkg::Pre-Invoke` and `Post-Invoke` run `sc apt begin` and
    `sc apt end`, guarded (`[ -x ]` and `|| true`), so a missing or
    failing `sc` neither stops apt nor prints anything. `apt-config -c`
    reads it.
  - **The mark** (`internal/aptrun`, `/run/smartconfig/apt-run`): the
    pid and start time of the apt above the hook's shells, and when the
    run began. scd reads it for each change it records; a mark whose apt
    is gone or whose pid was reused tags nothing. `sc apt` opens no store
    and is root only. Only the system's scd reads it: one with `--root`
    (the tests) does not, so an unattended upgrade cannot tag test rows.
  - **The rows:** origin `apt`, the computed intent and the run, e.g.
    `changed (apt run 2026-10-16 07:05:12 UTC)`. They are scd's rows
    (`store.Watched`): the checker reports what they add, `sc prune` may
    drop them, a snapshot equal to one is a row of its own. sc-m1 lists,
    shows and restores them (`make m1-compat` gains the case).
  - **Mutations:** 21, 20 killed after three tests were added; the
    survivor (an apt row before a change that was never checked, as
    after a full check queue, taken as stale) is out of reach of a test
    (`~/smartconfig-work/fu-scratch/k-mut/step8.py`, `step8-results.txt`).
  - **Checks:** `make build fmt vet`, the tests and race pass (40-minute
    timeout), `lab-test`, `m1-compat`, `make deb` and the root pass clean
    (`~/smartconfig-work/fu-scratch/checks-l8.log`).
  - **Next:** step 9, the lab's `--deb` mode checks the upgrade's rows.
- **Chunk L, step 9: the lab's `--deb` upgrade through apt** (2026-10-16,
  `9a40d4e`).
  - **Why apt:** `DPkg::Pre-Invoke` is apt's; D.1's `dpkg -i` never ran
    the hook. D.1 now runs `apt-get install` of the later build.
  - **A row to judge:** with the same files the upgrade changed no file
    scd watches. The guest adds a comment to that build's
    `42_smartconfig`, a conffile the old package left unmodified, so dpkg
    replaces it with no question, inside the run.
  - **D.1 checks** that file's newest row is origin `apt` with the run,
    that apt's mark is gone after the run, and that a change made after
    it is `auto`; six new fault cases, one problem each.
  - **The fstab sha checks** (`accept-m4.sh`, `facts.sh`, `e2e.py` 1.9
    and 4.6) read `sc cat --show-secrets`: fstab is a secret file since
    chunk K. Each runs as root with this tree's `sc`, so the flag is
    always there.
  - **Not run:** `make lab-e2e --deb` is a sign-off run (your OK).
  - **Checks:** `make lab-test` (364 tests) and `bash -n accept-m4.sh`
    (`~/smartconfig-work/fu-scratch/checks-l9.log`); no Go changed.
  - **Next:** the chunk L review (steps 8 and 9), one reviewer.
- **CI red on `c898df1`, and the fix** (2026-10-16).
  - **What failed:** `TestLabGuestFacts` (Go) runs the lab's `facts.sh`
    against a made-up `sc` whose `cat` read the id as its first word;
    step 9 put `--show-secrets` there. Step 9's checks ran only `make
    lab-test`, since no Go had changed: a Go test reads that shell script.
  - **The fix:** the fake wants the flag, so the test pins it too.
  - **Checks:** `make build fmt vet`, the tests and race pass, `lab-test`,
    `m1-compat` and the root pass clean
    (`~/smartconfig-work/fu-scratch/checks-l9b.log`). Every step runs the
    whole suite before its push.
- **The chunk L review** (2026-10-16): L1-L6, in
  `~/smartconfig-work/review-m5fu-l/findings.md`.
  - **L1 (high):** apt runs its hook lines from a fork of itself, gone
    before dpkg runs; `Runner` named that fork, so the mark was always
    stale and no row was ever tagged. Shown with the real apt-get 2.8.3
    in a sandbox (no package database touched). The lab's D.1 would have
    failed on it. The tests missed it: no fork in the fake process tree,
    and one test took its expected pid from `Runner` itself.
  - **L2 (medium):** the tag is read when scd records a change, after its
    quiet time, not when the change happened. **L3-L6 (low):** a silent
    hook, a rescan's old edits tagged, test gaps, docs.
  - **Verified:** its five failing tests fail again
    (`review-m5fu-l/scratch/verify-main-session.log`).
- **Chunk L fix 1: L1, L3, L5, L6** (2026-10-16, `51c8659`).
  - **L1:** `Runner` takes the parent when the process above the shells
    has its parent's name (apt's fork), one step only. A test runs the
    hook line from a real fork that `system()`s it, as apt does.
  - **L3:** the hook lines send `sc`'s output to `/dev/null` (a downgrade
    keeps the conffile; 0.5.0's `sc` printed "unknown command" twice into
    each apt run). This step's log entry said the hook printed nothing;
    it did when `sc` failed.
  - **L5, L6:** tests for the mark's modes and begin time, `begin` with
    no apt, a created file's rows, and D.1's commands; the README says
    only apt's runs are tagged.
  - **Checks:** the whole suite, race, `lab-test`, `m1-compat`, `make
    deb` and the root pass clean
    (`~/smartconfig-work/fu-scratch/checks-l-fix1.log`).
  - **Next:** L2 and L4, by an agent in its own clone at your earlier
    ask, then the write-up.
- **Chunk L fix 2: L2 and L4, by an agent** (2026-10-16, `6022f33`).
  - **L2:** the run is read at each event and kept on the path's entry,
    the latest event winning; a directory moved away carries its run to
    its files' rows. The mark is cached by its file's stat and its apt
    looked up at most every 100 ms (about 1.7 us an event).
  - **L4:** a rescan's row is the run's only if the file changed after
    the run began (the mark file's mtime); a tie goes to the owner.
  - **Tests:** the review's three cases, the latest event winning both
    ways, a directory moved just before the end, apt killed mid-run, and
    four startup-rescan cases; 18 mutations, 17 killed (the survivor
    changes only the cost).
  - **Checks:** the whole suite, race, `lab-test`, `m1-compat` and the
    root pass clean (`~/smartconfig-work/fu-scratch/checks-l-fix2.log`).
- **The chunk L write-up** (2026-10-16):
  `docs/reviews/2026-10-16-m5-followups-chunk-l.md`. L1-L6, one high, all
  fixed. MILESTONES: chunk L closed, step 8 says what it does now.
  **Chunk L is closed, and with it every step of the round.** **Next:**
  the sign-off runs, each with your OK.
- **Sign-off 1: `make lab-e2e LAB_E2E_ARGS=--deb`, PASS in both modes**
  (2026-10-16, on `9f017ab`).
  - **The verdict:** `lab-e2e: PASS deb=yes`, `make-exit=0`. UEFI PASS
    in 33m25s (69 PASS, 7 SKIP, `boot2=b goal3=multi-user`), BIOS PASS
    in 65m02s (70 PASS, 6 SKIP, `boot2=a goal3=early-only`); both
    `boot5=yes retries=0 dirty=no`, `sc` `dfc21777684d`. D.1-D.5 (the
    package's upgrade, remove, purge and reinstall) pass in both modes.
    The skips are the expected ones:
    no `--grub-password` (6.1-6.5), no VGA under UEFI (1.0, 3.8.vga),
    outcome a's B2 (2.6, BIOS).
  - **For sign-off:** clean tree, no `--no-boot5`, no forced boot 2.
    BIOS took 65 minutes of the 75 that `LAB_TIMEOUT` allows, twice its
    earlier runs. Its 3.5 saw the prompt "at +116587s", a jump in the
    guest's clock, which fits the host pausing the VM (not proven).
  - **Evidence:** `~/smartconfig-work/signoff/lab-e2e-20261016T091807Z-9f017ab-deb.log`,
    and each mode's result, e2e log, ledger, marks and QMP log copied
    from the lab cache to `~/smartconfig-work/signoff/lab-e2e-9f017ab/`.
  - **Logged late** (2026-10-23): the session that ran it stopped before
    it wrote this entry, and this VM then went down without a shutdown
    (`last -x`: crash). After that crash, `git fsck` of both clones was
    clean, with no empty objects and no NUL bytes in the worklog or handoffs.
  - **Next:** the rest of the sign-off, each with your OK.
- **Sign-off 2: `accept-m2/3/4` as root, the package over 0.5.0, PASS**
  (2026-10-23, on `9f017ab`; your OK, 2026-10-23, "ok start the next
  step").
  - **How:** `~/smartconfig-work/signoff/signoff-fu2-9f017ab.sh` as root,
    from a clone of `9f017ab` (`~/smartconfig-work/fu-scratch/fu2-clone-9f017ab`):
    main had moved on to `770d0a3` (the worklog only), and a git
    worktree's build has no vcs stamp, so its `bin/sc` was not the lab's.
    The clone's is (`dfc21777684d`); its package's sha256 is `9f6afaebfc3f`.
  - **First run failed, nothing installed**
    (`signoff-fu2-20261023T034552Z-9f017ab.log`): accept-m2's
    `TestDefaultScopeRealListing` flagged six `NAME.dpkg-old` files in
    `/etc`, which M5's install left on 2026-10-08 when it moved the hand
    install aside. The scope skips `*.dpkg-old` on purpose; the test
    allows only snap's names. accept-m2 last ran at 03:51 that day, two
    minutes before they were made. Your call (2026-10-23): move them
    aside and rerun. They are in
    `/var/backups/smartconfig/dpkg-old-20261023/`, paths kept
    (`signoff/dpkg-old-aside-20261023.{sh,log}`, with each sha256).
  - **The rerun passed** (`signoff-fu2-20261023T034840Z-9f017ab.log`):
    accept-m2, accept-m3 and accept-m4 exit 0; `apt-get install` over
    0.5.0 and `--reinstall` through the hook; 38 checks ok, none failed
    (dpkg `ii`, `/usr/sbin/sc` this build, scd restarted on it, the three
    units from `/usr/lib`, `50smartconfig` the package's conffile and
    read by apt, `dpkg --verify` and `grub-script-check` clean, one
    rescue entry, no menu flag, rows kept, no apt mark left, apt printed
    nothing of `sc`, no new failed unit). The only change in `/etc` and
    `/boot/grub` against the manifest: the new `50smartconfig`.
  - **For later (not this round):** accept-m2's real-`/etc` test should
    allow what the scope skips on purpose (`*.dpkg-old` and the other
    backup suffixes): on any machine with such a file in a tier 1-2
    directory, it fails as it did here.
  - **Next:** your reboot, then the read-only check ("At the next
    session" in Now); then "done" for the M6 session.
- **The reboot check: PASS** (2026-10-23, read only, as root; dump
  `~/smartconfig-work/signoff/post-fu2-reboot-20261023T040833Z.txt`).
  - **This boot** (`7b7b7e68`, the first with `0.5.99+git75…9f017ab`
    after a reboot): `sc version` and dpkg `ii` that build,
    `dpkg --verify smartconfig` clean; verdict ok (`failed-units=0`),
    `sc-boot-seen` and `sc-boot-ok` done, from `/usr/lib`; scd active
    from `/usr/sbin/sc` (baseline 2.7 s, nothing changed); `sc status`
    exit 0, this boot the last healthy; no `smartconfig_pending` in
    grubenv; one rescue entry in `grub.cfg`; no failed unit. Startup
    14.9 s. No policy-rc.d.
  - **Not one clean reboot but two boots.** The old boot (`95e16009`)
    shut down cleanly at 04:05:17 UTC. The boot after it (`4e86ee72`)
    came up healthy (`sc` rows: seen, then ok 32 s in) and ended about a
    minute later without a shutdown: its journal on disk stops at the
    flush and wtmp has no record of it. Then this boot. `sc` handled it
    as it should: two ok verdicts, no flag left. Whether it was a reset
    at the console or the host is your call to say. Crash checks after
    it: `git fsck` clean, no empty objects in either clone, no NUL bytes
    in the files the last session wrote.
  - **Next:** "done" for the M6 session, in Now and MILESTONES, with
    your word that this check counts.
- **The M5 follow-up round is done** (2026-10-23; your word, "yes it
  counts, write done"). The check above counts, the boot between
  included. **"done" for the M6 session** is written in Now and in
  MILESTONES: M6's steps 4 onward may use the lab, and its commits may
  land on main. No M6 session runs now, so no message was sent.
  **Next:** M6, from `~/smartconfig-work/m6/M6-RESUME.md`.
- **M6 lands from its clone** (2026-10-23; your word, "start M6 from the
  handoff"). The clone `~/smartconfig-work/m6/smartconfig` was rebased
  onto `c7127cd` (no file changed on both sides; the series before it is
  in branch `backup/pre-rebase-20261023` and
  `~/smartconfig-work/m6/m6-pre-rebase-20261023.bundle`), and its full
  checks pass there (`m6/logs/checks-rebased-c7127cd-20261023T042709Z.log`:
  build, fmt, vet, test, race, 483 lab tests). Its 13 commits land here
  one at a time, each with the full checks and CI; the steps after them
  are built here, not in the clone.
  - **1/13, the plan** (`docs/M6_PLAN.md`, draft 3 as amended in the
    clone): its "Where it is built" now says the round is done and the
    commits land here.
  - **2/13, step 1, the incident format** (`lab/incidents.py`): one JSON
    file per incident, `load` and `load_all` refuse a bad one; the
    content edits and single changes, the guest's facts as
    placeholders, the applies and expect probes, the surfaces scored,
    and the truth's content hash. 45 tests.
  - **3/13, a symlink may make a new path** (`lab/incidents.py`): masking
    a unit makes a link where there was no file, so the plan's two
    symlink incidents could not apply before. 46 tests.
    Its first full checks failed once, in `cmd/sc`, which it does not
    touch: `TestCtrlCStopsShellLoop` hit its 15 s limit ("the shell loop
    kept running"; `m6/logs/land-03-symlink-new-path-20261023T050253Z.log`).
    It then passed 15 of 15 alone and 30 of 30 beside a full `go test
    ./...`, and the background runs ignore no signal, so it is not the
    inherited-SIGHUP kind (`e37758b`). Not reproduced; noted for a hunt,
    not M6's. The rerun of the full checks passed.
  - **4/13, step 3, the first catalogue** (`eval/`): 81 hand-written
    incidents in 14 consumers, 15 of them harmless; goal 1's minimums
    hold. `eval/guest.json` and `eval/guest/` record the lab guest the
    set is written against.
  - **5/13, step 10's half with no lab, the factory** (`lab/factory.py`):
    plan 5.2's mutation operators, deterministic from a seed; neutral
    mutants never inside a quote, continuation, block scalar or include
    line; a file no checker reads gets none. The commit chunk A's
    review read (`e5c18b5` in the clone before its rebase).
  - **6/13, chunk A's fixes, the format** (`lab/incidents.py`): A9 (a
    fact must be `{root_uuid~N}`, N 1 to 9), A12 (the content hash of a
    canonical form) and the rest of the format's findings.
  - **7/13, chunk A's fixes, the catalogue** (`eval/`): A3 (a probe for
    root's login shell), A4 (exposure probes for shadow and preload) and
    the rest; the set is 83 incidents.
  - **8/13, chunk A's fixes, the factory** (`lab/factory.py`): A16 (the
    neutral operators leave a heredoc and a multi-line YAML quoted
    scalar whole) and the rest of the factory's findings.
  - **9/13, chunk A's write-up and the plan's fixes**
    (`docs/reviews/2026-10-12-m6-chunk-a.md`, `docs/M6_PLAN.md`): 5 high,
    4 medium, 7 low and 2 cleanup findings, no high open. The write-up
    now names the fixes by their hashes on main (`6a4252f`, `75af271`,
    `252b90d`; `145bb47`, `8f5d194`, `71e8f08` in the clone) and says
    where the reviewed commits landed (`a9b20f8` to `93e5e45`).
  - **10/13, step 5's half with no lab, the applier**
    (`lab/incidents.py`): `change_script` and `undo_script` (what is at
    the path saved outside `/etc`, new content in by rename),
    `applies_command` and the probes; the root channel is step 4's.
  - **11/13, the oracle's rules** (`lab/oracle.py`): plan 4.3, one
    observation into a class, and an incident's label from them.
  - **12/13, `labels.json` and the stale-label check** (`lab/oracle.py`,
    goal 2): labels for one guest keyed on each incident's content hash;
    which incidents have no usable label, and why.
  - **13/13, step 9 on canned results, the scorer** (`lab/score.py`):
    plan 6.2's measures from the labels and the sc-side run's record
    (step 8 fills it), and the report. **The clone's series is all on
    main.** Next, in parallel (your call, 2026-10-23, via the other
    session): step 2, `sc check --tsv`, built by the other session in
    its clone `~/smartconfig-work/m6/tsv/smartconfig` and landed by it
    on main; step 4 (the root channel and the installed-server profile,
    `lab/` only) built by this session in `~/smartconfig-work/m6/smartconfig`.

### 2026-11-30 — M6 step 2, machine-readable checker output

Integrated the reviewed TSV implementation and its six review fixes
from the M6 clone (`8f10a87`, `6dd987f`) together in `004995f`.
Each file record identifies the checked version, followed by findings
and notes. Secret-bearing inputs use redacted finding keys. The final
integration review moved TSV preparation off the ordinary table path.
The implemented format is in M6 plan question 5. See the
[step 2 review](reviews/2026-10-23-m6-step2-tsv.md).

The fresh Go suites passed as the regular user, under the race detector,
and as root. The M1 binary also passed the migrated-store compatibility
test. The integration log is
`~/smartconfig-work/m6/logs/step2-integration-20261130.log`.

### 2026-11-30 — M6 step 4, owner login and stopped-boot evidence

The installed-server overlay uses the existing owner key for SSH and a
fresh password for sudo and serial login. A live UEFI run verified both
logins, password-required sudo, and a normal transition to rescue mode.
The serial recording captured rescue mode. After shutdown, the reader
returned 197 system-manager records with the independently observed boot
ID. The password was absent from the serial recording. A separate fresh
healthy UEFI boot returned 449 records.

Archived BIOS and UEFI runs each supplied one healthy and one failed
boot, with serial offsets and boot IDs recorded independently. The failed
boots showed a device timeout and a failed dependency for /mnt/backup.
Neither healthy boot showed those messages. Recovered journal files
(`.journal~`) supplied the failed boots' records. The source overlay
hashes matched before and after inspection. These checks exercise the
evidence reader. Live evaluation of the incident catalogue is pending.

The run summaries are in `~/smartconfig-work/m6/logs/` under
`step4-profile-rescue-20261130.log`, `step4-live-observe-20261130.log`
and `step4-offline-complete-20261130.jsonl`.

The build, formatting, vet, Go suite, race detector and M1 store
compatibility check passed locally. All 495 Python lab tests passed.

### 2026-11-30 — M6 step 5, post-repair health

`lab/health.py` captures an installed-server guest's owner SSH, sudo
and failed units before a change. After a repair it compares fresh
measurements on the same overlay with the control. A newly failed unit
or unsuccessful sudo makes the result unhealthy. A missing control or
unavailable measurement can leave the result inconclusive.

On a fresh UEFI overlay the control was healthy. A transient test service
exited with status 1 and the check named that unit as the only new
failure. Resetting that test service's failed state returned the guest
to healthy. The run summary is in
`~/smartconfig-work/m6/logs/step5-health-live-20261130.log`.

Step 5 remains open for take-effect observations, service-specific
journal comparisons and the evaluation runner's use of the health check.

Formatting, vet and the Go suite passed. All 501 Python lab tests passed.

### 2026-11-30 — M6 step 5, take-effect measurements

The service-journal comparator reads a single consumer's messages in two
boot-identified windows. It reports new diagnostics by fingerprint.
The effect reader checks an incident's content hash, recorded expectations,
health and journal evidence before passing an observation to the existing
classifier. Incomplete inputs, transport errors and mixed-up boot IDs
are inconclusive. Health now captures the boot ID, sudo result and failed
unit list in a single fresh owner SSH session.

A fresh UEFI guest ran a benign fixture service that read a config value.
The file expectation passed and the service emitted one new warning.
The recorded outcome was `changed` for that warning alone. The post-repair
check returned healthy. A separate replay of the archived BIOS and UEFI
mount failures found no new journald or udevd warning. Those boots had
reported the mount problem through systemd's manager. Logs are in
`~/smartconfig-work/m6/logs/step5-effect-live-20261130.log` and
`step5-consumer-replay-20261130.jsonl`.

The take-effect classes, including access loss and exposure, have
transcript tests. A separate regular-user fixture in a private temporary
directory measured a synthetic marker as unreadable, then readable. The
reader returned `same` and `exposed` respectively with other observations
held fixed. The live guest fixture used an ordinary config change.
Sign-off on that coverage for security-sensitive cases is pending.

The build, formatting, vet, Go suite, race detector and M1 compatibility
check passed locally. All 516 Python lab tests passed.

### 2026-11-30 — Step 5 coverage accepted

The owner accepted the coverage described above and requested a project-wide
review before step 6. The [change and test log](CHANGE_AND_TEST_LOG.md)
records the sign-off, review findings and verification history.


## 2026-11-30 — M6 step 6 boot evidence

The historical missing-disk pair, lab retry recordings and BIOS journal
without a serial prompt passed through the boot assessor. The UEFI
snapshot probe saved and loaded the disk and vars together. All 547
Python lab tests and the local integration checks passed. The first live
BIOS reboot request lost its SSH acknowledgment. The guest timer and fresh
recheck are recorded in the [change and test log](CHANGE_AND_TEST_LOG.md).

## 2026-12-01 — M6 step 6 verified

The revised guest reboot request was acknowledged on a clean BIOS control.
A subsequent authenticated boot ID, a bounded replay and the guest's
failed-unit list confirmed the reboot. The lab suite passed all 547 tests.
The [change and test log](CHANGE_AND_TEST_LOG.md) records the measured SSH
timings, the rejected first control and the archived BIOS and UEFI evidence.
Step 7 is next, followed by step 8. Step 9's scorer is already implemented.

## 2026-12-01 — M6 step 7 started

The UEFI pilot measured `hosts-gateway-name` and `sysctl-swappiness`.
Both behaved as intended and recovered to their original values with
healthy owner access. The evidence review replayed both as `same` and
reported 81 missing labels. All 13 checker groups still need coverage.
The freeze command correctly stopped before publishing. The
[change and test log](CHANGE_AND_TEST_LOG.md) identifies the commands,
candidate labels, raw windows and coverage report. Step 7 remains open.

## 2026-12-01 — M6 step 7, six more live cases

Independent replay accepts 8 of 83 cases (9.6%). The misspelled sysctl
key left swappiness at 60. The inline-comment case set it to 10 both at
apply and after reboot. Four harmless controls covering fstab, the
ordinary maintenance note and a GRUB preference all measured `same`.
Each case passed its repair check. The sysctl checker has one measured
breaking case and one designated harmless case. It needs two breaking
cases. All 13 checker groups still have a coverage gap. The partial
freeze returned 2 and left the published labels absent.

The private run is `~/smartconfig-work/signoff/eval-20261201T135121Z-batch2-9Khd/`.
It contains the procedures, six new sets of measurements, original
evidence for the two earlier cases, and the cumulative review. The
[change and test log](CHANGE_AND_TEST_LOG.md) records the exact checks.

## 2026-12-01 — M6 step 7, all designated harmless controls measured

Two fresh UEFI guests supplied nine new controls. Independent replay now
accepts 17 of 83 cases, including all 15 designated harmless cases.
The first guest covered the empty loader file, SSH keepalive, the
systemd restart delay and Netplan DNS. The second covered group
membership, the sudoers lookup source, the PAM home-directory option,
the sudo timestamp timeout and the USB device rule. Every case passed
its repair check. The USB case measures the guest with the matching
device absent.

All 13 checker groups have a measured harmless baseline. Each still
needs breaking-case coverage. The partial freeze returned 2, with 66
missing labels. The private evidence is in
`~/smartconfig-work/signoff/eval-20261201T153151Z-batch3-Rhdk/`.
See the [change and test log](CHANGE_AND_TEST_LOG.md) for the procedures,
commands, results and limitations.

## 2026-12-01 — M6 readiness review

Step 7 remains active at 17 of 83 measured cases. The review checked all
17 implementation steps against the plan and corrected the earlier step
9 scorer. Its report now distinguishes partial coverage, validates the
guest identity, and counts actual prevention and recording decisions.
The [change and test log](CHANGE_AND_TEST_LOG.md) records each step's
readiness, the regression tests and the outstanding evaluation run.

## 2026-12-01 — M6 step 7, optional backup service

Two disposable UEFI guests measured the malformed section header and
missing executable cases for an optional backup service. Both explicit
starts returned 1. The malformed unit failed to load. The other loaded
and failed with exit status 203/EXEC. Each guest booted normally with the
file present and regained its original healthy state after removal.
Independent replay raised coverage to 19 of 83 (22.9%). All 13 checker
groups still need breaking cases before the labels can be frozen.
The [change and test log](CHANGE_AND_TEST_LOG.md) records the commands,
discarded setup attempts and evidence location.

## 2026-12-01 — M6 step 7, disk scheduler rules

Udev ignored a misspelled key and a comparison-only rule in two
separate UEFI guests. Reloading succeeded, but neither rule selected
the intended scheduler. The guest journals recorded the reason both
after applying the edit and at the next boot. Removing the files
cleared both diagnostics, and each guest passed its recovery checks.
The evidence replayed as `changed` in both phases for both cases. Udev
now has two verified breaking cases and one harmless control. Twelve
other groups still need coverage. See the [change and test log](CHANGE_AND_TEST_LOG.md).

## 2026-12-02 — KVM trial and fstab line endings

The first complete KVM evaluation measured `fstab-crlf` as `same`
at reload and boot. The mount table and all three live mounts matched
the control, and repair restored the original file bytes and permissions.
This case reaches 22 of 83 verified labels. The same guest profile
reached its first healthy SSH and sudo sample in 30.7 seconds with KVM
and 387.3 seconds under TCG in the earlier attempt. The lab now accepts
`SC_LAB_ACCEL=kvm` for subsequent hardware-accelerated runs.


## 2026-12-02 — Step 7 KVM measurements, batch 7

The fourth GRUB syntax rejection and the missing-kernel selection brought GRUB
up to its measured minimum. Hostname and mount probes were checked through
reboot and repair. The combined checkpoint contains 36 of 83 cases. See
[the change and test log](CHANGE_AND_TEST_LOG.md) for outcomes, commands and
the private evidence path. 10 consumer groups remain below minimum.


## 2026-12-02 — Step 7 hostname coverage and GRUB console replay

Two additional hostname cases each lost a specific local lookup on edit and
reboot and recovered after repair. Hosts meets its measured minimum. An original
GRUB case showed a firmware syntax error before Linux booted successfully.
The assessor now compares this part of the serial recording with the control.
The combined checkpoint contains 37 original cases and two additions. Nine
groups remain below their coverage minimum. See the [change and test log](CHANGE_AND_TEST_LOG.md).

## 2026-12-02 — Step 7 data mounts and file-handle limit

The batch 9 checkpoint contains 43 of 85 measured cases. The sysctl group
now meets its minimum. Each new emergency-boot label cites two original
control/attempt serial pairs and verified recovery of each guest. See the
[change and test log](CHANGE_AND_TEST_LOG.md) for the native-reader results,
guest measurements and remaining evidence gaps.

## 2026-12-02 — Step 7 verified case 44

The reference guest's sudoers include directory contained only a README.
Sudo exported identical policy for the original configuration and the
catalogue edit. The exact edit, reboot and byte-for-byte repair passed
independent review. The checkpoint now covers 44 of 85 cases, including
42 of the original 83. See the [change and test log](CHANGE_AND_TEST_LOG.md).

## 2026-12-02 — Step 7 verified case 45

The dotted sudoers drop-in was ignored after creation and after reboot.
The catalogue probe for the stated privilege failed both times, and repair
restored the original file absence. The checkpoint now covers 45 of 85
cases. Four other sudoers inputs were compared on private copies. See
the [change and test log](CHANGE_AND_TEST_LOG.md).
