"""Verify a real local Ollama tool call using the historical prototype database."""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from supplychainiq.assistant import chat
from supplychainiq.db.ingest import ingest
from supplychainiq.db.models import Base
from supplychainiq.db.repository import SnapshotRepository
from supplychainiq.services import IntelligenceService


def main():
    engine = create_engine("sqlite://", execution_options={"schema_translate_map": {
        s: None for s in ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session, session.begin():
            ingest(session)
            from supplychainiq.db.ingest import VERSION
            result = chat(session, IntelligenceService(SnapshotRepository(session)), VERSION,
                          "Use get_inventory_status for material 1340890. What is its available stock?")
            print("Status:", result["status"], "Tools:", [e["tool"] for e in result["evidence"]])
            if not any(e["tool"] == "get_inventory_status" for e in result["evidence"]):
                raise RuntimeError("The model did not produce the expected validated tool call")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
