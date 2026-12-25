import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { BrainCircuit, CalendarRange, CheckCircle2, ChevronDown, FlaskConical, Play, Send, Sparkles } from "lucide-react"
import { useSearchParams } from "react-router"
import { Link } from "react-router"
import { useDataset } from "../layout"
import { allRows, api, format, params, type Row } from "../lib/api"
import { Button, Empty, ErrorState, Loading, Panel, Provenance } from "../components/ui"
import { DataTable, DetailFields, Status } from "../components/data"
import { TrendChart } from "../components/charts"
import { PageHeader } from "./dashboard"
import { MetricStrip } from "../components/metric-strip"

type Forecast = { status: string; classification?: string; selected_model?: string; forecast?: number[]
  metrics?: Record<string, Record<string, number | null>>; validation?: string; model_version?: string }
type Demand = { history: { date: string; demand_kg: number }[]; snapshot_date: string }
export function DemandPage() {
  const { version } = useDataset()
  const [search] = useSearchParams()
  const [material, setMaterial] = useState(search.get("material") ?? "")
  const materials = useQuery({ queryKey: ["material-select", version], queryFn: () => allRows("/materials", version) })
  const id = material || String(materials.data?.items[0]?.material_id ?? "")
  const suffix = params({ dataset_version: version })
  const history = useQuery({ queryKey: ["demand", id, version], enabled: !!id, queryFn: () => api<Demand>("/demand/" + id + suffix) })
  const forecast = useQuery({ queryKey: ["forecast", id, version], enabled: !!id, queryFn: () => api<Forecast>("/demand/" + id + "/forecast" + suffix) })
  const projected = (forecast.data?.forecast ?? []).map((v, i) => ({ day: i+1, demand_kg: v }))
  return <>
    <PageHeader title="Demand Forecasting" description="Compare historical demand with evaluated 13-week projections.">
      <select className="control-select wide-select" aria-label="Select material" value={id} onChange={e => setMaterial(e.target.value)}>
        {(materials.data?.items ?? []).map(r => <option key={String(r.material_id)} value={String(r.material_id)}>{String(r.description)} · {String(r.material_id)}</option>)}
      </select>
    </PageHeader>
    {history.data && <MetricStrip metrics={[
      { label: "Recent demand", value: history.data.history.slice(-28).reduce((s, r) => s + r.demand_kg, 0), note: "Last 28 days · kg" },
      { label: "History", value: history.data.history.length, note: "Recorded days" },
      { label: "Forecast horizon", value: forecast.data?.status === "AVAILABLE" ? 13 : null, note: "Weeks" },
      { label: "Model status", value: forecast.data?.status ?? null, note: "Per-material evaluation" },
    ]} />}
    {history.isError ? <ErrorState message={history.error.message} retry={() => history.refetch()} /> : history.isPending ? <Loading /> :
      <div className="analysis-grid"><Panel title="Demand history" subtitle="Last 90 recorded calendar days · kg" action={<Provenance />}>
        <TrendChart rows={history.data.history} x="date" y="demand_kg" name="Demand (kg)" /></Panel>
        <Panel title="Model selection" subtitle="Rolling-origin evaluation"><div className="basis-content">
          {forecast.data ? <><Status value={forecast.data.status} /><h3>{format(forecast.data.selected_model)}</h3>
            <p>{forecast.data.validation ?? "More continuous history is required."}</p><Provenance value="DERIVED" /></> : <Loading />}
        </div></Panel></div>}
    {forecast.isError && <ErrorState message={forecast.error.message} retry={() => forecast.refetch()} />}
    {forecast.data?.status === "AVAILABLE" && <>
      <Panel title="13-week forecast" subtitle="Daily projected demand · kg" action={<Provenance value="MODEL_PREDICTION" />}>
        <TrendChart rows={projected} x="day" y="demand_kg" name="Forecast (kg)" /></Panel>
      <Panel title="Evaluation results" subtitle="Three chronological 7-day holdouts">
        <DataTable title="Model evaluation" rows={Object.entries(forecast.data.metrics ?? {}).map(([model, m]) => ({ model, ...m }))}
          columns={[{ key: "model", title: "Model" },{ key: "mae", title: "MAE" },{ key: "rmse", title: "RMSE" },{ key: "wape", title: "WAPE" },{ key: "bias", title: "Bias" }]} />
      </Panel></>}
  </>
}

const scenarios = ["SUPPLIER_DISRUPTION","HIGH_DEMAND","LEAD_TIME_INCREASE","SHIPMENT_DELAY",
  "QUALITY_ISSUE","CAPACITY_REDUCTION","ALTERNATIVE_SUPPLIER","TRANSPORT_DISRUPTION","FUEL_COST_INCREASE","COMBINED_DISRUPTION"]
type MaterialSimulation = { material_id: number; inventory_depletion?: Row[] }
type Run = { run_id: string; created_at: string; configuration: Row; results: {
  baseline: Row; scenario: Row; delta: Row; assumptions: string[]; uncertainty: string; affected_materials?: Row[] } }
export function SimulationPage() {
  const client = useQueryClient()
  const [scenario, setScenario] = useState(scenarios[0])
  const [seed, setSeed] = useState("42")
  const [days, setDays] = useState("14")
  const [supplier, setSupplier] = useState("")
  const [growth, setGrowth] = useState("18")
  const [transit, setTransit] = useState("5")
  const [capacity, setCapacity] = useState("30")
  const [material, setMaterial] = useState("")
  const [result, setResult] = useState<Run | null>(null)
  const runs = useQuery({ queryKey: ["simulation-runs"], queryFn: () => api<{ items: Run[] }>("/simulations?summary=true") })
  const loadRun = useMutation({ mutationFn: (id: string) => api<Run>("/simulations/" + id),
    onSuccess: data => { setResult(data); setMaterial("") } })
  const run = useMutation({ mutationFn: () => api<Run>("/simulations", { method: "POST",
    body: JSON.stringify({ scenario, seed: Number(seed), disruption_days: Number(days),
      supplier_id: supplier && ["SUPPLIER_DISRUPTION","SHIPMENT_DELAY","ALTERNATIVE_SUPPLIER"].includes(scenario) ? Number(supplier) : undefined,
      demand_growth: Number(growth)/100,
      extra_transit_days: Number(transit), capacity_reduction: Number(capacity)/100 }) }),
    onSuccess: data => { setResult(data); setMaterial(""); client.invalidateQueries({ queryKey: ["simulation-runs"] }) } })
  const metrics = ["unmet_kg","closing_stock_kg","procurement_cost_inr","transport_cost_inr"]
  const materials = (result?.results.scenario.materials ?? []) as MaterialSimulation[]
  const selected = materials.find(m => String(m.material_id) === material) ?? materials[0]
  return <>
    <PageHeader title="Digital Twin" description="Configure a disruption and compare its isolated simulation with the baseline." />
    <MetricStrip metrics={[
      { label: "Scenario", value: format(scenario), note: "Draft configuration" },
      { label: "Duration", value: days, note: "Disruption days" },
      { label: "Random seed", value: seed, note: "Paired comparison" },
      { label: "Run state", value: run.isPending ? "Running" : result ? "Available" : "Draft", note: "Isolated simulation" },
    ]} />
    <div className="analysis-grid"><Panel title="Scenario configuration" subtitle="Prototype assumptions · fixed-seed comparison" action={<Provenance value="SIMULATED_SCENARIO" />}>
      <form className="scenario-form" onSubmit={e => { e.preventDefault(); run.mutate() }}>
        <label>Scenario<select value={scenario} onChange={e => setScenario(e.target.value)}>{scenarios.map(s => <option key={s} value={s}>{format(s)}</option>)}</select></label>
        <div className="form-grid"><label>Random seed<input type="number" required value={seed} onChange={e => setSeed(e.target.value)} /></label>
          <label>Disruption days<input type="number" min="1" max="90" required value={days} onChange={e => setDays(e.target.value)} /></label></div>
        {["SUPPLIER_DISRUPTION","SHIPMENT_DELAY","ALTERNATIVE_SUPPLIER"].includes(scenario) &&
          <label>Supplier ID (optional)<input type="number" min="1" value={supplier} onChange={e => setSupplier(e.target.value)} placeholder="Automatic selection" /></label>}
        {scenario === "HIGH_DEMAND" && <label>Demand increase (%)<input type="number" min="0" max="100" required value={growth} onChange={e => setGrowth(e.target.value)} /></label>}
        {["LEAD_TIME_INCREASE","SHIPMENT_DELAY","TRANSPORT_DISRUPTION"].includes(scenario) &&
          <label>Extra days<input type="number" min="1" max="90" required value={transit} onChange={e => setTransit(e.target.value)} /></label>}
        {scenario === "CAPACITY_REDUCTION" && <label>Fleet reduction (%)<input type="number" min="0" max="100" required value={capacity} onChange={e => setCapacity(e.target.value)} /></label>}
        <Button type="submit" disabled={run.isPending}><Play size={16} /> {run.isPending ? "Running simulation…" : "Run comparison"}</Button>
        {run.isError && <ErrorState message={run.error.message} />}
      </form></Panel>
      <Panel title="Simulation history" subtitle="Isolated saved runs"><div className="signal-list">
        {runs.isPending ? <Loading /> : runs.isError ? <ErrorState message={runs.error.message} /> :
          runs.data.items.length ? runs.data.items.slice(0, 6).map(r => <button className="signal-item" key={r.run_id} onClick={() => loadRun.mutate(r.run_id)}>
            <span className="signal-icon teal"><FlaskConical size={16} /></span><span><strong>{format(r.configuration.scenario)}</strong>
            <small>Seed {String(r.configuration.seed)} · {r.created_at.slice(0,10)}</small></span></button>) : <Empty>No saved runs.</Empty>}
        {loadRun.isError && <ErrorState message={loadRun.error.message} />}
      </div></Panel></div>
    {result && <Panel title="Baseline comparison" subtitle={"Run " + result.run_id} action={<Provenance value="SIMULATED_SCENARIO" />}>
      <div className="comparison-grid">{metrics.map(k => <div className="comparison-card" key={k}><span>{format(k)}</span>
        <strong>{format(result.results.scenario[k])}</strong><small>Baseline {format(result.results.baseline[k])}</small>
        <small>Change {format(result.results.delta[k])}</small></div>)}</div>
      {result.results.scenario.production_pieces_at_risk_proxy != null && <div className="basis-content">
        <h3>Impact estimates</h3><p>Production pieces at risk (proxy) · {format(result.results.scenario.production_pieces_at_risk_proxy)}</p>
        <p>Mean estimated shipment delay · {format(result.results.scenario.mean_estimated_delay_days)} days</p>
      </div>}
      {!!result.results.affected_materials?.length && <DataTable title="Affected materials" rows={result.results.affected_materials}
        columns={[{ key: "material_id", title: "Material" }, { key: "unmet_delta_kg", title: "Unmet change (kg)" },
          { key: "closing_stock_delta_kg", title: "Stock change (kg)" }, { key: "first_shortage_date", title: "First shortage" }]} />}
      {selected?.inventory_depletion?.length ? <div className="basis-content"><h3>Inventory depletion</h3>
        <select className="control-select" aria-label="Select simulated material" value={String(selected.material_id)} onChange={e => setMaterial(e.target.value)}>
          {materials.map(m => <option key={m.material_id} value={m.material_id}>{m.material_id}</option>)}</select>
        <TrendChart rows={selected.inventory_depletion} x="date" y="on_hand_kg" name="Scenario stock (kg)" />
      </div> : null}
      <div className="basis-content"><h3>Assumptions</h3>{result.results.assumptions.map(a => <p key={a}>{a}</p>)}
        <p>{result.results.uncertainty}</p></div>
    </Panel>}
  </>
}

type Evidence = { tool: string; source_ids: string[]; summary: string; calculation_basis: string; uncertainty: string; data: Row }
type Turn = { question: string; answer: string; evidence: Evidence[]; model: string }
type ChatResponse = Turn & { session_id: string; status: string }
type SessionSummary = { session_id: string; created_at: string; turn_count: number }
function evidencePath(evidence: Evidence, id: string) {
  const tool = evidence.tool
  if (tool === "get_material_suppliers" || tool === "get_dependency_report" || tool === "compare_suppliers")
    return (id === evidence.source_ids[0] ? "/materials" : "/suppliers") + "?id=" + encodeURIComponent(id)
  const page = /supplier/.test(tool) && !/material|compare/.test(tool) ? "/suppliers" :
    /material|inventory|dependency|forecast/.test(tool) ? "/materials" :
    /shipment/.test(tool) ? "/shipments" : null
  return page ? page + "?id=" + encodeURIComponent(id) : null
}
export function AssistantPage() {
  const { version } = useDataset()
  const [input, setInput] = useState("")
  const [turns, setTurns] = useState<Turn[]>([])
  const [session, setSession] = useState<string | undefined>()
  const [evidence, setEvidence] = useState<Evidence | null>(null)
  const sessions = useQuery({ queryKey: ["assistant-sessions"], queryFn: () => api<{ items: SessionSummary[] }>("/assistant/sessions") })
  const restore = useMutation({ mutationFn: (id: string) => api<{ session_id: string; turns: Turn[] }>("/assistant/sessions/" + id),
    onSuccess: data => { setSession(data.session_id); setTurns(data.turns); setEvidence(null); setInput("") } })
  const send = useMutation({ mutationFn: (question: string) => api<ChatResponse>("/assistant/chat", {
    method: "POST", body: JSON.stringify({ message: question, dataset_version: version, session_id: session }) }),
    onSuccess: response => { setSession(response.session_id); setTurns(t => [...t, response])
      setEvidence(response.evidence[0] ?? null); setInput(""); sessions.refetch() } })
  function submit(question: string) { if (question.trim()) send.mutate(question.trim()) }
  return <>
    <PageHeader title="AI Assistant" description="Ask questions backed by validated business tools and source evidence.">
      <Button variant="outline" onClick={() => { setTurns([]); setSession(undefined); setEvidence(null); send.reset() }}>New conversation</Button>
    </PageHeader>
    <div className="analysis-grid assistant-grid">
      <Panel title="Conversation" subtitle="Local Qwen · evidence-backed responses" action={<Provenance value="DERIVED" />}>
        <div className="chat-messages">
          {!turns.length && <div className="chat-welcome"><div className="welcome-icon"><BrainCircuit size={26} /></div>
            <h3>Explore your supply chain</h3><p>Ask about a material, supplier or shipment. Every answer includes its evidence when available.</p>
            <div className="prompt-list">{["Find materials matching quartz","Show supplier 193269","Check inventory for material 1340890"].map(p =>
              <button key={p} onClick={() => submit(p)}><Sparkles size={14} /> {p}</button>)}</div></div>}
          {turns.map((t,i) => <div className="turn" key={i}><div className="user-message">{t.question}</div>
            <div className="assistant-message"><BrainCircuit size={18} /><div><strong>SupplyChainIQ</strong><p>{t.answer}</p>
              {t.evidence.map((ev,j) => <button className="tool-chip" key={j} onClick={() => setEvidence(ev)}>
                <CheckCircle2 size={14} /> {ev.tool} <ChevronDown size={14} /></button>)}</div></div></div>)}
          {send.isPending && <div className="tool-chip"><CalendarRange size={15} /> Selecting and executing validated tools…</div>}
          {send.isError && <ErrorState message={send.error.message} />}
        </div>
        <form className="composer" onSubmit={e => { e.preventDefault(); submit(input) }}>
          <input aria-label="Message" placeholder="Ask a supply-chain question…" value={input} onChange={e => setInput(e.target.value)} maxLength={2000} />
          <Button type="submit" disabled={!input.trim() || send.isPending} aria-label="Send message"><Send size={17} /></Button>
        </form>
      </Panel>
      <Panel title="Evidence panel" subtitle="Tool results and calculation basis">
        {evidence ? <div className="basis-content"><Provenance value="DERIVED" /><h3>{evidence.tool}</h3>
          <p>{evidence.summary}</p>
          <div className="evidence-links">{evidence.source_ids.map(id => {
            const path = evidencePath(evidence, id)
            return path ? <Link className="insight-link" key={id} to={path}>Source {id} ↗</Link> : <span key={id}>Source {id}</span>
          })}</div>
          <details open><summary>Calculation basis</summary><p>{evidence.calculation_basis}</p>
            <p>{evidence.uncertainty}</p></details>
          <details><summary>Source data</summary><DetailFields row={evidence.data} /></details></div> :
          <Empty>Select a tool result to inspect its evidence.</Empty>}
        <div className="session-history"><h3>Saved conversations</h3>
          {sessions.isPending ? <Loading /> : sessions.isError ? <ErrorState message={sessions.error.message} retry={() => sessions.refetch()} /> :
            sessions.data.items.length ? sessions.data.items.slice(0, 8).map(s =>
              <button className="signal-item" key={s.session_id} onClick={() => restore.mutate(s.session_id)}>
                <span><strong>{s.created_at.slice(0, 10)} · {s.turn_count} turns</strong><small>{s.session_id.slice(0, 8)}</small></span>
              </button>) : <p className="muted">No saved conversations.</p>}
          {restore.isError && <ErrorState message={restore.error.message} />}
        </div>
      </Panel>
    </div>
  </>
}

export function MonitoringPage() {
  const { version } = useDataset()
  const datasets = useQuery({ queryKey: ["datasets"], queryFn: () => api<{ items: Row[] }>("/monitoring/datasets") })
  const validation = useQuery({ queryKey: ["validation", version], queryFn: () => api<Row>("/monitoring/validation" + params({ dataset_version: version })) })
  const models = useQuery({ queryKey: ["models"], queryFn: () => api<Row>("/monitoring/models") })
  return <>
    <PageHeader title="Data & Model Monitoring" description="Inspect provenance, validation results and forecast readiness." />
    <MetricStrip metrics={[
      { label: "Datasets", value: datasets.data?.items.length ?? null, note: "Registered versions" },
      { label: "Validation checks", value: Array.isArray(validation.data?.checks) ? validation.data.checks.length : null, note: "Selected dataset" },
      { label: "Validation", value: validation.data?.validation_status ?? null, note: "Dataset status" },
      { label: "Model evaluation", value: models.data?.status ?? null, note: "Forecast readiness" },
    ]} />
    <div className="analysis-grid"><Panel title="Dataset registry" subtitle="Registered versioned sources">
      {datasets.isPending ? <Loading /> : datasets.isError ? <ErrorState message={datasets.error.message} /> :
        <DataTable title="Dataset" rows={datasets.data.items} columns={[{ key: "dataset_version", title: "Version" },
          { key: "snapshot_date", title: "Snapshot" }]} provenance="DERIVED" />}</Panel>
      <Panel title="Model readiness" subtitle="Statistical forecasting"><div className="basis-content">
        {models.isPending ? <Loading /> : models.isError ? <ErrorState message={models.error.message} /> : <>
          <Status value={models.data.status} /><p>Evaluation is calculated per material on demand. Results are not persisted.</p>
          <DetailFields row={models.data} /></>}</div></Panel></div>
    <Panel title="Validation and reconciliation" subtitle={"Selected dataset · " + version} action={<Provenance value="DERIVED" />}>
      {validation.isPending ? <Loading /> : validation.isError ? <ErrorState message={validation.error.message} /> :
        <div className="basis-content"><Status value={validation.data.validation_status} /><DetailFields row={validation.data} /></div>}
    </Panel>
  </>
}
