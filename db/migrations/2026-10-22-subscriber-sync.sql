-- Issue #352: record whether each signup reached the Buttondown newsletter.
-- Apply once to the production D1 (each ALTER fails harmlessly if its column already exists).
-- Older rows default to 'pending' because their provider result was never recorded.
ALTER TABLE subscribers ADD COLUMN sync_status TEXT NOT NULL DEFAULT 'pending';
ALTER TABLE subscribers ADD COLUMN sync_error TEXT;
ALTER TABLE subscribers ADD COLUMN sync_attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE subscribers ADD COLUMN synced_at TEXT;
-- To find signups that need recovery:
--   SELECT email, sync_status, sync_error, sync_attempts, created_at FROM subscribers
--   WHERE status = 'active' AND sync_status != 'synced';
-- A visitor signing up again with the same address retries the sync automatically.
