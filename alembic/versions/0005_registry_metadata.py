"""Expose dataset metadata and allow unknown supplier on-time counts."""
from alembic import op
import sqlalchemy as sa

revision = "0005_registry_metadata"
down_revision = "0004_assistant_sessions"
branch_labels = None
depends_on = None


def upgrade():
    for column in (
        sa.Column("mode", sa.String(20), nullable=False, server_default=sa.text("'UNKNOWN'")),
        sa.Column("run_id", sa.String(255), nullable=True),
        sa.Column("generator_version", sa.String(40), nullable=True),
        sa.Column("seed", sa.BigInteger(), nullable=True),
        sa.Column("validation_status", sa.String(40), nullable=True),
        sa.Column("reconciliation_status", sa.String(40), nullable=True),
    ):
        op.add_column("dataset_registry", column, schema="governance")
    op.execute("""
        UPDATE governance.dataset_registry SET
          mode = COALESCE(NULLIF(details->>'mode', ''), 'UNKNOWN'),
          run_id = details->>'run_id',
          generator_version = details->>'generator_version',
          seed = CASE WHEN details->>'seed' ~ '^-?[0-9]{1,19}$'
                      THEN CASE WHEN (details->>'seed')::numeric BETWEEN -9223372036854775808 AND 9223372036854775807
                                THEN (details->>'seed')::bigint ELSE NULL END ELSE NULL END,
          validation_status = details->>'validation_status',
          reconciliation_status = details->>'reconciliation_status'
    """)
    op.alter_column("supplier_performance", "on_time_receipts", nullable=True, schema="intelligence")
    # Earlier V2 imports preserved receipts and orders as artifacts only.
    # Project their monthly receipt totals for existing versions as well.
    op.execute("""
        INSERT INTO intelligence.supplier_performance
          (dataset_version, supplier_id, month, receipts, on_time_receipts, received_kg, rejected_kg)
        SELECT r.dataset_version, (p.payload->>'supplier_id')::bigint,
          date_trunc('month', (r.payload->>'date')::date)::date,
          count(*), NULL, sum((r.payload->>'received_kg')::double precision),
          sum((r.payload->>'rejected_kg')::double precision)
        FROM governance.dataset_artifact_rows r
        JOIN governance.dataset_artifact_rows p
          ON p.dataset_version = r.dataset_version AND p.table_name = 'purchase_orders'
          AND p.payload->>'po_id' = r.payload->>'po_id'
        JOIN governance.dataset_registry d ON d.version = r.dataset_version AND d.mode = 'V2'
        WHERE r.table_name = 'receipts'
        GROUP BY r.dataset_version, (p.payload->>'supplier_id')::bigint,
          date_trunc('month', (r.payload->>'date')::date)::date
        ON CONFLICT (dataset_version, supplier_id, month) DO NOTHING
    """)


def downgrade():
    # Unknown counts cannot be represented by the previous schema.
    op.alter_column("supplier_performance", "on_time_receipts", nullable=False, schema="intelligence")
    for name in ("reconciliation_status", "validation_status", "seed", "generator_version", "run_id", "mode"):
        op.drop_column("dataset_registry", name, schema="governance")
