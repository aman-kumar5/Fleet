"""Initial master, inventory, intelligence and governance schemas."""
from alembic import op
import sqlalchemy as sa

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    for schema in ("governance","master","inventory","intelligence"):
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    op.create_table("dataset_registry",
        sa.Column("version",sa.String(80),primary_key=True),
        sa.Column("snapshot_date",sa.Date(),nullable=False),
        sa.Column("source_hashes",sa.JSON(),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        schema="governance")
    op.create_table("materials",sa.Column("material_id",sa.BigInteger(),primary_key=True,autoincrement=False),
        sa.Column("description",sa.String(512),nullable=False),schema="master")
    op.create_table("suppliers",sa.Column("supplier_id",sa.BigInteger(),primary_key=True,autoincrement=False),
        sa.Column("name",sa.String(512),nullable=False),schema="master")
    op.create_table("material_suppliers",
        sa.Column("material_id",sa.BigInteger(),sa.ForeignKey("master.materials.material_id"),primary_key=True),
        sa.Column("supplier_id",sa.BigInteger(),sa.ForeignKey("master.suppliers.supplier_id"),primary_key=True),
        schema="master")
    op.create_table("material_attributes",
        sa.Column("dataset_version",sa.String(80),sa.ForeignKey("governance.dataset_registry.version"),primary_key=True),
        sa.Column("material_id",sa.BigInteger(),sa.ForeignKey("master.materials.material_id"),primary_key=True),
        sa.Column("category",sa.String(80),nullable=False),sa.Column("unit",sa.String(16),nullable=False),
        sa.Column("standard_cost_inr",sa.Float(),nullable=False),schema="master")
    op.create_table("inventory_snapshots",
        sa.Column("dataset_version",sa.String(80),sa.ForeignKey("governance.dataset_registry.version"),primary_key=True),
        sa.Column("material_id",sa.BigInteger(),sa.ForeignKey("master.materials.material_id"),primary_key=True),
        sa.Column("snapshot_date",sa.Date(),primary_key=True),
        sa.Column("on_hand_kg",sa.Float(),nullable=False),sa.Column("reserved_kg",sa.Float(),nullable=False),
        sa.Column("inbound_kg",sa.Float(),nullable=False),sa.Column("inbound_basis",sa.String(40),nullable=False),
        sa.Column("backorders_kg",sa.Float(),nullable=True),sa.Column("provenance",sa.String(40),nullable=False),
        schema="inventory")
    op.create_index("ix_inventory_material_date","inventory_snapshots",["material_id","snapshot_date"],schema="inventory")
    op.create_table("material_consumption",
        sa.Column("dataset_version",sa.String(80),sa.ForeignKey("governance.dataset_registry.version"),primary_key=True),
        sa.Column("material_id",sa.BigInteger(),sa.ForeignKey("master.materials.material_id"),primary_key=True),
        sa.Column("date",sa.Date(),primary_key=True),sa.Column("demand_kg",sa.Float(),nullable=False),
        sa.Column("issued_kg",sa.Float(),nullable=False),sa.Column("unmet_kg",sa.Float(),nullable=False),schema="inventory")
    op.create_index("ix_demand_material_date","material_consumption",["material_id","date"],schema="inventory")
    op.create_table("supplier_performance",
        sa.Column("dataset_version",sa.String(80),sa.ForeignKey("governance.dataset_registry.version"),primary_key=True),
        sa.Column("supplier_id",sa.BigInteger(),sa.ForeignKey("master.suppliers.supplier_id"),primary_key=True),
        sa.Column("month",sa.Date(),primary_key=True),sa.Column("receipts",sa.Integer(),nullable=False),
        sa.Column("on_time_receipts",sa.Integer(),nullable=False),sa.Column("received_kg",sa.Float(),nullable=False),
        sa.Column("rejected_kg",sa.Float(),nullable=False),schema="intelligence")
    op.create_index("ix_supplier_performance_date","supplier_performance",["supplier_id","month"],schema="intelligence")


def downgrade():
    for schema, table in (("intelligence","supplier_performance"),("inventory","material_consumption"),
                          ("inventory","inventory_snapshots"),("master","material_attributes"),
                          ("master","material_suppliers"),("master","suppliers"),
                          ("master","materials"),("governance","dataset_registry")):
        op.drop_table(table,schema=schema)
