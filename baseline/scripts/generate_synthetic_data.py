"""SupplyChainIQ synthetic data generator.
Reads the real material-supplier master (never writes to it) and simulates daily operations.
Every value outside data/master/ REAL_MASTER columns is FICTIONAL.
Usage: python scripts/generate_synthetic_data.py [--seed 42]
"""
import argparse, json, math, hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/India_ZRAW_Material_Supplier_Master.xlsx"
START, AS_OF = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-12-23")
ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=42)
SEED = ap.parse_args().seed
rng = np.random.default_rng(SEED)
DAYS = pd.date_range(START, AS_OF)
N = len(DAYS)
day = lambda i: START + pd.Timedelta(days=int(i))

def save(rows, folder, name, source="SYNTHETIC"):
    df = pd.DataFrame(rows)
    if source and "data_source" not in df.columns:
        df["data_source"] = source
    p = ROOT / "data" / folder; p.mkdir(parents=True, exist_ok=True)
    df.to_csv(p / f"{name}.csv", index=False, date_format="%Y-%m-%d", float_format="%.3f")
    return df

# ---------- 1. REAL MASTER (copied unchanged) ----------
src = pd.read_excel(SRC)
src.columns = ["material_id", "material_description", "supplier_id", "supplier_name"]
materials = src[["material_id", "material_description"]].drop_duplicates().reset_index(drop=True)
suppliers = src[["supplier_id", "supplier_name"]].drop_duplicates().reset_index(drop=True)
pairs = src[["material_id", "supplier_id"]].drop_duplicates().reset_index(drop=True)
save(materials, "master", "materials", "REAL_MASTER")
save(suppliers, "master", "suppliers", "REAL_MASTER")
save(pairs, "master", "material_suppliers", "REAL_MASTER")
n_src = pairs.groupby("material_id").size().to_dict()

# ---------- 2. Inferred / assumed attributes ----------
def category(d):
    d = d.upper()
    if "FRIT" in d or d.startswith("RIT "): return "FRIT"
    if any(k in d for k in ["ACTICIDE", "PREVENTOL", "BACTIBLOC"]): return "BIOCIDE"
    if any(k in d for k in ["STAIN", "PIGMENT", "BLUE", " RED", "COBALT", "GREEN", "TERRA COTTA"]): return "STAIN"
    if any(k in d for k in ["FELDSPAR", "QUARTZ"]): return "FELDSPAR_QUARTZ"
    if any(k in d for k in ["CLAY", "KAOLI", "KOLAYET", "JUMBO C/C", "BLEND", "EXCELCAST", "BIKANER"]): return "CLAY_KAOLIN"
    if any(k in d for k in ["ZIRCOSIL", "ZINC", "CALCITE", "TALC", "WOLLAST", "BARIUM", "ALUMINA", "TITANIUM"]): return "GLAZE_MINERAL"
    return "PROCESS_ADDITIVE"
CAT = {r.material_id: category(r.material_description) for r in materials.itertuples()}
#            price INR/kg,  total kg per month for the whole category, lot kg, shelf days
PROFILE = {"CLAY_KAOLIN": ((9, 38), 900_000, 1000, 720), "FELDSPAR_QUARTZ": ((4, 12), 650_000, 1000, 1080),
           "GLAZE_MINERAL": ((35, 260), 120_000, 500, 720), "FRIT": ((75, 135), 40_000, 500, 540),
           "STAIN": ((650, 2600), 3_500, 25, 540), "PROCESS_ADDITIVE": ((45, 380), 18_000, 100, 365),
           "BIOCIDE": ((280, 850), 900, 25, 270)}

PLANT = ("LOC_PLANT", "Jhagadia plant (assumed destination)", "PLANT", "Gujarat", "India", 21.70, 73.15)
PORTS = {"LOC_HAZIRA": ("Hazira port (assumed)", 21.11, 72.65), "LOC_NHAVA": ("Nhava Sheva port (assumed)", 18.95, 72.95)}
CITIES = [("Ahmedabad", "Gujarat", 23.02, 72.57), ("Vadodara", "Gujarat", 22.31, 73.18), ("Morbi", "Gujarat", 22.82, 70.83),
          ("Bhuj", "Gujarat", 23.25, 69.67), ("Udaipur", "Rajasthan", 24.58, 73.71), ("Beawar", "Rajasthan", 26.10, 74.32),
          ("Jaipur", "Rajasthan", 26.91, 75.79), ("Mumbai", "Maharashtra", 19.08, 72.88), ("Pune", "Maharashtra", 18.52, 73.86),
          ("Hyderabad", "Telangana", 17.39, 78.49), ("Visakhapatnam", "Andhra Pradesh", 17.69, 83.22)]
ABROAD = [("THAILAND", "Thailand", 13.75, 100.5), ("MALAYSIA", "Malaysia", 3.14, 101.69), ("UK ", "United Kingdom", 51.5, -0.12),
          ("CHINA", "China", 23.13, 113.26), ("FULLN", "China", 31.23, 121.47), ("LABORATORIOS", "Spain", 40.42, -3.70)]

def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 2 * 6371 * math.asin(math.sqrt(math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2))

SUP = {}
locations = [dict(zip(["location_id", "name", "type", "state", "country", "lat", "lon"], PLANT))]
for k, (nm, la, lo) in PORTS.items():
    locations.append(dict(location_id=k, name=nm, type="PORT", state="", country="India", lat=la, lon=lo))
for r in suppliers.itertuples():
    u = r.supplier_name.upper() + " "
    hit = next((a for a in ABROAD if a[0] in u), None)
    if hit:
        country, state, city, la, lo = hit[1], "", hit[1], hit[2], hit[3]
        port = "LOC_HAZIRA" if rng.random() < .6 else "LOC_NHAVA"
    else:
        c = ("Bikaner", "Rajasthan", 28.02, 73.31) if ("BIKANER" in u) else CITIES[rng.integers(len(CITIES))]
        city, state, la, lo = c; country, port = "India", None
        la += rng.normal(0, .08); lo += rng.normal(0, .08)
    loc = f"LOC_S{r.supplier_id}"
    road = km(*(PORTS[port][1:] if port else (la, lo)), PLANT[5], PLANT[6]) * 1.28
    lead = rng.integers(35, 60) if port else max(4, round(3 + road/350 + rng.integers(1, 7)))
    SUP[r.supplier_id] = dict(country=country, city=city, loc=loc, port=port, road_km=road, lead=int(lead),
                              rel=float(rng.beta(14, 2.2)), qual=float(rng.beta(60, 1.4)))
    locations.append(dict(location_id=loc, name=f"Site of supplier {r.supplier_id} (fictional)", type="SUPPLIER_SITE",
                          state=state, country=country, lat=la, lon=lo))
save(locations, "synthetic", "locations")
save([dict(supplier_id=s, country_assumed=v["country"], city_fictional=v["city"], location_id=v["loc"],
           sourcing_type="IMPORT" if v["port"] else "DOMESTIC", entry_port_id=v["port"] or "",
           nominal_lead_time_days=v["lead"]) for s, v in SUP.items()], "synthetic", "supplier_profile")

# ---------- 3. Products, production plan, BOM ----------
PRODUCTS = [("P01", "One-piece toilet", 14000, 38), ("P02", "Two-piece toilet bowl", 22000, 24), ("P03", "Toilet tank", 20000, 14),
            ("P04", "Wash basin", 30000, 12), ("P05", "Pedestal", 9000, 9), ("P06", "Urinal", 4000, 18)]
save([dict(product_id=p, product_family=n, fired_weight_kg=w) for p, n, _, w in PRODUCTS], "synthetic", "products")
months = pd.date_range(START, "2027-03-01", freq="MS")
season = {1:1.02,2:1.04,3:1.10,4:.95,5:.96,6:.93,7:.90,8:.94,9:1.02,10:1.08,11:.98,12:1.06}
plan, actual_idx = [], {}
for k, m in enumerate(months):
    idx = season[m.month] * (1 + .004*k) * rng.normal(1, .03)
    actual_idx[(m.year, m.month)] = idx
    for p, _, base, _w in PRODUCTS:
        plan.append(dict(month=m, product_id=p, planned_pieces=int(round(base*idx*rng.normal(1, .04), -1))))
save(plan, "synthetic", "production_plan")

share = {}
for c in PROFILE:
    ids = [m for m in materials.material_id if CAT[m] == c]
    w = rng.dirichlet(np.ones(len(ids))*0.9)
    share.update(dict(zip(ids, w)))
STD = {m: float(rng.uniform(*PROFILE[CAT[m]][0])) for m in materials.material_id}
monthly_base = {m: PROFILE[CAT[m]][1]*share[m] for m in materials.material_id}
intermittent = {m: CAT[m] == "STAIN" and rng.random() < .75 for m in materials.material_id}
base_pieces = sum(p[2] for p in PRODUCTS); base_kg = sum(p[2]*p[3] for p in PRODUCTS)
bom = [dict(product_id=p, material_id=m, kg_per_piece=monthly_base[m]*(w/base_kg)) for m in materials.material_id for p, _, _, w in PRODUCTS]
pd.DataFrame(bom).assign(data_source="SYNTHETIC").to_csv(ROOT/"data/synthetic/bill_of_materials.csv", index=False, float_format="%.6f")

# ---------- 4. Disruptions (planted) ----------
disr = []
sids = list(SUP)
def add(t, a, b, sup="", port="", mag=1.0, note=""):
    disr.append(dict(event_id=f"DIS{len(disr)+1:03d}", event_type=t, start_date=pd.Timestamp(a), end_date=pd.Timestamp(b),
                     supplier_id=sup, port_id=port, magnitude=mag, description=note))
for _ in range(16):
    s = sids[rng.integers(len(sids))]; a = day(rng.integers(90, N-60)); L = int(rng.integers(7, 30))
    add("SUPPLIER_OUTAGE", a, a+pd.Timedelta(days=L), s, mag=L, note="Supplier cannot dispatch")
for y in (2024, 2025, 2026):
    add("MONSOON_FLOODING", f"{y}-07-{int(rng.integers(5,20)):02d}", f"{y}-07-28", mag=1.5, note="Road transit slowed")
add("PORT_CONGESTION", "2025-10-01", "2025-10-25", port="LOC_HAZIRA", mag=8, note="Extra clearance days")
add("DEMAND_SURGE", "2026-09-01", "2026-10-31", mag=1.18, note="Consumption 18% above plan")
add("SUPPLIER_OUTAGE", "2026-12-10", "2027-01-05", 193269, mag=26, note="Active at as-of date (demo scenario)")
save(disr, "synthetic", "disruption_events")

# ---------- 5. Daily consumption ----------
surge = np.ones(N)
for e in disr:
    if e["event_type"] == "DEMAND_SURGE":
        surge[(DAYS >= e["start_date"]) & (DAYS <= e["end_date"])] = e["magnitude"]
prod_factor = np.array([actual_idx[(d.year, d.month)] * (0.25 if d.dayofweek == 6 else 1.125) for d in DAYS]) * surge
DEM = {}
for m in materials.material_id:
    daily = monthly_base[m]/30.4
    if intermittent[m]:
        p = rng.uniform(.04, .18)
        x = (rng.random(N) < p) * rng.gamma(4, daily/p/4, N) * prod_factor
    else:
        x = daily * prod_factor * rng.gamma(30, 1/30, N)
    DEM[m] = np.round(x, 2)

# ---------- 6. Commercial terms ----------
terms, TERM = [], {}
for r in pairs.itertuples():
    m, s = r.material_id, r.supplier_id; c = CAT[m]; v = SUP[s]; lot = PROFILE[c][2]
    k = n_src[m]; prior = [t for t in terms if t["material_id"] == m]
    alloc = 1.0 if k == 1 else (round(float(rng.uniform(.55, .75)), 2) if not prior else round(1-prior[0]["allocation_share"], 2))
    price = STD[m] * float(rng.normal(1, .07)) * (1.12 if v["port"] else 1)
    moq = max(lot, round(monthly_base[m]*alloc*.25/lot)*lot)
    cycle = 75 if v["port"] else 30
    order_cover = max(monthly_base[m]*alloc*cycle/30, moq)
    cap = math.ceil(max(monthly_base[m]*alloc*rng.uniform(1.5, 2.6), order_cover*1.6)/lot)*lot
    bulk = c in ("CLAY_KAOLIN", "FELDSPAR_QUARTZ", "GLAZE_MINERAL", "FRIT")
    inco = "CIF_PORT" if v["port"] else ("EXW" if bulk else "DAP")
    t = dict(material_id=m, supplier_id=s, unit_price_inr=round(price, 2), moq_kg=moq, lot_size_kg=lot,
             monthly_capacity_kg=cap, lead_time_days=v["lead"], incoterm=inco, allocation_share=alloc)
    terms.append(t); TERM[(m, s)] = t
save(terms, "synthetic", "supplier_material_terms")
price_hist = []
PRICE = {}
for (m, s), t in TERM.items():
    p = t["unit_price_inr"]*.93
    for q in pd.date_range(START, AS_OF, freq="QS"):
        p *= float(rng.normal(1.007, .018)); PRICE[(m, s, q.year, q.quarter)] = p
        price_hist.append(dict(material_id=m, supplier_id=s, effective_from=q, unit_price_inr=round(p, 2)))
save(price_hist, "synthetic", "supplier_price_history")

# ---------- 7. Vehicles, weather ----------
VT = [("10T", 10000, 5.2), ("16T", 16000, 4.3), ("21T", 21000, 3.8), ("32T", 32000, 2.9)]
veh = []
for i in range(48):
    t = VT[[0,1,2,2,3,3][i % 6]]
    veh.append(dict(vehicle_id=f"VEH{i+1:03d}", vehicle_type=t[0], capacity_kg=t[1], kmpl_loaded=t[2],
                    ownership="OWNED" if i < 12 else "CONTRACTED", home_location_id="LOC_PLANT", free_from=0))
save([{k: v for k, v in x.items() if k != "free_from"} for x in veh], "synthetic", "vehicles")
weather = []; TRAFFIC = np.zeros(N); RAIN = np.zeros(N)
for i, d in enumerate(DAYS):
    mon = d.month in (6, 7, 8, 9)
    RAIN[i] = rng.gamma(.8, 22) if mon and rng.random() < .65 else (rng.gamma(.5, 4) if rng.random() < .05 else 0)
    TRAFFIC[i] = np.clip(rng.normal(1.0 + .12*(d.month in (10, 11)) + .004*RAIN[i], .08), .8, 1.8)
    weather.append(dict(date=d, region="West India corridor", rainfall_mm=round(RAIN[i], 1), traffic_index=round(TRAFFIC[i], 3)))
save(weather, "synthetic", "weather_traffic_daily")

# ---------- 8. Daily simulation ----------
pos, lines, ships, grs, insp, trips, tripsh, inv_tx, cons, snaps, events = [], [], [], [], [], [], [], [], [], [], []
po_key = {}
stock, onorder, arrivals = {}, defaultdict(float), defaultdict(list)
capused = defaultdict(float)
POL = {}
for m in materials.material_id:
    d = monthly_base[m]/30.4
    lt = sum(SUP[s]["lead"]*TERM[(m, s)]["allocation_share"] for (mm, s) in TERM if mm == m)
    sd = DEM[m][:180].std()
    ss = 1.65*math.sqrt(lt*sd**2 + d**2*(.18*lt)**2)
    cyc = 75 if lt > 30 else 30
    POL[m] = (d*(lt+1)+ss, d*cyc, ss, lt)
    stock[m] = ss + d*min(cyc, 45)
    inv_tx.append(dict(txn_date=START, material_id=m, txn_type="OPENING", qty_kg=stock[m], balance_kg=stock[m], reference_id=""))

def outage_end(s, i):
    d = day(i)
    for e in disr:
        if e["event_type"] == "SUPPLIER_OUTAGE" and e["supplier_id"] == s and e["start_date"] <= d <= e["end_date"]:
            return (e["end_date"]-START).days + 1
    return i

pending = defaultdict(list)   # dispatch day -> shipments awaiting dispatch

def place_order(i, m, s, qty):
    t = TERM[(m, s)]; v = SUP[s]; d = day(i)
    mk = (m, s, d.year, d.month)
    qty = min(math.ceil(qty/t["lot_size_kg"])*t["lot_size_kg"], t["monthly_capacity_kg"]-capused[mk])
    if qty < t["moq_kg"]: return 0
    capused[mk] += qty
    key = (s, i)
    if key not in po_key:
        po_key[key] = f"PO{len(pos)+1:06d}"
        pos.append(dict(po_id=po_key[key], supplier_id=s, order_date=d, currency="INR"))
    lid = f"POL{len(lines)+1:06d}"
    price = PRICE[(m, s, d.year, d.quarter)]
    promised = i + v["lead"]
    lines.append(dict(po_line_id=lid, po_id=po_key[key], material_id=m, supplier_id=s, ordered_qty_kg=qty,
                      unit_price_inr=round(price, 2), promised_date=day(promised), status="OPEN"))
    road_days = max(1, math.ceil(v["road_km"]/350))
    ready = i + max(1, v["lead"]-road_days)
    slip = 0
    if rng.random() > v["rel"]: slip = 1 + int(rng.gamma(2, v["lead"]*.12+1))
    disp = outage_end(s, ready+slip)
    pending[disp].append(dict(line=len(lines)-1, m=m, s=s, qty=qty, promised=promised, road_days=road_days, inco=t["incoterm"]))
    onorder[m] += qty
    return qty

def dispatch(i):
    items = pending.pop(i, [])
    d = day(i); groups = defaultdict(list)
    for it in items:
        v = SUP[it["s"]]; sid = f"SHP{it['line']+1:06d}"; it["sid"] = sid
        port = v["port"]; origin = port or v["loc"]
        rain_pen = .012*RAIN[i]
        flood = 1.5 if any(e["event_type"]=="MONSOON_FLOODING" and e["start_date"]<=d<=e["end_date"] for e in disr) else 1.0
        transit = v["road_km"]/350 * TRAFFIC[i] * flood * (1+rain_pen*.15) * rng.lognormal(0, .12)
        if port:
            transit += rng.integers(1, 4)
            transit += sum(e["magnitude"] for e in disr if e["event_type"]=="PORT_CONGESTION" and e["port_id"]==port and e["start_date"]<=d<=e["end_date"])
        it["arr"] = i + max(1, math.ceil(transit)); it["origin"] = origin
        company = it["inco"] in ("EXW", "CIF_PORT") and it["qty"] >= 3000
        it["arranged"] = "COMPANY" if company else "SUPPLIER"
        if company: groups[origin].append(it)
    for origin, its in groups.items():
        v = SUP[its[0]["s"]]; dist = v["road_km"]
        queue = [[it, it["qty"]] for it in its]
        while queue:
            total = sum(q for _, q in queue)
            free = [x for x in veh if x["free_from"] <= i]
            if not free:
                for it, q in queue: it["unassigned"] = True
                break
            fit = [x for x in free if x["capacity_kg"] >= total]
            x = min(fit, key=lambda z: z["capacity_kg"]) if fit else max(free, key=lambda z: z["capacity_kg"])
            tid = f"TRP{len(trips)+1:06d}"; room = x["capacity_kg"]; load = 0
            while queue and room > 0:
                it, q = queue[0]; take = min(q, room); room -= take; load += take
                tripsh.append(dict(trip_id=tid, shipment_id=it["sid"], qty_kg=take))
                queue[0][1] -= take
                if queue[0][1] <= 0: queue.pop(0)
            back = load*0 if rng.random() > .2 else 1
            loaded = dist*float(rng.normal(1, .04)); empty = loaded*(0.35 if back else 1.0)
            days_round = max(1, math.ceil((loaded+empty)/350))
            x["free_from"] = i + days_round
            diesel = 89 + 6*i/N + rng.normal(0, .6)
            litres = loaded/x["kmpl_loaded"] + empty/(x["kmpl_loaded"]*1.3)
            fuel = litres*diesel; toll = 2.4*(loaded+empty); drv = 1400*days_round
            other = 6.5*(loaded+empty) if x["ownership"]=="OWNED" else 14*(loaded+empty)
            trips.append(dict(trip_id=tid, vehicle_id=x["vehicle_id"], origin_location_id=origin, destination_location_id="LOC_PLANT",
                              dispatch_date=d, return_date=day(i+days_round) if i+days_round <= N-1 else pd.NaT,
                              load_kg=load, capacity_kg=x["capacity_kg"], utilization_pct=100*load/x["capacity_kg"],
                              loaded_km=loaded, empty_km=empty, backhaul_flag=back, fuel_litres=litres,
                              fuel_cost_inr=fuel, toll_inr=toll, driver_cost_inr=drv, other_cost_inr=other,
                              total_cost_inr=fuel+toll+drv+other))
    for it in items:
        arr = it["arr"]; done = arr <= N-1
        arranged = "SPOT_MARKET" if it.get("unassigned") else it["arranged"]
        ships.append(dict(shipment_id=it["sid"], po_line_id=lines[it["line"]]["po_line_id"], origin_location_id=it["origin"],
                          destination_location_id="LOC_PLANT", transport_arranged_by=arranged, qty_kg=it["qty"],
                          dispatch_date=d, planned_arrival_date=day(it["promised"]),
                          actual_arrival_date=day(arr) if done else pd.NaT, status="DELIVERED" if done else "IN_TRANSIT"))
        events.append(dict(shipment_id=it["sid"], event_date=d, event_type="DISPATCHED"))
        if done:
            events.append(dict(shipment_id=it["sid"], event_date=day(arr), event_type="ARRIVED"))
            arrivals[arr].append(it)

for i in range(N):
    d = day(i)
    dispatch(i)
    for it in arrivals.pop(i, []):
        m, s, q = it["m"], it["s"], it["qty"]
        gid = f"GRN{len(grs)+1:06d}"
        bad = rng.random() > SUP[s]["qual"]
        rej = round(q*float(rng.uniform(.15, 1.0)), 2) if bad else 0
        grs.append(dict(grn_id=gid, shipment_id=it["sid"], po_line_id=lines[it["line"]]["po_line_id"], material_id=m,
                        receipt_date=d, received_qty_kg=q, accepted_qty_kg=q-rej))
        insp.append(dict(inspection_id=f"QC{len(insp)+1:06d}", grn_id=gid, result="REJECT_PARTIAL" if bad else "PASS",
                         rejected_qty_kg=rej, defect_type=str(rng.choice(["MOISTURE","PARTICLE_SIZE","CONTAMINATION","SHADE_VARIATION"])) if bad else ""))
        lines[it["line"]]["status"] = "RECEIVED"
        onorder[m] -= q; stock[m] += q-rej
        inv_tx.append(dict(txn_date=d, material_id=m, txn_type="RECEIPT", qty_kg=q-rej, balance_kg=stock[m], reference_id=gid))
    for m in materials.material_id:
        need = float(DEM[m][i])
        if need > 0:
            used = min(need, stock[m]); stock[m] -= used
            cons.append(dict(date=d, material_id=m, demand_qty_kg=need, issued_qty_kg=used, unmet_qty_kg=need-used))
            if used > 0:
                inv_tx.append(dict(txn_date=d, material_id=m, txn_type="ISSUE", qty_kg=-used, balance_kg=stock[m], reference_id=""))
        if i % 7 == 0 or i == N-1:
            pass
        rop, cyc, ss, lt = POL[m]
        position = stock[m] + onorder[m]
        if d.dayofweek == 0 and position <= rop + monthly_base[m]/30.4*7:
            gap = rop + cyc - position
            for (mm, s) in [k for k in TERM if k[0] == m]:
                place_order(i, m, s, max(gap*TERM[(mm, s)]["allocation_share"], TERM[(mm, s)]["moq_kg"]))
    if (d + pd.Timedelta(days=1)).day == 1 or i == N-1:
        for m in materials.material_id:
            snaps.append(dict(snapshot_date=d, material_id=m, on_hand_kg=stock[m], on_order_kg=onorder[m]))

save(pos, "synthetic", "purchase_orders"); ln = save(lines, "synthetic", "purchase_order_lines")
sh = save(ships, "synthetic", "shipments"); save(events, "synthetic", "delivery_events")
g = save(grs, "synthetic", "goods_receipts"); q = save(insp, "synthetic", "quality_inspections")
save(trips, "synthetic", "vehicle_trips"); save(tripsh, "synthetic", "trip_shipments")
save(inv_tx, "synthetic", "inventory_transactions"); save(cons, "synthetic", "material_consumption")
save(snaps, "synthetic", "inventory_monthly_snapshot")

save([dict(material_id=m, as_of_date=AS_OF, on_hand_kg=stock[m], reserved_kg=min(stock[m], monthly_base[m]/30.4*3),
           on_order_kg=onorder[m]) for m in materials.material_id], "synthetic", "inventory_current")
save([dict(material_id=r.material_id, category_inferred=CAT[r.material_id], base_uom="KG", std_cost_inr=round(STD[r.material_id], 2),
           shelf_life_days=PROFILE[CAT[r.material_id]][3], demand_pattern_designed="INTERMITTENT" if intermittent[r.material_id] else "REGULAR",
           service_level_target=.95) for r in materials.itertuples()], "synthetic", "material_attributes")

# routes
save([dict(route_id=f"RT_{v['port'] or v['loc']}_{s}", origin_location_id=v["port"] or v["loc"], destination_location_id="LOC_PLANT",
           supplier_id=s, est_road_km=round(v["road_km"], 1), est_drive_days=round(v["road_km"]/350, 2),
           distance_method="haversine_x1.28") for s, v in SUP.items()], "synthetic", "routes")

# ---------- 9. Supplier monthly performance (derived from transactions) ----------
j = g.merge(ln[["po_line_id", "supplier_id", "promised_date"]], on="po_line_id").merge(q[["grn_id", "rejected_qty_kg"]], on="grn_id")
j["month"] = j.receipt_date.dt.to_period("M").dt.to_timestamp()
j["on_time"] = (j.receipt_date <= j.promised_date).astype(int)
j["late_days"] = (j.receipt_date - j.promised_date).dt.days.clip(lower=0)
perf = j.groupby(["supplier_id", "month"]).agg(receipts=("grn_id", "count"), on_time_receipts=("on_time", "sum"),
        avg_late_days=("late_days", "mean"), received_qty_kg=("received_qty_kg", "sum"), rejected_qty_kg=("rejected_qty_kg", "sum")).reset_index()
save(perf, "synthetic", "supplier_performance_monthly")

# ---------- 10. Fictional alternative candidates (NOT KOHLER master) ----------
single = [m for m in materials.material_id if n_src[m] == 1]
single.sort(key=lambda m: -monthly_base[m]*STD[m])
ss_, sm = [], []
for k in range(20):
    ss_.append(dict(supplier_id=900001+k, supplier_name=f"SIM Candidate Supplier {k+1:02d}", entity_type="SIMULATED",
                    qualification_status="NOT_QUALIFIED"))
for n, m in enumerate(single[:40]):
    for k in rng.choice(20, 2, replace=False):
        sm.append(dict(material_id=m, supplier_id=900001+int(k), quoted_price_inr=round(STD[m]*float(rng.normal(1.04, .09)), 2),
                       lead_time_days=int(rng.integers(6, 45)), monthly_capacity_kg=round(monthly_base[m]*float(rng.uniform(.4, 1.5)), 0),
                       sample_quality_score=round(float(rng.uniform(65, 96)), 1), qualification_status="NOT_QUALIFIED"))
save(ss_, "simulation_entities", "sim_suppliers"); save(sm, "simulation_entities", "sim_material_suppliers")

# ---------- 11. Master data quality flags (from REAL data) ----------
flags = []
norm = lambda s: "".join(ch for ch in s.upper() if ch.isalnum())
for _, grp in materials.groupby(materials.material_description.map(norm)):
    if len(grp) > 1:
        flags.append(dict(flag_type="SAME_DESCRIPTION_DIFFERENT_ID", ids="|".join(map(str, grp.material_id)), values="|".join(grp.material_description)))
def manual(t, ids, col, df, key):
    vals = df.set_index(key).loc[ids, col]
    flags.append(dict(flag_type=t, ids="|".join(map(str, ids)), values="|".join(vals)))
manual("POSSIBLE_SAME_SUPPLIER", [173882, 242234], "supplier_name", suppliers, "supplier_id")
manual("POSSIBLE_SAME_SUPPLIER", [166277, 242306], "supplier_name", suppliers, "supplier_id")
manual("POSSIBLE_SAME_SUPPLIER", [233743, 169170], "supplier_name", suppliers, "supplier_id")
manual("POSSIBLE_SAME_MATERIAL", [1517259, 1625367], "material_description", materials, "material_id")
manual("POSSIBLE_TYPO", [1394673], "material_description", materials, "material_id")
manual("POSSIBLE_TYPO", [1354201], "material_description", materials, "material_id")
manual("POSSIBLE_TYPO", [1360904], "material_description", materials, "material_id")
save(flags, "master", "data_quality_flags", "REAL_MASTER")

gt = ROOT/"data/ground_truth"; gt.mkdir(parents=True, exist_ok=True)
pd.DataFrame([dict(supplier_id=s, latent_on_time_probability=v["rel"], latent_lot_pass_probability=v["qual"]) for s, v in SUP.items()]).to_csv(gt/"supplier_latent.csv", index=False)
(ROOT/"data/manifest.json").write_text(json.dumps(dict(seed=SEED, start=str(START.date()), as_of=str(AS_OF.date()),
    source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
    row_counts={str(p.relative_to(ROOT/"data")): len(pd.read_csv(p)) for p in sorted((ROOT/"data").rglob("*.csv"))}), indent=2))
