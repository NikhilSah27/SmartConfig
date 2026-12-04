package store

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
)

// The restore transaction links the successful attempt to its own observation.
// A NULL before_id means that the path was absent when the write was checked.
// Older clients can keep reading and writing the original changes table.
func recordRestorePair(ctx context.Context, conn *sql.Conn, id string, before *Change) error {
	if _, err := conn.ExecContext(ctx, `CREATE TABLE IF NOT EXISTS restore_history (restore_id TEXT PRIMARY KEY, before_id TEXT)`); err != nil {
		return fmt.Errorf("prepare restore history: %w", err)
	}
	var beforeID any
	if before != nil {
		beforeID = before.ID
	}
	_, err := conn.ExecContext(ctx, `INSERT INTO restore_history (restore_id,before_id) VALUES (?,?)`, id, beforeID)
	return err
}

// Restores lists completed restores in recording order, newest first.
func (s *Store) Restores(path string) ([]Row, error) {
	q := `SELECT rowid, ` + cols + ` FROM changes WHERE origin = ?`
	args := []any{OriginRestore}
	if path != "" {
		q += " AND path = ?"
		args = append(args, path)
	}
	return s.queryRows(q+" ORDER BY rowid DESC", args...)
}

// BeforeRestore returns the exact observed state when recorded by the writer.
// For older writers it returns the closest earlier snapshot, marked approximate.
func (s *Store) BeforeRestore(r Row) (before *Change, exact bool, err error) {
	var exists bool
	if err := s.db.QueryRow(`SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE type='table' AND name='restore_history')`).Scan(&exists); err != nil {
		return nil, false, err
	}
	if exists {
		var id sql.NullString
		err := s.db.QueryRow(`SELECT before_id FROM restore_history WHERE restore_id=?`, r.ID).Scan(&id)
		switch {
		case err == nil:
			if !id.Valid {
				return nil, true, nil
			}
			rows, err := s.queryRows(qByID, id.String, r.Path)
			if err != nil {
				return nil, false, err
			}
			if len(rows) != 1 || rows[0].Origin != OriginPreRestore || rows[0].RowID >= r.RowID {
				return nil, false, fmt.Errorf("pre-restore snapshot %s unavailable", id.String)
			}
			return &rows[0].Change, true, nil
		case !errors.Is(err, sql.ErrNoRows):
			return nil, false, err
		}
	}
	before, err = s.AsOf(r.Path, r.RowID-1)
	return before, false, err
}
