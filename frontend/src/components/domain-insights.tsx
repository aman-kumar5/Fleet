import { Link } from "react-router"
import { ArrowUpRight } from "lucide-react"
import { format, type Row } from "../lib/api"
import { Empty, Panel, Provenance } from "./ui"

type Insight = { label: string; value: number | null; unit?: string }
type Definition = { title: string; metrics: Insight[]; description: string; link?: { label: string; path: string } }

function number(row: Row, key: string): number | null {
  const value = row[key]
  return typeof value === "number" && Number.isFinite(value) ? value : null
}
function sum(rows: Row[], key: string) {
  const values = rows.map(r => number(r, key)).filter((v): v is number => v !== null)
  return values.length ? values.reduce((a, b) => a + b, 0) : null
}
function count(rows: Row[], key: string, value: string) {
  return rows.filter(r => r[key] === value).length
}
function definition(kind: string, rows: Row[]): Definition {
  switch (kind) {
    case "suppliers": return { title: "Supplier coverage", metrics: [
      { label: "Listed suppliers", value: rows.length }, { label: "Listed relationships", value: sum(rows, "listed_materials") },
      { label: "Unknown qualification", value: count(rows, "qualification_status", "UNKNOWN") }],
      description: "Listings describe master relationships. Qualification requires separate evidence.",
      link: { label: "Review material dependencies", path: "/materials" } }
    case "materials": return { title: "Material dependencies", metrics: [
      { label: "Single listed source", value: count(rows, "dependency_status", "SINGLE_LISTED") },
      { label: "Multiple listed sources", value: count(rows, "dependency_status", "MULTIPLE_LISTED") },
      { label: "Low cover", value: count(rows, "cover_state", "LOW_COVER") }],
      description: "Dependency is based on listed relationships. Replenishment risk also considers available stock cover.",
      link: { label: "Review inventory", path: "/inventory" } }
    case "inventory": return { title: "Stock exposure", metrics: [
      { label: "Low cover", value: count(rows, "cover_state", "LOW_COVER") },
      { label: "No demand", value: count(rows, "cover_state", "NO_DEMAND") },
      { label: "Insufficient data", value: count(rows, "cover_state", "INSUFFICIENT_DATA") }],
      description: "Cover uses available stock and calendar-day demand. Historical open inbound is unverified." }
    case "quality": return { title: "Inspection quantities", metrics: [
      { label: "Inspected", value: sum(rows, "inspected_kg"), unit: "kg" },
      { label: "Accepted", value: sum(rows, "accepted_kg"), unit: "kg" },
      { label: "Rejected", value: sum(rows, "rejected_kg"), unit: "kg" }],
      description: "Quantities are summed from linked synthetic inspection and receipt records." }
    case "fleet": return { title: "Fleet utilization", metrics: [
      { label: "Vehicle records", value: rows.length }, { label: "Recorded trips", value: sum(rows, "trip_count") },
      { label: "Available at snapshot", value: rows.filter(r => r.recorded_available_at_snapshot === true).length }],
      description: "Availability reflects recorded assignments at the snapshot date. Trip utilization is based on loaded capacity." }
    case "fleet-trips": return { title: "Trip activity", metrics: [
      { label: "Recorded trips", value: rows.length }, { label: "Loaded quantity", value: sum(rows, "load_kg"), unit: "kg" },
      { label: "Trip capacity", value: sum(rows, "capacity_kg"), unit: "kg" }],
      description: "Trip capacity is summed across recorded journeys. Vehicle availability is shown in the vehicle view." }
    case "shipments": return { title: "Shipment status", metrics: [
      { label: "Shipment records", value: rows.length }, { label: "Delivered", value: count(rows, "status", "DELIVERED") },
      { label: "In transit", value: count(rows, "status", "IN_TRANSIT") }],
      description: "Open a shipment to inspect its recorded event timeline. Locations are simulated." }
    case "disruptions": return { title: "Risk signals", metrics: [
      { label: "Signals in view", value: rows.length }, { label: "Derived alerts", value: count(rows, "status", "DERIVED_ALERT") },
      { label: "Active source events", value: count(rows, "status", "ACTIVE") }],
      description: "Source events and derived alerts have different evidence bases. Inspect each signal before acting." }
    case "procurement": return { title: "Order evidence", metrics: [
      { label: "Order records", value: rows.length }, { label: "Ordered quantity", value: sum(rows, "ordered_kg"), unit: "kg" }],
      description: "Order records are synthetic. Recommendations require verified qualification and feasible terms." }
    default: return { title: "Lane evidence", metrics: [{ label: "Estimated lanes", value: rows.length }],
      description: "Distances are estimated. Compare vehicle assignments with explicit travel assumptions." }
  }
}

export function DomainInsight({ kind, rows, snapshot }: { kind: string; rows: Row[]; snapshot: string }) {
  const insight = definition(kind, rows)
  return <Panel title={insight.title} subtitle="Evidence summary" className="domain-insight">
    {rows.length ? <div className="insight-metrics">{insight.metrics.map(m =>
      <div className="insight-metric" key={m.label}><span>{m.label}</span>
        <strong>{m.value == null ? "—" : format(m.value)}{m.value != null && m.unit && <small> {m.unit}</small>}</strong></div>)}</div> :
      <Empty>Evidence is unavailable for this view.</Empty>}
    <div className="insight-note"><Provenance value="DERIVED" /><p>{insight.description}</p>
      <div className="basis-date">Snapshot {snapshot}</div>
      {insight.link && <Link className="insight-link" to={insight.link.path}>{insight.link.label} <ArrowUpRight size={14} /></Link>}
    </div>
  </Panel>
}
