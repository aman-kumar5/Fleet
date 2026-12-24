"""Persist assistant conversations and evidence."""
from alembic import op
import sqlalchemy as sa

revision = "0004_assistant_sessions"
down_revision = "0003_simulation_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE SCHEMA IF NOT EXISTS assistant")
    op.create_table("sessions",
        sa.Column("session_id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("turns", sa.JSON(), nullable=False), schema="assistant")


def downgrade():
    op.drop_table("sessions", schema="assistant")
