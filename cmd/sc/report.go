package main

import (
	"bufio"
	"bytes"
	_ "embed"
	"fmt"
	"html/template"
	"io"
	"path/filepath"
	"strconv"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/spf13/cobra"
	"smartconfig/internal/redact"
	"smartconfig/internal/store"
)

func newReportCmd() *cobra.Command {
	var html bool
	var path string
	cmd := &cobra.Command{
		Use:     "report [restore-id]",
		Aliases: []string{"recovery-log"},
		Short:   "Browse recorded restores, newest first",
		Args:    cobra.MaximumNArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			s, err := openStore()
			if err != nil {
				return err
			}
			defer s.Close()
			if len(args) == 1 && filepath.IsAbs(args[0]) && path == "" {
				path = args[0]
				args = nil
			}
			if path != "" {
				path, err = filepath.Abs(path)
				if err != nil {
					return err
				}
			}
			rows, err := s.Restores(path)
			if err != nil {
				return err
			}
			out := cmd.OutOrStdout()
			if len(args) == 1 {
				for _, r := range rows {
					if r.ID == args[0] {
						if html {
							return reportHTML(out, s, []store.Row{r})
						}
						return reportText(out, s, r)
					}
				}
				return fmt.Errorf("no recorded restore with ID %s; run sc report to see restore IDs", show(args[0]))
			}
			if html {
				return reportHTML(out, s, rows)
			}
			return reportMenu(cmd.InOrStdin(), out, s, rows)
		},
	}
	cmd.Flags().BoolVar(&html, "html", false, "write a self-contained, offline HTML report to stdout")
	cmd.Flags().StringVar(&path, "path", "", "list restores for one file")
	return cmd
}

func reportMenu(in io.Reader, out io.Writer, s *store.Store, rows []store.Row) error {
	if len(rows) == 0 {
		_, err := fmt.Fprintln(out, "No recorded restores.")
		return err
	}
	if _, err := fmt.Fprintln(out, "Recorded restores · newest first"); err != nil {
		return err
	}
	for i, r := range rows {
		if _, err := fmt.Fprintf(out, "%d.  %s  %s  %s\n", i+1, reportTime(r), r.ID, show(r.Path)); err != nil {
			return err
		}
	}
	if !atTerminal(in, out) {
		_, err := fmt.Fprintln(out, "Use sc report <restore-id> to view the changes.")
		return err
	}
	input := bufio.NewScanner(in)
	for {
		if _, err := fmt.Fprint(out, "Choose a restore number (q to quit): "); err != nil {
			return err
		}
		if !input.Scan() {
			return input.Err()
		}
		choice := strings.TrimSpace(input.Text())
		if choice == "q" || choice == "" {
			return nil
		}
		n, err := strconv.Atoi(choice)
		if err != nil || n < 1 || n > len(rows) {
			if _, err := fmt.Fprintf(out, "Enter a number from 1 to %d.\n", len(rows)); err != nil {
				return err
			}
			continue
		}
		return reportText(out, s, rows[n-1])
	}
}

func reportTime(r store.Row) string {
	return time.Unix(r.TS, 0).Local().Format("2006-01-02 15:04:05 MST")
}

type reportState struct {
	Summary, Text string
	comparable    bool
}
type restoreDetail struct {
	ID, Path, Time, Source, BeforeLabel, Diff string
	Before, After                             reportState
}

func readReportState(s *store.Store, c *store.Change) (state reportState, data []byte) {
	if c == nil || c.Kind == store.KindDeleted {
		return reportState{Summary: "Missing file", comparable: true}, nil
	}
	state.Summary = fmt.Sprintf("%s · %d bytes · mode %s · uid %d · gid %d", c.Kind, c.Size, octalMode(c.Mode), c.UID, c.GID)
	content, err := rowContent(s, *c)
	if err != nil {
		state.Summary += " · " + show(err.Error())
		return state, nil
	}
	if !utf8.Valid(content) || bytes.IndexByte(content, 0) >= 0 {
		state.Summary += " · binary content"
		return state, nil
	}
	if len(content) == 0 {
		state.Summary += " · Empty file"
	}
	state.comparable = true
	return state, content
}

// Preserve text layout while making terminal controls in recorded content visible.
func reportSafeText(data []byte) string {
	var b strings.Builder
	for _, r := range string(data) {
		if (unicode.IsControl(r) && r != '\n' && r != '\t') || unicode.Is(unicode.Cf, r) {
			fmt.Fprintf(&b, "\\u%04x", r)
		} else {
			b.WriteRune(r)
		}
	}
	return b.String()
}

func reportDetail(s *store.Store, r store.Row) (d restoreDetail) {
	d.ID, d.Path, d.Time = r.ID, show(r.Path), reportTime(r)
	d.Source = show(r.Intent)
	before, exact, err := s.BeforeRestore(r)
	d.BeforeLabel = "Before restore"
	var a, b []byte
	switch {
	case err != nil:
		d.Before.Summary = "Unavailable · " + show(err.Error())
	case !exact && before == nil:
		d.Before.Summary = "Unavailable · no earlier recorded state"
	default:
		if !exact {
			d.BeforeLabel = "Earlier recorded state (exact before state unavailable)"
		}
		d.Before, a = readReportState(s, before)
	}
	d.After, b = readReportState(s, &r.Change)
	ah, bh := redact.Sides(hiddenValues(r.Path, a), hiddenValues(r.Path, b))
	shownA, _ := hideSecrets(r.Path, a, ah)
	shownB, _ := hideSecrets(r.Path, b, bh)
	d.Before.Text = reportSafeText(shownA)
	d.After.Text = reportSafeText(shownB)
	if !d.Before.comparable || !d.After.comparable {
		d.Diff = "Content comparison unavailable."
		return
	}
	diff, err := store.UnifiedDiff(shownA, shownB, d.BeforeLabel, "After restore")
	switch {
	case err != nil:
		d.Diff = "Content comparison unavailable: " + show(err.Error())
	case diff != "":
		d.Diff = reportSafeText([]byte(diff))
	case !bytes.Equal(a, b):
		d.Diff = "Only hidden values differ."
	default:
		d.Diff = "No text changes."
	}
	return
}

func reportText(out io.Writer, s *store.Store, r store.Row) error {
	d := reportDetail(s, r)
	_, err := fmt.Fprintf(out, "%s  %s  %s  (%s)\n%s: %s\nAfter restore: %s\n%s\n", d.Time, d.ID, d.Path, d.Source, d.BeforeLabel, d.Before.Summary, d.After.Summary, strings.TrimSuffix(d.Diff, "\n"))
	return err
}

//go:embed report.html
var reportTemplate string
var recoveryPage = template.Must(template.New("report").Parse(reportTemplate))

// Each record is rendered separately so exporting a long history holds at
// most one restore's contents in memory.
func reportHTML(out io.Writer, s *store.Store, rows []store.Row) error {
	if err := recoveryPage.ExecuteTemplate(out, "header", len(rows)); err != nil {
		return err
	}
	for _, r := range rows {
		if err := recoveryPage.ExecuteTemplate(out, "restore", reportDetail(s, r)); err != nil {
			return err
		}
	}
	_, err := io.WriteString(out, "</main></body></html>\n")
	return err
}
