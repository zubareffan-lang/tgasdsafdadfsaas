"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Run the full schema SQL
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.create_table(
        "users",
        sa.Column("id",         postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("email",      sa.String,  nullable=False, unique=True),
        sa.Column("password",   sa.String,  nullable=False),
        sa.Column("full_name",  sa.String),
        sa.Column("plan",       sa.String,  nullable=False, server_default="free"),
        sa.Column("is_active",  sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )

    op.create_table(
        "proxies",
        sa.Column("id",           postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",      postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label",        sa.String),
        sa.Column("protocol",     sa.String, nullable=False, server_default="socks5"),
        sa.Column("host",         sa.String, nullable=False),
        sa.Column("port",         sa.Integer, nullable=False),
        sa.Column("username",     sa.String),
        sa.Column("password",     sa.String),
        sa.Column("is_active",    sa.Boolean, server_default="true"),
        sa.Column("last_checked", sa.TIMESTAMP(timezone=True)),
        sa.Column("latency_ms",   sa.Integer),
        sa.Column("created_at",   sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )

    op.create_table(
        "tg_accounts",
        sa.Column("id",               postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",          postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("phone",            sa.String, nullable=False),
        sa.Column("session_string",   sa.Text),
        sa.Column("session_file",     sa.String),
        sa.Column("api_id",           sa.Integer, nullable=False),
        sa.Column("api_hash",         sa.String,  nullable=False),
        sa.Column("proxy_id",         postgresql.UUID(as_uuid=False), sa.ForeignKey("proxies.id", ondelete="SET NULL")),
        sa.Column("username",         sa.String),
        sa.Column("first_name",       sa.String),
        sa.Column("last_name",        sa.String),
        sa.Column("bio",              sa.Text),
        sa.Column("avatar_url",       sa.String),
        sa.Column("status",           sa.String, nullable=False, server_default="inactive"),
        sa.Column("last_seen",        sa.TIMESTAMP(timezone=True)),
        sa.Column("flood_wait_until", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at",       sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at",       sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("user_id", "phone"),
    )

    op.create_table(
        "channels",
        sa.Column("id",              postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",         postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tg_id",           sa.BigInteger),
        sa.Column("username",        sa.String),
        sa.Column("title",           sa.String),
        sa.Column("description",     sa.Text),
        sa.Column("member_count",    sa.Integer),
        sa.Column("avg_views",       sa.Integer),
        sa.Column("avg_reactions",   sa.Integer),
        sa.Column("post_frequency",  sa.Float),
        sa.Column("engagement_rate", sa.Float),
        sa.Column("ai_score",        sa.Float),
        sa.Column("category",        sa.String),
        sa.Column("language",        sa.String, server_default="ru"),
        sa.Column("is_monitored",    sa.Boolean, nullable=False, server_default="false"),
        sa.Column("last_analyzed",   sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at",      sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at",      sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("user_id", "tg_id"),
    )

    op.create_table(
        "automation_tasks",
        sa.Column("id",             postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",        postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id",      ondelete="CASCADE"), nullable=False),
        sa.Column("account_id",     postgresql.UUID(as_uuid=False), sa.ForeignKey("tg_accounts.id",ondelete="CASCADE"), nullable=False),
        sa.Column("channel_id",     postgresql.UUID(as_uuid=False), sa.ForeignKey("channels.id",   ondelete="CASCADE")),
        sa.Column("task_type",      sa.String, nullable=False),
        sa.Column("persona",        sa.String, server_default="friendly"),
        sa.Column("config",         postgresql.JSONB, server_default="{}"),
        sa.Column("status",         sa.String, nullable=False, server_default="pending"),
        sa.Column("next_run",       sa.TIMESTAMP(timezone=True)),
        sa.Column("last_run",       sa.TIMESTAMP(timezone=True)),
        sa.Column("run_count",      sa.Integer, nullable=False, server_default="0"),
        sa.Column("celery_task_id", sa.String),
        sa.Column("created_at",     sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at",     sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )

    op.create_table(
        "activity_logs",
        sa.Column("id",         postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",    postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id",         ondelete="CASCADE"), nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("tg_accounts.id",   ondelete="SET NULL")),
        sa.Column("task_id",    postgresql.UUID(as_uuid=False), sa.ForeignKey("automation_tasks.id",ondelete="SET NULL")),
        sa.Column("channel_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("channels.id",      ondelete="SET NULL")),
        sa.Column("event_type", sa.String, nullable=False),
        sa.Column("message_id", sa.BigInteger),
        sa.Column("details",    postgresql.JSONB),
        sa.Column("success",    sa.Boolean, nullable=False, server_default="true"),
        sa.Column("error_msg",  sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )

    op.create_table(
        "scheduled_posts",
        sa.Column("id",              postgresql.UUID(as_uuid=False), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id",         postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id",       ondelete="CASCADE"), nullable=False),
        sa.Column("account_id",      postgresql.UUID(as_uuid=False), sa.ForeignKey("tg_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel_id",      postgresql.UUID(as_uuid=False), sa.ForeignKey("channels.id",    ondelete="CASCADE"), nullable=False),
        sa.Column("content",         sa.Text,    nullable=False),
        sa.Column("media_urls",      postgresql.ARRAY(sa.Text)),
        sa.Column("scheduled_at",    sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("posted_at",       sa.TIMESTAMP(timezone=True)),
        sa.Column("tg_message_id",   sa.BigInteger),
        sa.Column("status",          sa.String, nullable=False, server_default="scheduled"),
        sa.Column("auto_edit_at",    sa.TIMESTAMP(timezone=True)),
        sa.Column("edit_content",    sa.Text),
        sa.Column("created_at",      sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )

    # Indexes
    op.create_index("idx_tg_accounts_user",    "tg_accounts",      ["user_id"])
    op.create_index("idx_tg_accounts_status",  "tg_accounts",      ["status"])
    op.create_index("idx_channels_user",       "channels",         ["user_id"])
    op.create_index("idx_automation_tasks_status",   "automation_tasks", ["status"])
    op.create_index("idx_activity_logs_user",  "activity_logs",    ["user_id"])
    op.create_index("idx_activity_logs_created","activity_logs",   ["created_at"])
    op.create_index("idx_scheduled_posts_at",  "scheduled_posts",  ["scheduled_at"])


def downgrade() -> None:
    op.drop_table("scheduled_posts")
    op.drop_table("activity_logs")
    op.drop_table("automation_tasks")
    op.drop_table("channels")
    op.drop_table("tg_accounts")
    op.drop_table("proxies")
    op.drop_table("users")
