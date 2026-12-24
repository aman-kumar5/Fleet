import React from "react"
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
import { OperationsPage } from "./pages/operations"
import { AssistantPage, DemandPage, MonitoringPage, SimulationPage } from "./pages/workflows"

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 30000, retry: 1, refetchOnWindowFocus: false } } })
const operational = ["suppliers","materials","inventory","procurement","quality","fleet","routes","shipments","disruptions"]
createRoot(document.getElementById("root")!).render(<React.StrictMode>
  <QueryClientProvider client={client}><BrowserRouter><AppShell><Routes>
    <Route path="/" element={<DashboardPage />} />
    {operational.map(kind => <Route key={kind} path={"/" + kind} element={<OperationsPage key={kind} kind={kind} />} />)}
    <Route path="/demand" element={<DemandPage />} />
    <Route path="/simulations" element={<SimulationPage />} />
    <Route path="/assistant" element={<AssistantPage />} />
    <Route path="/monitoring" element={<MonitoringPage />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></AppShell></BrowserRouter></QueryClientProvider>
</React.StrictMode>)
