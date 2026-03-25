-- ============================================================
-- Telegram Automation SaaS — PostgreSQL Schema
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── Users ───────────────────────────────────────────────────
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email       TEXT UNIQUE NOT NULL,
    password    TEXT NOT NULL,                      -- bcrypt hash
    full_name   TEXT,
    plan        TEXT NOT NULL DEFAULT 'free',       -- free | pro | business
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Telegram Accounts ───────────────────────────────────────
CREATE TABLE tg_accounts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    phone           TEXT NOT NULL,
    session_string  TEXT,                           -- Telethon/Pyrogram StringSession
    session_file    TEXT,                           -- path to .session file
    api_id          INTEGER NOT NULL,
    api_hash        TEXT NOT NULL,
    proxy_id        UUID,                           -- FK set below
    username        TEXT,
    first_name      TEXT,
    last_name       TEXT,
    bio             TEXT,
    avatar_url      TEXT,
    status          TEXT NOT NULL DEFAULT 'inactive', -- active | inactive | banned | flood_wait
    last_seen       TIMESTAMPTZ,
    flood_wait_until TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, phone)
);

-- ─── Proxies ─────────────────────────────────────────────────
CREATE TABLE proxies (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    label       TEXT,
    protocol    TEXT NOT NULL DEFAULT 'socks5',    -- socks5 | http | mtproto
    host        TEXT NOT NULL,
    port        INTEGER NOT NULL,
    username    TEXT,
    password    TEXT,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    last_checked TIMESTAMPTZ,
    latency_ms  INTEGER,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE tg_accounts ADD CONSTRAINT fk_proxy
    FOREIGN KEY (proxy_id) REFERENCES proxies(id) ON DELETE SET NULL;

-- ─── Channels ─────────────────────────────────────────────────
CREATE TABLE channels (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tg_id           BIGINT,                         -- Telegram channel ID
    username        TEXT,
    title           TEXT,
    description     TEXT,
    member_count    INTEGER,
    avg_views       INTEGER,
    avg_reactions   INTEGER,
    post_frequency  FLOAT,                          -- posts per day
    engagement_rate FLOAT,
    ai_score        FLOAT,                          -- 0..100 AI quality rating
    category        TEXT,
    language        TEXT DEFAULT 'ru',
    is_monitored    BOOLEAN NOT NULL DEFAULT FALSE,
    last_analyzed   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, tg_id)
);

-- ─── Automation Tasks ────────────────────────────────────────
CREATE TABLE automation_tasks (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id      UUID NOT NULL REFERENCES tg_accounts(id) ON DELETE CASCADE,
    channel_id      UUID REFERENCES channels(id) ON DELETE CASCADE,
    task_type       TEXT NOT NULL,  -- comment | reaction | watch | schedule_post | update_profile
    persona         TEXT DEFAULT 'friendly',  -- expert | friendly | informative
    config          JSONB NOT NULL DEFAULT '{}',
    status          TEXT NOT NULL DEFAULT 'pending', -- pending | running | paused | completed | failed
    next_run        TIMESTAMPTZ,
    last_run        TIMESTAMPTZ,
    run_count       INTEGER NOT NULL DEFAULT 0,
    celery_task_id  TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Activity Logs ───────────────────────────────────────────
CREATE TABLE activity_logs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id  UUID REFERENCES tg_accounts(id) ON DELETE SET NULL,
    task_id     UUID REFERENCES automation_tasks(id) ON DELETE SET NULL,
    channel_id  UUID REFERENCES channels(id) ON DELETE SET NULL,
    event_type  TEXT NOT NULL,   -- comment_sent | reaction_added | message_edited | profile_updated | error
    message_id  BIGINT,
    details     JSONB,
    success     BOOLEAN NOT NULL DEFAULT TRUE,
    error_msg   TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Scheduled Posts ─────────────────────────────────────────
CREATE TABLE scheduled_posts (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id  UUID NOT NULL REFERENCES tg_accounts(id) ON DELETE CASCADE,
    channel_id  UUID NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    content     TEXT NOT NULL,
    media_urls  TEXT[],
    scheduled_at TIMESTAMPTZ NOT NULL,
    posted_at   TIMESTAMPTZ,
    tg_message_id BIGINT,
    status      TEXT NOT NULL DEFAULT 'scheduled', -- scheduled | posted | failed | cancelled
    auto_edit_at TIMESTAMPTZ,
    edit_content TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Indexes ─────────────────────────────────────────────────
CREATE INDEX idx_tg_accounts_user ON tg_accounts(user_id);
CREATE INDEX idx_tg_accounts_status ON tg_accounts(status);
CREATE INDEX idx_channels_user ON channels(user_id);
CREATE INDEX idx_channels_monitored ON channels(is_monitored) WHERE is_monitored = TRUE;
CREATE INDEX idx_automation_tasks_status ON automation_tasks(status);
CREATE INDEX idx_automation_tasks_next_run ON automation_tasks(next_run) WHERE status = 'running';
CREATE INDEX idx_activity_logs_user ON activity_logs(user_id);
CREATE INDEX idx_activity_logs_created ON activity_logs(created_at DESC);
CREATE INDEX idx_scheduled_posts_scheduled ON scheduled_posts(scheduled_at) WHERE status = 'scheduled';

-- ─── Updated_at trigger ──────────────────────────────────────
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated           BEFORE UPDATE ON users           FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_tg_accounts_updated     BEFORE UPDATE ON tg_accounts     FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_channels_updated        BEFORE UPDATE ON channels        FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER trg_automation_tasks_updated BEFORE UPDATE ON automation_tasks FOR EACH ROW EXECUTE FUNCTION update_updated_at();
