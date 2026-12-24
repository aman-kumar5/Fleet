"""Record dataset metadata and preserve generated artifact rows."""
from alembic import op
import sqlalchemy as sa

revision = "0002_dataset_artifacts"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("dataset_registry", sa.Column("details", sa.JSON(), nullable=True), schema="governance")
    op.create_table(
        "dataset_artifact_rows",
        sa.Column("dataset_version", sa.String(80), sa.ForeignKey("governance.dataset_registry.version"), primary_key=True),
        sa.Column("table_name", sa.String(80), primary_key=True),
        sa.Column("row_number", sa.Integer(), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        schema="governance",
    )


def downgrade():
    op.drop_table("dataset_artifact_rows", schema="governance")
    op.drop_column("dataset_registry", "details", schema="governance")
