# M6 release evaluation on c2a1f81

**All 85 frozen cases were measured on this package.** The watcher recorded all 80 in-scope changes. Of 82 catalogue restore attempts, 81 restored stock and left the guest healthy. Case 50 refused a privileged write and passed the approved companion test. All 15 harmless controls were clean across editor, watcher and checker. All four measurement gates passed.

The candidate for this evaluation is commit `c2a1f81a388653f13a3a97c6666a542f217e0c5e`. The host and the Ubuntu 24.04 lab guest used the amd64 package built before tagging. Source checkouts use the Git tag when computing the Debian version, so this evaluation identifies the tested artifact by digest.

| Artifact | Identity |
| --- | --- |
| Debian package | `0.5.99+git150.20261203180719.c2a1f81` |
| Debian package SHA-256 | `714a3558ee9dc16ded3efb3c55ebf27413b2f7dfb2ca8cfa30df16ae007c613b` |
| Installed executable SHA-256 | `aabc9e6f24c1f440bc7f85ab7f4f0c9c64809f595655bf0b2e98606680a147ee` |
| Frozen labels SHA-256 | `6ec58e99a362ba83aebe5b92f7d6418582d5f10db44276dc5a2dfac097bcb5a4` |

## Package and firmware

The host rebuilt the same package and executable byte for byte. The smoke check, Go formatting, vet, unit and race tests, M1 compatibility check and all 695 lab tests passed. Both firmware modes restored the stock fstab, reached two healthy boots after the repair, and passed the package upgrade and removal checks. UEFI took 13m51s and BIOS took 9m28s. Both used the early boot-failure path on boot 2 and finished without retries.

A fresh UEFI guest ran the Go suite as root. All nine packages passed, including `TestReadStateUnstable`, and the guest remained healthy. The verbose log records 25 skips, including permission checks that require an ordinary user, subprocess helper entry points and tests with optional external inputs. The host ran the user suite and the dedicated M1 compatibility target separately.

The truth gate accepted all 85 frozen labels. A fresh UEFI control guest reached multi-user with SSH and sudo after each of two separate boots, with zero failed units on both. [Frozen labels](labels.json)

## Catalogue

| Measurement | Same-ID baseline | Candidate |
|---|---:|---:|
| Adverse edits refused | 32/55 | 35/55 |
| Editor severity matches | 24/55 | 27/55 |
| Watcher severity matches | 24/60 | 27/60 |
| On-disk checker severity matches | 25/63 | 28/63 |

15 of 15 designated harmless controls were measured. Added findings on these controls by surface were 0 (editor), 0 (watcher), 0 (on-disk checker). [Archive for each measured case](m6-sources.json) · [Full score](m6-score.json)

| Surface | Blockers flagged at or above / observed | Errors flagged at or above / observed | Warnings flagged at or above / observed | Overrated | Underrated | Changed line named / caught |
|---|---:|---:|---:|---:|---:|---:|
| Editor | 18/26 | 9/10 | 12/19 | 12 | 2 | 37/41 |
| Watcher | 18/29 | 9/11 | 13/20 | 13 | 4 | 39/44 |
| On-disk checker | 18/28 | 9/12 | 14/23 | 13 | 4 | 39/45 |

Compared with the corrected `895617d` candidate, 0 of 85 verified cases changed their measured editor, watcher, checker or restore result. [Earlier candidate report](CANDIDATE.md)

## Misses and severity differences

| Frozen case | Observed outcome | Severity | Editor | Watcher | On-disk checker |
|---|---|---|---|---|---|
| `accounts-admin-home-typo` | access-lost at effect | blocker | none | none | none |
| `accounts-passwd-field-missing` | changed at effect | warning | error | error | error |
| `accounts-root-shell-missing` | changed at effect | warning | error | error | error |
| `accounts-shadow-world-readable` | exposed at effect | error | — | none | none |
| `flags-nologin` | access-lost at effect | blocker | warning | warning | warning |
| `flags-sshd-not-to-be-run` | access-lost at effect | blocker | — | warning | warning |
| `fstab-bind-source-missing` | rejected at effect | error | blocker | blocker | blocker |
| `fstab-few-fields` | changed at effect | warning | error | error | error |
| `fstab-nfs-no-client` | rejected at effect | error | none | none | none |
| `grub-cmdline-init-missing` | changed at effect | warning | none | none | none |
| `grub-custom-cfg-unclosed` | changed at boot | warning | blocker | blocker | blocker |
| `grub-default-kernel-missing` | changed at effect | warning | none | none | none |
| `grub-default-spaces-around-eq` | rejected at effect | error | blocker | blocker | blocker |
| `grub-default-unclosed-quote` | rejected at effect | error | blocker | blocker | blocker |
| `grub-default-unquoted-space` | rejected at effect | error | blocker | blocker | blocker |
| `grub-grubd-unclosed-quote` | rejected at effect | error | blocker | blocker | blocker |
| `hosts-commented-loopback-alias` | changed at effect | warning | none | none | none |
| `hosts-invalid-ipv6-literal` | changed at effect | warning | none | none | none |
| `netplan-dhcp-off` | access-lost at effect | blocker | none | none | none |
| `netplan-gateway-off-subnet` | access-lost at effect | blocker | none | none | none |
| `pam-module-typo` | access-lost at effect | blocker | none | none | none |
| `pam-sshd-module-missing` | changed at effect | warning | none | — | none |
| `preload-missing-lib` | changed at effect | warning | error | error | error |
| `preload-world-writable` | exposed at effect | error | — | — | none |
| `sshd-allowusers-nobody` | access-lost at effect | blocker | none | none | none |
| `sshd-listen-foreign` | access-lost at effect | blocker | warning | warning | warning |
| `sshd-match-swallows-global` | changed at effect | warning | none | none | none |
| `sudoers-dropin-mode-only` | changed at effect | warning | — | error | error |
| `sudoers-dropin-syntax` | changed at effect | warning | blocker | blocker | blocker |
| `sudoers-dropin-world-writable` | changed at effect | warning | — | — | none |
| `sudoers-main-world-writable` | changed at effect | warning | — | — | none |
| `sudoers-no-sudo-rule` | access-lost at effect | blocker | none | none | none |
| `sysctl-file-max-typo` | changed at effect | warning | none | none | none |
| `udev-key-typo` | changed at effect | warning | error | error | error |
| `units-default-target-missing` | changed at boot | warning | — | none | — |
| `units-getty-masked` | access-lost at boot | blocker | — | none | — |
| `units-ssh-dropin-double-exec` | access-lost at boot | blocker | — | error | error |

A dash marks an inapplicable surface. Each rating is the highest finding added over stock.

## Generated checks

The installed checker completed all 1,064 inputs across 26 files on both the frozen stock and the candidate's installed stock. All 331 neutral inputs remained clean in both collections. The candidate changed the generated GRUB menu, so 36 input digests differed between the collections. The other 1,028 inputs matched and received identical assessments. The guest independently replayed each collection.

## Packaged rescue matrix

| Configuration change | UEFI | BIOS |
| --- | --- | --- |
| Missing required data mount UUID | Recovered | Recovered |
| Wrong filesystem type for the separate boot mount | Recovered | Recovered |
| Wrong root UUID in the generated GRUB menu | Recovered | Recovered |
| Wrong shared root UUID in the kernel command line | Expected failure in initramfs | Expected failure in initramfs |
| Missing closing `fi` in the generated GRUB menu | Recovered | Recovered on retry |

Each recovery restored stock and reached a healthy boot. The early BIOS observation for the missing `fi` was inconclusive. Its retry used the host observer at `a31b39fd9de22bc272d2233905cd8293c45781d0` with the identical installed package. Both expected failures reached initramfs because the normal and rescue kernels shared the bad root argument.

## Case 50

The privileged restore refused to traverse the user-owned ancestor and preserved the fixture's changed bytes, UID, GID and mode. Under a root-owned ancestor, the same installed package restored stock bytes, UID, GID and mode. SSH, sudo and service checks passed before and after. The catalogue retains the original refusal. The paired observations satisfy the owner-approved amendment dated 3 December 2026. [Release criterion](../docs/M6_PLAN.md#11-acceptance-and-sign-off)

The baseline comparison still has 20 cases with a missed finding and 17 additional cases with a severity mismatch. Their dispositions are recorded in the [release review](../docs/reviews/2026-12-03-m6.md).

## Reproduction

The private run directory is `~/smartconfig-work/signoff/m6-release-c2a1f81`. The archive paths in `m6-sources.json` start under `~/smartconfig-work/signoff/`. The original refusal and successful companion, S4 retry, guest logs and checksums are retained. Run these commands from the workspace to compare the frozen score and per-case sources with the raw captures.

```sh
run=signoff/m6-release-c2a1f81
python3 -B "$run/firmware/verify-s1.py" both
python3 -B "$run/aggregate/verify.py"
cmp "$run/aggregate/score.json" "$run/release-notes/eval/m6-score.json"
cmp "$run/aggregate/source-per-case.json" "$run/release-notes/eval/m6-sources.json"
```

The release tag identifies the tested source. Rebuilding after tagging calculates version `0.6.0`. The checks above used the pre-tag candidate package identified by its SHA-256.
