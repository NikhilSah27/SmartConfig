# M6 candidate evaluation · 3 December 2026

**Release blocked on `895617d`.** The package refused to restore the private PAM fixture under the regular user’s home directory. The file kept its changed contents until the harness repaired it. The owner requires this refusal to block release. [Fixture definition](incidents/pam/pam-sshd-module-missing.json) · [Release review](../docs/reviews/2026-12-03-m6.md)

## Installed catalogue

The installed package produced complete observations for **85 of 85** frozen cases. The baseline comparison uses the same case IDs. Each denominator includes only the cases where that operation applies.

| Measurement | Baseline | Candidate |
|---|---:|---:|
| Adverse edits refused / eligible | 32 / 55 | 35 / 55 |
| Editor at the observed severity / adverse cases | 24 / 55 | 27 / 55 |
| Watcher at the observed severity / adverse cases | 24 / 60 | 27 / 60 |
| On-disk checker at the observed severity / adverse cases | 25 / 63 | 28 / 63 |
| In-scope changes recorded | 80 / 80 | 80 / 80 |
| Successful restores with healthy guest | 81 / 82 | 81 / 82 |

Each severity column gives two catch rates for the candidate. The first counts findings at or above the observed severity. The second counts findings of any severity. The changed-line column counts caught cases where a finding named a changed line.

| Surface | Blocker | Error | Warning | Rated too high | Rated too low | Changed line named |
|---|---|---|---|---:|---:|---:|
| Editor | 18/26, 20/26 | 9/10, 9/10 | 12/19, 12/19 | 12 | 2 | 37/41 |
| Watcher | 18/29, 22/29 | 9/11, 9/11 | 13/20, 13/20 | 13 | 4 | 39/44 |
| On-disk checker | 18/28, 22/28 | 9/12, 9/12 | 14/23, 14/23 | 13 | 4 | 39/45 |

All measurements use the `installed-server-1` guest, provision revision 1, image SHA-256 `6a81c37564db9b1ee84e141922625e1d7c5b389b99bb3c572e0243607d5bb4d2`. The scorer found 0 cases without a usable label. The applicable surfaces disagreed on their highest added severity in 0 cases. The frozen labels identify the evidence for each case. [Label archive index](labels.json)

Of the 15 designated harmless controls, 15 have complete installed measurements. Across those controls the editor, watcher and on-disk checker produced 0, 0 and 0 added findings respectively. The full catalogue verdict is **FAIL** because of the refused restore.

The two checker changes caught the bad local root UUID in both GRUB cases and the Netplan MAC typo on the sole active uplink. Each identified the changed line on the three applicable finding surfaces. The release review records how all baseline misses and severity disagreements were triaged. [Case dispositions](../docs/reviews/2026-12-03-m6.md#disposition-of-the-baseline-misses)

## Candidate misses and severity differences

An applicable surface added no finding for 20 adverse cases. For 17 cases, a finding had a different severity from the observed outcome.

<details>
<summary>Show all 37 cases</summary>

Each rating is the highest finding added over stock. “none” means zero added findings. A dash marks an inapplicable surface.

| Frozen case | Observed outcome | Observed severity | Editor | Watcher | On-disk checker |
|---|---|---|---|---|---|
| [`accounts-admin-home-typo`](incidents/accounts/accounts-admin-home-typo.json) | access-lost at effect | blocker | none | none | none |
| [`accounts-passwd-field-missing`](incidents/accounts/accounts-passwd-field-missing.json) | changed at effect | warning | error | error | error |
| [`accounts-root-shell-missing`](incidents/accounts/accounts-root-shell-missing.json) | changed at effect | warning | error | error | error |
| [`accounts-shadow-world-readable`](incidents/accounts/accounts-shadow-world-readable.json) | exposed at effect | error | — | none | none |
| [`flags-nologin`](incidents/flags/flags-nologin.json) | access-lost at effect | blocker | warning | warning | warning |
| [`flags-sshd-not-to-be-run`](incidents/flags/flags-sshd-not-to-be-run.json) | access-lost at effect | blocker | — | warning | warning |
| [`fstab-bind-source-missing`](incidents/fstab/fstab-bind-source-missing.json) | rejected at effect | error | blocker | blocker | blocker |
| [`fstab-few-fields`](incidents/fstab/fstab-few-fields.json) | changed at effect | warning | error | error | error |
| [`fstab-nfs-no-client`](incidents/fstab/fstab-nfs-no-client.json) | rejected at effect | error | none | none | none |
| [`grub-cmdline-init-missing`](incidents/grub/grub-cmdline-init-missing.json) | changed at effect | warning | none | none | none |
| [`grub-custom-cfg-unclosed`](incidents/grub/grub-custom-cfg-unclosed.json) | changed at boot | warning | blocker | blocker | blocker |
| [`grub-default-kernel-missing`](incidents/grub/grub-default-kernel-missing.json) | changed at effect | warning | none | none | none |
| [`grub-default-spaces-around-eq`](incidents/grub/grub-default-spaces-around-eq.json) | rejected at effect | error | blocker | blocker | blocker |
| [`grub-default-unclosed-quote`](incidents/grub/grub-default-unclosed-quote.json) | rejected at effect | error | blocker | blocker | blocker |
| [`grub-default-unquoted-space`](incidents/grub/grub-default-unquoted-space.json) | rejected at effect | error | blocker | blocker | blocker |
| [`grub-grubd-unclosed-quote`](incidents/grub/grub-grubd-unclosed-quote.json) | rejected at effect | error | blocker | blocker | blocker |
| [`hosts-commented-loopback-alias`](incidents/hosts/hosts-commented-loopback-alias.json) | changed at effect | warning | none | none | none |
| [`hosts-invalid-ipv6-literal`](incidents/hosts/hosts-invalid-ipv6-literal.json) | changed at effect | warning | none | none | none |
| [`netplan-dhcp-off`](incidents/netplan/netplan-dhcp-off.json) | access-lost at effect | blocker | none | none | none |
| [`netplan-gateway-off-subnet`](incidents/netplan/netplan-gateway-off-subnet.json) | access-lost at effect | blocker | none | none | none |
| [`pam-module-typo`](incidents/pam/pam-module-typo.json) | access-lost at effect | blocker | none | none | none |
| [`pam-sshd-module-missing`](incidents/pam/pam-sshd-module-missing.json) | changed at effect | warning | none | — | none |
| [`preload-missing-lib`](incidents/preload/preload-missing-lib.json) | changed at effect | warning | error | error | error |
| [`preload-world-writable`](incidents/preload/preload-world-writable.json) | exposed at effect | error | — | — | none |
| [`sshd-allowusers-nobody`](incidents/sshd/sshd-allowusers-nobody.json) | access-lost at effect | blocker | none | none | none |
| [`sshd-listen-foreign`](incidents/sshd/sshd-listen-foreign.json) | access-lost at effect | blocker | warning | warning | warning |
| [`sshd-match-swallows-global`](incidents/sshd/sshd-match-swallows-global.json) | changed at effect | warning | none | none | none |
| [`sudoers-dropin-mode-only`](incidents/sudoers/sudoers-dropin-mode-only.json) | changed at effect | warning | — | error | error |
| [`sudoers-dropin-syntax`](incidents/sudoers/sudoers-dropin-syntax.json) | changed at effect | warning | blocker | blocker | blocker |
| [`sudoers-dropin-world-writable`](incidents/sudoers/sudoers-dropin-world-writable.json) | changed at effect | warning | — | — | none |
| [`sudoers-main-world-writable`](incidents/sudoers/sudoers-main-world-writable.json) | changed at effect | warning | — | — | none |
| [`sudoers-no-sudo-rule`](incidents/sudoers/sudoers-no-sudo-rule.json) | access-lost at effect | blocker | none | none | none |
| [`sysctl-file-max-typo`](incidents/sysctl/sysctl-file-max-typo.json) | changed at effect | warning | none | none | none |
| [`udev-key-typo`](incidents/udev/udev-key-typo.json) | changed at effect | warning | error | error | error |
| [`units-default-target-missing`](incidents/units/units-default-target-missing.json) | changed at boot | warning | — | none | — |
| [`units-getty-masked`](incidents/units/units-getty-masked.json) | access-lost at boot | blocker | — | none | — |
| [`units-ssh-dropin-double-exec`](incidents/units/units-ssh-dropin-double-exec.json) | access-lost at boot | blocker | — | error | error |

</details>

## Generated inputs

1,064 of 1,064 generated inputs completed a check across 26 stock files. The 331 neutral inputs added 0 findings. Guest replay matched. The assessment changed for 1 input. The candidate recorded blocker `netplan-nic-missing` on line 6 for `/etc/netplan/50-cloud-init.yaml#char_neighbour.2`. 421 changed content inputs produced no new finding or note. Their service effects were unmeasured.

## Final eight installed cases

The collector and the installed watcher shared a private configuration directory and store. Each case ran at its configured path. Guest health checks used the ordinary system configuration.

| Frozen case | Editor | Watcher | Added disk finding | Restore |
|---|---|---|---|---|
| `accounts-admin-home-typo` | saved | recorded | None | healthy |
| `accounts-admin-out-of-sudo` | refused | recorded | blocker `group-no-admin` | healthy |
| `accounts-passwd-field-missing` | refused | recorded | error `passwd-invalid` | healthy |
| `accounts-root-shell-missing` | refused | recorded | error `passwd-shell-missing` | healthy |
| `nsswitch-group-typo` | refused | recorded | blocker `nsswitch-no-files` | healthy |
| `nsswitch-passwd-no-files` | refused | recorded | blocker `nsswitch-no-files` | healthy |
| `pam-module-typo` | saved | recorded | No checker | healthy |
| `preload-missing-lib` | refused | recorded | error `preload-missing-lib` | healthy |

The earlier guest check used stock and changed file copies for 8 cases. Added findings and exit codes matched the original guest checker measurements for 8 of 8. All operational configuration files retained their stock state. The guest reproduced the group-no-admin blocker that the host copied-file check missed.

## S4 packaged rescue evidence

On `895617d`, 6 of 10 path and firmware combinations have a conclusive, consistent verdict. 1 passed, 5 failed and 0 reached the documented root limitation.

The other 4 cells comprise 4 inconclusive, 0 unverified, 0 awaiting a terminal receipt, 0 without a recorded launch and 0 with conflicting verdicts.

| Frozen rescue path | Firmware | Attempt (UTC or local ID) | Verdict | Evidence |
|---|---|---|---|---|
| `fstab-uuid-one-char` | UEFI | 20261203T155459Z | PASS | Authenticated restore matched stock. A fresh boot was healthy. |
| `fstab-uuid-one-char` | BIOS | 20261203T160920Z | INCONCLUSIVE | The runner could not establish a product verdict. |
| `fstab-uuid-one-char` | BIOS | 20261203T165826Z | INCONCLUSIVE | The runner could not establish a product verdict. |
| `fstab-wrong-type` | UEFI | 20261203T155955Z | FAIL | GRUB hid the menu or set a zero timeout. Linux started without input. |
| `fstab-wrong-type` | BIOS | 20261203T161338Z | INCONCLUSIVE | The runner could not establish a product verdict. |
| `grub-cfg-root-wrong` | UEFI | 20261203T160149Z | FAIL | GRUB hid the menu or set a zero timeout. Linux started without input. |
| `grub-cfg-root-wrong` | BIOS | 20261203T161611Z | INCONCLUSIVE | The runner could not establish a product verdict. |
| `grub-cmdline-root-wrong` | UEFI | 20261203T160409Z | FAIL | GRUB hid the menu or set a zero timeout. Linux started without input. |
| `grub-cmdline-root-wrong` | BIOS | 20261203T161925Z | INCONCLUSIVE | The runner could not establish a product verdict. |
| `grub-cfg-fi-deleted` | UEFI | 20261203T160640Z | FAIL | The rescue report named the changed file and omitted its stock restore instructions. |
| `grub-cfg-fi-deleted` | BIOS | 20261203T162252Z | FAIL | The rescue report named the changed file and omitted its stock restore instructions. |

11 attempts are retained, including 5 independently verified inconclusive results, 0 unverified attempts and 0 launches awaiting a terminal receipt.

The UEFI damaged-menu capture used the reviewed host console parser. The package and executable match the other cells.

## Reproduction

Candidate commit `895617dd1d4b2dcbfe469a580ea8d944543db316`. Package SHA-256 `9ccff417481540f3d77349d6b1da29523aabc77dfd963b0524815a06c4ea2e2f`. Frozen-label SHA-256 `6ec58e99a362ba83aebe5b92f7d6418582d5f10db44276dc5a2dfac097bcb5a4`. On this revision, `make eval` measures the 42 cases supported by the standard runner. To reproduce the full comparison, run `python3 -B signoff/m6-final-895617d/update-report.py` from the sign-off workspace with the archived observations available. [Evaluation guide](README.md) · [Baseline report](REPORT.md)
