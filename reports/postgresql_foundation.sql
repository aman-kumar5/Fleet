BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_foundation

CREATE SCHEMA IF NOT EXISTS governance;

CREATE SCHEMA IF NOT EXISTS master;

CREATE SCHEMA IF NOT EXISTS inventory;

CREATE SCHEMA IF NOT EXISTS intelligence;

CREATE TABLE governance.dataset_registry (
    version VARCHAR(80) NOT NULL, 
    snapshot_date DATE NOT NULL, 
    source_hashes JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (version)
);

CREATE TABLE master.materials (
    material_id BIGINT NOT NULL, 
    description VARCHAR(512) NOT NULL, 
    PRIMARY KEY (material_id)
);

CREATE TABLE master.suppliers (
    supplier_id BIGINT NOT NULL, 
    name VARCHAR(512) NOT NULL, 
    PRIMARY KEY (supplier_id)
);

CREATE TABLE master.material_suppliers (
    material_id BIGINT NOT NULL, 
    supplier_id BIGINT NOT NULL, 
    PRIMARY KEY (material_id, supplier_id), 
    FOREIGN KEY(material_id) REFERENCES master.materials (material_id), 
    FOREIGN KEY(supplier_id) REFERENCES master.suppliers (supplier_id)
);

CREATE TABLE master.material_attributes (
    dataset_version VARCHAR(80) NOT NULL, 
    material_id BIGINT NOT NULL, 
    category VARCHAR(80) NOT NULL, 
    unit VARCHAR(16) NOT NULL, 
    standard_cost_inr FLOAT NOT NULL, 
    PRIMARY KEY (dataset_version, material_id), 
    FOREIGN KEY(dataset_version) REFERENCES governance.dataset_registry (version), 
    FOREIGN KEY(material_id) REFERENCES master.materials (material_id)
);

CREATE TABLE inventory.inventory_snapshots (
    dataset_version VARCHAR(80) NOT NULL, 
    material_id BIGINT NOT NULL, 
    snapshot_date DATE NOT NULL, 
    on_hand_kg FLOAT NOT NULL, 
    reserved_kg FLOAT NOT NULL, 
    inbound_kg FLOAT NOT NULL, 
    inbound_basis VARCHAR(40) NOT NULL, 
    backorders_kg FLOAT, 
    provenance VARCHAR(40) NOT NULL, 
    PRIMARY KEY (dataset_version, material_id, snapshot_date), 
    FOREIGN KEY(dataset_version) REFERENCES governance.dataset_registry (version), 
    FOREIGN KEY(material_id) REFERENCES master.materials (material_id)
);

CREATE INDEX ix_inventory_material_date ON inventory.inventory_snapshots (material_id, snapshot_date);

CREATE TABLE inventory.material_consumption (
    dataset_version VARCHAR(80) NOT NULL, 
    material_id BIGINT NOT NULL, 
    date DATE NOT NULL, 
    demand_kg FLOAT NOT NULL, 
    issued_kg FLOAT NOT NULL, 
    unmet_kg FLOAT NOT NULL, 
    PRIMARY KEY (dataset_version, material_id, date), 
    FOREIGN KEY(dataset_version) REFERENCES governance.dataset_registry (version), 
    FOREIGN KEY(material_id) REFERENCES master.materials (material_id)
);

CREATE INDEX ix_demand_material_date ON inventory.material_consumption (material_id, date);

CREATE TABLE intelligence.supplier_performance (
    dataset_version VARCHAR(80) NOT NULL, 
    supplier_id BIGINT NOT NULL, 
    month DATE NOT NULL, 
    receipts INTEGER NOT NULL, 
    on_time_receipts INTEGER NOT NULL, 
    received_kg FLOAT NOT NULL, 
    rejected_kg FLOAT NOT NULL, 
    PRIMARY KEY (dataset_version, supplier_id, month), 
    FOREIGN KEY(dataset_version) REFERENCES governance.dataset_registry (version), 
    FOREIGN KEY(supplier_id) REFERENCES master.suppliers (supplier_id)
);

CREATE INDEX ix_supplier_performance_date ON intelligence.supplier_performance (supplier_id, month);

INSERT INTO alembic_version (version_num) VALUES ('0001_foundation') RETURNING alembic_version.version_num;

COMMIT;

