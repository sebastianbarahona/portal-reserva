PRAGMA foreign_keys = OFF;

CREATE TABLE auditoriums_new (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) BETWEEN 1 AND 80),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

INSERT INTO auditoriums_new (id, name, active)
SELECT id, name, 1 FROM auditoriums;

DROP TABLE auditoriums;
ALTER TABLE auditoriums_new RENAME TO auditoriums;

CREATE TABLE IF NOT EXISTS app_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    opening_time TEXT NOT NULL,
    closing_time TEXT NOT NULL,
    updated_at INTEGER NOT NULL,
    updated_by INTEGER REFERENCES users(id)
);

INSERT OR IGNORE INTO app_settings (id, opening_time, closing_time, updated_at, updated_by)
VALUES (1, '08:00', '22:00', 0, NULL);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    actor_user_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT,
    detail TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log (created_at);

PRAGMA foreign_keys = ON;
