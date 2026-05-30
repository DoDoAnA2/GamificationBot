"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2025-04-15 10:00:00.000000

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # users
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("username", sa.String(64), nullable=True),
        sa.Column("first_name", sa.String(128), nullable=True),
        sa.Column("last_name", sa.String(128), nullable=True),
        sa.Column("language", sa.String(2), nullable=False, server_default="uk"),
        sa.Column("registered_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("current_streak", sa.Integer, nullable=False, server_default="0"),
        sa.Column("max_streak", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_active_date", sa.Date, nullable=True),
        sa.Column("streak_shields", sa.Integer, nullable=False, server_default="1"),
        sa.Column("is_admin", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("settings", sa.JSON, nullable=False, server_default="{}"),
    )

    # disciplines
    op.create_table(
        "disciplines",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("language", sa.String(2), nullable=False, server_default="uk"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
    )

    # topics
    op.create_table(
        "topics",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("discipline_id", sa.BigInteger,
                  sa.ForeignKey("disciplines.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
    )

    # questions
    op.create_table(
        "questions",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("topic_id", sa.BigInteger,
                  sa.ForeignKey("topics.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("created_by", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="SET NULL"),
                  nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("type", sa.Enum("single", "multi", "open", name="question_type"),
                  nullable=False, server_default="single"),
        sa.Column("difficulty", sa.Integer, nullable=False, server_default="1"),
        sa.Column("explanation", sa.Text, nullable=True),
        sa.Column("xp_reward", sa.Integer, nullable=False, server_default="10"),
        sa.Column("extra_data", sa.JSON, nullable=False, server_default="{}"),
    )

    # answer_options
    op.create_table(
        "answer_options",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("question_id", sa.BigInteger,
                  sa.ForeignKey("questions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("is_correct", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
    )

    # user_progress
    op.create_table(
        "user_progress",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("user_id", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("discipline_id", sa.BigInteger,
                  sa.ForeignKey("disciplines.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("xp", sa.Integer, nullable=False, server_default="0"),
        sa.Column("level", sa.Integer, nullable=False, server_default="1"),
        sa.Column("sessions_completed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("answers_total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("answers_correct", sa.Integer, nullable=False, server_default="0"),
        sa.Column("accuracy", sa.Float, nullable=False, server_default="0"),
        sa.UniqueConstraint("user_id", "discipline_id",
                            name="uq_user_progress_user_disc"),
    )

    # user_answers
    op.create_table(
        "user_answers",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("question_id", sa.BigInteger,
                  sa.ForeignKey("questions.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("is_correct", sa.Boolean, nullable=False),
        sa.Column("response_time_ms", sa.Integer, nullable=False, server_default="0"),
        sa.Column("answered_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False, index=True),
    )

    # achievements
    op.create_table(
        "achievements",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("code", sa.String(64), unique=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("icon", sa.String(16), nullable=True),
        sa.Column("rarity", sa.Enum("bronze", "silver", "gold", "legendary",
                                    name="achievement_rarity"),
                  nullable=False, server_default="bronze"),
        sa.Column("is_secret", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("criterion", sa.JSON, nullable=False, server_default="{}"),
    )

    # user_achievements
    op.create_table(
        "user_achievements",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("achievement_id", sa.BigInteger,
                  sa.ForeignKey("achievements.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("earned_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievements"),
    )

    # daily_quests
    op.create_table(
        "daily_quests",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("criterion", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("reward_xp", sa.Integer, nullable=False, server_default="20"),
        sa.Column("valid_date", sa.Date, nullable=False, index=True),
    )

    # user_quest_progress
    op.create_table(
        "user_quest_progress",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.Column("user_id", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("quest_id", sa.BigInteger,
                  sa.ForeignKey("daily_quests.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("progress_value", sa.Integer, nullable=False, server_default="0"),
        sa.Column("is_completed", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "quest_id", name="uq_user_quest"),
    )

    # admin_log
    op.create_table(
        "admin_log",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("admin_id", sa.BigInteger,
                  sa.ForeignKey("users.id", ondelete="SET NULL"),
                  nullable=True, index=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_id", sa.BigInteger, nullable=True),
        sa.Column("payload", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    for table in [
        "admin_log",
        "user_quest_progress",
        "daily_quests",
        "user_achievements",
        "achievements",
        "user_answers",
        "user_progress",
        "answer_options",
        "questions",
        "topics",
        "disciplines",
        "users",
    ]:
        op.drop_table(table)
    op.execute("DROP TYPE IF EXISTS achievement_rarity")
    op.execute("DROP TYPE IF EXISTS question_type")
