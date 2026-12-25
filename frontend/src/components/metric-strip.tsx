import { format, type Row } from "../lib/api"

type Metric = { label: string; value: unknown; note: string }

export function MetricStrip({ metrics }: { metrics: Metric[] }) {
  return <div className="metric-strip">{metrics.map(m => <div className="metric-tile" key={m.label}>
    <span>{m.label}</span><strong>{m.value == null ? "—" : format(m.value)}</strong><small>{m.note}</small>
  </div>)}</div>
}

export function operationMetrics(kind: string, rows: Row[]): Metric[] {
  const count = (key: string, value: string) => rows.filter(r => r[key] === value).length
  const sum = (key: string) => {
    const values = rows.map(r => r[key]).filter((v): v is number => typeof v === "number" && Number.isFinite(v))
    return values.length ? values.reduce((a, b) => a + b, 0) : null
  }
  const metric = (label: string, value: unknown, note: string): Metric => ({ label, value, note })
  switch (kind) {
    case "suppliers": return [metric("Listed suppliers", rows.length, "Supplier master"),
      metric("Listed pairs", sum("listed_materials"), "Material relationships"),
      metric("Unknown qualification", count("qualification_status", "UNKNOWN"), "Evidence required"),
      metric("Receipt records", sum("receipts"), "Synthetic receipts")]
    case "materials": return [metric("Materials", rows.length, "Material master"),
      metric("Low cover", count("cover_state", "LOW_COVER"), "Below 10 days"),
      metric("Single-listed", count("dependency_status", "SINGLE_LISTED"), "Listed source"),
      metric("Multiple-listed", count("dependency_status", "MULTIPLE_LISTED"), "Listed sources")]
    case "inventory": return [metric("Available (kg)", sum("available_kg"), "On hand less reserved"),
      metric("Low cover", count("cover_state", "LOW_COVER"), "Selected demand window"),
      metric("No demand", count("cover_state", "NO_DEMAND"), "Selected demand window"),
      metric("On hand (kg)", sum("on_hand_kg"), "Synthetic stock")]
    case "procurement": return [metric("Order lines", rows.length, "Synthetic records"),
      metric("Ordered (kg)", sum("ordered_kg"), "Recorded quantity"),
      metric("Open", count("status", "OPEN"), "Recorded status"),
      metric("Suppliers", new Set(rows.map(r => r.supplier_id).filter(v => v != null)).size, "Listed on orders")]
    case "quality": return [metric("Inspections", rows.length, "Synthetic records"),
      metric("Inspected (kg)", sum("inspected_kg"), "Receipt quantities"),
      metric("Rejected (kg)", sum("rejected_kg"), "Inspection evidence"),
      metric("Accepted (kg)", sum("accepted_kg"), "Receipt quantities")]
    case "fleet": return [metric("Vehicles", rows.length, "Vehicle records"),
      metric("Recorded trips", sum("trip_count"), "Synthetic journeys"),
      metric("Available", rows.filter(r => r.recorded_available_at_snapshot === true).length, "At snapshot"),
      metric("Capacity (kg)", sum("capacity_kg"), "Vehicle capacity")]
    case "routes": return [metric("Estimated lanes", rows.length, "Simulated network"),
      metric("Suppliers", new Set(rows.map(r => r.supplier_id).filter(v => v != null)).size, "Lane origins"),
      metric("Estimated km", sum("est_road_km"), "Across listed lanes"),
      metric("Distance basis", "Estimated", "Prototype distances")]
    case "shipments": return [metric("Shipment records", rows.length, "Synthetic records"),
      metric("Delivered", count("status", "DELIVERED"), "Recorded status"),
      metric("In transit", count("status", "IN_TRANSIT"), "Recorded status"),
      metric("Quantity (kg)", sum("qty_kg"), "Recorded shipments")]
    case "disruptions": return [metric("Active events", count("status", "ACTIVE"), "Source events"),
      metric("Derived alerts", count("status", "DERIVED_ALERT"), "Calculated signals"),
      metric("Low cover", count("event_type", "LOW_COVER"), "Cover threshold"),
      metric("Signals", rows.length, "All evidence records")]
    default: return []
  }
}
