"""Shared API response contracts and list handling."""
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field


def utc_now():
    return datetime.now(timezone.utc)


class ResponseMetadata(BaseModel):
    generated_at: datetime = Field(default_factory=utc_now)


class EvidencePage(ResponseMetadata):
    dataset_version: str
    snapshot_date: str
    provenance: str = "SYNTHETIC_OPERATIONAL"
    status: str
    total: int
    limit: int
    offset: int
    items: list[dict[str, Any]]


class EvidenceDetail(ResponseMetadata):
    dataset_version: str
    snapshot_date: str
    provenance: str
    item: dict[str, Any]
    lines: list[dict[str, Any]] | None = None


def evidence_page(version, snapshot, rows, default_key, q, descending, limit, offset, sort=None, allowed=()):
    key = sort or default_key
    if key not in (default_key, *allowed):
        raise HTTPException(422, "Unsupported sort field")
    items = [r for r in (rows or []) if not q or q.casefold() in str(r).casefold()]
    # Keep missing values last in either direction. Numeric fields sort numerically.
    known = [r for r in items if r.get(key) is not None]
    missing = [r for r in items if r.get(key) is None]
    def order_value(row):
        value = row[key]
        return (0, value) if isinstance(value, (float, int)) else (1, str(value).casefold())
    items = sorted(known, key=order_value, reverse=descending) + missing
    return {"dataset_version": version, "snapshot_date": snapshot.isoformat(),
            "status": "NOT_AVAILABLE" if rows is None else "AVAILABLE",
            "total": len(items), "limit": limit, "offset": offset, "items": items[offset:offset+limit]}
