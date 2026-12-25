import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
  Line, LineChart } from "recharts"
import { Empty } from "./ui"

const axis = { fontSize: 11, fill: "#526875" }
export function CoverChart({ rows }: { rows: Record<string, unknown>[] }) {
  const bins = [
    { range: "0–5 d", count: 0 }, { range: "5–10 d", count: 0 }, { range: "10–20 d", count: 0 },
    { range: "20–40 d", count: 0 }, { range: "40+ d", count: 0 }, { range: "No demand", count: 0 },
  ]
  rows.forEach(row => {
    const d = row.days_of_cover
    if (typeof d !== "number") { if (row.cover_state === "NO_DEMAND") bins[5].count++; return }
    bins[d < 5 ? 0 : d < 10 ? 1 : d < 20 ? 2 : d < 40 ? 3 : 4].count++
  })
  if (!rows.length) return <Empty>Cover data is unavailable.</Empty>
  return <div className="chart-wrap" aria-label="Material count by days of cover">
    <ResponsiveContainer width="100%" height="100%"><BarChart data={bins} margin={{ top: 14, right: 12, bottom: 4, left: -20 }}>
      <CartesianGrid vertical={false} stroke="#e4ebed" strokeDasharray="3 4" />
      <XAxis dataKey="range" tick={{ ...axis, fontSize: 10 }} interval={0}
        tickFormatter={value => String(value) === "No demand" ? "No dem." : String(value).replace(/ d$/, "d")}
        axisLine={false} tickLine={false} />
      <YAxis tick={axis} axisLine={false} tickLine={false} allowDecimals={false} />
      <Tooltip cursor={{ fill: "#eef5f5" }} />
      <Bar dataKey="count" name="Materials" fill="#007f82" radius={[5, 5, 0, 0]} maxBarSize={50} isAnimationActive={false} />
    </BarChart></ResponsiveContainer>
  </div>
}
export function TrendChart({ rows, x, y, name }: { rows: Record<string, unknown>[]; x: string; y: string; name: string }) {
  if (!rows.length) return <Empty>No observations available.</Empty>
  return <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
    <LineChart data={rows} margin={{ top: 12, right: 14, bottom: 4, left: -12 }}>
      <CartesianGrid vertical={false} stroke="#e4ebed" strokeDasharray="3 4" />
      <XAxis dataKey={x} tick={axis} axisLine={false} tickLine={false} minTickGap={35} />
      <YAxis tick={axis} axisLine={false} tickLine={false} />
      <Tooltip /><Line type="linear" dataKey={y} name={name} stroke="#007f82" strokeWidth={2} dot={false} isAnimationActive={false} />
    </LineChart></ResponsiveContainer></div>
}
export function CategoryChart({ rows, field }: { rows: Record<string, unknown>[]; field: string }) {
  const counts = new Map<string, number>()
  rows.forEach(r => {
    const value = r[field]
    const key = field === "listed_materials" && typeof value === "number"
      ? value >= 5 ? "5+ materials" : value + (value === 1 ? " material" : " materials")
      : String(value ?? "Unknown").replaceAll("_", " ").toLowerCase().replace(/^./, c => c.toUpperCase())
    counts.set(key, (counts.get(key) ?? 0)+1)
  })
  const entries = [...counts.entries()].sort((a,b) => field === "listed_materials"
    ? parseInt(a[0]) - parseInt(b[0]) : b[1]-a[1])
  const data = entries.slice(0, 8).map(([name, count]) => ({ name, count }))
  if (!data.length) return <Empty>No evidence available.</Empty>
  const horizontal = data.length > 4 || data.some(d => d.name.length > 10)
  if (horizontal) return <div className="category-chart">
    <div className="chart-wrap" style={{ height: Math.max(236, data.length * 30 + 38) }}
      aria-label="Record counts by category">
      <ResponsiveContainer width="100%" height="100%"><BarChart data={data} layout="vertical"
        margin={{ top: 10, right: 20, bottom: 4, left: 0 }}>
        <CartesianGrid horizontal={false} stroke="#e4ebed" strokeDasharray="3 4" />
        <XAxis type="number" tick={axis} axisLine={false} tickLine={false} allowDecimals={false} />
        <YAxis type="category" dataKey="name" width={120} tick={axis} axisLine={false} tickLine={false} />
        <Tooltip cursor={{ fill: "#eef5f5" }} />
        <Bar dataKey="count" name="Records" fill="#007f82" radius={[0, 5, 5, 0]} maxBarSize={22} isAnimationActive={false} />
      </BarChart></ResponsiveContainer>
    </div>
    {entries.length > 8 && <p className="chart-note">Showing the 8 most frequent categories.</p>}
  </div>
  return <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
    <BarChart data={data} margin={{ top: 12, right: 12, bottom: 8, left: -18 }}>
      <CartesianGrid vertical={false} stroke="#e4ebed" strokeDasharray="3 4" />
      <XAxis dataKey="name" tick={axis} axisLine={false} tickLine={false} interval={0} />
      <YAxis tick={axis} axisLine={false} tickLine={false} allowDecimals={false} />
      <Tooltip /><Bar dataKey="count" name="Records" fill="#007f82" radius={[5, 5, 0, 0]} maxBarSize={48} isAnimationActive={false} />
    </BarChart></ResponsiveContainer></div>
}
