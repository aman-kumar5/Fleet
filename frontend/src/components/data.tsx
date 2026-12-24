import { useEffect, useMemo, useRef, useState } from "react"
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, MoveHorizontal, Search } from "lucide-react"
import { Button, Empty, Sheet, Provenance } from "./ui"
import { format, label, type Row } from "../lib/api"

export type Column = { key: string; title: string; render?: (value: unknown, row: Row) => React.ReactNode }
export function Status({ value }: { value: unknown }) {
  const text = String(value ?? "UNAVAILABLE")
  const tone = /LOW|REJECT|CRITICAL|FAILED|SHORTAGE|NEGATIVE/.test(text) ? "danger" :
    /UNKNOWN|UNVERIFIED|PARTIAL|PENDING|INSUFFICIENT|SINGLE|NOT_/.test(text) ? "warning" :
    /COVERED|PASS|AVAILABLE|CLOSED|DELIVERED|HEALTHY|QUALIFIED/.test(text) ? "positive" : "neutral"
  return <span className={"badge badge-" + tone}><span className="badge-dot" />{label(text.toLowerCase())}</span>
}
export function DetailFields({ row }: { row: Row }) {
  return <div className="detail-fields">{Object.entries(row).filter(([k]) => k !== "data_source" && k !== "dataset_version").map(([k, v]) =>
    <div className="detail-field" key={k}><span>{label(k)}</span>
      {typeof v === "object" && v !== null ? <pre>{JSON.stringify(v, null, 2)}</pre> : <strong>{format(v)}</strong>}
    </div>)}</div>
}
export function DataTable({ rows, columns, title, provenance, onSelect, renderDetail, initialId, idKey, initialSort }: {
  rows: Row[]; columns: Column[]; title: string; provenance?: string; onSelect?: (row: Row) => void
  renderDetail?: (row: Row) => React.ReactNode
  initialId?: string | null; idKey?: string
  initialSort?: string
}) {
  const [search, setSearch] = useState("")
  const [sort, setSort] = useState<{ key: string; desc: boolean }>({ key: initialSort ?? columns[0]?.key ?? "", desc: false })
  const [page, setPage] = useState(0)
  const scrollRef = useRef<HTMLDivElement>(null)
  const [overflow, setOverflow] = useState(false)
  useEffect(() => {
    const el = scrollRef.current
    if (!el) return
    const measure = () => setOverflow(el.scrollWidth > el.clientWidth + 1)
    const observer = new ResizeObserver(measure)
    observer.observe(el)
    if (el.firstElementChild) observer.observe(el.firstElementChild)
    measure()
    return () => observer.disconnect()
  }, [])
  const [selected, setSelected] = useState<Row | null>(() => initialId && idKey
    ? rows.find(r => String(r[idKey]) === initialId) ?? null : null)
  const size = 10
  const filtered = useMemo(() => {
    const result = rows.filter(r => !search || JSON.stringify(r).toLowerCase().includes(search.toLowerCase()))
    return [...result].sort((a, b) => {
      const x = a[sort.key], y = b[sort.key]
      const cmp = typeof x === "number" && typeof y === "number" ? x-y : format(x).localeCompare(format(y), undefined, { numeric: true })
      return sort.desc ? -cmp : cmp
    })
  }, [rows, search, sort])
  const safePage = Math.min(page, Math.max(0, Math.ceil(filtered.length/size)-1))
  function choose(row: Row) { setSelected(row); onSelect?.(row) }
  return <div className="table-block">
    <div className="table-toolbar"><div className="search-box"><Search size={16} /><input value={search}
      onChange={e => { setSearch(e.target.value); setPage(0) }} placeholder="Search records…" aria-label="Search records" /></div>
      <span className="record-count">{format(filtered.length)} records</span></div>
    <div className="table-scroll" ref={scrollRef} tabIndex={overflow ? 0 : undefined}
      role={overflow ? "region" : undefined} aria-label={overflow ? title + " table" : undefined}><table><thead><tr>{columns.map(c => <th key={c.key}>
      <button onClick={() => { setSort({ key: c.key, desc: sort.key === c.key ? !sort.desc : false }); setPage(0) }}>
        {c.title} {sort.key !== c.key ? <ArrowUpDown size={13} /> : sort.desc ? <ArrowDown size={13} /> : <ArrowUp size={13} />}
      </button></th>)}<th aria-label="Details" /></tr></thead><tbody>
      {filtered.slice(safePage*size, (safePage+1)*size).map((row, i) => <tr key={i}>
        {columns.map((c, index) => <td key={c.key} className={index === 0 ? "primary-cell" : ""}>
          {c.render ? c.render(row[c.key], row) : c.key.endsWith("_id") ? String(row[c.key] ?? "—") : format(row[c.key])}</td>)}
        <td><Button variant="ghost" size="icon" aria-label={"Inspect " + format(row[columns[0].key])} onClick={() => choose(row)}><ChevronRight size={16} /></Button></td>
      </tr>)}
    </tbody></table>{filtered.length === 0 && <Empty />}</div>
    {overflow && <div className="table-scroll-hint"><MoveHorizontal size={13} /> Scroll horizontally to view all columns</div>}
    <div className="pagination"><span>Page {safePage+1} of {Math.max(1, Math.ceil(filtered.length/size))}</span>
      <div><Button variant="outline" size="icon" disabled={safePage === 0} onClick={() => setPage(safePage-1)} aria-label="Previous page"><ChevronLeft size={16} /></Button>
      <Button variant="outline" size="icon" disabled={(safePage+1)*size >= filtered.length} onClick={() => setPage(safePage+1)} aria-label="Next page"><ChevronRight size={16} /></Button></div></div>
    <Sheet open={selected !== null} onOpenChange={open => { if (!open) setSelected(null) }} title={title + " details"}
      description="Source record and calculation inputs">
      {selected && <><Provenance value={provenance ?? "SYNTHETIC_OPERATIONAL"} />{renderDetail?.(selected)}<DetailFields row={selected} /></>}
    </Sheet>
  </div>
}
