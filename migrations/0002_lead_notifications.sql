CREATE TABLE IF NOT EXISTS lead_notifications (
 lead_id INTEGER PRIMARY KEY REFERENCES leads(id),
 attempts INTEGER NOT NULL DEFAULT 0,
 next_attempt INTEGER NOT NULL DEFAULT 0,
 sent_at INTEGER,
 last_error TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS lead_notifications_due ON lead_notifications(next_attempt) WHERE sent_at IS NULL;
