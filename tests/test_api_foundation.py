import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from supplychainiq.api import app
from supplychainiq.db.models import Base
from supplychainiq.db.session import get_session
from supplychainiq.db.ingest import ingest


class ApiFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Test-only database. Production migrations target PostgreSQL.
        cls.engine = create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool,
            execution_options={"schema_translate_map":{s:None for s in ("master","inventory","intelligence","governance","simulation","assistant")}})
        Base.metadata.create_all(cls.engine)
        with Session(cls.engine) as session, session.begin():
            assert ingest(session)

        def test_session():
            with Session(cls.engine) as session:
                yield session
        app.dependency_overrides[get_session] = test_session
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        app.dependency_overrides.clear()
        cls.engine.dispose()

    def test_dashboard_from_baseline(self):
        response = self.client.get("/api/v1/dashboard")
        self.assertEqual(response.status_code,200,response.text)
        data = response.json()
        self.assertEqual((data["materials"],data["suppliers"],data["listed_pairs"]),(112,49,121))
        self.assertEqual(data["single_listed_materials"],103)
        self.assertEqual(data["low_cover_materials"],35)

    def test_inventory_filters_and_windows(self):
        response = self.client.get("/api/v1/inventory",params={"window_days":28,"state":"LOW_COVER","limit":5})
        self.assertEqual(response.status_code,200,response.text)
        data = response.json()
        self.assertEqual(data["total"],35)
        self.assertEqual(len(data["items"]),5)
        self.assertIsNone(data["items"][0]["inventory_position_kg"])
        for window, expected in ((7,30),(56,36)):
            result = self.client.get("/api/v1/inventory",params={"window_days":window,"state":"LOW_COVER"})
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()["total"],expected)
        detail = self.client.get("/api/v1/inventory/1340890")
        self.assertEqual(detail.status_code,200)
        self.assertEqual(detail.json()["snapshot_date"],"2026-12-23")
        self.assertEqual(self.client.get("/api/v1/inventory",params={"window_days":5}).status_code,422)
        self.assertEqual(self.client.get("/api/v1/inventory",params={"as_of":"2025-01-01"}).status_code,404)

    def test_supplier_detail_and_pagination(self):
        response = self.client.get("/api/v1/suppliers/193269")
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["supplier"]["qualification_status"],"UNKNOWN")
        self.assertEqual(len(response.json()["listed_materials"]),15)
        response = self.client.get("/api/v1/suppliers",params={"limit":3,"offset":2,"sort":"name"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["items"]),3)
        self.assertEqual(response.json()["total"],49)
        self.assertEqual(self.client.get("/api/v1/suppliers/99999999").status_code,404)

    def test_idempotent_ingestion(self):
        with Session(self.engine) as session, session.begin():
            self.assertFalse(ingest(session))

    def test_missing_dataset(self):
        self.assertEqual(self.client.get("/api/v1/dashboard",params={"dataset_version":"missing"}).status_code,404)

    def test_material_intelligence(self):
        response = self.client.get("/api/v1/materials", params={"dependency": "SINGLE_LISTED", "limit": 4})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["total"], 103)
        self.assertEqual(len(response.json()["items"]), 4)
        material = response.json()["items"][0]["material_id"]
        detail = self.client.get(f"/api/v1/materials/{material}").json()
        sources = self.client.get(f"/api/v1/materials/{material}/suppliers").json()
        dependency = self.client.get(f"/api/v1/materials/{material}/dependency").json()
        self.assertIsNone(detail["qualified_supplier_count"])
        self.assertEqual(len(sources["items"]), 1)
        self.assertEqual(sources["items"][0]["qualification_status"], "UNKNOWN")
        self.assertEqual(dependency["calculation_basis"], "MASTER_LISTINGS_ONLY")
        self.assertEqual(self.client.get("/api/v1/materials/99999999").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/materials", params={"dataset_version": "missing"}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
