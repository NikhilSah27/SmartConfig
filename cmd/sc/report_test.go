package main

import (
	"bytes"
	"database/sql"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestReportNewestFirstAndSelection(t *testing.T) {
	t.Setenv("SC_HOME", t.TempDir())
	mustSC(t, "init")
	if out := mustSC(t, "report"); !strings.Contains(out, "No recorded restores") {
		t.Fatal(out)
	}
	dir := t.TempDir()
	a, b := filepath.Join(dir, "hosts"), filepath.Join(dir, "service.conf")
	for _, p := range []string{a, b} {
		if err := os.WriteFile(p, []byte("good <entry>\n"), 0600); err != nil {
			t.Fatal(err)
		}
		id := strings.TrimSpace(mustSC(t, "snapshot", "-q", p))
		if p == a {
			if err := os.Remove(p); err != nil {
				t.Fatal(err)
			}
		} else if err := os.WriteFile(p, []byte("broken line\n"), 0600); err != nil {
			t.Fatal(err)
		}
		mustSC(t, "restore", "--force", id)
	}
	index := mustSC(t, "report")
	if strings.Index(index, b) < 0 || strings.Index(index, a) < strings.Index(index, b) || strings.Contains(index, "good <entry>") {
		t.Fatal(index)
	}
	latest := strings.Fields(strings.Split(mustSC(t, "log", b), "\n")[1])[0]
	details := mustSC(t, "report", latest)
	for _, want := range []string{"-broken line", "+good <entry>", b} {
		if !strings.Contains(details, want) {
			t.Fatal(details)
		}
	}
	html := mustSC(t, "report", "--html")
	if strings.Index(html, b) < 0 || strings.Index(html, a) < strings.Index(html, b) || strings.Count(html, "<details>") != 2 || strings.Contains(html, "<entry>") || !strings.Contains(html, "good &lt;entry&gt;") {
		t.Fatal(html)
	}
	old := strings.Fields(strings.Split(mustSC(t, "log", a), "\n")[1])[0]
	if out := mustSC(t, "report", old); !strings.Contains(out, "Missing file") {
		t.Fatal(out)
	}
	if r := sc(t, "report", "bad-id"); r.code == 0 {
		t.Fatal(r)
	}
}

func TestReportLegacyAndSecretStates(t *testing.T) {
	home := t.TempDir()
	t.Setenv("SC_HOME", home)
	mustSC(t, "init")
	p := filepath.Join(t.TempDir(), "config")
	previous := secretFile
	secretFile = func(string) secrecy { return secretWhole }
	t.Cleanup(func() { secretFile = previous })
	if err := os.WriteFile(p, []byte("privateValue\n"), 0644); err != nil {
		t.Fatal(err)
	}
	good := strings.TrimSpace(mustSC(t, "snapshot", "-q", p))
	if err := os.WriteFile(p, nil, 0644); err != nil {
		t.Fatal(err)
	}
	if err := os.Chmod(p, 0600); err != nil {
		t.Fatal(err)
	}
	mustSC(t, "restore", "--force", good)
	id := strings.Fields(strings.Split(mustSC(t, "log", p), "\n")[1])[0]
	for _, args := range [][]string{{"report", id}, {"report", "--html"}} {
		out := mustSC(t, args...)
		for _, want := range []string{"Empty file", "0600", "0644", "hidden"} {
			if !strings.Contains(out, want) {
				t.Fatal(out)
			}
		}
		if strings.Contains(out, "privateValue") {
			t.Fatal(out)
		}
	}
	// A legacy writer has no association table. Reading its report on a
	// read-only store must not attempt a migration or consult today's path.
	db, err := sql.Open("sqlite", filepath.Join(home, "changes.db"))
	if err != nil {
		t.Fatal(err)
	}
	if _, err = db.Exec("DROP TABLE restore_history"); err != nil {
		t.Fatal(err)
	}
	if err = db.Close(); err != nil {
		t.Fatal(err)
	}
	if err = os.Remove(p); err != nil {
		t.Fatal(err)
	}
	if err = os.Chmod(home, 0500); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { os.Chmod(home, 0700) })
	if out := mustSC(t, "report", id); !strings.Contains(out, "Earlier recorded state") || !strings.Contains(out, "Empty file") {
		t.Fatal(out)
	}
}

func TestReportPickerAndPathFilter(t *testing.T) {
	t.Setenv("SC_HOME", t.TempDir())
	mustSC(t, "init")
	p := filepath.Join(t.TempDir(), "same.conf")
	if err := os.WriteFile(p, []byte("healthy"), 0600); err != nil {
		t.Fatal(err)
	}
	id := strings.TrimSpace(mustSC(t, "snapshot", "-q", p))
	for _, bad := range []string{"older incident", "later incident"} {
		if err := os.WriteFile(p, []byte(bad), 0600); err != nil {
			t.Fatal(err)
		}
		mustSC(t, "restore", "--force", id)
	}
	if out := mustSC(t, "recovery-log", "--path", p+".other"); !strings.Contains(out, "No recorded restores") {
		t.Fatal(out)
	}
	oldTTY := atTerminal
	atTerminal = func(io.Reader, io.Writer) bool { return true }
	t.Cleanup(func() { atTerminal = oldTTY })
	root := newRoot()
	root.SetArgs([]string{"report", "--path", p})
	var out bytes.Buffer
	root.SetIn(strings.NewReader("9\n2\n"))
	root.SetOut(&out)
	if err := root.Execute(); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(out.String(), "Enter a number from 1 to 2") || !strings.Contains(out.String(), "-older incident") || strings.Contains(out.String(), "later incident") {
		t.Fatal(out.String())
	}
}
