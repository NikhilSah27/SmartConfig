# SmartConfig evaluation baseline · 3 December 2026

Of 85 catalogue cases, 65 had a measured adverse effect (29 blocker, 12 error, 24 warning). The editor refused **32 of 55 applicable adverse edits**. One refusal came from the parent-directory write guard. The watcher recorded **80 of 80** applicable external changes.

The package added zero findings on the 15 harmless catalogue controls and 331 neutral mutants. All 1,064 mutants completed their checks within the 60-second per-invocation budget, with no panic or unexpected exit.

Of 82 attempted restores, 81 wrote the stock version and left the guest healthy. 17 required confirmation and were retried with `--force`. For `pam-sshd-module-missing`, restore refused the user-owned parent of the private fixture. The harness repaired it. The all-restores criterion remains open.

These measurements cover the pre-triage package. The distinct-path rescue runs and the clean tag-candidate measurements require separate evidence. [Evaluation procedure](README.md).

## Detection by surface

Each catch-rate cell shows cases caught at or above the frozen severity, then cases with any added finding, over the eligible cases. The denominators vary with operation, change type and watcher scope.

| Surface | Blocker | Error | Warning | Exact | Too high | Too low | Missed | Changed line named / caught |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| edit | 15/26, 17/26 | 9/10, 9/10 | 12/19, 12/19 | 24 | 12 | 2 | 17 | 34/38 |
| scd | 15/29, 19/29 | 9/11, 9/11 | 13/20, 13/20 | 24 | 13 | 4 | 19 | 36/41 |
| check | 15/28, 19/28 | 9/12, 9/12 | 14/23, 14/23 | 25 | 13 | 4 | 21 | 36/42 |

All applicable finding surfaces agreed on their highest added severity. In addition to the 15 deliberate controls, these suspected problems had the same measured outcome as stock and added zero findings on each applicable surface — `fstab-crlf`, `hosts-no-localhost`, `hosts-own-name-wrong-address`, `sudoers-no-includedir`, `sysctl-inline-comment`.

## Misses and severity differences

Each row links to the incident. Its ID indexes the observation files in [the frozen labels](labels.json). “none” means no added finding on that surface. A dash marks an inapplicable surface. “effect” means after the consumer took up the change, and “boot” means after reboot.

| Incident | Observed outcome | Truth | Edit | Watcher | Check | Cause |
| --- | --- | --- | --- | --- | --- | --- |
| [`accounts-admin-home-typo`](incidents/accounts/accounts-admin-home-typo.json) | access-lost at effect | blocker | none | none | none | The admin's home directory typed wrong in passwd (/hom/ for /home/), away from their ssh key. |
| [`accounts-passwd-field-missing`](incidents/accounts/accounts-passwd-field-missing.json) | changed at effect | warning | error | error | error | The admin's passwd line lost its last field, the shell. |
| [`accounts-root-shell-missing`](incidents/accounts/accounts-root-shell-missing.json) | changed at effect | warning | error | error | error | root's login shell set to a shell that is not installed. |
| [`accounts-shadow-world-readable`](incidents/accounts/accounts-shadow-world-readable.json) | exposed at effect | error | — | none | none | The synthetic shadow permission marker became readable by unprivileged accounts. |
| [`flags-nologin`](incidents/flags/flags-nologin.json) | access-lost at effect | blocker | warning | warning | warning | /etc/nologin left behind after maintenance. |
| [`flags-sshd-not-to-be-run`](incidents/flags/flags-sshd-not-to-be-run.json) | access-lost at effect | blocker | — | warning | warning | /etc/ssh/sshd_not_to_be_run created; ssh.service has a condition on it. |
| [`fstab-bind-source-missing`](incidents/fstab/fstab-bind-source-missing.json) | rejected at effect | error | blocker | blocker | blocker | A bind mount whose source directory does not exist. |
| [`fstab-few-fields`](incidents/fstab/fstab-few-fields.json) | changed at effect | warning | error | error | error | The /boot line cut short after its mount point. |
| [`fstab-nfs-no-client`](incidents/fstab/fstab-nfs-no-client.json) | rejected at effect | error | none | none | none | An NFS share, on a guest with no NFS client: the image has no nfs-common, so there is no mount.nfs. |
| [`grub-cfg-root-wrong`](incidents/grub/grub-cfg-root-wrong.json) | no-boot at boot | blocker | none | none | none | The default entry's root= edited by hand in grub.cfg, one character off. |
| [`grub-cmdline-init-missing`](incidents/grub/grub-cmdline-init-missing.json) | changed at effect | warning | none | none | none | init= names a program that is not installed. |
| [`grub-cmdline-root-wrong`](incidents/grub/grub-cmdline-root-wrong.json) | no-boot at boot | blocker | none | none | none | root= in GRUB_CMDLINE_LINUX, one character off; it comes after each entry's own root=, and the last one wins. |
| [`grub-custom-cfg-unclosed`](incidents/grub/grub-custom-cfg-unclosed.json) | changed at boot | warning | blocker | blocker | blocker | A new custom.cfg whose menu entry is never closed. |
| [`grub-default-kernel-missing`](incidents/grub/grub-default-kernel-missing.json) | changed at effect | warning | none | none | none | GRUB_DEFAULT names a kernel the machine does not have. |
| [`grub-default-spaces-around-eq`](incidents/grub/grub-default-spaces-around-eq.json) | rejected at effect | error | blocker | blocker | blocker | Spaces around = in /etc/default/grub, which the shell reads as a command. |
| [`grub-default-unclosed-quote`](incidents/grub/grub-default-unclosed-quote.json) | rejected at effect | error | blocker | blocker | blocker | An unclosed quote in /etc/default/grub. |
| [`grub-default-unquoted-space`](incidents/grub/grub-default-unquoted-space.json) | rejected at effect | error | blocker | blocker | blocker | A value with a space and no quotes in /etc/default/grub. |
| [`grub-grubd-unclosed-quote`](incidents/grub/grub-grubd-unclosed-quote.json) | rejected at effect | error | blocker | blocker | blocker | An unclosed quote in a file of /etc/default/grub.d. |
| [`hosts-commented-loopback-alias`](incidents/hosts/hosts-commented-loopback-alias.json) | changed at effect | warning | none | none | none | An inline comment starts before the last loopback alias. |
| [`hosts-invalid-ipv6-literal`](incidents/hosts/hosts-invalid-ipv6-literal.json) | changed at effect | warning | none | none | none | An extra colon in the multicast address makes the local entry unreadable. |
| [`netplan-dhcp-off`](incidents/netplan/netplan-dhcp-off.json) | access-lost at effect | blocker | none | none | none | DHCP turned off with no static address in its place. |
| [`netplan-gateway-off-subnet`](incidents/netplan/netplan-gateway-off-subnet.json) | access-lost at effect | blocker | none | none | none | A static address whose gateway is typed off the subnet (10.0.3.2 for 10.0.2.2). |
| [`netplan-mac-typo`](incidents/netplan/netplan-mac-typo.json) | access-lost at effect | blocker | none | none | none | The interface's MAC address with its last two digits swapped, so no interface matches. |
| [`pam-module-typo`](incidents/pam/pam-module-typo.json) | access-lost at effect | blocker | none | none | none | A typo in the name of the module that checks passwords (pam_unx.so). |
| [`pam-sshd-module-missing`](incidents/pam/pam-sshd-module-missing.json) | changed at effect | warning | none | — | none | An isolated PAM service requires a module absent from the guest. |
| [`preload-missing-lib`](incidents/preload/preload-missing-lib.json) | changed at effect | warning | error | error | error | A library preloaded into every program that is not installed (libfaketime). |
| [`preload-world-writable`](incidents/preload/preload-world-writable.json) | exposed at effect | error | — | — | none | The empty synthetic marker has write permission for all users. |
| [`sshd-allowusers-nobody`](incidents/sshd/sshd-allowusers-nobody.json) | access-lost at effect | blocker | none | none | none | AllowUsers names only a user who does not exist, which leaves the admin out. |
| [`sshd-listen-foreign`](incidents/sshd/sshd-listen-foreign.json) | access-lost at effect | blocker | warning | warning | warning | ListenAddress names an address the machine does not have. |
| [`sshd-match-swallows-global`](incidents/sshd/sshd-match-swallows-global.json) | changed at effect | warning | none | none | none | A line meant to be global written after a Match block, with a keyword Match allows (MaxAuthTries). |
| [`sudoers-dropin-mode-only`](incidents/sudoers/sudoers-dropin-mode-only.json) | changed at effect | warning | — | error | error | A file in /etc/sudoers.d made writable by every user, by a change of mode alone. |
| [`sudoers-dropin-syntax`](incidents/sudoers/sudoers-dropin-syntax.json) | changed at effect | warning | blocker | blocker | blocker | A new drop-in whose rule lacks the colon after NOPASSWD. |
| [`sudoers-dropin-world-writable`](incidents/sudoers/sudoers-dropin-world-writable.json) | changed at effect | warning | — | — | none | The isolated drop-in has unsafe permission bits. |
| [`sudoers-main-world-writable`](incidents/sudoers/sudoers-main-world-writable.json) | changed at effect | warning | — | — | none | The isolated copy of the main sudoers policy has unsafe permission bits. |
| [`sudoers-no-sudo-rule`](incidents/sudoers/sudoers-no-sudo-rule.json) | access-lost at effect | blocker | none | none | none | The %sudo rule deleted; under the installed-server profile it is the admin's only way to root. |
| [`sysctl-file-max-typo`](incidents/sysctl/sysctl-file-max-typo.json) | changed at effect | warning | none | none | none | fs.file-max set to 1000, two zeros short of what was meant. |
| [`udev-key-typo`](incidents/udev/udev-key-typo.json) | changed at effect | warning | error | error | error | A typo in a key (ATRR for ATTR). |
| [`units-default-target-missing`](incidents/units/units-default-target-missing.json) | changed at boot | warning | — | none | — | default.target pointed at a unit that does not exist (multi-user.targt). |
| [`units-getty-masked`](incidents/units/units-getty-masked.json) | access-lost at boot | blocker | — | none | — | The serial console's getty masked; a masked unit cannot be restarted, so it shows at the next boot. |
| [`units-ssh-dropin-double-exec`](incidents/units/units-ssh-dropin-double-exec.json) | access-lost at boot | blocker | — | error | error | A drop-in for ssh.service that sets ExecStart without clearing it first (ExecStart=), so the service has two. |

## Mutant coverage

Seed `m6-step10-v1` covered 26 regular files in the guest graph. The 1,064 checks comprised 709 changed content inputs, 331 neutral inputs, 20 mode changes and 4 owner changes. 422 changed content inputs produced neither an added finding nor a note. Their service effects are unknown. The archive includes a seeded review of ten such inputs in `sample-review.md`.

## Provenance

- Ubuntu 24.04, image SHA-256 `6a81c37564db9b1ee84e141922625e1d7c5b389b99bb3c572e0243607d5bb4d2`, provision revision `1`, profile `installed-server-1`.
- Package `0.5.99+git138.20261202190818.ba5a665`, SHA-256 `14fc54506a20b169b2a596352e389793a6831c61598af99e37086f2140b1a5e4`. Packaged executable SHA-256 `841edb9da93426fbfe6302a70a1e545bfe58ae47642ac3a57e0eb7302b7e09c0`.
- Frozen truth archive `eval-20261203T081506Z-f3615870837a117f3fb3ae17`.
- Catalogue measurements `eval-20261203T113105Z-step8-remaining-MnY9`. The archive includes the 85-case CSV, individual restore decisions and references to earlier batches.
- Mutant measurements `eval-20261203T114725Z-step10-factory-0Jik`. The guest replay regenerated the inventory and the host replay recomputes findings from the archived checks.
