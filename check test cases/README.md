# SmartConfig rescue drills

Can you recover a VM after a bad edit to `/etc/fstab`? These three drills use one empty mount point. Two make a required mount fail in different ways. The third checks whether the same typo can be present while Ubuntu boots normally.

> [!IMPORTANT]
> Run these drills inside a **disposable Ubuntu 24.04 amd64 VM**. Use GRUB, a plain ext4 root partition with `/var` on it, and a hypervisor with snapshots. Open the VM console and make sure you can authenticate at its maintenance prompt. SSH alone is insufficient when a boot fails.

| Drill | Edit | Expected normal boot |
| --- | --- | --- |
| [1 · Invalid size](#drill-1-invalid-size) | Give a required tmpfs an invalid size | Required mount fails |
| [2 · Wrong object type](#drill-2-wrong-object-type) | Bind a regular file onto a directory | Required mount fails |
| [3 · Manual mount](#drill-3-manual-mount) | Add `noauto` to the first drill | Boots with the mount inactive |

## Prepare a known-good starting point

1. Install the recovery update **inside the VM**. `dpkg --print-architecture` should print `amd64`. Reboot the VM normally once after installation, then check that `systemctl is-active scd` prints `active` and `sudo sc status` shows a last healthy boot. [Download the recovery installer](https://github.com/NikhilSah27/SmartConfig/releases/download/recovery-2026.12.04/smartconfig_0.6.99%2Bgit15.20261204011610.4c7c18d_amd64.deb) · [Installation instructions](https://github.com/NikhilSah27/SmartConfig/releases/tag/recovery-2026.12.04)
2. With the VM healthy, create the two disposable paths and save the working fstab.

   ```sh
   sudo mkdir -p /mnt/scdrill
   sudo touch /srv/scdrill-source-file
   sudo sc snapshot -q /etc/fstab -m "before rescue drill" | sudo tee /root/scdrill-good-id
   sha256sum /etc/fstab | sudo tee /root/scdrill-fstab.sha256
   systemctl --failed
   ```

3. Write down the snapshot ID and any already-failed units. Take a **hypervisor snapshot** named `before-sc-drill`. The SmartConfig ID restores one file. The hypervisor snapshot resets the whole VM between drills or gets you back in if the rescue shell is inaccessible.

## Pick one edit

Start each drill from `before-sc-drill`. Run `sudoedit /etc/fstab` **in the VM** and append exactly one of the lines below. Keep all existing entries.

### Drill 1. Invalid size

```fstab
tmpfs /mnt/scdrill tmpfs size=bogus 0 0
```

**Look for** a failed `mnt-scdrill.mount` during normal startup. The kernel cannot use `bogus` as a tmpfs size. This is the simplest drill to try first.

### Drill 2. Wrong object type

```fstab
/srv/scdrill-source-file /mnt/scdrill none bind 0 0
```

**Look for** a required mount failure even though both paths exist. In the M6 guest, the mount command reported `Not a directory`.

### Drill 3. Manual mount

```fstab
tmpfs /mnt/scdrill tmpfs noauto,size=bogus 0 0
```

**Look for** a healthy normal boot. With `noauto`, systemd leaves the mount out of the normal boot dependencies. After login, `mountpoint /mnt/scdrill` should report that the path is not a mount point. Leave it unmounted and reset the VM to the snapshot when finished.

## Boot and observe

After saving your one edit, run these commands in the VM. Wait until the log shows a **new** version of `/etc/fstab`, and note what the checker reports. A checker warning, a failed boot and a successful restore are three separate observations.

```sh
sudo sc log /etc/fstab
sudo sc check /etc/fstab
```

Run `sudo systemctl reboot` and watch the **normal Ubuntu boot** in the console. For drills 1 and 2, record any mount error or emergency prompt. If you reach a login prompt, check `systemctl status mnt-scdrill.mount` and `systemctl --failed` before deciding the boot was healthy. For drill 3, record the normal boot and mount status.

## Recover the file

For drills 1 and 2, reboot from the emergency console or the hypervisor, select **SmartConfig rescue** in GRUB, and authenticate if prompted. At the rescue shell, run:

```sh
sc status --console
```

Record whether the report identifies `/etc/fstab` and recommends the known-good content. The ID in your report belongs to your VM. If the report gives no recipe, mark diagnosis as missed. You can still test restoration using the ID you saved during setup.

```sh
mount -o remount,rw /
sc restore "$(cat /root/scdrill-good-id)"
sha256sum -c /root/scdrill-fstab.sha256
```

When the checksum prints **`/etc/fstab: OK`**, finish the repair:

```sh
sync
systemctl daemon-reload
systemctl reboot
```

Choose the normal **Ubuntu** entry. Confirm that `systemctl --failed` shows no new failed units and `sudo sc status` records a healthy boot. If the checksum differs or the rescue entry is unreachable, record where the drill stopped and revert the hypervisor snapshot.

After a successful repair with the recovery update, run `sudo sc report --path /etc/fstab` and select the latest restore. Its diff should show that the drill line was removed.

## Record your result

| Drill | What did `sc check` say? | What happened at normal boot? | Did rescue name the file and a good version? | Checksum OK? | Healthy boot after repair? |
| --- | --- | --- | --- | --- | --- |
| 1 · Invalid size | | | | | |
| 2 · Wrong object type | | | | | |
| 3 · Manual mount | | | N/A | N/A | N/A |

## Results with the recovery update

On 4 December 2026, all three drills passed on separate Ubuntu 24.04.5 amd64 UEFI guests using the released package.

| Drill | Checker | Observed outcome |
| --- | --- | --- |
| Invalid tmpfs size | Blocker | Required mount failed. The suggested snapshot restored the original fstab checksum. Normal boot recovered. |
| File bound onto a directory | Blocker | Required mount failed. The suggested snapshot restored the original fstab checksum. Normal boot recovered. |
| Invalid size with `noauto` | Warning | Normal boot stayed healthy. The edited fstab remained in place and the mount stayed inactive. |

The two repairs appeared in `sc report` after reboot. Three additional guests exercised an emptied service configuration, a deleted service configuration and a blank GRUB menu. Each recovered the original checksum and a healthy boot. The GRUB case required offline recovery. [All release test results](https://github.com/NikhilSah27/SmartConfig/releases/download/recovery-2026.12.04/recovery-test-results.json)

## Historical results with the original M6 installer

On 3 December 2026 we downloaded the M6 release asset and these drill inputs from GitHub. Each completed case used a fresh Ubuntu 24.04.5 amd64 VM with UEFI, verified the installed binary, and established a healthy boot before the edit. The watcher recorded all three edits. [Tested guide revision](https://github.com/NikhilSah27/SmartConfig/blob/06bbfe9d99704b88d050366398989f4b8770e45c/check%20test%20cases/README.md)

| Drill | What happened | Outcome |
| --- | --- | --- |
| Invalid tmpfs size | `sc check` reported no problems. The next boot failed on `mnt-scdrill.mount`. The rescue report listed `/etc/fstab` as changed and gave no restore command. | Restored using the ID saved during setup. The checksum matched in rescue and after a healthy normal reboot. |
| File bound onto a directory | `sc check` reported no problems. The required mount failed on the next boot. The rescue report listed the changed fstab and gave no restore command. | Restored using the saved ID. The checksum matched in rescue and after a healthy normal reboot. |
| Manual mount with `noauto` | `sc check` reported no problems. Ubuntu booted normally with the edited fstab still in place and `/mnt/scdrill` unmounted. | Healthy control boot with zero failed units. |

Both repaired guests had zero failed units. The first automated attempts stopped when the rescue report returned exit code 2. After updating the test runner to capture that diagnostic and continue, both drills completed using the same released package. These three measurements cover UEFI. The separate M6 release scenario also tested BIOS. [M6 recovery evaluation](https://github.com/NikhilSah27/SmartConfig/blob/m6-release-evidence/eval/M6_RELEASE.md)
