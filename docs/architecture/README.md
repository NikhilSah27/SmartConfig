# SmartConfig architecture

SmartConfig keeps a local history of configuration changes on an Ubuntu machine. When a boot fails, the rescue shell can use that history to show what changed after the last healthy boot and restore a saved version. This guide follows the released **M6** package for Ubuntu 24.04 amd64. [Tagged source](https://github.com/NikhilSah27/SmartConfig/tree/m6) · [Try the rescue drills](../../check%20test%20cases/README.md)

## System overview

```mermaid
flowchart TB
    accTitle: SmartConfig on one Ubuntu machine
    user["Operator"] --> cli["sc commands"]
    files["Watched configuration files"] -->|changes| watcher["scd.service · sc watch"]
    cli -->|check or edit| checks["Configuration checkers"]
    watcher -->|check recorded changes| checks
    cli <-->|save and read versions| history[("Local snapshot store")]
    watcher -->|record versions| history
    boot["systemd boot services"] -->|record boot verdicts| boots[("Boot history")]
    grub["GRUB rescue entry"] -->|starts| rescue["Rescue shell and sc status"]
    history --> rescue
    boots --> rescue
    rescue -->|operator runs sc restore| files
```

The package installs one executable, `/usr/sbin/sc`. The operator, the watcher service, and the boot services invoke different commands of that executable. The store and boot history live on the machine, by default under `/var/lib/smartconfig`.

| Follow a change | Diagram |
| --- | --- |
| Someone edits a watched file with their usual editor | [Recording and storage](#recording-and-storage) |
| An operator wants to catch a problem before saving | [Configuration checks](#configuration-checks) |
| Ubuntu fails to boot after an edit | [Boot and rescue](#boot-and-rescue) |
| A developer wants to know how recovery is verified | [The QEMU test lab](#the-qemu-test-lab) |

## Recording and storage

```mermaid
flowchart TB
    accTitle: How file versions are recorded and read
    event["inotify events"] --> watch["Watcher"]
    scan["Startup and later rescans"] --> watch
    watch -->|in-scope path| capture["Capture file state"]
    capture --> db[("changes.db · SQLite history")]
    capture -->|restorable regular file| blobs[("objects/ · content by SHA-256")]
    db -->|version ID| read["sc log, cat, diff or restore"]
    blobs -->|saved bytes when needed| read
```

For a regular file such as `/etc/fstab`, the history row records the path and metadata and refers to saved content. Multiple versions can share identical bytes. A symlink row records its target, a deletion records absence, and a fingerprint-only path keeps a digest. A digest alone cannot supply the original bytes for a restore. [Watch scope](https://github.com/NikhilSah27/SmartConfig/blob/m6/internal/scope/default.scope) · [Recording logic](https://github.com/NikhilSah27/SmartConfig/blob/m6/internal/store/record.go)

## Configuration checks

```mermaid
sequenceDiagram
    accTitle: What happens before sc edit saves a changed file
    actor User as Operator
    participant CLI as sc edit
    participant Check as Checker
    participant Disk as File and store
    User->>CLI: Edit a temporary copy
    CLI->>Check: Check original and edited content
    Check-->>CLI: Findings and incomplete-check notes
    alt New error or blocker
        CLI-->>User: Edit again, save anyway, or quit
        opt Operator chooses save anyway
            CLI->>Disk: Write and record the edit
        end
    else Warnings only or no new findings
        CLI->>Disk: Write and record the edit
    end
```

The file graph maps paths to checkers. A checker can run built-in rules and, where available, a system validator. `sc check` prints the result for inspection. For changes made outside `sc edit`, the watcher checks **after** recording the change and can report new findings to the journal. A clean check cannot guarantee a healthy boot. [File graph](https://github.com/NikhilSah27/SmartConfig/blob/m6/internal/check/default.graph) · [Edit decisions](https://github.com/NikhilSah27/SmartConfig/blob/m6/cmd/sc/edit.go) · [Watcher checks](https://github.com/NikhilSah27/SmartConfig/blob/m6/internal/watch/checker.go)

## Boot and rescue

```mermaid
flowchart TD
    accTitle: Boot tracking and operator-led rescue
    normal["Normal Ubuntu boot"] --> seen["sc boot seen records the boot and sets the pending flag"]
    seen --> verdict{"Healthy verdict recorded?"}
    verdict -->|Yes| healthy["Save healthy boot and clear pending flag"]
    verdict -->|No| next["Next GRUB boot checks pending and recordfail"]
    normal -.->|failure before sc boot seen| next
    next -->|failure flag set| menu["Show boot menu"]
    menu -->|operator selects SmartConfig rescue| shell["Start rescue.target with fstab ignored and root read-only"]
    shell --> report["sc status compares current history with the last healthy boot"]
    report -->|operator chooses a saved version| restore["Remount writable and run sc restore"]
    restore -->|reboot into Ubuntu| normal
```

The boot verdict checks whether local filesystems are active and whether emergency or rescue mode is active. It records the failed-unit count alongside that decision. [Boot health rules](https://github.com/NikhilSah27/SmartConfig/blob/m6/internal/boot/boot.go)

The rescue report can list a changed file even when it cannot recommend an undo. If you recorded a known-good ID, you can select that version yourself. Restore checks the destination and mount state, preserves the previous state where applicable, and writes the saved file. A successful file write and a healthy subsequent boot are separate checks.

GRUB still has to load a kernel that can reach the root filesystem. The M6 firmware tests demonstrate this limit: a bad root UUID shared by the normal and rescue entries stopped both in initramfs. [GRUB entry](https://github.com/NikhilSah27/SmartConfig/blob/m6/scripts/42_smartconfig) · [Boot verdict](https://github.com/NikhilSah27/SmartConfig/blob/m6/cmd/sc/boot.go) · [Restore command](https://github.com/NikhilSah27/SmartConfig/blob/m6/cmd/sc/restore.go)

## The QEMU test lab

```mermaid
flowchart TB
    accTitle: Recovery verification in a disposable guest
    driver["Host test runner"] -->|starts| guest["Disposable Ubuntu VM"]
    pkg["Candidate .deb"] -->|installed in| guest
    guest --> good["Record healthy boot and stock file"]
    good --> change["Apply one configuration change"]
    change --> observe["Observe normal boot and console"]
    observe -->|recovery drill| repair["Select rescue and restore"]
    repair --> verify["Compare file hash and verify a healthy boot"]
    observe -->|healthy control| control["Verify normal boot and expected mount state"]
```

The lab runs on the developer's host. A fresh writable overlay keeps each guest's changes isolated from the reference image. A console observation can establish that a mount failed; the original checksum and a subsequent healthy boot establish recovery. The release evaluation records which cases ran on UEFI and BIOS. [QEMU lab](https://github.com/NikhilSah27/SmartConfig/blob/m6/lab/README.md) · [M6 results](https://github.com/NikhilSah27/SmartConfig/blob/m6-release-evidence/eval/M6_RELEASE.md)
