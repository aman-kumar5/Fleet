import {
  Activity, BarChart3, Boxes, BrainCircuit, ChartNoAxesCombined, ClipboardCheck, Compass,
  Factory, Gauge, GitBranch, LayoutDashboard, PackageCheck, Route, ShieldAlert, Truck,
} from "lucide-react"
import type { LucideIcon } from "lucide-react"

export type NavItem = { path: string; title: string; short: string; icon: LucideIcon; group: string; description: string }
export const navigation: NavItem[] = [
  { path: "/", title: "Executive Dashboard", short: "Executive", icon: LayoutDashboard, group: "Overview", description: "A consolidated view of supply-chain signals and inventory exposure." },
  { path: "/suppliers", title: "Supplier Intelligence", short: "Suppliers", icon: Factory, group: "Intelligence", description: "Explore listed relationships, performance and qualification evidence." },
  { path: "/materials", title: "Material Intelligence", short: "Materials", icon: Boxes, group: "Intelligence", description: "Inspect material availability, sourcing dependencies and stock cover." },
  { path: "/demand", title: "Demand Forecasting", short: "Demand", icon: ChartNoAxesCombined, group: "Intelligence", description: "Review demand history and evaluated 13-week statistical forecasts." },
  { path: "/inventory", title: "Inventory Management", short: "Inventory", icon: PackageCheck, group: "Intelligence", description: "Monitor available stock, demand windows and replenishment assumptions." },
  { path: "/procurement", title: "Procurement", short: "Procurement", icon: ClipboardCheck, group: "Intelligence", description: "Review purchase orders and constrained sourcing recommendations." },
  { path: "/quality", title: "Quality Intelligence", short: "Quality", icon: ShieldAlert, group: "Intelligence", description: "Inspect acceptance and rejection evidence by receipt and supplier." },
  { path: "/fleet", title: "Fleet Management", short: "Fleet", icon: Truck, group: "Operations", description: "Review simulated vehicle capacity, trip history and utilization." },
  { path: "/routes", title: "Route Optimization", short: "Routes", icon: Route, group: "Operations", description: "Explore estimated lanes and compare feasible vehicle assignments." },
  { path: "/shipments", title: "Shipment Tracking", short: "Shipments", icon: Compass, group: "Operations", description: "Follow shipment events and linked receipt evidence." },
  { path: "/disruptions", title: "Disruption Monitoring", short: "Disruptions", icon: Activity, group: "Control", description: "Investigate source events and derived material risk signals." },
  { path: "/simulations", title: "Digital Twin", short: "Digital Twin", icon: GitBranch, group: "Control", description: "Compare isolated disruption scenarios against a paired baseline." },
  { path: "/assistant", title: "AI Assistant", short: "Assistant", icon: BrainCircuit, group: "AI & Governance", description: "Ask questions using validated tools and inspect the supporting evidence." },
  { path: "/monitoring", title: "Data & Model Monitoring", short: "Monitoring", icon: BarChart3, group: "AI & Governance", description: "Review dataset provenance, validation and model evaluation status." },
]
export const groups = ["Overview", "Intelligence", "Operations", "Control", "AI & Governance"]
export const TowerIcon = Gauge
