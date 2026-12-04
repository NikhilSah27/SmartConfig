package main

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"syscall"
	"text/tabwriter"
	"unicode/utf8"

	"github.com/spf13/cobra"

	"smartconfig/internal/check"
	"smartconfig/internal/fsutil"
	"smartconfig/internal/scope"
	"smartconfig/internal/store"
)

// testHookChecks, if set by a test, adjusts the checks a command runs (its
// graph and where validators are looked up).
var testHookChecks func(*check.Checks)

// recordedFile reports whether sc keeps p (the default scope). sc check
// with no argument looks only at those; the tests point it elsewhere.
var recordedFile = func(p string) bool { return scope.Default().Recorded(p) }

// rowID is what an id or id prefix looks like to sc cat and sc restore. An
// argument of sc check is an id when it looks like one and no file of that
// name exists.
var rowID = regexp.MustCompile(`^[0-9a-fA-F]{1,6}$`)

func isRowID(arg string) bool {
	if _, err := os.Lstat(arg); err == nil {
		return false
	}
	return rowID.MatchString(arg)
}

// checkOpts are how sc check prints what it found.
type checkOpts struct {
	verbose bool // explain each rule, show the validators' own lines
	tsv     bool // records for a script instead of the table (M6 question 5)
}

func newCheckCmd() *cobra.Command {
	var o checkOpts
	var as string
	cmd := &cobra.Command{
		Use:   "check [path|id]...",
		Short: "Check config files, or saved versions, for problems",
		Long: `Check config files for problems before they bite. With no argument, every
file on this machine that sc has a checker for; an id checks that saved
version; --as PATH FILE checks FILE as if it were PATH, before it is
copied there. In a secret file (sc scope says which), what a validator
quotes from it is shown with its secret values hidden; as root,
--show-secrets shows them. Exit status 2 when a file has a blocker or
an error, 1 when a file could not be checked.

--tsv prints records for a script instead, one per line, fields split
by tabs, file by file in the order checked: "file PATH STATE ID", then
the file's "finding RULE SEVERITY PATH LINE KEY TEXT" and "note PATH
TEXT" records. STATE is checked, incomplete (a validator was cut short),
unchecked or no-checker; a checked file's notes may still say that part
of its check did not run. ID is the saved version's id, else -. LINE
and KEY are - when there is none. KEY tells apart findings with the
same text, and holds nothing of a secret value. No field holds a tab, a
line break or another character that is not printable: such a field,
or one that starts with a double quote, is a Go string literal, whose
\xNN is a byte. Compare fields as printed, or unquote them by Go's
rules. --tsv never carries what the validators said.`,
		RunE: func(cmd *cobra.Command, args []string) error {
			if o.tsv && o.verbose {
				return errors.New("--tsv and -v do not go together: --tsv never carries the validators' lines")
			}
			if as != "" {
				if len(args) != 1 {
					return fmt.Errorf("--as %s takes one file to check", as)
				}
				return runCheckAs(cmd, as, args[0], o)
			}
			return runCheck(cmd, args, o)
		},
	}
	cmd.Flags().BoolVarP(&o.verbose, "verbose", "v", false, "explain each rule and show the validators' own lines")
	cmd.Flags().BoolVar(&o.tsv, "tsv", false, "print tab-separated records for a script instead of the table")
	cmd.Flags().StringVar(&as, "as", "", "check the one file given as if it were at this path")
	addShowSecrets(cmd)
	return cmd
}

// runCheckAs checks the content of file as if it were at path: a candidate
// before it is copied into place. Rules about the file on disk at path (its
// mode) are left out, as for a saved version.
func runCheckAs(cmd *cobra.Command, path, file string, o checkOpts) error {
	p, err := filepath.Abs(path)
	if err != nil {
		return err
	}
	data, err := readCandidate(file)
	if err != nil {
		return err
	}
	c, cleanup, err := newChecks()
	if err != nil {
		return err
	}
	defer cleanup()
	return runTargets(cmd, c, []checkTarget{{p + " (from " + file + ")", p, data, true, nil, ""}}, nil, o)
}

// newChecks returns the checks sc check runs, with a scratch directory
// for their copies, and its cleanup.
func newChecks() (*check.Checks, func(), error) {
	home, cleanup, err := scratchHome()
	if err != nil {
		return nil, nil, err
	}
	c := &check.Checks{Home: home}
	if testHookChecks != nil {
		testHookChecks(c)
	}
	return c, cleanup, nil
}

// checkerOf is the checker of path in the graph newChecks uses, found
// without a scratch directory: a command that only needs to know whether a
// path is checked makes none (the chunk J review, J11).
func checkerOf(path string) string {
	c := &check.Checks{}
	if testHookChecks != nil {
		testHookChecks(c)
	}
	return c.GraphInUse().Checker(path)
}

// readCandidate reads a file to check with --as, refusing what sc would
// not keep (more than 8 MB) and anything that is not a regular file.
// O_NONBLOCK: a FIFO with no writer opens at once and is then refused,
// where a plain open would wait for a writer.
func readCandidate(file string) ([]byte, error) {
	f, err := os.OpenFile(file, os.O_RDONLY|syscall.O_NONBLOCK, 0)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return readCandidateFile(f, file)
}

func readCandidateFile(f *os.File, file string) ([]byte, error) {
	fi, err := f.Stat()
	switch {
	case err != nil:
		return nil, err
	case !fi.Mode().IsRegular():
		return nil, fmt.Errorf("%s is not a regular file", file)
	case fi.Size() > fsutil.MaxSize:
		return nil, fmt.Errorf("%s is larger than the %d MB limit", file, fsutil.MaxSize>>20)
	}
	return io.ReadAll(io.LimitReader(f, fsutil.MaxSize+1))
}

// checkTarget is one thing to check: a file as it is now, or a saved row.
type checkTarget struct {
	label string // as shown: the path, or "path (id)"
	path  string
	data  []byte
	saved bool // a version from the store, not the file on disk
	// meta, for a file row, is its mode and owner: rules about them judge
	// these, as scd and sc restore do (the chunk J review, J2).
	meta *check.Meta
	id   string // a saved row's id, for --tsv; "" for a file as it is now or --as's
}

func runCheck(cmd *cobra.Command, args []string, o checkOpts) error {
	c, cleanup, err := newChecks()
	if err != nil {
		return err
	}
	defer cleanup()
	var targets []checkTarget
	var unread []checkNote // files with a checker that could not be read, and why
	if len(args) == 0 {
		for _, p := range c.GraphInUse().Files() {
			if !recordedFile(p) {
				continue // an editor or package backup (x~, x.dpkg-old): not a config file sc keeps
			}
			st, err := fsutil.ReadState(p)
			switch {
			case errors.Is(err, os.ErrPermission):
				unread = append(unread, checkNote{p, p, "not checked: permission denied (run sc check as root)"})
			case err != nil:
				unread = append(unread, checkNote{p, p, "not checked: " + err.Error()})
			case st.Kind == "file":
				targets = append(targets, checkTarget{p, p, st.Data, false, nil, ""})
			}
		}
	}
	var s *store.Store
	for _, a := range args {
		if isRowID(a) {
			if s == nil {
				if s, err = openStore(); err != nil {
					return err
				}
				defer s.Close()
			}
			row, err := s.Get(a)
			if err != nil {
				return err
			}
			if row.Kind == store.KindLink {
				return fmt.Errorf("%s is a link row of %s; sc check reads files", row.ID, row.Path)
			}
			data, err := rowContent(s, row)
			if err != nil {
				return err
			}
			var meta *check.Meta
			if row.Kind == store.KindFile {
				meta = &check.Meta{Mode: row.Mode, UID: row.UID, GID: row.GID}
			}
			targets = append(targets, checkTarget{row.Path + " (" + row.ID + ")", row.Path, data, true, meta, row.ID})
			continue
		}
		p, err := filepath.Abs(a)
		if err != nil {
			return err
		}
		st, err := fsutil.ReadState(p)
		if err != nil {
			return err
		}
		if st.Kind != "file" {
			return fmt.Errorf("%s is a symlink; sc check reads files", p)
		}
		targets = append(targets, checkTarget{p, p, st.Data, false, nil, ""})
	}

	return runTargets(cmd, c, targets, unread, o)
}

// checkNote is a line under the findings table, about the file shown as
// label, whose path is path.
type checkNote struct{ label, path, text string }

func (n checkNote) String() string { return show(n.label) + ": " + show(n.text) }

// runTargets checks targets with c and prints the table, the notes and
// the summary, or with --tsv the records; unread are the files that
// gathering the targets could not read.
func runTargets(cmd *cobra.Command, c *check.Checks, targets []checkTarget, unread []checkNote, o checkOpts) error {
	out := cmd.OutOrStdout()
	var rows []findingRow
	var said []string        // the validators' words behind the notes, for -v
	var recs [][]string      // the --tsv records, file by file
	checked, partial := 0, 0 // partial: a validator was cut short (its note says so)
	unchecked := len(unread)
	notes := append([]checkNote(nil), unread...)
	bad := false
	if o.tsv {
		for _, n := range unread {
			recs = append(recs, []string{"file", n.path, "unchecked", "-"}, []string{"note", n.path, n.text})
		}
	}
	for _, t := range targets {
		var rep check.Report
		var err error
		switch {
		case t.meta != nil:
			rep, err = c.CheckVersion(cmd.Context(), t.path, t.data, *t.meta)
		case t.saved:
			rep, err = c.CheckSaved(cmd.Context(), t.path, t.data)
		default:
			rep, err = c.Check(cmd.Context(), t.path, t.data)
		}
		if err != nil {
			return err
		}
		state := "checked"
		switch {
		case rep.Checker == "":
			state = "no-checker"
			rep.Notes = append(rep.Notes, "no checker reads this file")
		case rep.Unchecked:
			unchecked++ // its note says why (review of chunk F, B6)
			state = "unchecked"
		case rep.Incomplete:
			checked++
			partial++
			state = "incomplete"
		default:
			checked++
		}
		if o.tsv {
			id := t.id
			if id == "" {
				id = "-"
			}
			recs = append(recs, []string{"file", t.path, state, id})
			keys := hideKeys(t.path, t.data, rep.Findings)
			for i, f := range rep.Findings {
				line := "-"
				if f.Line > 0 {
					line = strconv.Itoa(f.Line)
				}
				recs = append(recs, []string{"finding", f.Rule, f.Severity.String(), t.path, line, tsvKey(keys[i]), f.Text})
				bad = bad || f.Severity >= check.Error
			}
			for _, n := range rep.Notes {
				recs = append(recs, []string{"note", t.path, n})
			}
			continue
		}
		hideSaid(t.path, t.data, rep.Findings, rep.Said)
		for _, f := range rep.Findings {
			rows = append(rows, findingRow{t.label, f})
		}
		for _, n := range rep.Notes {
			notes = append(notes, checkNote{t.label, t.path, n})
		}
		for _, s := range rep.Said {
			said = append(said, show(t.label)+": "+show(s))
		}
	}

	// A file that was not checked is not a clean file: exit 1, unless a
	// finding already makes it 2.
	var notChecked error
	var why []string
	if unchecked > 0 {
		why = append(why, count(unchecked, "file")+" not checked")
	}
	if partial > 0 {
		why = append(why, count(partial, "file")+" not fully checked")
	}
	if len(why) > 0 {
		notChecked = fmt.Errorf("%s (see the notes)", strings.Join(why, ", "))
	}
	if o.tsv {
		if err := printTSV(out, recs); err != nil {
			return err
		}
		if bad {
			return exitCode(2)
		}
		return notChecked
	}

	n, err := findingsTable(out, rows)
	if err != nil {
		return err
	}
	for _, note := range notes {
		fmt.Fprintln(out, "note: "+note.String())
	}
	// Like a finding's raw lines, a validator's words behind a note may
	// quote a file: with -v only (M3 follow-up 4).
	switch {
	case len(said) > 0 && o.verbose:
		fmt.Fprintln(out, "\nbehind the notes, from the validators:")
		for _, s := range said {
			fmt.Fprintln(out, "  "+s)
		}
		fmt.Fprintln(out) // the tally that follows is not part of it (B9)
	case len(said) > 0 && len(rows) == 0:
		fmt.Fprintln(out, "sc check -v shows what the validators said.")
	}
	if len(rows) == 0 {
		switch {
		case checked == 0 && len(notes) == 0:
			fmt.Fprintln(out, "no files to check")
		case checked > partial:
			fmt.Fprintf(out, "no problems found in %s\n", count(checked-partial, "file"))
		}
		return notChecked
	}
	fmt.Fprintf(out, "%s in %s.\n", tally(n), count(checked, "file"))
	if o.verbose {
		fs := make([]check.Finding, len(rows))
		for i, r := range rows {
			fs[i] = r.f
		}
		explain(out, fs)
	} else {
		fmt.Fprintln(out, "sc check -v explains; sc log FILE lists the versions to restore.")
	}
	if n[check.Blocker]+n[check.Error] > 0 {
		return exitCode(2)
	}
	return notChecked
}

// findingRow is one line of the findings table.
type findingRow struct {
	label string // the file as shown: its path, or "path (id)"
	f     check.Finding
}

// findingsTable prints the table of rows (nothing when there are none) and
// returns how many findings of each severity it holds.
func findingsTable(out io.Writer, rows []findingRow) (n [check.Blocker + 1]int, err error) {
	if len(rows) == 0 {
		return n, nil
	}
	tw := tabwriter.NewWriter(out, 0, 0, 2, ' ', 0)
	fmt.Fprintln(tw, "SEVERITY\tFILE\tLINE\tRULE\tPROBLEM")
	for _, r := range rows {
		line := "-"
		if r.f.Line > 0 {
			line = fmt.Sprint(r.f.Line)
		}
		fmt.Fprintf(tw, "%s\t%s\t%s\t%s\t%s\n", r.f.Severity, show(r.label), line, r.f.Rule, show(r.f.Text))
		n[r.f.Severity]++
	}
	return n, tw.Flush()
}

// printTSV prints sc check --tsv's records, one per line, each field
// escaped by tsvField.
func printTSV(out io.Writer, recs [][]string) error {
	var b strings.Builder
	for _, r := range recs {
		for i, f := range r {
			if i > 0 {
				b.WriteByte('\t')
			}
			b.WriteString(tsvField(f))
		}
		b.WriteByte('\n')
	}
	_, err := io.WriteString(out, b.String())
	return err
}

// tsvField is s as one field of sc check --tsv: quoted when show() would
// quote it, and more: when it holds any character strconv.IsPrint rejects
// (U+2028 is a line break to Python's splitlines, a bidi control turns
// what is shown around; the step 2 review, T2), or starts with a double
// quote. So it holds no tab and no line break, and a reader unquotes a
// field exactly when it starts with a double quote.
func tsvField(s string) string {
	if strings.HasPrefix(s, `"`) || !utf8.ValidString(s) || strings.ContainsFunc(s, func(r rune) bool { return !strconv.IsPrint(r) }) {
		return strconv.Quote(s)
	}
	return s
}

// tsvKey is what --tsv prints for a finding's key, as hideKeys gives it:
// a hash of it, or - when it has none. A key may be a validator's own line
// (fstab-verify's, netplan's, sshd's), which --tsv never carries; equal
// keys still give equal hashes, so a script compares two checks as
// check.Added does.
func tsvKey(k string) string {
	if k == "" {
		return "-"
	}
	sum := sha256.Sum256([]byte(k))
	return hex.EncodeToString(sum[:8])
}

// tally is "1 blocker, 2 warnings" for the counts findingsTable returns.
func tally(n [check.Blocker + 1]int) string {
	var parts []string
	for _, sev := range []check.Severity{check.Blocker, check.Error, check.Warning} {
		if n[sev] > 0 {
			parts = append(parts, count(n[sev], sev.String()))
		}
	}
	return strings.Join(parts, ", ")
}

// explain prints each rule's explanation once, in the order the findings
// came, and the validators' own lines.
func explain(out io.Writer, fs []check.Finding) {
	seen := map[string]bool{}
	for _, f := range fs {
		if r, ok := check.Lookup(f.Rule); ok && !seen[f.Rule] {
			seen[f.Rule] = true
			fmt.Fprintf(out, "\n%s:\n", f.Rule)
			for _, l := range strings.Split(strings.TrimRight(r.Explain, "\n"), "\n") {
				fmt.Fprintln(out, "  "+l)
			}
		}
	}
	first := true
	for _, f := range fs {
		if f.Raw == "" {
			continue
		}
		if first {
			fmt.Fprintln(out, "\nfrom the validators:")
			first = false
		}
		fmt.Fprintf(out, "  %s:%d: %s\n", show(f.Path), f.Line, show(f.Raw))
	}
}

// count is "1 file" or "3 files".
func count(n int, word string) string {
	if n == 1 {
		return "1 " + word
	}
	return fmt.Sprintf("%d %ss", n, word)
}

// scratchHome returns where the validators' scratch copies go: $SC_HOME
// when its tmp exists and this user may write there (root, once scd made
// it; a command that only reads does not make it: M4 follow-up 7), else a
// private directory of its own that cleanup removes, so a file the user
// can read can be checked without sudo. On a read-only root (the rescue shell) $SC_HOME and
// $TMPDIR are read-only too, and a tmpfs takes the copies
// (fsutil.TempParents). A signal or a broken pipe removes it too.
func scratchHome() (dir string, cleanup func(), err error) {
	home := store.Home()
	tmp := filepath.Join(home, "tmp")
	if fi, err := os.Stat(tmp); err == nil && fi.IsDir() && syscall.Access(tmp, 2 /* W_OK */) == nil {
		return home, func() {}, nil
	}
	dir, err = fsutil.PrivateDir("sc-check-", scratchParents())
	if err != nil {
		return "", nil, fmt.Errorf("no scratch directory for the validators' copies (%s/tmp is not one this user may write); %w", home, err)
	}
	return dir, func() { fsutil.RemoveDir(dir) }, nil
}

// scratchParents are the places tried, in turn, for a private scratch
// directory when $SC_HOME may not be written. Tests replace it.
var scratchParents = fsutil.TempParents
