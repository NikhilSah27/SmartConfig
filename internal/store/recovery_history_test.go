package store

import (
	"path/filepath"
	"testing"
)

func TestRestoreHistoryPairsSameSecondAndInterleavedObservations(t *testing.T) {
	s, dir := setup(t)
	clock(s)
	p := filepath.Join(dir, "record")
	write(t, p, "good", 0600)
	good, _ := snap(t, s, p)
	write(t, p, "first", 0600)
	var otherID string
	testHookBeforeRestoreLock = func() {
		testHookBeforeRestoreLock = nil
		other, _, err := s.savePreRestore(good)
		if err != nil {
			t.Fatal(err)
		}
		otherID = other.ID
	}
	t.Cleanup(func() { testHookBeforeRestoreLock = nil })
	first, before, err := s.Restore(good.ID)
	if err != nil {
		t.Fatal(err)
	}
	write(t, p, "second", 0600)
	second, _, err := s.Restore(good.ID)
	if err != nil {
		t.Fatal(err)
	}
	rows, err := s.Restores(p)
	if err != nil || len(rows) != 2 || rows[0].ID != second.ID || rows[1].ID != first.ID || first.TS != second.TS {
		t.Fatalf("history %v: %v", rows, err)
	}
	got, exact, err := s.BeforeRestore(rows[1])
	if err != nil || !exact || got == nil || got.ID != before.ID || got.ID == otherID {
		t.Fatalf("before %v, exact %t, err %v", got, exact, err)
	}
}
