package main

import (
	"errors"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"smartconfig/internal/check"
	"smartconfig/internal/scope"
)

// checkEnv gives sc check a graph whose fstab is dir/fstab and a machine
// with no validators, so only sc's own rules run. /dev/null is a device
// that exists everywhere.
func checkEnv(t *testing.T) (dir, fstab string) {
	t.Helper()
	t.Setenv("SC_HOME", filepath.Join(t.TempDir(), "home"))
	dir = t.TempDir()
	fstab = filepath.Join(dir, "fstab")
	g, err := check.ParseGraph("check fstab " + fstab + "\n")
	if err != nil {
		t.Fatal(err)
	}
	empty := t.TempDir()
	testHookChecks = func(c *check.Checks) { c.Graph, c.Run.Dirs = g, []string{empty} }
	recordedFile = func(p string) bool { return !strings.HasSuffix(p, "~") }
	t.Cleanup(func() {
		testHookChecks = nil
		recordedFile = func(p string) bool { return scope.Default().Recorded(p) }
	})
	return dir, fstab
}

const (
	noValidator = "no validator found (findmnt); only sc's own rules ran\n"
	badFstab    = "/dev/sc-no-such-disk /data ext4 defaults 0 2\n/dev/null /x ext4 defalts,nofail 0 2\n"
)

func TestCheckCLI(t *testing.T) {
	dir, fstab := checkEnv(t)

	// A clean file: exit 0.
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	if r := sc(t, "check", fstab); r.code != 0 || r.stderr != "" ||
		r.stdout != "note: "+fstab+": "+noValidator+"no problems found in 1 file\n" {
		t.Fatalf("clean: %+v", r)
	}

	// A blocker and a warning: the table, exit 2, nothing on stderr.
	os.WriteFile(fstab, []byte(badFstab), 0o644)
	r := sc(t, "check", fstab)
	lines := strings.Split(r.stdout, "\n")
	if r.code != 2 || r.stderr != "" || len(lines) != 7 {
		t.Fatalf("findings: %+v", r)
	}
	for i, want := range [][]string{
		{"SEVERITY", "FILE", "LINE", "RULE", "PROBLEM"},
		{"blocker", fstab, "1", "fstab-source-missing", "/dev/sc-no-such-disk (for /data) is not a device on this machine"},
		{"warning", fstab, "2", "fstab-option-typo", `option "defalts" of /x looks like a misspelling of "defaults"`},
	} {
		got := strings.Fields(lines[i])
		if strings.Join(got[:4], " ") != strings.Join(want[:4], " ") || !strings.HasSuffix(lines[i], want[4]) {
			t.Errorf("line %d: %q, want %q", i, lines[i], want)
		}
	}
	if lines[3] != "note: "+fstab+": "+strings.TrimSpace(noValidator) || lines[4] != "1 blocker, 1 warning in 1 file." ||
		lines[5] != "sc check -v explains; sc log FILE lists the versions to restore." {
		t.Errorf("tail: %q", lines[3:])
	}
	if len(lines[4]) > 80 || len(lines[5]) > 80 {
		t.Errorf("a summary line is wider than 80 columns: %q", lines[4:6])
	}

	// With no argument: the files of the graph that are on disk.
	if r2 := sc(t, "check"); r2.code != 2 || r2.stdout != r.stdout {
		t.Errorf("no argument: %+v", r2)
	}

	// -v explains each rule once and drops the hint.
	v := sc(t, "check", "-v", fstab)
	if v.code != 2 || !strings.Contains(v.stdout, "1 blocker, 1 warning in 1 file.\n\nfstab-source-missing:\n  The line names a disk, partition, image file") ||
		!strings.Contains(v.stdout, "\nfstab-option-typo:\n  The option is not one sc knows") || strings.Contains(v.stdout, "sc check -v explains") {
		t.Errorf("-v: %+v", v)
	}

	// Warnings alone: exit 0.
	os.WriteFile(fstab, []byte("/dev/null /x ext4 defalts,nofail 0 2\n"), 0o644)
	if r := sc(t, "check", fstab); r.code != 0 || !strings.Contains(r.stdout, "1 warning in 1 file.") {
		t.Errorf("warning only: %+v", r)
	}

	// A file no checker reads; a path that is not there; a symlink.
	other := filepath.Join(dir, "other")
	os.WriteFile(other, []byte("x\n"), 0o644)
	if r := sc(t, "check", other); r.code != 0 || r.stdout != "note: "+other+": no checker reads this file\n" {
		t.Errorf("no checker: %+v", r)
	}
	if r := sc(t, "check", filepath.Join(dir, "missing")); r.code != 1 || r.stdout != "" || strings.Count(r.stderr, "\n") != 1 || !strings.HasPrefix(r.stderr, "sc: ") {
		t.Errorf("missing: %+v", r)
	}
	link := filepath.Join(dir, "link")
	os.Symlink(fstab, link)
	if r := sc(t, "check", link); r.code != 1 || !strings.Contains(r.stderr, "is a symlink; sc check reads files") {
		t.Errorf("symlink: %+v", r)
	}
}

// An id checks that saved version, whatever the file holds now; a file
// whose name looks like an id is given as ./name.
func TestCheckCLIByID(t *testing.T) {
	dir, fstab := checkEnv(t)
	mustSC(t, "init")
	os.WriteFile(fstab, []byte(badFstab), 0o644)
	id := strings.TrimSpace(mustSC(t, "snapshot", "-q", fstab))
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)

	r := sc(t, "check", id)
	if r.code != 2 || !strings.Contains(r.stdout, "blocker   "+fstab+" ("+id+")  1     fstab-source-missing") {
		t.Errorf("by id: %+v", r)
	}
	if r := sc(t, "check", fstab); r.code != 0 {
		t.Errorf("the file now: %+v", r)
	}
	// An id prefix and upper case work as for sc cat; an unknown id and
	// something too long to be an id are one-line errors.
	for _, a := range []string{id[:3], strings.ToUpper(id)} {
		if r := sc(t, "check", a); r.code != 2 || !strings.Contains(r.stdout, " ("+id+") ") {
			t.Errorf("id %q: %+v", a, r)
		}
	}
	t.Chdir(dir)
	for _, a := range []string{"abcdef", "deadbeef"} {
		if r := sc(t, "check", a); r.code != 1 || r.stdout != "" || !strings.HasPrefix(r.stderr, "sc: ") || strings.Count(r.stderr, "\n") != 1 {
			t.Errorf("%s: %+v", a, r)
		}
	}
	// A file that exists is a path, whatever its name looks like.
	os.WriteFile("cafe", []byte("x\n"), 0o644)
	if r := sc(t, "check", "cafe"); r.code != 0 || !strings.Contains(r.stdout, "cafe: no checker reads this file") {
		t.Errorf("a file named like an id: %+v", r)
	}
}

// Without the right to write $SC_HOME (a user, no sudo) sc check still
// checks a file the user can read, in a scratch directory of its own.
func TestCheckCLIWithoutStoreAccess(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("root may write anywhere")
	}
	_, fstab := checkEnv(t)
	locked := filepath.Join(t.TempDir(), "locked")
	os.Mkdir(locked, 0o500)
	t.Setenv("SC_HOME", filepath.Join(locked, "home"))
	tmp := t.TempDir()
	t.Setenv("TMPDIR", tmp)
	os.WriteFile(fstab, []byte(badFstab), 0o644)
	if r := sc(t, "check", fstab); r.code != 2 || !strings.Contains(r.stdout, "fstab-source-missing") {
		t.Fatalf("%+v", r)
	}
	if left, _ := os.ReadDir(tmp); len(left) != 0 {
		t.Errorf("scratch directory left behind: %v", left)
	}
}

// With no argument, a file sc has a checker for but may not read is not a
// clean file: exit 1 and one line on stderr, after the notes.
func TestCheckCLIUncheckedFile(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("root reads every file")
	}
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o000)
	r := sc(t, "check")
	if r.code != 1 || r.stderr != "sc: 1 file not checked (see the notes)\n" ||
		r.stdout != "note: "+fstab+": not checked: permission denied (run sc check as root)\n" {
		t.Fatalf("%+v", r)
	}
}

// A validator cut short (here: out of time) leaves the file not fully
// checked: exit 1, never "no problems found".
func TestCheckCLIIncomplete(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\nsleep 30\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs, c.Run.Timeout = []string{tools}, 300*time.Millisecond }
	r := sc(t, "check", fstab)
	if r.code != 1 || r.stderr != "sc: 1 file not fully checked (see the notes)\n" || strings.Contains(r.stdout, "no problems found") ||
		!strings.Contains(r.stdout, "findmnt did not finish in time") {
		t.Fatalf("%+v", r)
	}
}

// A relative SC_HOME still gives the validator a path it can open (it
// once ran in the scratch directory with a relative path: a false clean).
func TestCheckCLIRelativeHome(t *testing.T) {
	dir, fstab := checkEnv(t)
	t.Chdir(dir)
	t.Setenv("SC_HOME", "home")
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\nfor f; do :; done\n"+
		"[ -r \"$f\" ] || { echo \"findmnt: $f: No such file or directory\" >&2; exit 1; }\necho /data\necho '   [E] something new'\nexit 1\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs = []string{tools} }
	if r := sc(t, "check", fstab); r.code != 2 || !strings.Contains(r.stdout, "fstab-verify") {
		t.Fatalf("%+v", r)
	}
}

// On a read-only root (the rescue shell) $SC_HOME and $TMPDIR are
// read-only too: the copies go to the next writable place (a tmpfs) and
// are removed; with none, one line names every place tried.
func TestCheckCLIScratchFallback(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("root writes through file modes")
	}
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	ro := func() string {
		d := t.TempDir()
		os.Chmod(d, 0o500)
		t.Cleanup(func() { os.Chmod(d, 0o700) })
		return d
	}
	home := ro()
	t.Setenv("SC_HOME", home)
	shm := t.TempDir()
	old := scratchParents
	t.Cleanup(func() { scratchParents = old })
	scratchParents = func() []string { return []string{ro(), shm} }
	if r := sc(t, "check", fstab); r.code != 0 || !strings.Contains(r.stdout, "no problems found in 1 file") {
		t.Fatalf("fallback: %+v", r)
	}
	if left, _ := os.ReadDir(shm); len(left) != 0 {
		t.Errorf("scratch left: %v", left)
	}
	scratchParents = func() []string { return []string{ro(), ro()} }
	if r := sc(t, "check", fstab); r.code != 1 || !strings.HasPrefix(r.stderr, "sc: no scratch directory for the validators' copies ("+home+"/tmp is not one this user may write); no writable place for a private directory: ") ||
		strings.Count(r.stderr, "permission denied") != 2 || strings.Count(r.stderr, "\n") != 1 {
		t.Errorf("none writable: %+v", r)
	}
	// A $SC_HOME/tmp this user may not write (scd made it), or that is
	// not a directory: the private directory again (the chunk G review:
	// no test had one).
	scratchParents = func() []string { return []string{shm} }
	for name, mk := range map[string]func(string){
		"read-only": func(p string) { os.Mkdir(p, 0o500) },
		"a file":    func(p string) { os.WriteFile(p, nil, 0o600) },
	} {
		home := t.TempDir()
		mk(filepath.Join(home, "tmp"))
		t.Setenv("SC_HOME", home)
		if r := sc(t, "check", fstab); r.code != 0 || !strings.Contains(r.stdout, "no problems found in 1 file") {
			t.Errorf("%s tmp: %+v", name, r)
		}
	}
}

// With no argument, sc check looks only at files sc keeps: an editor's
// backup next to a checked file is left out.
func TestCheckCLISkipsUnrecorded(t *testing.T) {
	dir, fstab := checkEnv(t)
	g, _ := check.ParseGraph("check fstab " + dir + "/fstab*\n")
	empty := t.TempDir()
	testHookChecks = func(c *check.Checks) { c.Graph, c.Run.Dirs = g, []string{empty} }
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	os.WriteFile(fstab+"~", []byte(badFstab), 0o644)
	if r := sc(t, "check"); r.code != 0 || !strings.Contains(r.stdout, "no problems found in 1 file") {
		t.Fatalf("%+v", r)
	}
	// Named, it is checked.
	if r := sc(t, "check", fstab+"~"); r.code != 2 {
		t.Fatalf("named: %+v", r)
	}
	// The default scope leaves these names out.
	for _, p := range []string{"/etc/sudoers.d/90-local~", "/etc/sudoers.d/90-local.dpkg-old"} {
		if scope.Default().Recorded(p) {
			t.Errorf("the default scope records %s", p)
		}
	}
}

// One set of checks both picks the files and checks them: the graph is
// worked out once.
func TestCheckCLIOneChecks(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	hook, n := testHookChecks, 0
	testHookChecks = func(c *check.Checks) { n++; hook(c) }
	for _, args := range [][]string{{"check"}, {"check", fstab}, {"check", "--as", fstab, fstab}} {
		n = 0
		if r := sc(t, args...); r.code != 0 || n != 1 {
			t.Errorf("%q: %d sets of checks: %+v", args, n, r)
		}
	}
}

// --as checks a file's content as if it were at the path given: the
// path's checker runs, the file at that path is not read, and rules about
// the file on disk do not apply.
func TestCheckCLIAs(t *testing.T) {
	dir, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644) // what is there now: clean
	cand := filepath.Join(dir, "candidate")
	os.WriteFile(cand, []byte(badFstab), 0o644)
	r := sc(t, "check", "--as", fstab, cand)
	if r.code != 2 || !strings.Contains(r.stdout, "blocker   "+fstab+" (from "+cand+")  1     fstab-source-missing") {
		t.Fatalf("%+v", r)
	}
	// A relative path is taken from the working directory; so is the file.
	t.Chdir(dir)
	if r := sc(t, "check", "--as", "fstab", "candidate"); r.code != 2 || !strings.Contains(r.stdout, fstab+" (from candidate)") {
		t.Errorf("relative: %+v", r)
	}
	for _, args := range [][]string{
		{"check", "--as", fstab},
		{"check", "--as", fstab, cand, cand},
		{"check", "--as", fstab, filepath.Join(dir, "missing")},
		{"check", "--as", fstab, dir},
	} {
		if r := sc(t, args...); r.code != 1 || r.stdout != "" || !strings.HasPrefix(r.stderr, "sc: ") || strings.Count(r.stderr, "\n") != 1 {
			t.Errorf("%q: %+v", args, r)
		}
	}
	if r := sc(t, "check", "--as", filepath.Join(dir, "nochecker"), cand); r.code != 0 || !strings.Contains(r.stdout, "no checker reads this file") {
		t.Errorf("no checker: %+v", r)
	}
	// A FIFO with no writer is refused at once, not waited on.
	fifo := filepath.Join(dir, "fifo")
	if err := syscall.Mkfifo(fifo, 0o600); err != nil {
		t.Fatal(err)
	}
	done := make(chan result, 1)
	go func() { done <- sc(t, "check", "--as", fstab, fifo) }()
	select {
	case r := <-done:
		if r.code != 1 || r.stderr != "sc: "+fifo+" is not a regular file\n" {
			t.Errorf("fifo: %+v", r)
		}
	case <-time.After(10 * time.Second):
		if f, err := os.OpenFile(fifo, os.O_WRONLY|syscall.O_NONBLOCK, 0); err == nil {
			f.Close() // lets the open return
		}
		t.Fatal("sc check --as waited on a FIFO")
	}
}

// A validator's words behind a note may quote a file, as a finding's raw
// lines may: sc check shows them with -v only, and says so without (M3
// follow-up 4).
func TestCheckCLISaid(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\necho \"findmnt: unrecognized option '--x'\" >&2\nexit 1\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs = []string{tools} }
	note := "note: " + fstab + ": findmnt could not check the file; only sc's own rules ran\n"
	r := sc(t, "check", fstab)
	if !strings.HasPrefix(r.stdout, note+"sc check -v shows what the validators said.\n") || strings.Contains(r.stdout, "unrecognized") {
		t.Errorf("without -v: %+v", r)
	}
	r = sc(t, "check", "-v", fstab)
	if !strings.HasPrefix(r.stdout, note+"\nbehind the notes, from the validators:\n  "+fstab+": findmnt: unrecognized option '--x'\n") {
		t.Errorf("with -v: %+v", r)
	}
}

// A file whose check did nothing (a drop-in for every unit with a prefix)
// is a file not checked: exit 1, not "no problems found" (review of chunk
// F, B6). Its note, which carries the stem from the path, is escaped (B7).
func TestCheckCLIUnchecked(t *testing.T) {
	t.Setenv("SC_HOME", filepath.Join(t.TempDir(), "home"))
	empty := t.TempDir()
	testHookChecks = func(c *check.Checks) { c.Run.Dirs = []string{empty} }
	t.Cleanup(func() { testHookChecks = nil })
	cand := filepath.Join(t.TempDir(), "d.conf")
	os.WriteFile(cand, []byte("[Service]\nRestart=always\n"), 0o644)
	r := sc(t, "check", "--as", "/etc/systemd/system/x\x1b[7m-.service.d/a.conf", cand)
	if r.code != 1 || r.stderr != "sc: 1 file not checked (see the notes)\n" || strings.Contains(r.stdout, "no problems found") ||
		strings.Contains(r.stdout, "\x1b") || !strings.Contains(r.stdout, `a drop-in for every unit whose name starts with x\x1b[7m-; it was not checked`) {
		t.Errorf("%+v", r)
	}
}

// What a validator said behind a note is escaped as a finding's raw lines
// are; with findings, the "-v explains" line says enough, and the
// "behind the notes" block is set off from the tally.
func TestCheckCLISaidShown(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte(badFstab), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\nprintf 'findmnt: \\033[7mbad\\n' >&2\nexit 1\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs = []string{tools} }
	r := sc(t, "check", fstab)
	if strings.Contains(r.stdout, "shows what the validators said") || !strings.Contains(r.stdout, "sc check -v explains") {
		t.Errorf("without -v: %q", r.stdout)
	}
	r = sc(t, "check", "-v", fstab)
	if strings.Contains(r.stdout, "\x1b") || !strings.Contains(r.stdout, "  "+fstab+`: "findmnt: \x1b[7mbad"`+"\n\n1 blocker, 1 warning in 1 file.") {
		t.Errorf("with -v: %q", r.stdout)
	}
}

// --tsv prints records for a script: a file record, then its findings
// with their key, then its notes; no table, no summary, and the exit
// status of the table (M6 question 5).
func TestCheckCLITSV(t *testing.T) {
	dir, fstab := checkEnv(t)
	note := "note\t" + fstab + "\t" + strings.TrimSpace(noValidator) + "\n"

	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	if r := sc(t, "check", "--tsv", fstab); r.code != 0 || r.stderr != "" || r.stdout != "file\t"+fstab+"\tchecked\t-\n"+note {
		t.Errorf("clean: %+v", r)
	}

	os.WriteFile(fstab, []byte(badFstab), 0o644)
	r := sc(t, "check", "--tsv", fstab)
	lines := strings.Split(strings.TrimSuffix(r.stdout, "\n"), "\n")
	if r.code != 2 || r.stderr != "" || len(lines) != 4 || lines[0] != "file\t"+fstab+"\tchecked\t-" || lines[3]+"\n" != note {
		t.Fatalf("findings: %+v", r)
	}
	for i, want := range [][]string{
		{"finding", "fstab-source-missing", "blocker", fstab, "1", "-", "/dev/sc-no-such-disk (for /data) is not a device on this machine"},
		{"finding", "fstab-option-typo", "warning", fstab, "2", "-", `option "defalts" of /x looks like a misspelling of "defaults"`},
	} {
		if got := strings.Split(lines[i+1], "\t"); strings.Join(got, "|") != strings.Join(want, "|") {
			t.Errorf("finding %d: %q, want %q", i, got, want)
		}
	}

	// Two lines with the same finding have keys of their own, a hash, not
	// the line; a line that moves keeps its key.
	keyOf := func(out, line string) string {
		for _, l := range strings.Split(out, "\n") {
			if f := strings.Split(l, "\t"); len(f) == 7 && f[1] == "fstab-fields" && f[4] == line {
				return f[5]
			}
		}
		return ""
	}
	os.WriteFile(fstab, []byte("sc-line-one\nsc-line-two\n"), 0o644)
	r = sc(t, "check", "--tsv", fstab)
	k1, k2 := keyOf(r.stdout, "1"), keyOf(r.stdout, "2")
	if r.code != 2 || !regexp.MustCompile(`^[0-9a-f]{16}$`).MatchString(k1) || !regexp.MustCompile(`^[0-9a-f]{16}$`).MatchString(k2) || k1 == k2 ||
		strings.Contains(r.stdout, "sc-line") {
		t.Fatalf("keys: %+v", r)
	}
	// In a file that is not secret, KEY is a hash of the checker's key (here
	// the line's own key), not that key itself.
	if lk := check.LineKey([]byte("sc-line-one\nsc-line-two\n"), 1); k1 != tsvKey(lk) || k1 == lk {
		t.Errorf("key %s, want a hash of %s", k1, lk)
	}
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\nsc-line-two\nsc-line-one\n"), 0o644)
	if r := sc(t, "check", "--tsv", fstab); keyOf(r.stdout, "3") != k1 || keyOf(r.stdout, "2") != k2 {
		t.Errorf("moved: %q, keys %s %s", r.stdout, k1, k2)
	}

	// Warnings alone: exit 0. --as names the path checked, not the file
	// read. No checker: its own state.
	os.WriteFile(fstab, []byte("/dev/null /x ext4 defalts,nofail 0 2\n"), 0o644)
	if r := sc(t, "check", "--tsv", fstab); r.code != 0 || strings.Count(r.stdout, "\nfinding\t") != 1 {
		t.Errorf("warning only: %+v", r)
	}
	cand := filepath.Join(dir, "candidate")
	os.WriteFile(cand, []byte(badFstab), 0o644)
	if r := sc(t, "check", "--tsv", "--as", fstab, cand); r.code != 2 || !strings.HasPrefix(r.stdout, "file\t"+fstab+"\tchecked\t-\n") || strings.Contains(r.stdout, cand) {
		t.Errorf("--as: %+v", r)
	}
	other := filepath.Join(dir, "other")
	os.WriteFile(other, []byte("x\n"), 0o644)
	if r := sc(t, "check", "--tsv", other); r.code != 0 || r.stdout != "file\t"+other+"\tno-checker\t-\nnote\t"+other+"\tno checker reads this file\n" {
		t.Errorf("no checker: %+v", r)
	}
	// By id: the row's path, and its id, which tells it apart from the
	// file as it is now (the step 2 review, T4).
	mustSC(t, "init")
	id := strings.TrimSpace(mustSC(t, "snapshot", "-q", fstab))
	if r := sc(t, "check", "--tsv", id, fstab); r.code != 0 || !strings.HasPrefix(r.stdout, "file\t"+fstab+"\tchecked\t"+id+"\n") ||
		strings.Count(r.stdout, "file\t"+fstab+"\tchecked\t-\n") != 1 {
		t.Errorf("by id: %+v", r)
	}
	// -v shows the validators' lines, which --tsv never carries: refused,
	// with --as too.
	for _, args := range [][]string{{"check", "--tsv", "-v", fstab}, {"check", "--tsv", "-v", "--as", fstab, cand}} {
		if r := sc(t, args...); r.code != 1 || r.stdout != "" || !strings.HasPrefix(r.stderr, "sc: --tsv and -v") || strings.Count(r.stderr, "\n") != 1 {
			t.Errorf("%q: %+v", args, r)
		}
	}
}

// --tsv carries neither a validator's lines nor what it said behind a
// note, and its key for a finding a validator named is a hash, not the
// validator's line.
func TestCheckCLITSVNoRaw(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\nprintf '/data\\n   [E] sc-raw-word from findmnt\\n'\necho 'sc-said-word' >&2\nexit 1\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs = []string{tools} }
	if v := sc(t, "check", "-v", fstab); !strings.Contains(v.stdout, "sc-raw-word") {
		t.Fatalf("the fake findmnt found nothing: %+v", v)
	}
	r := sc(t, "check", "--tsv", fstab)
	if r.code != 2 || !strings.Contains(r.stdout, "finding\tfstab-verify\tblocker\t"+fstab+"\t1\t") || strings.Contains(r.stdout, "sc-raw-word") || strings.Contains(r.stdout, "sc-said-word") {
		t.Errorf("%+v", r)
	}
}

// --tsv says which files were not fully checked or not checked, with the
// status the table gives them, and escapes what it prints.
func TestCheckCLITSVStates(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "findmnt"), []byte("#!/bin/sh\nsleep 30\n"), 0o755)
	hook := testHookChecks
	testHookChecks = func(c *check.Checks) { hook(c); c.Run.Dirs, c.Run.Timeout = []string{tools}, 300*time.Millisecond }
	r := sc(t, "check", "--tsv", fstab)
	if r.code != 1 || r.stderr != "sc: 1 file not fully checked (see the notes)\n" || !strings.HasPrefix(r.stdout, "file\t"+fstab+"\tincomplete\t-\nnote\t"+fstab+"\t") ||
		!strings.Contains(r.stdout, "findmnt did not finish in time") {
		t.Errorf("incomplete: %+v", r)
	}

	// A drop-in for every unit with a prefix is not checked; its path
	// carries an escape.
	testHookChecks = func(c *check.Checks) { c.Run.Dirs = []string{t.TempDir()} }
	cand := filepath.Join(t.TempDir(), "d.conf")
	os.WriteFile(cand, []byte("[Service]\nRestart=always\n"), 0o644)
	p := "/etc/systemd/system/x\x1b[7m-.service.d/a.conf"
	r = sc(t, "check", "--tsv", "--as", p, cand)
	if r.code != 1 || r.stderr != "sc: 1 file not checked (see the notes)\n" || strings.Contains(r.stdout, "\x1b") ||
		!strings.HasPrefix(r.stdout, "file\t"+strconv.Quote(p)+"\tunchecked\t-\nnote\t"+strconv.Quote(p)+"\t\"") {
		t.Errorf("unchecked: %+v", r)
	}
}

// With no argument, a file sc has a checker for but may not read is an
// unchecked file record and its note.
func TestCheckCLITSVUnreadable(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("root reads every file")
	}
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o000)
	r := sc(t, "check", "--tsv")
	if r.code != 1 || r.stderr != "sc: 1 file not checked (see the notes)\n" ||
		r.stdout != "file\t"+fstab+"\tunchecked\t-\nnote\t"+fstab+"\tnot checked: permission denied (run sc check as root)\n" {
		t.Fatalf("%+v", r)
	}
}

// A finding with no line: LINE and KEY are -.
func TestCheckCLITSVNoLine(t *testing.T) {
	t.Setenv("SC_HOME", filepath.Join(t.TempDir(), "home"))
	g, err := check.ParseGraph("check flag /etc/nologin\n")
	if err != nil {
		t.Fatal(err)
	}
	empty := t.TempDir()
	testHookChecks = func(c *check.Checks) { c.Graph, c.Run.Dirs = g, []string{empty} }
	t.Cleanup(func() { testHookChecks = nil })
	cand := filepath.Join(t.TempDir(), "nologin")
	os.WriteFile(cand, nil, 0o644)
	r := sc(t, "check", "--tsv", "--as", "/etc/nologin", cand)
	want := "file\t/etc/nologin\tchecked\t-\nfinding\tflag-nologin\twarning\t/etc/nologin\t-\t-\t/etc/nologin exists, so only root can log in until it is deleted\n"
	if r.code != 0 || r.stdout != want {
		t.Errorf("got %+v, want stdout %q", r, want)
	}
}

// A TEXT that starts with a double quote is quoted, though nothing in it
// needs an escape: a sysctl key that starts with one (a fake sysctl says
// what procps says of it).
func TestCheckCLITSVLeadingQuote(t *testing.T) {
	t.Setenv("SC_HOME", filepath.Join(t.TempDir(), "home"))
	g, err := check.ParseGraph("check sysctl /etc/sysctl.d/q.conf\n")
	if err != nil {
		t.Fatal(err)
	}
	tools := t.TempDir()
	os.WriteFile(filepath.Join(tools, "sysctl"), []byte("#!/bin/sh\necho 'sysctl: cannot stat /proc/sys/\"net/x: No such file or directory' >&2\nexit 255\n"), 0o755)
	testHookChecks = func(c *check.Checks) { c.Graph, c.Run.Dirs = g, []string{tools} }
	t.Cleanup(func() { testHookChecks = nil })
	cand := filepath.Join(t.TempDir(), "q.conf")
	os.WriteFile(cand, []byte("\"net.x = 1\n"), 0o644)
	r := sc(t, "check", "--tsv", "--as", "/etc/sysctl.d/q.conf", cand)
	text := `"net.x is not a setting of this kernel (a typo, or a module that is not loaded): systemd-sysctl skips the line`
	var got []string
	for _, l := range strings.Split(r.stdout, "\n") {
		if f := strings.Split(l, "\t"); len(f) == 7 && f[0] == "finding" {
			got = append(got, f[6])
		}
	}
	if len(got) != 1 || got[0] != strconv.Quote(text) {
		t.Errorf("want TEXT %q: %+v", strconv.Quote(text), r)
	}
}

// A path that holds a character strconv.IsPrint rejects is quoted in
// every record, so no record is cut in two by a reader that splits on
// Unicode line breaks (the step 2 review, T2).
func TestCheckCLITSVOddPath(t *testing.T) {
	dir, _ := checkEnv(t)
	p := filepath.Join(dir, "a\u2028b")
	os.WriteFile(p, []byte("x\n"), 0o644)
	r := sc(t, "check", "--tsv", p)
	want := "file\t" + strconv.Quote(p) + "\tno-checker\t-\nnote\t" + strconv.Quote(p) + "\tno checker reads this file\n"
	if r.code != 0 || r.stdout != want || strings.Contains(r.stdout, "\u2028") {
		t.Errorf("got %+v, want stdout %q", r, want)
	}
}

// fullWriter fails every write, as a full disk or a closed pipe does.
type fullWriter struct{}

func (fullWriter) Write([]byte) (int, error) { return 0, errors.New("no space left on device") }

// Records that cannot be written are an error, exit 1, whatever the
// findings would make it.
func TestCheckCLITSVWriteError(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte(badFstab), 0o644)
	var stderr strings.Builder
	if code := run([]string{"check", "--tsv", fstab}, fullWriter{}, &stderr); code != 1 || !strings.Contains(stderr.String(), "no space left on device") {
		t.Errorf("exit %d, stderr %q", code, stderr.String())
	}
}

// In a secret file KEY holds nothing of a secret value (the step 2 review,
// T1): the same whatever the password on the line, so no word list finds
// it, while the rest of the line still tells two lines apart. /etc/fstab
// is a secret file: CIFS lines carry passwords. --show-secrets changes
// nothing.
func TestCheckCLITSVSecretKey(t *testing.T) {
	if secretFile("/etc/fstab") == notSecret {
		t.Fatal("/etc/fstab is no longer a secret file: this test needs another")
	}
	t.Setenv("SC_HOME", filepath.Join(t.TempDir(), "home"))
	g, err := check.ParseGraph("check fstab /etc/fstab\n")
	if err != nil {
		t.Fatal(err)
	}
	empty := t.TempDir()
	testHookChecks = func(c *check.Checks) { c.Graph, c.Run.Dirs = g, []string{empty} }
	t.Cleanup(func() { testHookChecks = nil })
	cand := filepath.Join(t.TempDir(), "fstab")
	key := func(user, password string) string {
		t.Helper()
		// Its second line has two fields: fstab-fields, keyed by the line.
		data := "//srv/share /mnt/s cifs\n  username=" + user + ",password=" + password + " 0\n"
		os.WriteFile(cand, []byte(data), 0o644)
		r := sc(t, "check", "--tsv", "--as", "/etc/fstab", cand)
		for _, l := range strings.Split(r.stdout, "\n") {
			if f := strings.Split(l, "\t"); len(f) == 7 && f[1] == "fstab-fields" && f[4] == "2" {
				if f[5] == tsvKey(check.LineKey([]byte(data), 2)) || strings.Contains(r.stdout, password) {
					t.Errorf("KEY %s is the line's own: %q", f[5], r.stdout)
				}
				return f[5]
			}
		}
		t.Fatalf("no fstab-fields finding on line 2: %+v", r)
		return ""
	}
	bob := key("bob", "hunter22")
	if k := key("bob", "letmein"); k != bob {
		t.Errorf("KEY %s with one password, %s with another", bob, k)
	}
	if k := key("amy", "hunter22"); k == bob {
		t.Errorf("KEY %s for two lines that differ outside the password", k)
	}

	old := geteuid
	geteuid = func() int { return 0 }
	t.Cleanup(func() { geteuid = old })
	a := sc(t, "check", "--tsv", "--as", "/etc/fstab", cand)
	if b := sc(t, "check", "--tsv", "--show-secrets", "--as", "/etc/fstab", cand); a != b {
		t.Errorf("--show-secrets changed --tsv:\n%+v\n%+v", a, b)
	}
}

// hideKeys, for the kinds of key a checker makes in a secret file: a line's
// own key followed by a validator's message (netplan-invalid), and a
// validator's line that quotes a value (fstab-verify). In a file that is
// not secret, every key is left as the checker made it.
func TestHideKeys(t *testing.T) {
	const p = "/etc/netplan/60-wifi.yaml"
	if secretFile(p) == notSecret {
		t.Fatalf("%s is no longer a secret file: this test needs another", p)
	}
	keys := func(path, password string) []string {
		data := []byte("network:\n  wifis:\n    wlan0:\n      access-points:\n        home:\n          password: " + password + "\n")
		got := hideKeys(path, data, []check.Finding{
			{Line: 6, Key: check.LineKey(data, 6) + " Error in network definition: expected scalar"},
			{Line: 6, Key: "[E] password=" + password + " was refused"},
			{Key: "no admin"},
			{},
		})
		for _, k := range got {
			if path == p && strings.Contains(k, password) {
				t.Errorf("a key holds the password: %q", got)
			}
		}
		return got
	}
	a, b := keys(p, "hunter22"), keys(p, "letmein1")
	if strings.Join(a, "|") != strings.Join(b, "|") || a[2] != "no admin" || a[3] != "" {
		t.Errorf("keys %q and %q", a, b)
	}
	if !strings.HasPrefix(a[0], "          password: <hidden> Error in") {
		t.Errorf("the line's key is not the line as sc cat shows it: %q", a[0])
	}
	plain := "/etc/sc-not-secret.yaml"
	if got := keys(plain, "hunter22"); !strings.Contains(got[1], "hunter22") || strings.Contains(got[0], "password") {
		t.Errorf("a file that is not secret: %q", got)
	}
}

// A --tsv field never holds a tab or a newline, and a reader unquotes it
// exactly when it starts with a double quote.
func TestTSVField(t *testing.T) {
	for in, want := range map[string]string{
		"plain text":   "plain text",
		"a\tb":         `"a\tb"`,
		"a\nb":         `"a\nb"`,
		`"quoted" end`: `"\"quoted\" end"`,
		`mid "quote"`:  `mid "quote"`,
		"bad \xff":     `"bad \xff"`,
		"":             "",
		// Printable but not ASCII: as is. What strconv.IsPrint rejects is
		// quoted, a line break to Python's splitlines (U+2028, U+2029) or
		// an invisible or bidi character among it (the step 2 review, T2).
		"naïve":    "naïve",
		"a\u2028b": `"a\u2028b"`,
		"a\u2029b": `"a\u2029b"`,
		"a\u0085b": `"a\u0085b"`,
		"a\u202eb": `"a\u202eb"`,
		"a\u200bb": `"a\u200bb"`,
		"\ufeffa":  `"\ufeffa"`,
		"a\u00a0b": `"a\u00a0b"`,
	} {
		got := tsvField(in)
		if got != want {
			t.Errorf("tsvField(%q) = %q, want %q", in, got, want)
		}
		if strings.HasPrefix(got, `"`) {
			if back, err := strconv.Unquote(got); err != nil || back != in {
				t.Errorf("tsvField(%q) = %q does not unquote back: %q, %v", in, got, back, err)
			}
		}
	}
	if tsvKey("") != "-" || tsvKey("a") != tsvKey("a") || tsvKey("a") == tsvKey("b") || len(tsvKey("a")) != 16 {
		t.Errorf("tsvKey: %q %q", tsvKey("a"), tsvKey("b"))
	}
}

// Commands that only read do not make $SC_HOME/tmp: their scratch copies
// go to a private directory unless scd made it (M4 follow-up 7).
func TestReadersMakeNoTmp(t *testing.T) {
	_, fstab := checkEnv(t)
	os.WriteFile(fstab, []byte("/dev/null /data ext4 defaults 0 2\n"), 0o644)
	home := os.Getenv("SC_HOME")
	mustSC(t, "init")
	mustSC(t, "snapshot", fstab)
	sc(t, "check", fstab)
	sc(t, "status")
	if _, err := os.Stat(filepath.Join(home, "tmp")); !os.IsNotExist(err) {
		t.Errorf("%s/tmp made: %v", home, err)
	}
}
