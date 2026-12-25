import { lazy, Suspense, useMemo, useState } from "react"
import { Link, useSearchParams } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { ArrowRight, Filter, SlidersHorizontal } from "lucide-react"
import { useDataset } from "../layout"
import { navigation } from "../navigation"
import { allRows, api, format, params, type Row } from "../lib/api"
import { Button, Empty, ErrorState, Loading, Panel, Provenance, Sheet } from "../components/ui"
import { DataTable, DetailFields, Status, type Column } from "../components/data"
import { CategoryChart, CoverChart, TrendChart } from "../components/charts"
const LaneMap = lazy(() => import("../components/lanemap").then(module => ({ default: module.LaneMap })))
import { PageHeader } from "./dashboard"
import { DomainInsight } from "../components/domain-insights"
import { MetricStrip, operationMetrics } from "../components/metric-strip"
import { RankedBars } from "../components/ranked-bars"

type Definition = { endpoint: string; id: string; fields: [string, string][]; category: string; basis: string }
const definitions: Record<string, Definition> = {
  suppliers: { endpoint: "/suppliers", id: "supplier_id", fields: [["name","Supplier"],["supplier_id","Supplier ID"],["listed_materials","Listed materials"],["on_time_pct","On time (%)"],["rejected_pct","Rejected (%)"],["qualification_status","Qualification"]], category: "qualification_status", basis: "A listed relationship does not establish qualification. Performance reflects synthetic receipt evidence." },
  materials: { endpoint: "/materials", id: "material_id", fields: [["description","Material"],["material_id","ID"],["category","Category"],["available_kg","Available (kg)"],["days_of_cover","Cover (days)"],["dependency_status","Dependency"]], category: "dependency_status", basis: "Dependency counts listed sources. Qualified sourcing options remain unknown." },
  inventory: { endpoint: "/inventory", id: "material_id", fields: [["description","Material"],["material_id","ID"],["on_hand_kg","On hand (kg)"],["reserved_kg","Reserved (kg)"],["days_of_cover","Cover (days)"],["cover_state","Status"]], category: "cover_state", basis: "Available = on-hand − reserved. Cover uses the selected calendar-day demand window. Historical inbound is unverified." },
  procurement: { endpoint: "/procurement", id: "po_id", fields: [["po_id","Purchase order"],["material_id","Material"],["supplier_id","Supplier"],["ordered_kg","Ordered (kg)"],["order_date","Order date"],["status","Status"]], category: "status", basis: "Recommendations require compatible, qualified sources and feasible quantities. Human approval is required." },
  quality: { endpoint: "/quality/inspections", id: "inspection_id", fields: [["inspection_id","Inspection"],["material_id","Material"],["supplier_id","Supplier"],["inspected_kg","Inspected (kg)"],["rejected_kg","Rejected (kg)"],["result","Result"]], category: "result", basis: "Quality metrics use recorded synthetic inspections and linked receipt quantities." },
  fleet: { endpoint: "/fleet", id: "vehicle_id", fields: [["vehicle_id","Vehicle"],["vehicle_type","Class"],["capacity_kg","Capacity (kg)"],["trip_count","Trips"],["utilization_pct","Utilization (%)"],["ownership","Ownership"]], category: "vehicle_type", basis: "Utilization is total recorded load divided by total trip capacity. Availability reflects recorded trips." },
  routes: { endpoint: "/routes", id: "route_id", fields: [["route_id","Lane"],["supplier_id","Supplier"],["origin_location_id","Origin"],["destination_location_id","Destination"],["est_road_km","Distance (km)"],["distance_method","Method"]], category: "distance_method", basis: "Distances are simulated estimates. Single-load assignments use historical cost per loaded kilometre." },
  shipments: { endpoint: "/shipments", id: "shipment_id", fields: [["shipment_id","Shipment"],["po_line_id","PO line"],["qty_kg","Quantity (kg)"],["dispatch_date","Dispatch"],["planned_arrival_date","Planned arrival"],["status","Status"]], category: "status", basis: "Shipment timelines use recorded events. Positions are not live GPS locations." },
  disruptions: { endpoint: "/disruptions", id: "event_id", fields: [["event_id","Signal"],["event_type","Type"],["material_id","Material"],["supplier_id","Supplier"],["status","Status"],["basis","Evidence basis"]], category: "event_type", basis: "Source events and derived cover signals have distinct provenance. Low cover uses a prototype 10-day threshold." },
}
const statusKeys = new Set(["status", "cover_state", "dependency_status", "qualification_status", "result"])
const chartTitles: Record<string, string> = {
  routes: "Estimated lane map", suppliers: "On-time receipts", materials: "Inventory value by category",
  inventory: "Inventory cover distribution", procurement: "Purchase orders by status", quality: "Inspections by result",
  fleet: "Utilization by vehicle class", shipments: "Shipments by status", disruptions: "Signals by type",
}

function RecordEvidence({ kind, row }: { kind: string; row: Row }) {
  const { version } = useDataset()
  const id = String(row[definitions[kind].id])
  const suffix = params({ dataset_version: version })
  const paths: Record<string, string> = {
    suppliers: "/suppliers/" + id + "/score", materials: "/materials/" + id + "/suppliers",
    shipments: "/shipments/" + id,
  }
  const result = useQuery({ queryKey: ["record-evidence", kind, id, version], enabled: !!paths[kind],
    queryFn: () => api<Row>(paths[kind] + suffix) })
  if (!paths[kind]) return null
  return <div className="detail-extra">
    <h3>{kind === "suppliers" ? "Score evidence" : kind === "materials" ? "Listed sources" : "Event timeline"}</h3>
    {result.isPending ? <Loading /> : result.isError ? <ErrorState message={result.error.message} retry={() => result.refetch()} /> :
      kind === "shipments" ? <ShipmentTimeline tracking={(result.data.item as Row | undefined)?.tracking as Row | undefined} /> :
        <DetailFields row={result.data} />}
    {kind === "materials" && <Button asChild variant="outline"><Link to={"/demand?material=" + id}>Review demand <ArrowRight size={15} /></Link></Button>}
    {kind === "suppliers" && <Provenance value="DERIVED" />}
  </div>
}

function ShipmentTimeline({ tracking }: { tracking?: Row }) {
  if (!tracking) return <Empty>Tracking evidence is unavailable.</Empty>
  const events = (tracking.timeline ?? []) as Row[]
  const { timeline: _timeline, ...fields } = tracking
  return <div className="basis-content">
    <DetailFields row={fields} />
    <h3>Recorded event timeline</h3>
    {events.length ? <div className="signal-list">{events.map((event, index) =>
      <div className="signal-item" key={index}><span><strong>{format(event.event_type)}</strong>
        <small>{String(event.event_date ?? "Date unavailable")}</small></span></div>)}</div> :
      <Empty>No recorded events available.</Empty>}
  </div>
}

function ScenarioCalculator({ kind, rows }: { kind: string; rows: Row[] }) {
  const { version } = useDataset()
  const [id, setId] = useState(String(rows[0]?.[kind === "routes" ? "route_id" : "material_id"] ?? ""))
  const [quantity, setQuantity] = useState("1000")
  const [days, setDays] = useState("30")
  const [date, setDate] = useState("2026-12-23")
  const [traffic, setTraffic] = useState("1")
  const [weather, setWeather] = useState("0")
  const [request, setRequest] = useState<string | null>(null)
  const result = useQuery({ queryKey: ["calculator", kind, version, request], enabled: !!request,
    queryFn: () => api<Row>((kind === "routes" ? "/routes/optimization" : "/procurement/recommendations") + request) })
  return <Panel title={kind === "routes" ? "Compare lane assignments" : "Review sourcing feasibility"}
    subtitle="Prototype calculation · Human review required" className="calculator-panel">
    <form className="form-grid" onSubmit={e => { e.preventDefault(); setRequest(params(kind === "routes"
      ? { dataset_version: version, route_id: id, shipment_kg: Number(quantity), departure_date: date,
          deadline_days: Number(days), traffic_multiplier: Number(traffic), weather_delay_days: Number(weather) }
      : { dataset_version: version, material_id: id, required_kg: Number(quantity), deadline_days: Number(days) })) }}>
      <label>{kind === "routes" ? "Lane" : "Material"}<select required value={id} onChange={e => setId(e.target.value)}>
        <option value="">Select record</option>{rows.map(r => { const key = String(r[kind === "routes" ? "route_id" : "material_id"])
          return <option key={key} value={key}>{key}</option> })}</select></label>
      <label>Quantity (kg)<input type="number" min="0.01" step="any" required value={quantity} onChange={e => setQuantity(e.target.value)} /></label>
      {kind === "routes" ? <label>Departure date<input type="date" required value={date} onChange={e => setDate(e.target.value)} /></label>
        : <label>Deadline (days)<input type="number" min="0" required value={days} onChange={e => setDays(e.target.value)} /></label>}
      {kind === "routes" && <>
        <label>Deadline (days)<input type="number" min="0" required value={days} onChange={e => setDays(e.target.value)} /></label>
        <label>Traffic multiplier<input type="number" min="0.1" max="10" step="any" required value={traffic} onChange={e => setTraffic(e.target.value)} /></label>
        <label>Weather delay (days)<input type="number" min="0" max="30" step="any" required value={weather} onChange={e => setWeather(e.target.value)} /></label>
      </>}
      <Button type="submit" disabled={!id}><SlidersHorizontal size={15} /> Calculate</Button>
    </form>
    {request && (result.isPending ? <Loading /> : result.isError ? <ErrorState message={result.error.message} /> :
      <div className="calculator-result"><Status value={result.data.status} /><DetailFields row={result.data} /></div>)}
  </Panel>
}

export function OperationsPage({ kind }: { kind: string }) {
  const { version } = useDataset()
  const [search] = useSearchParams()
  const [windowDays, setWindowDays] = useState("28")
  const [fleetTab, setFleetTab] = useState("vehicles")
  const [filterOpen, setFilterOpen] = useState(false)
  const [status, setStatus] = useState(search.get("state") ?? "")
  const [draftStatus, setDraftStatus] = useState(status)
  const def = definitions[kind]
  const nav = navigation.find(n => n.path === "/" + kind)!
  const endpoint = kind === "fleet" && fleetTab === "trips" ? "/fleet/trips" : def.endpoint
  const category = kind === "fleet" && fleetTab === "trips" ? "vehicle_id" : def.category
  const extra: Record<string, string> = kind === "inventory" ? { window_days: windowDays } : {}
  const result = useQuery({ queryKey: ["domain", endpoint, version, extra], queryFn: () => allRows(endpoint, version, extra) })
  const locations = useQuery({ queryKey: ["locations", version], enabled: kind === "routes",
    queryFn: () => allRows("/locations", version) })
  const fleetSummary = useQuery({ queryKey: ["fleet-summary", version], enabled: kind === "fleet",
    queryFn: () => api<Row>("/fleet/summary" + params({ dataset_version: version })) })
  const qualitySummary = useQuery({ queryKey: ["quality-summary", version], enabled: kind === "quality",
    queryFn: () => api<{ status: string; trends: Row[]; partial_rejections: number | null }>("/quality" + params({ dataset_version: version })) })
  const materialList = useQuery({ queryKey: ["material-select", version], enabled: kind === "procurement",
    queryFn: () => allRows("/materials", version) })
  const rows = useMemo(() => (result.data?.items ?? []).filter(r => !status || String(r[category] ?? "Unknown") === status),
    [result.data, status, category])
  const fields: [string, string][] = kind === "fleet" && fleetTab === "trips"
    ? [["trip_id","Trip"],["vehicle_id","Vehicle"],["dispatch_date","Dispatch"],["load_kg","Load (kg)"],["capacity_kg","Capacity (kg)"],["utilization_pct","Utilization (%)"]]
    : def.fields
  const columns: Column[] = fields.map(([key, title]) => ({ key, title,
    render: statusKeys.has(key) ? v => <Status value={v} /> : undefined }))
  const categories = [...new Set((result.data?.items ?? []).map(r => String(r[category] ?? "Unknown")))].sort()
  return <>
    <PageHeader title={nav.title} description={nav.description}>
      {result.data?.snapshot_date && <div className="date-pill">As of <strong>{result.data.snapshot_date}</strong></div>}
      {kind === "inventory" && <select className="control-select" aria-label="Demand window" value={windowDays}
        onChange={e => setWindowDays(e.target.value)}><option value="7">7-day window</option><option value="28">28-day window</option><option value="56">56-day window</option></select>}
      <Button onClick={() => { setDraftStatus(status); setFilterOpen(true) }}><Filter size={16} /> Filters {status && "· 1"}</Button>
    </PageHeader>
    {kind === "fleet" && <div className="segmented">{["vehicles","trips"].map(t => <button key={t} className={fleetTab === t ? "selected" : ""}
      onClick={() => { setFleetTab(t); setStatus("") }}>{t === "vehicles" ? "Vehicles" : "Trip history"}</button>)}</div>}
    {result.isPending ? <Loading /> : result.isError ? <ErrorState message={result.error.message} retry={() => result.refetch()} /> : <>
      {result.data.status !== "NOT_AVAILABLE" && <MetricStrip metrics={operationMetrics(kind, result.data.items)} />}
      {kind === "fleet" && fleetSummary.data?.status === "AVAILABLE" && <div className="basis-note">
        Recorded utilization · {format(fleetSummary.data.utilization_pct)}% · Empty capacity {format(fleetSummary.data.empty_capacity_kg)} kg
      </div>}
      <div className="analysis-grid">
        <Panel title={kind === "fleet" && fleetTab === "trips" ? "Trips by vehicle" : chartTitles[kind]}
          subtitle={kind === "routes" ? "Simulated locations and estimated connections" :
            kind === "suppliers" ? "Top five by recorded on-time receipt rate" :
            kind === "materials" ? "Estimated on-hand value · INR" :
            kind === "fleet" && fleetTab !== "trips" ? "Mean vehicle utilization · percent" : "Record counts · " + result.data.snapshot_date}
          action={<Provenance value="DERIVED" />}>
          {kind === "routes" ? locations.isPending ? <Loading /> : locations.isError ? <ErrorState message={locations.error.message} /> :
            <Suspense fallback={<Loading />}><LaneMap routes={rows} locations={locations.data?.items ?? []} /></Suspense> :
            kind === "suppliers" || kind === "materials" || (kind === "fleet" && fleetTab !== "trips") ?
              <RankedBars kind={kind} rows={rows} /> : kind === "inventory" ?
              <CoverChart rows={rows} /> : <CategoryChart rows={rows} field={category} />}
        </Panel>
        <DomainInsight kind={kind === "fleet" && fleetTab === "trips" ? "fleet-trips" : kind}
          rows={rows} snapshot={result.data.snapshot_date} />
      </div>
      {kind === "routes" && <ScenarioCalculator key={version} kind={kind} rows={result.data.items} />}
      {kind === "procurement" && materialList.data && <ScenarioCalculator key={version} kind={kind} rows={materialList.data.items} />}
      {kind === "quality" && <Panel title="Rejection trend" subtitle="Monthly inspected quantities · kg" action={<Provenance value="DERIVED" />}>
        {qualitySummary.isPending ? <Loading /> : qualitySummary.isError ?
          <ErrorState message={qualitySummary.error.message} retry={() => qualitySummary.refetch()} /> :
          qualitySummary.data.status !== "AVAILABLE" ? <Empty>Inspection evidence is unavailable for this dataset.</Empty> :
          <><TrendChart rows={qualitySummary.data.trends} x="month" y="rejected_kg" name="Rejected (kg)" />
            <div className="chart-caption"><span className="legend-dot" /> Rejected quantity
              <span className="caption-divider" /> {format(qualitySummary.data.partial_rejections)} partial rejections</div></>}
      </Panel>}
      <Panel title={kind === "quality" ? "Inspection evidence" : kind === "fleet" && fleetTab === "trips" ? "Trip records" : nav.title + " records"}
        subtitle="Search, sort and inspect source records" action={<Provenance />}>
        {result.data.status === "NOT_AVAILABLE" ? <Empty>Evidence is not available for this dataset.</Empty> :
          <DataTable key={endpoint + version + status + windowDays} title={nav.short} rows={rows} columns={columns}
            initialId={search.get("id")} idKey={def.id}
            renderDetail={row => <RecordEvidence kind={kind} row={row} />} />}
      </Panel>
    </>}
    <Sheet open={filterOpen} onOpenChange={setFilterOpen} title="Filter records" description="Filter the current evidence view">
      <label className="form-label">{category.replaceAll("_", " ")}<select value={draftStatus} onChange={e => setDraftStatus(e.target.value)}>
        <option value="">All values</option>{categories.map(c => <option key={c}>{c}</option>)}</select></label>
      <div className="sheet-actions"><Button variant="outline" onClick={() => setDraftStatus("")}>Reset</Button>
        <Button onClick={() => { setStatus(draftStatus); setFilterOpen(false) }}>Apply filters</Button></div>
    </Sheet>
  </>
}
