-- 068: errors of the API, the web app and the till, for the platform admin (D23).
-- One row per source, place and type; `count` goes up. No request data is kept.
BEGIN;

CREATE TABLE IF NOT EXISTS platform.error_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source TEXT NOT NULL CHECK (source IN ('api', 'web', 'mobile')),
    app_version TEXT NOT NULL,
    place TEXT NOT NULL,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    stack TEXT NOT NULL,
    tenant_id UUID REFERENCES platform.tenants (id) ON DELETE CASCADE,
    trace_id TEXT,
    first_seen TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen TIMESTAMPTZ NOT NULL DEFAULT now(),
    count INTEGER NOT NULL DEFAULT 1,
    done_at TIMESTAMPTZ,
    UNIQUE (source, place, error_type)
);

CREATE INDEX IF NOT EXISTS idx_error_reports_last_seen ON platform.error_reports (last_seen);

GRANT SELECT, INSERT, UPDATE, DELETE ON platform.error_reports TO shopper_app;
GRANT ALL ON platform.error_reports TO shopper_migrate;

COMMIT;
