"""Local tool-calling assistant with deterministic evidence-backed answers."""
import json
import os
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .db.models import AssistantSession
from .generation.config import SCENARIOS
from .operations import OperationsService


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MaterialArgs(Arguments):
    material_id: int = Field(gt=0)


class SupplierArgs(Arguments):
    supplier_id: int = Field(gt=0)


class SearchArgs(Arguments):
    query: str = Field(min_length=1, max_length=100)


class ShipmentArgs(Arguments):
    shipment_id: str = Field(min_length=1, max_length=80)


class ScenarioArgs(Arguments):
    scenario: str


class NoArgs(Arguments):
    pass


TOOLS = {
    "find_material": (SearchArgs, "Find materials by ID or description"),
    "find_supplier": (SearchArgs, "Find listed suppliers by name or ID"),
    "get_material_suppliers": (MaterialArgs, "Get listed sources and qualification status"),
    "get_supplier_profile": (SupplierArgs, "Get supplier performance and listed count"),
    "get_inventory_status": (MaterialArgs, "Get stock and cover for a material"),
    "get_dependency_report": (MaterialArgs, "Get listed-source dependency"),
    "forecast_demand": (MaterialArgs, "Evaluate a statistical demand forecast"),
    "recommend_order": (NoArgs, "Check whether sourcing recommendations can be made"),
    "compare_suppliers": (MaterialArgs, "Compare listed sources for a material"),
    "get_alerts": (NoArgs, "Read available disruption events"),
    "get_shipment_status": (ShipmentArgs, "Read a shipment and its status"),
    "get_quality_summary": (NoArgs, "Summarize available quality evidence"),
    "get_fleet_status": (NoArgs, "Summarize recorded vehicle and trip evidence"),
    "get_procurement_status": (NoArgs, "Summarize available purchase orders"),
    "simulate_disruption": (ScenarioArgs, "Prepare a scenario for explicit user confirmation"),
}


def tool_definitions():
    return [{"type": "function", "function": {"name": name, "description": description,
             "parameters": schema.model_json_schema()}} for name, (schema, description) in TOOLS.items()]


def execute_tool(name, arguments, intelligence, version):
    if name not in TOOLS:
        raise ValueError("Unknown business tool")
    args = TOOLS[name][0].model_validate(arguments)
    snapshot = intelligence.snapshot(version)[1]
    ops = OperationsService(intelligence)
    ids = []
    basis = "Versioned database records"
    uncertainty = "Prototype data; operational values are synthetic."
    if name in {"find_material", "find_supplier"}:
        rows = intelligence.materials(version)[1] if name == "find_material" else intelligence.suppliers(version)[1]
        key = "material_id" if name == "find_material" else "supplier_id"
        label = "description" if name == "find_material" else "name"
        data = [r for r in rows if args.query.casefold() in str(r[key]) or
                args.query.casefold() in r[label].casefold()][:10]
        ids = [str(r[key]) for r in data]
        summary = f"Found {len(data)} matching {'materials' if name == 'find_material' else 'suppliers'}."
    elif name in {"get_material_suppliers", "get_dependency_report", "compare_suppliers"}:
        _, rows, sources = intelligence.materials(version)
        item = next((r for r in rows if r["material_id"] == args.material_id), None)
        if not item:
            raise ValueError("Material not found")
        data = {"material_id": args.material_id, "sources": sources.get(args.material_id, []),
                "dependency_status": item["dependency_status"], "qualification_status": "UNKNOWN"}
        ids = [str(args.material_id)] + [str(r["supplier_id"]) for r in data["sources"]]
        summary = f"Material {args.material_id} has {len(data['sources'])} listed sources. Qualification is unknown."
        basis = "Master listings only"
    elif name in {"get_inventory_status", "forecast_demand"}:
        if name == "forecast_demand":
            _, _, data = intelligence.demand(version, args.material_id)
            data = {k: v for k, v in data.items() if k != "forecast"}
            summary = f"Forecast for material {args.material_id} has status {data['status']}."
            basis = "Chronological rolling-origin evaluation"
        else:
            _, rows = intelligence.inventory(version)
            data = next((r for r in rows if r["material_id"] == args.material_id), None)
            if data is None:
                raise ValueError("Material not found")
            summary = (f"Material {args.material_id} has {data['available_kg']:,.2f} kg available. "
                       f"Cover status is {data['cover_state']}.")
            basis = "Available = on-hand minus reserved; cover uses 28 calendar days"
        ids = [str(args.material_id)]
    elif name == "get_supplier_profile":
        _, rows = intelligence.suppliers(version)
        data = next((r for r in rows if r["supplier_id"] == args.supplier_id), None)
        if data is None:
            raise ValueError("Supplier not found")
        ids = [str(args.supplier_id)]
        summary = f"{data['name']} has {data['listed_materials']} listed materials. Qualification is unknown."
    elif name == "recommend_order":
        data = ops.recommendation(version)
        summary = data["reason"]
    elif name == "get_shipment_status":
        data = next((r for r in ops.shipments(version) or [] if r["shipment_id"] == args.shipment_id), None)
        if data is None:
            raise ValueError("Shipment not found or evidence unavailable")
        ids = [args.shipment_id]
        summary = f"Shipment {args.shipment_id} has recorded status {data['status']}."
    elif name == "get_quality_summary":
        rows = ops.quality(version)
        data = {"status": "NOT_AVAILABLE" if rows is None else "AVAILABLE",
                "inspected_kg": sum(r["inspected_kg"] for r in rows) if rows is not None else None,
                "rejected_kg": sum(r["rejected_kg"] for r in rows) if rows is not None else None}
        summary = (f"Quality evidence records {data['inspected_kg']:,.2f} kg inspected and "
                   f"{data['rejected_kg']:,.2f} kg rejected." if rows else "Quality evidence is unavailable.")
    elif name in {"get_alerts", "get_fleet_status", "get_procurement_status"}:
        rows = (ops.disruptions(version) if name == "get_alerts" else
                ops.table(version, "vehicle_trips") if name == "get_fleet_status" else ops.orders(version))
        data = {"status": "NOT_AVAILABLE" if rows is None else "AVAILABLE",
                "record_count": len(rows) if rows is not None else None}
        summary = f"Available evidence contains {len(rows)} records." if rows is not None else "Evidence is unavailable."
    else:
        if args.scenario not in SCENARIOS or args.scenario == "BASELINE":
            raise ValueError("Unknown disruption scenario")
        data = {"scenario": args.scenario, "status": "APPROVAL_REQUIRED", "execution": "/api/v1/simulations"}
        summary = "The scenario is ready to configure. Run it from Digital Twin to confirm its assumptions."
    return {"tool": name, "source_ids": ids, "dataset_version": version, "snapshot_date": snapshot.isoformat(),
            "calculation_basis": basis, "uncertainty": uncertainty, "summary": summary, "data": data}


class OllamaUnavailable(RuntimeError):
    pass


def ollama_request(path, payload=None):
    base = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(base + path, data=body, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=180) as response:
            return json.load(response)
    except (OSError, URLError, ValueError) as exc:
        raise OllamaUnavailable("Local Ollama service is unavailable") from exc


def chat(session, intelligence, version, message, session_id=None, transport=ollama_request):
    intelligence.snapshot(version)
    row = session.get(AssistantSession, session_id) if session_id else None
    if session_id and row is None:
        raise ValueError("Conversation not found")
    model = os.environ.get("OLLAMA_MODEL", "qwen3.5:9b")
    tags = transport("/api/tags")
    if model not in {m["name"] for m in tags.get("models", [])}:
        raise OllamaUnavailable(f"Configured model {model} is not installed")
    turns = list(row.turns) if row else []
    messages = [{"role": "system", "content": "Choose a business tool for the user's question. "
                 "Use only the provided tools. Ask for missing identifiers. Never invent business facts."}]
    for turn in turns[-10:]:
        messages.append({"role": "user", "content": turn["question"]})
        messages.append({"role": "assistant", "content": turn["answer"]})
    messages.append({"role": "user", "content": message})
    evidence = []
    for _ in range(3):
        response = transport("/api/chat", {"model": model, "messages": messages, "stream": False,
                                          "tools": tool_definitions()})
        reply = response.get("message", {})
        calls = reply.get("tool_calls", [])
        if not calls:
            break
        messages.append({k: v for k, v in reply.items() if k != "thinking"})
        for call in calls[:4]:
            function = call.get("function", {})
            name = function.get("name", "")
            try:
                result = execute_tool(name, function.get("arguments", {}), intelligence, version)
                evidence.append(result)
            except (ValueError, ValidationError, LookupError) as exc:
                result = {"status": "INVALID_OR_MISSING_EVIDENCE", "reason": str(exc)}
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
        if evidence:
            break
    answer = " ".join(e["summary"] for e in evidence) or "I could not verify an answer. Please provide a material, supplier or shipment identifier."
    turn = {"question": message, "answer": answer, "evidence": evidence, "model": model}
    if row is None:
        row = AssistantSession(session_id=str(uuid4()), turns=[])
        session.add(row)
    row.turns = [*turns, turn]
    session.flush()
    return {"session_id": row.session_id, **turn, "status": "AVAILABLE" if evidence else "INSUFFICIENT_EVIDENCE"}
