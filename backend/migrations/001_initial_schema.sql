CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE CHECK (email = lower(email) AND length(email) <= 254),
    password_hash TEXT NOT NULL CHECK (length(password_hash) > 0),
    role TEXT NOT NULL CHECK (role IN ('user', 'admin')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS auditoriums (
    id INTEGER PRIMARY KEY CHECK (id BETWEEN 1 AND 10),
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY,
    auditorium_id INTEGER NOT NULL REFERENCES auditoriums(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    starts_at INTEGER NOT NULL,
    ends_at INTEGER NOT NULL CHECK (starts_at < ends_at),
    purpose TEXT NOT NULL CHECK (length(trim(purpose)) BETWEEN 1 AND 200),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
    created_at INTEGER NOT NULL,
    cancelled_by INTEGER REFERENCES users(id),
    cancelled_at INTEGER,
    cancellation_reason TEXT CHECK (
        cancellation_reason IS NULL OR length(trim(cancellation_reason)) BETWEEN 1 AND 200
    ),
    CHECK (
        (status = 'active' AND cancelled_by IS NULL AND cancelled_at IS NULL)
        OR (status = 'cancelled' AND cancelled_by IS NOT NULL AND cancelled_at IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE CHECK (length(token_hash) > 0),
    user_id INTEGER REFERENCES users(id),
    expires_at INTEGER NOT NULL,
    csrf_token TEXT NOT NULL CHECK (length(csrf_token) > 0)
);

CREATE INDEX IF NOT EXISTS idx_reservations_auditorium_status_times
    ON reservations (auditorium_id, status, starts_at, ends_at);
CREATE INDEX IF NOT EXISTS idx_reservations_user_starts_at
    ON reservations (user_id, starts_at);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);

INSERT OR IGNORE INTO auditoriums (id, name) VALUES
    (1, 'Auditorio 1'),
    (2, 'Auditorio 2'),
    (3, 'Auditorio 3'),
    (4, 'Auditorio 4'),
    (5, 'Auditorio 5'),
    (6, 'Auditorio 6'),
    (7, 'Auditorio 7'),
    (8, 'Auditorio 8'),
    (9, 'Auditorio 9'),
    (10, 'Auditorio 10');
