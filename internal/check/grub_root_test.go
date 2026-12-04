//go:build linux

package check

import (
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"testing"
)

func TestGrubCmdlineRoot(t *testing.T) {
	t.Setenv("SC_HOME", t.TempDir())
	read := func(path string) string {
		t.Helper()
		b, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		return string(b)
	}
	stock := "../../eval/guest"
	main := read(stock + "/etc/default/grub")
	cfg := read(stock + "/boot/grub/grub.cfg")
	cloud := read(stock + "/etc/default/grub.d/50-cloudimg-settings.cfg")
	lab := read("../../lab/guest/60-sclab.cfg")
	const root = "1bfefdfb-34c9-46c7-854f-399d0a1dea04"
	const missing = "1bfefdfb-34c9-46c7-854f-399d0a1dea05"
	bad := "root=UUID=" + missing
	mainBad := strings.Replace(main, `GRUB_CMDLINE_LINUX=""`, `GRUB_CMDLINE_LINUX="`+bad+`"`, 1)
	cfgBad := strings.Replace(cfg, "root=UUID="+root+" ro", bad+" ro", 1)
	// A second explicitly named, bootable entry can be selected after
	// the original entry has already been declared.
	alternate := cfgBad + "\nmenuentry 'working' {\n linux /vmlinuz root=UUID=" + root + " ro\n initrd /initrd.img\n}\n"
	for _, tc := range []struct {
		name, path, data, later string
		want                    bool
	}{
		{"grub-cmdline-root-wrong", "/etc/default/grub", mainBad, "", true},
		{"grub-cfg-root-wrong", "/boot/grub/grub.cfg", cfgBad, "", true},
		{"late alternate entry", "/boot/grub/grub.cfg", alternate + "set  default=working\n", "", false},
		{"inline alternate selection", "/boot/grub/grub.cfg", alternate + "if true; then set default=working; fi\n", "", false},
		{"bare alternate selection", "/boot/grub/grub.cfg", alternate + "default=working\n", "", false},
		{"late one-shot write", "/boot/grub/grub.cfg", alternate + `set default="${next_entry}"`, "", false},
		{"quoted alternate selection", "/boot/grub/grub.cfg", alternate + `set "default=working"`, "", false},
		{"continued selection", "/boot/grub/grub.cfg", alternate + "set def\\\nault=working\n", "", false},
		{"dynamic assignment name", "/boot/grub/grub.cfg", alternate + `set ${option}=working`, "", false},
		{"NFS in generated line", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, "boot=nfs "+bad, 1), "", false},
		{"explicit network root", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, bad+" nfsroot=10.1.0.1:/export", 1), "", false},
		{"unrecognized handler", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, bad+" boot=custom", 1), "", false},
		{"unrecognized initramfs option", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, bad+" rd.live.image", 1), "", false},
		{"NFS in default settings", "/etc/default/grub", mainBad, "GRUB_CMDLINE_LINUX_DEFAULT=boot=nfs", false},
		{"inherited network handler", "/etc/default/grub", strings.Replace(mainBad, bad, "boot=nfs "+bad, 1), `GRUB_CMDLINE_LINUX="${GRUB_CMDLINE_LINUX} quiet"`, false},
		{"override clears handler", "/etc/default/grub", mainBad, "GRUB_CMDLINE_LINUX_DEFAULT=boot=nfs\nGRUB_CMDLINE_LINUX_DEFAULT=quiet", true},
		{"root inherited across handler append", "/etc/default/grub", mainBad, `GRUB_CMDLINE_LINUX="$GRUB_CMDLINE_LINUX nfsroot=10.1.0.1:/export"`, false},
		{"stock", "/boot/grub/grub.cfg", cfg, "", false},
		{"present root", "/etc/default/grub", strings.ReplaceAll(mainBad, missing, root), "", false},
		{"later assignment", "/etc/default/grub", mainBad, "GRUB_CMDLINE_LINUX=quiet", false},
		{"later argument", "/etc/default/grub", mainBad, "GRUB_CMDLINE_LINUX_DEFAULT=root=UUID=" + root, false},
		{"later dynamic", "/etc/default/grub", mainBad, `GRUB_CMDLINE_LINUX="$OTHER"`, false},
		{"conditional", "/etc/default/grub", mainBad, "if test x; then GRUB_CMDLINE_LINUX=quiet; fi", false},
		{"saved selection", "/etc/default/grub", mainBad, "GRUB_DEFAULT=saved", false},
		{"other OS", "/boot/grub/grub.cfg", strings.Replace(cfgBad, "gnulinux-simple-"+root, "gnulinux-simple-"+missing, 1), "", false},
		{"custom menu", "/boot/grub/custom.cfg", cfgBad, "", false},
		{"nondefault entry", "/boot/grub/grub.cfg", strings.Replace(strings.ReplaceAll(cfg, "root=UUID="+root, bad), bad, "root=UUID="+root, 1), "", false},
		{"overridden token", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, bad+" root=UUID="+root, 1), "", false},
		{"variable argument", "/boot/grub/grub.cfg", strings.Replace(cfgBad, bad, bad+" ${opts}", 1), "", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			dir := t.TempDir()
			if err := os.Mkdir(filepath.Join(dir, "grub.d"), 0700); err != nil {
				t.Fatal(err)
			}
			for name, s := range map[string]string{"grub": main, "grub.d/50-cloudimg-settings.cfg": cloud, "grub.d/60-sclab.cfg": lab, "grub.d/99-local.cfg": tc.later} {
				if err := os.WriteFile(filepath.Join(dir, name), []byte(s), 0600); err != nil {
					t.Fatal(err)
				}
			}
			f := grubRootFinding(input{path: tc.path, data: []byte(tc.data)}, dir, root, map[string]bool{root: true})
			if !tc.want {
				if len(f) > 0 {
					t.Fatalf("unexpected %+v", f)
				}
				return
			}
			if len(f) != 1 || f[0].Rule != "grub-cmdline-root" || f[0].Severity != Blocker || f[0].Key == "" || f[0].Line < 1 || !strings.Contains(strings.Split(tc.data, "\n")[f[0].Line-1], bad) {
				t.Fatalf("missing changed-line blocker: %+v", f)
			}
		})
	}
}

func TestGrubDiskInventory(t *testing.T) {
	const id = "1bfefdfb-34c9-46c7-854f-399d0a1dea04"
	const other = "1bfefdfb-34c9-46c7-854f-399d0a1dea05"
	dir := t.TempDir()
	for _, name := range []string{id, other} {
		if err := os.WriteFile(filepath.Join(dir, name), nil, 0600); err != nil {
			t.Fatal(err)
		}
	}
	for _, tc := range []struct {
		name      string
		otherRdev uint64
		mode      uint32
		err       error
		want      bool
	}{
		{"complete", 2, syscall.S_IFBLK, nil, true},
		{"duplicate-root", 1, syscall.S_IFBLK, nil, false},
		{"not-block", 2, syscall.S_IFREG, nil, false},
		{"unreadable", 2, syscall.S_IFBLK, syscall.EACCES, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			root, ids := grubDiskInventory(dir, 1, func(p string, st *syscall.Stat_t) error {
				st.Mode = syscall.S_IFBLK
				st.Rdev = 1
				if filepath.Base(p) == other {
					st.Mode = tc.mode
					st.Rdev = tc.otherRdev
					return tc.err
				}
				return nil
			})
			if tc.want {
				if root != id || !ids[other] {
					t.Fatalf("root %q, IDs %v", root, ids)
				}
			} else if root != "" || ids != nil {
				t.Fatalf("uncertain inventory accepted: %q %v", root, ids)
			}
		})
	}
	if f := grubRootFinding(input{path: "/etc/default/grub", data: []byte("GRUB_CMDLINE_LINUX=root=UUID=" + other)}, dir, "", nil); len(f) != 0 {
		t.Fatalf("finding without root inventory: %+v", f)
	}
}
