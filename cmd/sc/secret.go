package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"github.com/spf13/cobra"

	"smartconfig/internal/check"
	"smartconfig/internal/redact"
	"smartconfig/internal/scope"
)

// showSecrets is set by --show-secrets (sc cat, sc diff and sc check):
// secret files are shown as stored. Only root may set it (chunk K, step
// 7). Each run builds its commands afresh, which sets it back to false.
var showSecrets bool

// geteuid is os.Geteuid; the tests point it elsewhere.
var geteuid = os.Geteuid

// addShowSecrets gives cmd the --show-secrets flag. Set by anyone but
// root, it is an error before cmd reads anything.
func addShowSecrets(cmd *cobra.Command) {
	cmd.Flags().BoolVar(&showSecrets, "show-secrets", false, "show the secret values of secret files as stored (root only)")
	cmd.PreRunE = func(*cobra.Command, []string) error {
		if showSecrets && geteuid() != 0 {
			return errors.New("--show-secrets needs root")
		}
		return nil
	}
}

// secrecy is how a file's content is shown.
type secrecy int

const (
	notSecret    secrecy = iota // as stored
	secretValues                // its secret values hidden (scope: secret)
	secretWhole                 // every line hidden (scope: hide)
)

// secretFile returns how p's content is shown: sc stores a secret file's
// content but shows its secret values, or all of it, hidden. Like the
// store's FingerprintOnly, it asks of p as given and of p with its
// directories resolved. The tests point it elsewhere.
var secretFile = func(p string) secrecy {
	if k := secrecyOf(p); k != notSecret {
		return k
	}
	dir, err := filepath.EvalSymlinks(filepath.Dir(p))
	if err != nil {
		return notSecret
	}
	return secrecyOf(filepath.Join(dir, filepath.Base(p)))
}

// secrecyOf is what the default scope says of p as given.
func secrecyOf(p string) secrecy {
	switch d := scope.Default(); {
	case d.Hidden(p):
		return secretWhole
	case d.Secret(p):
		return secretValues
	}
	return notSecret
}

// hideSecrets returns data, p's content, with its secret values replaced
// by hide's markers when p is a secret file and --show-secrets is not
// set, and how many it hid.
func hideSecrets(p string, data []byte, hide redact.Hider) ([]byte, int) {
	if showSecrets {
		return data, 0
	}
	switch secretFile(p) {
	case secretWhole:
		return redact.Whole(data, hide)
	case secretValues:
		return redact.File(p, data, hide)
	}
	return data, 0
}

// hiddenNote says on stderr that the secret values of p are shown as
// marker, and how to see them.
func hiddenNote(p, marker string) {
	fmt.Fprintf(noteOut, "sc: note: the secret values of %s are shown as %s (as root, --show-secrets shows them)\n", show(p), marker)
}

// hideSaid hides, when p is a secret file, its secret values (data is the
// content that was checked) in what the validators said about it: the
// findings' raw lines and the words behind the notes. A validator may
// quote the line it stopped at. --show-secrets leaves them as said.
func hideSaid(p string, data []byte, fs []check.Finding, said []string) {
	k := secretFile(p)
	if showSecrets || k == notSecret {
		return
	}
	vals := redact.Values(p, data, k == secretWhole)
	for i := range fs {
		if fs[i].Raw != "" {
			fs[i].Raw = redact.Line(fs[i].Raw, vals, redact.Plain)
		}
	}
	for i := range said {
		said[i] = redact.Line(said[i], vals, redact.Plain)
	}
}

// hideKeys returns the key of each of fs as sc check --tsv hashes it: as
// the checker made it, but in a secret file (p, whose content data is
// what was checked) with no secret value in it. There a key may be the
// hash of a line that holds one, or a validator's line that quotes one,
// and a hash of either is guessed back with a word list (the step 2
// review, T1). So a line's own key at the front of a key gives way to the
// line as sc cat shows it, and the values in the rest are hidden as -v
// hides them. Two lines that differ only in a secret value then get the
// same key. --show-secrets changes nothing: a key is for a script.
func hideKeys(p string, data []byte, fs []check.Finding) []string {
	keys := make([]string, len(fs))
	for i, f := range fs {
		keys[i] = f.Key
	}
	k := secretFile(p)
	if k == notSecret || len(fs) == 0 {
		return keys
	}
	var shown []byte
	if k == secretWhole {
		shown, _ = redact.Whole(data, redact.Plain)
	} else {
		shown, _ = redact.File(p, data, redact.Plain)
	}
	lines := strings.Split(string(shown), "\n") // as lineKey splits data: line for line
	vals := redact.Values(p, data, k == secretWhole)
	for i, f := range fs {
		if f.Key == "" {
			continue
		}
		// Apart: hiding the two as one, a value at the end of the line
		// (YAML's "password: x") would take the validator's words with it.
		line, rest := "", f.Key
		if lk := check.LineKey(data, f.Line); lk != "" && strings.HasPrefix(rest, lk) && f.Line <= len(lines) {
			line, rest = lines[f.Line-1], rest[len(lk):]
		}
		keys[i] = line + redact.Line(rest, vals, redact.Plain)
	}
	return keys
}
