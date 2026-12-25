import { test, expect } from "@playwright/test"

const pages = [
  ["/", "Executive Dashboard"], ["/suppliers", "Supplier Intelligence"],
  ["/materials", "Material Intelligence"], ["/demand", "Demand Forecasting"],
  ["/inventory", "Inventory Management"], ["/procurement", "Procurement"],
  ["/quality", "Quality Intelligence"], ["/fleet", "Fleet Management"],
  ["/routes", "Route Optimization"], ["/shipments", "Shipment Tracking"],
  ["/disruptions", "Disruption Monitoring"], ["/simulations", "Digital Twin"],
  ["/assistant", "AI Assistant"], ["/monitoring", "Data & Model Monitoring"],
]

for (const [path, heading] of pages) {
  test(heading + " renders without overflow", async ({ page }) => {
    const errors: string[] = []
    page.on("pageerror", error => errors.push(error.message))
    await page.goto(path)
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible()
    await expect(page.getByText("Request failed", { exact: false })).toHaveCount(0)
    await expect(page.getByText("Loading evidence…")).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
    expect(errors).toEqual([])
  })
}

test("inventory filters, sorting and record evidence", async ({ page }) => {
  await page.goto("/inventory")
  await expect(page.getByRole("table")).toBeVisible()
  await page.getByRole("button", { name: "Filters" }).click()
  await page.getByRole("dialog").getByRole("combobox").selectOption("LOW_COVER")
  await page.getByRole("button", { name: "Apply filters" }).click()
  await page.getByRole("button", { name: "Cover (days)" }).click()
  await page.getByRole("button", { name: /Inspect / }).first().click()
  await expect(page.getByRole("dialog")).toBeVisible()
  await page.keyboard.press("Escape")
  await expect(page.getByRole("dialog")).toHaveCount(0)
  await page.getByRole("combobox", { name: "Demand window" }).selectOption("7")
  await expect(page.getByRole("table")).toBeVisible()
})

test("dashboard pairs its low-cover list with scoped demand history", async ({ page }) => {
  await page.goto("/")
  await expect(page.getByRole("heading", { name: "Domestic lane view" })).toBeVisible()
  await expect(page.getByRole("heading", { name: "Low-cover materials" })).toBeVisible()
  await expect(page.getByRole("heading", { name: "Demand trend" })).toBeVisible()
  await expect(page.getByRole("heading", { name: "Inventory cover distribution" })).toHaveCount(0)
  await expect(page.locator(".recharts-line").first()).toBeAttached()
})

test("material search and linked evidence", async ({ page }) => {
  await page.goto("/materials")
  await page.getByRole("textbox", { name: "Search records" }).fill("1340890")
  await page.getByRole("button", { name: /Inspect / }).first().click()
  await expect(page.getByRole("dialog")).toBeVisible()
  await expect(page.getByRole("link", { name: "Review demand" })).toBeVisible()
  await page.getByRole("link", { name: "Review demand" }).click()
  await expect(page.getByRole("heading", { name: "Demand Forecasting" })).toBeVisible()
  await expect(page.getByRole("heading", { name: "13-week forecast" })).toBeVisible()
})

test("navigation and route calculator", async ({ page }, info) => {
  await page.goto("/")
  if (info.project.name === "mobile") await page.getByRole("button", { name: "Open navigation" }).click()
  await page.getByRole("link", { name: "Route Optimization" }).click()
  await expect(page.getByRole("heading", { name: "Estimated lane map" })).toBeVisible()
  await page.getByRole("button", { name: "Calculate" }).click()
  await expect(page.getByText(/Available|No feasible assignment/i).first()).toBeVisible()
})

test("assistant composer and scenario controls", async ({ page }) => {
  await page.goto("/assistant")
  await page.getByRole("textbox", { name: "Message" }).fill("Check material 1340890")
  await expect(page.getByRole("button", { name: "Send message" })).toBeEnabled()
  await page.getByRole("button", { name: "New conversation" }).click()
  await page.goto("/simulations")
  await expect(page.getByRole("button", { name: "Run comparison" })).toBeVisible()
})

test("isolated scenario comparison", async ({ page }) => {
  await page.goto("/simulations")
  await page.getByRole("button", { name: "Run comparison" }).click()
  await expect(page.getByRole("heading", { name: "Baseline comparison" })).toBeVisible({ timeout: 60000 })
  await expect(page.getByText("SIMULATED SCENARIO", { exact: true }).first()).toBeVisible()
})

test("map layers and extent controls", async ({ page }) => {
  await page.goto("/routes")
  await expect(page.locator(".leaflet-overlay-pane svg path").first()).toBeAttached()
  await page.getByRole("button", { name: "Estimated lanes on" }).click()
  await expect(page.getByRole("button", { name: "Estimated lanes off" })).toBeVisible()
  await page.getByRole("button", { name: "Zoom in" }).click()
  await page.getByRole("button", { name: "Reset map extent" }).click()
  await page.getByRole("button", { name: "Estimated lanes off" }).click()
  await expect(page.getByRole("button", { name: "Estimated lanes on" })).toBeVisible()
})

test("supplier coverage and responsive table guidance", async ({ page }, info) => {
  await page.goto("/suppliers")
  await expect(page.getByRole("heading", { name: "On-time receipts" })).toBeVisible()
  await expect(page.locator(".ranked-bar").first()).toBeAttached()
  if (info.project.name === "mobile") {
    await expect(page.getByText("Scroll horizontally to view all columns").first()).toBeVisible()
    await expect(page.getByText("Baseline", { exact: true })).toBeVisible()
  }
})

test("desktop navigation can collapse and expand", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "Desktop navigation control")
  await page.goto("/")
  await page.getByRole("button", { name: "Collapse navigation" }).click()
  await expect(page.getByRole("button", { name: "Expand navigation" })).toBeVisible()
  await page.getByRole("button", { name: "Expand navigation" }).click()
  await expect(page.getByRole("button", { name: "Collapse navigation" })).toBeVisible()
})

test("fleet trip filter uses vehicle IDs", async ({ page }) => {
  await page.goto("/fleet")
  await page.getByRole("button", { name: "Trip history" }).click()
  await page.getByRole("button", { name: "Filters" }).click()
  const selector = page.getByRole("dialog").getByRole("combobox")
  await selector.selectOption({ index: 1 })
  const vehicle = await selector.inputValue()
  await page.getByRole("button", { name: "Apply filters" }).click()
  await expect(page.getByRole("table").getByText(vehicle, { exact: true }).first()).toBeVisible()
})

test("domain summaries and quality evidence", async ({ page }) => {
  await page.goto("/materials")
  await expect(page.getByRole("heading", { name: "Material dependencies" })).toBeVisible()
  await page.getByRole("link", { name: "Review inventory" }).click()
  await expect(page.getByRole("heading", { name: "Stock exposure" })).toBeVisible()
  await page.goto("/quality")
  await expect(page.getByRole("heading", { name: "Rejection trend" })).toBeVisible()
  await expect(page.locator(".recharts-line").first()).toBeAttached()
  await page.goto("/assistant")
  await expect(page.getByRole("heading", { name: "Saved conversations" })).toBeVisible()
})

test("local assistant tool evidence", async ({ page }, info) => {
  test.skip(!process.env.RUN_OLLAMA_E2E || info.project.name !== "desktop", "Requires a running local Qwen model")
  test.setTimeout(240000)
  await page.goto("/assistant")
  await page.getByRole("textbox", { name: "Message" }).fill("Use get_inventory_status for material 1340890. What is its available stock?")
  await page.getByRole("button", { name: "Send message" }).click()
  await expect(page.getByRole("button", { name: /get_inventory_status/ })).toBeVisible({ timeout: 180000 })
  await page.getByRole("button", { name: /get_inventory_status/ }).click()
  await expect(page.getByRole("heading", { name: "get_inventory_status" })).toBeVisible()
})
