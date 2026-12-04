package main

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"

	"github.com/spf13/cobra"
	"smartconfig/internal/boot"
	"smartconfig/internal/check"
	"smartconfig/internal/fsutil"
	"smartconfig/internal/store"
)

const grubMenu = "/boot/grub/grub.cfg"
const grubBaseline = "healthy-grub.json"

type grubStamp struct {
	Boot     string
	Menu     string
	Snapshot string
	Defaults string
}

func sumMenu(b []byte) string { return fmt.Sprintf("%x", sha256.Sum256(b)) }

// Capture the menu observed at verdict time, even when the watcher has not
// recorded it yet. Record reuses an identical row and checks for a racing edit.
func healthyGrubStamp(id string, s *store.Store) *grubStamp {
	path := filepath.Join(filepath.Dir(grubenvPath), "grub.cfg")
	state, err := fsutil.ReadState(path)
	if err != nil || !state.Stable || state.Kind != store.KindFile {
		return nil
	}
	rows, err := s.Record([]store.Obs{{Path: path, State: &state, CheckStamp: true, Origin: store.OriginAuto}})
	if err != nil || rows[0].Moved || rows[0].Change.Kind != store.KindFile {
		return nil
	}
	row := rows[0].Change
	v := grubStamp{Boot: id, Menu: row.Blob, Snapshot: row.ID}
	if defaults, err := readCandidate("/etc/default/grub"); err == nil {
		v.Defaults = sumMenu(defaults)
	}
	return &v
}

func newGrubReportCmd() *cobra.Command {
	var rootDir string
	cmd := &cobra.Command{Use: "grub-report", Short: "Check the generated Ubuntu menu on a running or mounted system", Args: cobra.NoArgs,
		RunE: func(cmd *cobra.Command, _ []string) error {
			path, err := filepath.Abs(rootDir)
			if err != nil {
				return err
			}
			path, err = filepath.EvalSymlinks(path)
			if err != nil {
				return err
			}
			root, err := os.OpenRoot(path)
			if err != nil {
				return err
			}
			defer root.Close()
			home := store.DefaultHome
			if path == "/" {
				home = store.Home()
			}
			dir, err := os.MkdirTemp("", "sc-grub-report-")
			if err != nil {
				return err
			}
			defer os.RemoveAll(dir)
			return grubReport(cmd.Context(), cmd.OutOrStdout(), root, home, &check.Checks{Home: dir, GrubRoot: root})
		}}
	cmd.Flags().StringVar(&rootDir, "root", "/", "installed root, with its separate filesystems mounted")
	return cmd
}

func readInstalled(root *os.Root, path string) ([]byte, error) {
	f, err := root.OpenFile(strings.TrimPrefix(path, "/"), os.O_RDONLY|syscall.O_NONBLOCK, 0)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return readCandidateFile(f, path)
}

var menuHash = regexp.MustCompile(`^[0-9a-f]{64}$`)
var menuID = regexp.MustCompile(`^[0-9a-f]{6}$`)

func loadGrubStamp(root *os.Root, home string) *grubStamp {
	b, err := readInstalled(root, filepath.Join(home, grubBaseline))
	if err != nil {
		return nil
	}
	var v grubStamp
	if json.Unmarshal(b, &v) != nil || !menuHash.MatchString(v.Menu) {
		return nil
	}
	b, err = readInstalled(root, filepath.Join(home, boot.FileName))
	if err != nil {
		return nil
	}
	last, _, ok := boot.LastHealthy(boot.Parse(b))
	if !ok || last.ID != v.Boot {
		return nil
	}
	return &v
}

func grubReport(ctx context.Context, out io.Writer, root *os.Root, home string, c *check.Checks) error {
	fstab, err := readInstalled(root, "/etc/fstab")
	if err != nil {
		return fmt.Errorf("cannot verify installed mounts: %w", err)
	}
	table, ok := mountTable()
	if !ok {
		return fmt.Errorf("cannot verify mounted filesystems")
	}
	historyMounted := true
	for _, t := range check.FstabTargets(fstab) {
		if t == "/" || table.reached(filepath.Join(root.Name(), t)) {
			continue
		}
		if t == grubMenu || strings.HasPrefix(grubMenu, t+"/") {
			return fmt.Errorf("mount the installed %s at %s before checking GRUB", t, filepath.Join(root.Name(), t))
		}
		if t == home || strings.HasPrefix(home, t+"/") {
			historyMounted = false
		}
	}
	var baseline *grubStamp
	if historyMounted {
		baseline = loadGrubStamp(root, home)
	}
	b, err := readInstalled(root, grubMenu)
	absent := errors.Is(err, fs.ErrNotExist)
	if err != nil && !absent {
		return err
	}
	matches := false
	if baseline == nil {
		fmt.Fprintln(out, "Healthy menu comparison unavailable.")
	} else {
		matches = !absent && baseline.Menu == sumMenu(b)
		state := "changed"
		if matches {
			state = "unchanged"
		}
		fmt.Fprintf(out, "Generated menu %s since healthy boot %s.\n", state, show(baseline.Boot))
		if defaults, err := readInstalled(root, "/etc/default/grub"); err == nil && matches && menuHash.MatchString(baseline.Defaults) && sumMenu(defaults) != baseline.Defaults {
			fmt.Fprintln(out, "/etc/default/grub changed; the generated menu still matches the healthy copy.")
		}
	}
	bad, unknown := absent, false
	if absent {
		fmt.Fprintln(out, "The installed /boot/grub/grub.cfg is missing.")
	} else {
		rep, err := c.CheckSaved(ctx, grubMenu, b)
		if err != nil {
			return err
		}
		for _, f := range rep.Findings {
			fmt.Fprintf(out, "%s (line %d): %s\n", f.Rule, f.Line, show(f.Text))
			bad = bad || f.Severity >= check.Error
		}
		for _, n := range rep.Notes {
			fmt.Fprintln(out, show(n))
		}
		unknown = rep.Incomplete || rep.Unchecked || len(rep.Notes) > 0
	}
	if bad && baseline != nil && !matches && menuID.MatchString(baseline.Snapshot) {
		old, err := readInstalled(root, filepath.Join(home, "objects", baseline.Menu[:2], baseline.Menu))
		if err == nil && sumMenu(old) == baseline.Menu {
			previous, err := c.CheckSaved(ctx, grubMenu, old)
			if err == nil && len(previous.Findings) == 0 && len(previous.Notes) == 0 && !previous.Incomplete && !previous.Unchecked {
				fmt.Fprintf(out, "Healthy menu snapshot %s passes these checks on the installed volumes.\n", baseline.Snapshot)
				if root.Name() == "/" {
					fmt.Fprintf(out, "To restore it: sc restore %s\n", baseline.Snapshot)
				} else {
					fmt.Fprintf(out, "From a live recovery shell with the installed volumes writable and /proc mounted there:\n  chroot %s /usr/sbin/sc restore %s\n", shellQuote(root.Name()), baseline.Snapshot)
				}
			}
		}
	}
	if bad || unknown {
		if root.Name() == "/" {
			fmt.Fprintln(out, "Inspect other recent changes: sc status --suspects")
		} else if historyMounted {
			// Running status against the live OS would use its boot and disk
			// evidence. Query only the installed system's recorded history here.
			if db, err := root.Stat(strings.TrimPrefix(filepath.Join(home, "changes.db"), "/")); err == nil && db.Mode().IsRegular() {
				fmt.Fprintf(out, "Five recent records from the installed system:\n  env SC_HOME=%s sc log -n 5\n", shellQuote(filepath.Join(root.Name(), home)))
			}
		}
	}
	switch {
	case bad:
		return exitCode(2)
	case unknown:
		return exitCode(1)
	default:
		fmt.Fprintln(out, "Syntax and referenced files checked for the normal Ubuntu entry. Actual firmware selection is unverified.")
		return nil
	}
}

func saveGrubStamp(home string, v *grubStamp) error {
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return fsutil.WriteAtomic(filepath.Join(home, grubBaseline), append(b, '\n'), 0600, os.Geteuid(), os.Getegid())
}
