package main

import (
	"fmt"
	"io"
	"sort"
	"strings"
	"time"

	"smartconfig/internal/check"
	"smartconfig/internal/store"
)

// Entries arrive newest first, one per path. Keep that ordering within each
// severity. An identical snapshot supplies no evidence of a new problem.
func inspectionLeads(entries []entry) []entry {
	var leads []entry
	for _, e := range entries {
		b, r := e.before, e.row
		if b != nil && r.Kind == b.Kind && r.Blob == b.Blob && r.Target == b.Target && r.Mode == b.Mode && r.UID == b.UID && r.GID == b.GID {
			continue
		}
		leads = append(leads, e)
	}
	sort.SliceStable(leads, func(i, j int) bool {
		if leads[i].sev != leads[j].sev {
			return leads[i].sev > leads[j].sev
		}
		return leads[i].sev == 0 && leads[i].possibleCause && !leads[j].possibleCause
	})
	return leads[:min(len(leads), 4)]
}

func printInspection(out io.Writer, s *store.Store, leads []entry) {
	if len(leads) == 0 {
		fmt.Fprintln(out, "\nNo distinct recorded changes to inspect.")
		return
	}
	// Split recent observations without a finding from evidence of a problem.
	for i, e := range leads {
		switch {
		case e.sev == 0 && e.possibleCause && (i == 0 || leads[i-1].sev > 0):
			fmt.Fprintln(out, "\nPossible boot-related changes to investigate:")
		case e.sev == 0 && !e.possibleCause && (i == 0 || leads[i-1].sev > 0 || leads[i-1].possibleCause):
			fmt.Fprintln(out, "\nRecent changes to inspect (impact unverified):")
		case i == 0 && e.sev >= check.Error:
			fmt.Fprintln(out, "\nStrongest finding to investigate:")
		case i == 0:
			fmt.Fprintln(out, "\nRecent warnings to investigate:")
		case i == 1 && leads[0].sev >= check.Error:
			fmt.Fprintln(out, "\nOther recent findings:")
		}
		r, b := e.row, e.before
		why := e.problem
		if why == "-" {
			why = "change recorded"
		}
		healthy := e.healthyBefore && b != nil && inspectable(s, *b)
		if healthy {
			why = strings.TrimSuffix(why, " (healthy ID "+b.ID+")")
		}
		fmt.Fprintf(out, "  %s  %s  %s\n", when(time.Unix(r.TS, 0)), show(r.Path), why)
		if healthy {
			fmt.Fprintf(out, "    Healthy version: %s\n", b.ID)
		}
		if r.Kind == store.KindFile && e.sev > 0 && strings.HasPrefix(e.problem, e.sev.String()+" ") {
			fmt.Fprintf(out, "    sc check -v %s\n", r.ID)
		}
		// Diff supports regular files and symlinks. Absence and digest-only
		// rows have no text; offer a usable history command in those cases.
		if b != nil && inspectable(s, *b) && inspectable(s, r.Change) {
			fmt.Fprintf(out, "    sc diff %s %s\n", b.ID, r.ID)
		} else {
			fmt.Fprintf(out, "    sc log -- %s\n", shellQuote(r.Path))
			if b != nil && r.Kind == store.KindDeleted && inspectable(s, *b) {
				fmt.Fprintf(out, "    sc cat %s\n", b.ID)
			}
		}
	}
}

func inspectable(s *store.Store, r store.Change) bool {
	return !s.FingerprintOnly(r.Path) && (r.Kind == store.KindLink || (r.Kind == store.KindFile && s.HasObject(r.Blob)))
}
