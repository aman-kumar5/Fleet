import { useState } from "react"
import { Link } from "react-router"
import { useQuery } from "@tanstack/react-query"
import { AlertTriangle, ArrowRight, Boxes, Factory, Layers3, Package, TrendingDown } from "lucide-react"
import { useDataset } from "../layout"
import { allRows, api, currency, format, params, type Row } from "../lib/api"
import { Button, ErrorState, Loading, Panel, Provenance, Sheet } from "../components/ui"
import { CoverChart } from "../components/charts"
import { DataTable, DetailFields, Status } from "../components/data"

type Dashboard = {
  snapshot_date: string; materials: number; suppliers: number; listed_pairs: number
  single_listed_materials: number; low_cover_materials: number; zero_on_hand_materials: number
  inventory_value_inr: number; on_time_receipts_pct: number | null
}
export function Kpi({ title, value, note, icon: Icon, tone = "teal" }: {
  title: string; value: string; note: string; icon: typeof Boxes; tone?: string
}) {
  return <div className="kpi-card"><div className="kpi-top"><span>{title}</span><div className={"kpi-icon " + tone}><Icon size={18} /></div></div>
    <strong>{value}</strong><small>{note}</small></div>
}
export function PageHeader({ title, description, children }: { title: string; description: string; children?: React.ReactNode }) {
  return <div className="page-heading"><div><div className="eyebrow"><span /> CONTROL TOWER <i /> PROTOTYPE DATA</div>
    <h1>{title}</h1><p>{description}</p></div><div className="page-actions">{children}</div></div>
}
export function DashboardPage() {
  const { version } = useDataset()
  const dash = useQuery({ queryKey: ["dashboard", version], queryFn: () => api<Dashboard>("/dashboard" + params({ dataset_version: version })) })
  const inventory = useQuery({ queryKey: ["inventory-all", version, 28], queryFn: () => allRows("/inventory", version, { window_days: 28 }) })
  const [signal, setSignal] = useState<Row | null>(null)
  const data = dash.data
  const rows = inventory.data?.items ?? []
  const low = rows.filter(r => r.cover_state === "LOW_COVER").sort((a,b) => Number(a.days_of_cover)-Number(b.days_of_cover))
  return <>
    <PageHeader title="Executive Dashboard" description="Monitor supply-chain health and the signals that need attention.">
      {data && <div className="date-pill">Snapshot <strong>{data.snapshot_date}</strong></div>}
    </PageHeader>
    {dash.isPending ? <Loading /> : dash.isError ? <ErrorState message={dash.error.message} retry={() => dash.refetch()} /> : data && <>
      <div className="kpi-grid">
        <Kpi title="Materials monitored" value={format(data.materials)} note="Material snapshots" icon={Boxes} />
        <Kpi title="Listed suppliers" value={format(data.suppliers)} note={format(data.listed_pairs) + " listed relationships"} icon={Factory} tone="blue" />
        <Kpi title="Low-cover materials" value={format(data.low_cover_materials)} note="Below 10 days · 28-day basis" icon={TrendingDown} tone="amber" />
        <Kpi title="Inventory value" value={currency(data.inventory_value_inr)} note="On-hand × standard cost" icon={Layers3} />
      </div>
      <div className="analysis-grid">
        <Panel title="Inventory cover distribution" subtitle="Materials by available stock cover · 28-day demand window"
          action={<Provenance value="DERIVED" />}>
          {inventory.isPending ? <Loading /> : inventory.isError ? <ErrorState message={inventory.error.message} retry={() => inventory.refetch()} /> : <CoverChart rows={rows} />}
          <div className="chart-caption"><span className="legend-dot" /> Material count <span className="caption-divider" /> Cover in calendar days</div>
        </Panel>
        <Panel title="Priority signals" subtitle="Evidence requiring review" className="signals-panel">
          <div className="signal-list">
            {inventory.isPending ? <Loading /> : inventory.isError ?
              <ErrorState message={inventory.error.message} retry={() => inventory.refetch()} /> :
            low.slice(0, 3).map(row => <button className="signal-item" key={String(row.material_id)} onClick={() => setSignal(row)}>
              <span className="signal-icon"><AlertTriangle size={17} /></span><span><strong>{String(row.description)}</strong>
              <small>{format(row.days_of_cover)} days of cover · Material {String(row.material_id)}</small></span><ArrowRight size={15} />
            </button>)}
            {inventory.isSuccess && !low.length && <p className="muted">No low-cover signals in this snapshot.</p>}
          </div>
          <Link className="panel-link" to="/disruptions">View disruption monitoring <ArrowRight size={15} /></Link>
        </Panel>
      </div>
      <Panel title="Materials requiring attention" subtitle="Lowest available cover first"
        action={<Button variant="outline" size="sm" asChild><Link to="/inventory?state=LOW_COVER">View inventory <ArrowRight size={15} /></Link></Button>}>
        <DataTable title="Material" rows={low} initialSort="days_of_cover" columns={[
          { key: "description", title: "Material" }, { key: "material_id", title: "Material ID" },
          { key: "available_kg", title: "Available (kg)" }, { key: "days_of_cover", title: "Cover (days)" },
          { key: "cover_state", title: "Status", render: v => <Status value={v} /> },
        ]} />
      </Panel>
      <div className="basis-note"><Package size={15} /> Operational values are synthetic. Master identities and listings are sourced from the supplied workbook.</div>
    </>}
    <Sheet open={!!signal} onOpenChange={open => { if (!open) setSignal(null) }} title="Priority signal" description="Material cover calculation">
      {signal && <><Provenance value="DERIVED" /><DetailFields row={signal} />
        <Button asChild><Link to={"/materials?id=" + String(signal.material_id)}>Inspect material</Link></Button></>}
    </Sheet>
  </>
}
