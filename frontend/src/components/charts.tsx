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
      <XAxis dataKey="range" tick={axis} axisLine={false} tickLine={false} />
      <YAxis tick={axis} axisLine={false} tickLine={false} allowDecimals={false} />
      <Tooltip cursor={{ fill: "#eef5f5" }} />
      <Bar dataKey="count" name="Materials" fill="#007f82" radius={[5, 5, 0, 0]} maxBarSize={50} />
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
      <Tooltip /><Line type="linear" dataKey={y} name={name} stroke="#007f82" strokeWidth={2} dot={false} />
    </LineChart></ResponsiveContainer></div>
}
export function CategoryChart({ rows, field }: { rows: Record<string, unknown>[]; field: string }) {
  const counts = new Map<string, number>()
  rows.forEach(r => { const key = String(r[field] ?? "Unknown").replaceAll("_", " "); counts.set(key, (counts.get(key) ?? 0)+1) })
  const data = [...counts.entries()].sort((a,b) => b[1]-a[1]).slice(0, 8).map(([name, count]) => ({ name, count }))
  if (!data.length) return <Empty>No evidence available.</Empty>
  return <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
    <BarChart data={data} margin={{ top: 12, right: 12, bottom: 8, left: -18 }}>
      <CartesianGrid vertical={false} stroke="#e4ebed" strokeDasharray="3 4" />
      <XAxis dataKey="name" tick={axis} axisLine={false} tickLine={false} interval={0} />
      <YAxis tick={axis} axisLine={false} tickLine={false} allowDecimals={false} />
      <Tooltip /><Bar dataKey="count" name="Records" fill="#007f82" radius={[5, 5, 0, 0]} maxBarSize={48} />
    </BarChart></ResponsiveContainer></div>
}
