import React, { lazy, Suspense } from "react"
import { createRoot } from "react-dom/client"
import { BrowserRouter, Navigate, Route, Routes } from "react-router"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import "@fontsource/inter/400.css"
import "@fontsource/inter/500.css"
import "@fontsource/inter/600.css"
import "@fontsource/inter/700.css"
import "./styles.css"
import { AppShell } from "./layout"
import { DashboardPage } from "./pages/dashboard"
import { Loading } from "./components/ui"

const OperationsPage = lazy(() => import("./pages/operations").then(m => ({ default: m.OperationsPage })))
const DemandPage = lazy(() => import("./pages/workflows").then(m => ({ default: m.DemandPage })))
const AssistantPage = lazy(() => import("./pages/workflows").then(m => ({ default: m.AssistantPage })))
const MonitoringPage = lazy(() => import("./pages/workflows").then(m => ({ default: m.MonitoringPage })))
const SimulationPage = lazy(() => import("./pages/workflows").then(m => ({ default: m.SimulationPage })))

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 30000, retry: 1, refetchOnWindowFocus: false } } })
const operational = ["suppliers","materials","inventory","procurement","quality","fleet","routes","shipments","disruptions"]
createRoot(document.getElementById("root")!).render(<React.StrictMode>
  <QueryClientProvider client={client}><BrowserRouter><AppShell><Suspense fallback={<Loading />}><Routes>
    <Route path="/" element={<DashboardPage />} />
    {operational.map(kind => <Route key={kind} path={"/" + kind} element={<OperationsPage key={kind} kind={kind} />} />)}
    <Route path="/demand" element={<DemandPage />} />
    <Route path="/simulations" element={<SimulationPage />} />
    <Route path="/assistant" element={<AssistantPage />} />
    <Route path="/monitoring" element={<MonitoringPage />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></Suspense></AppShell></BrowserRouter></QueryClientProvider>
</React.StrictMode>)
