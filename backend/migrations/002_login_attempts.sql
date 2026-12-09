CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY,
    client_key TEXT NOT NULL,
    attempted_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_login_attempts_client_time
    ON login_attempts (client_key, attempted_at);
