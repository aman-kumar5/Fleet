"""Isolated scenario result storage."""
from alembic import op
import sqlalchemy as sa

revision = "0003_simulation_runs"
down_revision = "0002_dataset_artifacts"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE SCHEMA IF NOT EXISTS simulation")
    op.create_table("scenario_runs",
        sa.Column("run_id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("source_hashes", sa.JSON(), nullable=False),
        sa.Column("results", sa.JSON(), nullable=False), schema="simulation")


def downgrade():
    op.drop_table("scenario_runs", schema="simulation")
