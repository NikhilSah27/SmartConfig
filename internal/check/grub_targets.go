//go:build linux

package check

import (
	"bytes"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
)

// A literal Ubuntu entry can be inspected without interpreting GRUB commands.
// Keep each line number so a finding identifies the reference, even for a
// multi-image initrd command.
type menuRef struct {
	command, path string
	line          int
}

var menuPath = regexp.MustCompile(`^/[a-zA-Z0-9_.+/-]+$`)
var ubuntuEntry = regexp.MustCompile(`'gnulinux-simple-[a-fA-F0-9-]+' \{$`)

func ubuntuMenuRefs(data []byte) (string, []menuRef) {
	lines := strings.Split(string(data), "\n")
	if !grubDefaultIsZero(lines) {
		return "", nil
	}
	generator, entry, hint, alternative := false, false, false, false
	var uuid string
	var refs []menuRef
	kernel := false
	for n, raw := range lines {
		line := strings.TrimSpace(raw)
		if !entry {
			switch {
			case line == "### BEGIN /etc/grub.d/10_linux ###":
				generator = true
			case line == "### END /etc/grub.d/10_linux ###" || strings.HasPrefix(line, "submenu "):
				return "", nil
			case strings.HasPrefix(line, "menuentry "):
				if !generator || !ubuntuEntry.MatchString(line) {
					return "", nil
				}
				entry = true
			}
			continue
		}
		words := strings.Fields(line)
		if len(words) == 0 || strings.HasPrefix(line, "#") {
			continue
		}
		switch {
		case line == "if [ x$grub_platform = xxen ]; then insmod xzio; insmod lzopio; fi":
		case line == "if [ x$feature_platform_search_hint = xy ]; then" && !hint && uuid == "":
			hint = true
		case line == "else" && hint && !alternative && uuid != "":
			alternative = true
		case line == "fi" && hint && alternative:
			hint = false
		case words[0] == "search":
			if len(words) < 5 || strings.Join(words[1:4], " ") != "--no-floppy --fs-uuid --set=root" {
				return "", nil
			}
			for _, w := range words[4 : len(words)-1] {
				if !strings.HasPrefix(w, "--hint-") || strings.ContainsAny(w, ";$|&\\") {
					return "", nil
				}
			}
			id := strings.ToLower(words[len(words)-1])
			if !grubUUID.MatchString(id) || (uuid != "" && id != uuid) || kernel {
				return "", nil
			}
			uuid = id
		case hint:
			return "", nil
		case words[0] == "linux" || words[0] == "linuxefi" || words[0] == "initrd" || words[0] == "initrdefi":
			if uuid == "" || len(words) < 2 || strings.ContainsAny(line, ";|&\\") {
				return "", nil
			}
			paths := words[1:]
			if strings.HasPrefix(words[0], "linux") {
				if kernel {
					return "", nil
				}
				kernel = true
				paths = paths[:1]
			} else if !kernel {
				return "", nil
			}
			for _, p := range paths {
				if !menuPath.MatchString(p) || filepath.Clean(p) != p || p == "/" {
					return "", nil
				}
				refs = append(refs, menuRef{words[0], p, n + 1})
			}
		case line == "}":
			if kernel && len(refs) > 1 {
				return uuid, refs
			}
			return "", nil
		case words[0] == "set" && len(words) == 2 && strings.HasPrefix(words[1], "root=") && uuid == "":
		case words[0] == "recordfail" || words[0] == "load_video" || words[0] == "gfxmode" || words[0] == "insmod" || words[0] == "echo":
			if strings.ContainsAny(line, ";|&\\") {
				return "", nil
			}
		default:
			return "", nil
		}
	}
	return "", nil
}

// Only map GRUB's absolute paths onto a mounted whole filesystem with the
// matching UUID. Subvolume roots, a missing separate /boot, and directories
// below a mount cannot establish that a kernel is absent on the boot volume.
func grubVolume(root *os.Root, uuid string) (string, bool) {
	var device syscall.Stat_t
	if syscall.Stat(filepath.Join("/dev/disk/by-uuid", uuid), &device) != nil || device.Mode&syscall.S_IFMT != syscall.S_IFBLK {
		return "", false
	}
	table, err := os.ReadFile("/proc/self/mountinfo")
	if err != nil {
		return "", false
	}
	for _, rel := range []string{"boot", "."} {
		info, err := root.Stat(rel)
		if err != nil || uint64(info.Sys().(*syscall.Stat_t).Dev) != uint64(device.Rdev) {
			continue
		}
		want := filepath.Join(root.Name(), rel)
		for _, line := range strings.Split(string(table), "\n") {
			f := strings.Fields(line)
			if len(f) > 5 && f[3] == "/" && Unmangle(f[4]) == want {
				return rel, true
			}
		}
	}
	return "", false
}

// GrubTargets checks the files referenced by the normal Ubuntu entry.
// A note means that this menu or volume could not be assessed.
func GrubTargets(root *os.Root, data []byte) ([]Finding, string) {
	uuid, refs := ubuntuMenuRefs(data)
	if len(refs) == 0 {
		return nil, "normal Ubuntu entry or default selection is unverified"
	}
	if f, err := root.OpenFile("boot/grub/grubenv", os.O_RDONLY|syscall.O_NONBLOCK, 0); err == nil {
		defer f.Close()
		fi, err := f.Stat()
		if err != nil || !fi.Mode().IsRegular() || fi.Size() != 1024 {
			return nil, "GRUB environment and menu selection are unverified"
		}
		env, err := io.ReadAll(io.LimitReader(f, 1025))
		if err != nil || !bytes.HasPrefix(env, []byte("# GRUB Environment Block\n")) {
			return nil, "GRUB environment and menu selection are unverified"
		}
		for _, line := range strings.Split(string(env), "\n") {
			key, value, ok := strings.Cut(line, "=")
			if ok && value != "" && (key == "next_entry" || key == "initrdfail") {
				return nil, "pending GRUB selection is unverified"
			}
		}
	} else if !errors.Is(err, fs.ErrNotExist) {
		return nil, "GRUB environment and menu selection are unverified"
	}
	base, ok := grubVolume(root, uuid)
	if !ok {
		return nil, "GRUB boot volume " + uuid + " is unverified"
	}
	// Linux can hide part of the GRUB volume under a later mount. The live
	// path cannot then prove what GRUB saw underneath it.
	table, err := os.ReadFile("/proc/self/mountinfo")
	if err != nil {
		return nil, "GRUB target mounts are unverified"
	}
	dir := filepath.Join(root.Name(), base)
	for _, line := range strings.Split(string(table), "\n") {
		f := strings.Fields(line)
		if len(f) < 5 {
			continue
		}
		mount := Unmangle(f[4])
		if !strings.HasPrefix(mount, strings.TrimSuffix(dir, "/")+"/") || mount == dir {
			continue
		}
		for _, ref := range refs {
			p := filepath.Join(dir, ref.path)
			if p == mount || strings.HasPrefix(p, mount+"/") {
				return nil, "another mount covers a GRUB target; its on-disk path is unverified"
			}
		}
	}
	return checkMenuRefs(root, base, refs)
}

func checkMenuRefs(root *os.Root, base string, refs []menuRef) ([]Finding, string) {
	var findings []Finding
	var note string
	for _, ref := range refs {
		p := filepath.Join(base, strings.TrimPrefix(ref.path, "/"))
		fi, err := root.Stat(p)
		switch {
		case errors.Is(err, fs.ErrNotExist) || errors.Is(err, syscall.ENOTDIR):
			findings = append(findings, Finding{Rule: "grub-menu-target", Severity: Error, Line: ref.line, Key: ref.path, Text: fmt.Sprintf("Ubuntu entry: %s references missing %s", ref.command, ref.path)})
		case err != nil:
			note = "one or more GRUB target paths are unverified"
		case !fi.Mode().IsRegular() || fi.Size() == 0:
			findings = append(findings, Finding{Rule: "grub-menu-target", Severity: Error, Line: ref.line, Key: ref.path, Text: fmt.Sprintf("Ubuntu entry: %s requires a nonempty file at %s", ref.command, ref.path)})
		}
	}
	return findings, note
}
