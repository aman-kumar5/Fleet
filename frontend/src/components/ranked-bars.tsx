import { currency, format, type Row } from "../lib/api"

type Bar = { label: string; value: number; detail: string }

export function RankedBars({ kind, rows }: { kind: string; rows: Row[] }) {
  const bars: Bar[] = []
  if (kind === "suppliers") {
    for (const r of rows) if (typeof r.on_time_pct === "number")
      bars.push({ label: String(r.name), value: r.on_time_pct, detail: format(r.on_time_pct) + "%" })
  } else {
    const groups = new Map<string, { total: number; count: number }>()
    const field = kind === "materials" ? "category" : "vehicle_type"
    const value = kind === "materials" ? "estimated_value_inr" : "utilization_pct"
    for (const r of rows) {
      if (typeof r[value] !== "number") continue
      const key = String(r[field] ?? "Unknown")
      const group = groups.get(key) ?? { total: 0, count: 0 }
      group.total += r[value] as number
      group.count++
      groups.set(key, group)
    }
    for (const [label, group] of groups) {
      const value = kind === "materials" ? group.total : group.total / group.count
      bars.push({ label, value, detail: kind === "materials" ? currency(value) : format(value) + "%" })
    }
  }
  const top = bars.sort((a, b) => b.value - a.value).slice(0, 5)
  const max = kind === "materials" ? Math.max(...top.map(b => b.value), 1) : 100
  if (!top.length) return <div className="state-box">Performance evidence is unavailable.</div>
  return <div className="ranked-bars">{top.map(b => <div className="ranked-bar" key={b.label}>
    <div><span>{b.label.replaceAll("_", " ")}</span><strong>{b.detail}</strong></div>
    <div className="bar-track"><i style={{ width: Math.max(0, Math.min(100, b.value / max * 100)) + "%" }} /></div>
  </div>)}</div>
}
