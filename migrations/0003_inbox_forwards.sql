CREATE TABLE IF NOT EXISTS inbox_forwards (
 email_id TEXT PRIMARY KEY,
 thread_id TEXT NOT NULL,
 lease_until INTEGER NOT NULL DEFAULT 0,
 attempts INTEGER NOT NULL DEFAULT 0,
 sent_at INTEGER,
 provider_id TEXT
);
