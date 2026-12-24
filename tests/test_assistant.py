from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from supplychainiq.assistant import chat, execute_tool
from supplychainiq.db.models import Base


class Intelligence:
    repository = None

    def snapshot(self, version):
        return None, date(2026, 12, 23)

    def inventory(self, version):
        return date(2026, 12, 23), [{"material_id": 1, "available_kg": 12, "cover_state": "LOW_COVER"}]


def test_tool_validation_and_evidence():
    intelligence = Intelligence()
    with pytest.raises(ValueError):
        execute_tool("run_sql", {}, intelligence, "test")
    with pytest.raises(ValueError):
        execute_tool("get_inventory_status", {"material_id": 1, "other": 2}, intelligence, "test")
    evidence = execute_tool("get_inventory_status", {"material_id": 1}, intelligence, "test")
    assert evidence["source_ids"] == ["1"]
    assert evidence["data"]["available_kg"] == 12


def test_chat_persists_verified_answer():
    engine = create_engine("sqlite://", execution_options={"schema_translate_map": {
        s: None for s in ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    def transport(path, payload=None):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3.5:9b"}]}
        return {"message": {"role": "assistant", "tool_calls": [
            {"function": {"name": "get_inventory_status", "arguments": {"material_id": 1}}}]}}
    try:
        with Session(engine) as session, session.begin():
            result = chat(session, Intelligence(), "test", "Stock for material 1?", transport=transport)
            assert result["status"] == "AVAILABLE"
            assert "12.00 kg" in result["answer"]
            assert result["evidence"][0]["dataset_version"] == "test"
    finally:
        engine.dispose()
