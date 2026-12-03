//go:build linux

package check

import (
	"bytes"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"syscall"

	"smartconfig/internal/fsutil"
)

var (
	grubUUID       = regexp.MustCompile(`^[[:xdigit:]]{8}-[[:xdigit:]]{4}-[[:xdigit:]]{4}-[[:xdigit:]]{4}-[[:xdigit:]]{12}$`)
	grubLiteral    = regexp.MustCompile(`^[A-Za-z0-9_./:,=@%+ -]*$`)
	grubSelection  = regexp.MustCompile(`\bdefault\b|(?:^|[;[:space:]])(?:set|unset)[[:space:]]+[^=;[:space:]]*\$`)
	grubUnquote    = strings.NewReplacer("'", "", "\"", "", "\\", "")
	grubAssignment = regexp.MustCompile(`^([A-Za-z_][A-Za-z0-9_]*)=(.*)$`)
	// An unrelated setting assigned the output of one command substitution
	// (Ubuntu's GRUB_DISTRIBUTOR). Its subshell cannot assign our variables.
	grubSubstitution = regexp.MustCompile("^`[^`\\\\]*`$")
)

func checkGrubRoot(in input) []Finding {
	if !bytes.Contains(in.data, []byte("root=UUID=")) {
		return nil
	}
	// Anchor the inventory to the block device actually mounted at /.
	// Containers, absent udev links, broken links and ambiguous roots give
	// no evidence that a referenced UUID is missing.
	var mounted syscall.Stat_t
	if syscall.Stat("/", &mounted) != nil {
		return nil
	}
	root, ids := grubDiskInventory("/dev/disk/by-uuid", uint64(mounted.Dev), syscall.Stat)
	return grubRootFinding(in, "/etc/default", root, ids)
}

func grubDiskInventory(dir string, mounted uint64, stat func(string, *syscall.Stat_t) error) (string, map[string]bool) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return "", nil
	}
	ids := make(map[string]bool)
	root := ""
	for _, e := range entries {
		var device syscall.Stat_t
		if stat(filepath.Join(dir, e.Name()), &device) != nil || device.Mode&syscall.S_IFMT != syscall.S_IFBLK {
			return "", nil
		}
		id := strings.ToLower(e.Name())
		ids[id] = true
		if uint64(device.Rdev) == mounted {
			if root != "" {
				return "", nil
			}
			root = id
		}
	}
	return root, ids
}

type grubRootArg struct {
	value       string // Whole root= argument, including a non-UUID override.
	line        int    // Zero if it comes from a different file.
	unknownBoot bool   // Effective arguments may select another root handler.
}

// The kernel takes the last root= argument. Keep an override even when
// it is a form we cannot resolve.
func lastGrubRoot(args string, line int) grubRootArg {
	var root grubRootArg
	for _, word := range strings.Fields(args) {
		if word == "--" {
			break // remaining words go to init
		}
		switch {
		case strings.HasPrefix(word, "root="):
			root.value, root.line = word, line
			if !strings.HasPrefix(word, "root=UUID=") {
				root.unknownBoot = true
			}
		case word == "ro", word == "rw", word == "quiet", word == "splash",
			word == "no_timer_check", strings.HasPrefix(word, "console="):
			// These options leave selection of the local root to root=.
		default:
			// Initramfs handlers can bypass root= (boot=nfs, nfsroot=,
			// live images and site-specific options). Do not guess.
			root.unknownBoot = true
		}
	}
	return root
}

func grubRootFinding(in input, defaults string, current string, ids map[string]bool) []Finding {
	if !grubUUID.MatchString(current) || !ids[current] {
		return nil
	}
	var arg grubRootArg
	switch {
	case in.path == "/boot/grub/grub.cfg":
		arg = grubMenuRoot(string(in.data), current)
	case in.path == "/etc/default/grub" || filepath.Dir(in.path) == "/etc/default/grub.d":
		arg = grubDefaultRoot(in, defaults)
	}
	id, ok := strings.CutPrefix(arg.value, "root=UUID=")
	if !ok || arg.unknownBoot || arg.line == 0 || !grubUUID.MatchString(id) || ids[strings.ToLower(id)] {
		return nil
	}
	return []Finding{{Rule: "grub-cmdline-root", Severity: Blocker, Line: arg.line, Key: strings.ToLower(id),
		Text: "the Linux root UUID " + id + " is absent from the local disk inventory, so the kernel cannot mount that root"}}
}

// Scan past the first menuentry. GRUB executes later top-level commands
// before selecting the default. Accept the standard one-shot header and
// its saved-entry read, and decline any additional selection expression.
func grubDefaultIsZero(lines []string) bool {
	zero, oneShot := false, false
	for i, raw := range lines {
		line := strings.TrimSpace(raw)
		if strings.HasPrefix(line, "#") {
			continue
		}
		if strings.HasSuffix(line, "\\") {
			return false
		}
		switch line {
		case `set default="0"`, "set default=0":
			if zero {
				return false
			}
			zero = true
		case `set default="${next_entry}"`:
			if oneShot || i == 0 || strings.TrimSpace(lines[i-1]) != `if [ "${next_entry}" ] ; then` {
				return false
			}
			oneShot = true
		case `set prev_entry="${default}"`: // reads the current setting
		default:
			if grubSelection.MatchString(grubUnquote.Replace(line)) {
				return false
			}
		}
	}
	return zero
}

// grubMenuRoot recognizes the first, normal entry emitted by 10_linux
// for this installation. Other operating systems, submenus, dynamic
// kernel arguments and conditional Linux commands are outside this rule.
func grubMenuRoot(data, current string) grubRootArg {
	lines := strings.Split(data, "\n")
	if !grubDefaultIsZero(lines) {
		return grubRootArg{}
	}
	inLinux, inEntry := false, false
	var arg grubRootArg
	for i, raw := range lines {
		line := strings.TrimSpace(raw)
		if !inEntry {
			switch {
			case line == "### BEGIN /etc/grub.d/10_linux ###":
				inLinux = true
			case line == "### END /etc/grub.d/10_linux ###":
				return grubRootArg{}
			case strings.HasPrefix(line, "submenu "):
				return grubRootArg{}
			case strings.HasPrefix(line, "menuentry "):
				if !inLinux || !strings.HasSuffix(line, "'gnulinux-simple-"+current+"' {") {
					return grubRootArg{}
				}
				inEntry = true
			}
			continue
		}
		words := strings.Fields(line)
		if len(words) == 0 || strings.HasPrefix(line, "#") {
			continue
		}
		switch words[0] {
		case "}":
			if line == "}" {
				return arg
			}
			return grubRootArg{}
		case "linux", "linuxefi":
			if arg.line != 0 || len(words) < 3 || !strings.HasPrefix(words[1], "/") || !grubLiteral.MatchString(strings.Join(words[1:], " ")) {
				return grubRootArg{}
			}
			arg = lastGrubRoot(strings.Join(words[2:], " "), i+1)
			if arg.line == 0 {
				return grubRootArg{}
			}
		case "if":
			// The generator's one-line platform check loads decompression modules.
			if line != "if [ x$grub_platform = xxen ]; then insmod xzio; insmod lzopio; fi" {
				return grubRootArg{}
			}
		case "recordfail", "load_video", "gfxmode", "insmod", "search", "echo", "initrd", "initrdefi":
			if strings.ContainsAny(line, ";|&\\") {
				return grubRootArg{}
			}
		default:
			return grubRootArg{}
		}
	}
	return grubRootArg{}
}

// Look only at straight-line assignments in sourcing order. An unreadable
// sibling or shell control flow makes the result uncertain. Never source a
// file. The file being checked may be a candidate or a stored version.
func grubDefaultRoot(in input, defaults string) grubRootArg {
	names, err := os.ReadDir(filepath.Join(defaults, "grub.d"))
	if err != nil && !os.IsNotExist(err) {
		return grubRootArg{}
	}
	paths := []string{"grub"}
	target := strings.TrimPrefix(in.path, "/etc/default/")
	for _, e := range names {
		if strings.HasSuffix(e.Name(), ".cfg") && !strings.HasPrefix(e.Name(), ".") {
			paths = append(paths, "grub.d/"+e.Name())
		}
	}
	if !slices.Contains(paths, target) {
		paths = append(paths, target)
		slices.Sort(paths)
	}
	if len(paths) > 64 {
		return grubRootArg{}
	}
	vars := map[string]grubRootArg{}
	selection := "0"
	totalBytes := 0
	for _, path := range paths {
		data := in.data
		if path != target {
			data, _, err = fsutil.ReadWithMeta(filepath.Join(defaults, path))
			if err != nil {
				return grubRootArg{}
			}
		}
		totalBytes += len(data)
		if totalBytes > fsutil.MaxSize {
			return grubRootArg{}
		}
		for i, row := range strings.Split(string(data), "\n") {
			line := strings.Trim(row, " \t")
			if line == "" || strings.HasPrefix(line, "#") {
				continue
			}
			m := grubAssignment.FindStringSubmatch(line)
			if m == nil {
				return grubRootArg{}
			}
			name, value := m[1], m[2]
			quoted := len(value) >= 2 && (value[0] == '"' || value[0] == '\'') && value[len(value)-1] == value[0]
			if quoted {
				value = value[1 : len(value)-1]
			} else if strings.ContainsAny(value, " \t") && !grubSubstitution.MatchString(value) {
				return grubRootArg{}
			}
			cmdline := name == "GRUB_CMDLINE_LINUX" || name == "GRUB_CMDLINE_LINUX_DEFAULT"
			// A common drop-in appends options to the existing value,
			// preserving its root unless the appended text supplies one.
			appendPrior := false
			if cmdline && strings.HasPrefix(m[2], "\"") && quoted {
				for _, prefix := range []string{"${" + name + ":+$" + name + " }", "$" + name + " ", "${" + name + "} "} {
					if strings.HasPrefix(value, prefix) {
						value = strings.TrimPrefix(value, prefix)
						appendPrior = true
						break
					}
				}
			}
			if !grubLiteral.MatchString(value) {
				if !cmdline && name != "GRUB_DEFAULT" && !quoted && grubSubstitution.MatchString(value) {
					continue
				}
				return grubRootArg{}
			}
			if name == "GRUB_DEFAULT" {
				selection = value
			}
			if !cmdline {
				continue
			}
			// A separator in either setting changes the interpretation of
			// all following arguments, including the other setting.
			if slices.Contains(strings.Fields(value), "--") {
				return grubRootArg{}
			}
			n := 0
			if path == target {
				n = i + 1
			}
			arg := lastGrubRoot(value, n)
			if appendPrior {
				prev := vars[name]
				if arg.value == "" {
					arg.value, arg.line = prev.value, prev.line
				}
				arg.unknownBoot = arg.unknownBoot || prev.unknownBoot
			}
			vars[name] = arg
		}
	}
	if selection != "0" {
		return grubRootArg{}
	}
	common, normal := vars["GRUB_CMDLINE_LINUX"], vars["GRUB_CMDLINE_LINUX_DEFAULT"]
	if common.unknownBoot || normal.unknownBoot {
		return grubRootArg{}
	}
	if normal.value != "" {
		return normal
	}
	return common
}
