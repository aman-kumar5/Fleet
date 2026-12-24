export type Row = Record<string, unknown>
export type Page = { dataset_version: string; snapshot_date: string; total: number; items: Row[]; status?: string }
export type Dataset = { dataset_version: string; snapshot_date: string; details: Row }
export const DEFAULT_DATASET = "baseline-2026-12-23"

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    ...options, headers: { "Content-Type": "application/json", ...options?.headers },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(typeof body.detail === "string" ? body.detail : "Request failed (" + response.status + ")")
  }
  return response.json() as Promise<T>
}
export function params(values: Record<string, string | number | boolean | undefined>) {
  const search = new URLSearchParams()
  Object.entries(values).forEach(([key, value]) => { if (value !== undefined && value !== "") search.set(key, String(value)) })
  return search.size ? "?" + search.toString() : ""
}
export const label = (key: string) => key.replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase())
export function format(value: unknown): string {
  if (value === null || value === undefined) return "Unavailable"
  if (typeof value === "number") return new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(value)
  if (typeof value === "boolean") return value ? "Yes" : "No"
  if (typeof value === "object") return JSON.stringify(value)
  return String(value).replaceAll("_", " ")
}
export function currency(value: number | null | undefined) {
  if (value == null) return "—"
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", notation: "compact", maximumFractionDigits: 1 }).format(value)
}
export async function allRows(path: string, version: string, extra: Record<string, string | number> = {}): Promise<Page> {
  const first = await api<Page>(path + params({ dataset_version: version, limit: 200, ...extra }))
  const items = [...first.items]
  for (let offset = items.length; offset < first.total; offset += 200) {
    const next = await api<Page>(path + params({ dataset_version: version, limit: 200, offset, ...extra }))
    items.push(...next.items)
    if (!next.items.length) break
  }
  return { ...first, items }
}
