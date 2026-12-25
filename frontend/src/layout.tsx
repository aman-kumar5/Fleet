import { useState, type ReactNode } from "react"
import { NavLink, useLocation } from "react-router"
import { ChevronDown, ChevronRight, Database, Menu, PanelLeftClose, PanelLeftOpen } from "lucide-react"
import { useQuery } from "@tanstack/react-query"
import { Button, Sheet, Provenance } from "./components/ui"
import { api, DEFAULT_DATASET, type Dataset } from "./lib/api"
import { groups, navigation } from "./navigation"
import { createContext, useContext } from "react"

const DatasetContext = createContext({ version: DEFAULT_DATASET, setVersion: (_v: string) => {} })
export const useDataset = () => useContext(DatasetContext)

function Brand() {
  return <div className="brand"><div className="brand-mark" aria-hidden="true">S</div>
    <div className="brand-copy"><strong>SupplyChain<span>IQ</span></strong><small>KOHLER CONTROL TOWER</small></div></div>
}
function Sidebar({ close, collapsed = false, onToggle }: { close?: () => void; collapsed?: boolean; onToggle?: () => void }) {
  return <div className="sidebar-inner"><Brand /><nav aria-label="Main navigation">
    {groups.map(group => <div className="nav-group" key={group}><div className="nav-group-title">{group}</div>
      {navigation.filter(n => n.group === group).map(n => <NavLink key={n.path} to={n.path} end={n.path === "/"}
        onClick={close} title={n.title} className={({ isActive }) => "nav-link " + (isActive ? "active" : "")}>
        <n.icon size={18} strokeWidth={1.7} /><b className="nav-index" aria-hidden="true">{String(navigation.indexOf(n) + 1).padStart(2, "0")}</b><span>{n.title}</span><i />
      </NavLink>)}</div>)}
  </nav><div className="sidebar-footer"><span className="footer-indicator" /><div><strong>Prototype workspace</strong><small>Evidence environment</small></div>
    {onToggle && <Button variant="ghost" size="icon" className="sidebar-toggle" onClick={onToggle}
      aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}>
      {collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}</Button>}</div></div>
}
export function AppShell({ children }: { children: ReactNode }) {
  const [version, setVersion] = useState(DEFAULT_DATASET)
  const [drawer, setDrawer] = useState(false)
  const [collapsed, setCollapsed] = useState(false)
  const { pathname } = useLocation()
  const current = navigation.find(n => n.path === pathname) ?? navigation[0]
  const datasets = useQuery({ queryKey: ["datasets"], queryFn: () => api<{ items: Dataset[] }>("/monitoring/datasets"), staleTime: 60000 })
  return <DatasetContext.Provider value={{ version, setVersion }}><div className="app-shell">
    <aside className={"sidebar" + (collapsed ? " is-collapsed" : "")}>
      <Sidebar collapsed={collapsed} onToggle={() => setCollapsed(c => !c)} /></aside>
    <div className="workspace">
      <header className="topbar">
        <Button className="mobile-menu" variant="ghost" size="icon" aria-label="Open navigation" onClick={() => setDrawer(true)}><Menu size={20} /></Button>
        <div className="breadcrumbs"><span>Control Tower</span><ChevronRight size={15} /><strong>{current.title}</strong></div>
        <div className="top-actions"><Provenance /><div className="dataset-select" title={"Dataset " + version}><Database size={15} />
          <span className="dataset-compact" aria-hidden="true">{version.startsWith("baseline-") ? "Baseline" : version}</span>
          <select aria-label="Select dataset" value={version} onChange={e => setVersion(e.target.value)}>
            {(datasets.data?.items ?? [{ dataset_version: DEFAULT_DATASET }]).map(d =>
              <option key={d.dataset_version} value={d.dataset_version}>{d.dataset_version}</option>)}
          </select><ChevronDown size={14} />
        </div></div>
      </header>
      <main className="main-content" key={pathname + ":" + version}>{children}</main>
      <footer className="workspace-footer"><span>SupplyChainIQ · KOHLER</span><span>Prototype data · For demonstration</span></footer>
    </div>
    <Sheet open={drawer} onOpenChange={setDrawer} title="Navigation"><div className="drawer-sidebar"><Sidebar close={() => setDrawer(false)} /></div></Sheet>
  </div></DatasetContext.Provider>
}
