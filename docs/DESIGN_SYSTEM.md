# SupplyChainIQ interface system

The implemented system follows the written [design handoff](DESIGN_HANDOFF.md) and has been reviewed against supplied desktop screenshots. Full-resolution Figma frames and mobile references remain unavailable to the connected account. The CSS tokens and components below describe the current prototype.

## Foundations

| Role | Value | Usage |
|---|---|---|
| Navigation | `#102B38` | Sidebar and brand |
| Data accent | `#007F82` | Primary chart series and map lanes |
| Primary action | `#00656A` | Buttons and selected controls |
| Workspace | `#F2F5F6` | Page background |
| Surface | `#FFFFFF` | Cards, tables and panels |
| Border | `#DCE5E8` | Surface boundaries |
| Text | `#102B3A` | Headings and values |
| Secondary text | `#526875` | Labels and supporting information |
| Status | `#16734E`, `#A45C00`, `#B8323E`, `#356DB0` | Healthy, attention, critical and informational states |

Inter is used throughout. Page titles are 30 px, section titles 17 px, body text 14 px, labels 12 px and captions 11 px. KPI values use 29 px semibold text. Mobile page titles reduce to 26 px.

Spacing follows a 4 px base with 8, 12, 16, 20, 24 and 30 px increments in the interface. Cards use 12 px corners and a 1 px border. Controls use 7–8 px corners. Focus is indicated by a visible teal outline.

## Components

| Component | Behavior |
|---|---|
| Navigation | Numbered desktop links, icon rail at tablet widths, active indicator and mobile drawer |
| Buttons | Primary, outline, ghost and subtle variants with disabled and focus states |
| KPI card | Label, value, supporting context and optional icon |
| Panel | Title, subtitle, optional action and content |
| Status badge | Text and colored indicator together |
| Provenance label | Distinguishes synthetic operations, master data, derived results and model output |
| Data table | Search, sorting, pagination, filters and record inspection |
| Evidence sheet | Modal detail panel with source fields, close control and Escape dismissal |
| Charts | Responsive plots with labeled units, tooltips and teal primary series |
| Summary strip | Four evidence-derived measures with source-specific notes |
| Ranked bars | Compact on-time receipt, inventory value and vehicle utilization summaries |
| Map | Local geographic boundaries, estimated lanes, site selection, zoom and reset |
| Assistant | Conversation composer, tool evidence and expandable results |

Component implementations live in `frontend/src/components`. Shared styling lives in `frontend/src/styles.css`. Icons use Lucide with consistent stroke weights.

## Layout

Desktop uses a 244 px navigation rail and a flexible workspace. Below 1280 px the rail becomes a 64 px icon rail. Below 1001 px analysis columns stack and KPI cards use two columns. Below 768 px navigation becomes a drawer. At 390 px and below KPI cards stack.

Tables scroll within their containers. Panels stack when horizontal space is limited. Prototype provenance remains visible in page headings and evidence panels.

## Screen patterns

| Screen | Main content |
|---|---|
| Executive Dashboard | KPIs, inventory cover, priority signals and material evidence |
| Supplier Intelligence | Supplier measures and relationship evidence |
| Material Intelligence | Material stock and linked demand |
| Demand Forecasting | History, 13-week forecast and model evaluation |
| Inventory Management | Cover calculations, filters and record details |
| Procurement | Feasibility review and qualification limitations |
| Quality Intelligence | Inspection and receipt evidence |
| Fleet Management | Vehicle and utilization records |
| Route Optimization | Estimated lane map and assignment calculator |
| Shipment Tracking | Shipment records and historical events |
| Disruption Monitoring | Derived disruptions and linked evidence |
| Digital Twin | Scenario assumptions and isolated baseline comparison |
| AI Assistant | Conversational requests and tool results |
| Data and Model Monitoring | Dataset checks and model readiness |

All operational values are prototype data. Review the approved Figma frames before treating the current interface as the final visual specification.
