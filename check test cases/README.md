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

1. Install the tested M6 package **inside the VM**. `dpkg --print-architecture` should print `amd64`. Reboot the VM normally once after installation, then check that `systemctl is-active scd` prints `active` and `sudo sc status` shows a last healthy boot. [Download the M6 installer](https://github.com/NikhilSah27/SmartConfig/releases/download/m6/smartconfig_0.5.99%2Bgit150.20261203180719.c2a1f81_amd64.deb) · [Installation instructions](https://github.com/NikhilSah27/SmartConfig/releases/tag/m6)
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

## Record your result

| Drill | What did `sc check` say? | What happened at normal boot? | Did rescue name the file and a good version? | Checksum OK? | Healthy boot after repair? |
| --- | --- | --- | --- | --- | --- |
| 1 · Invalid size | | | | | |
| 2 · Wrong object type | | | | | |
| 3 · Manual mount | | | N/A | N/A | N/A |

**What we verified.** In a running Ubuntu 24.04 amd64 guest with the released M6 package, systemd required the first two mounts and both failed when started. It omitted the third from the normal boot requirements. SmartConfig restored the original fstab checksum after each edit. The reboot outcomes above are expectations for these three drills. The separate M6 release test exercised an actual failed boot, GRUB rescue, fstab restore and two healthy boots on both UEFI and BIOS. [M6 recovery evaluation](https://github.com/NikhilSah27/SmartConfig/blob/m6-release-evidence/eval/M6_RELEASE.md)
