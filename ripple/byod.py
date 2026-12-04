"""Bring your own data: run Ripple on your own shipments.

One CSV, one row per shipment that is not delivered yet:

  shipment         your reference, e.g. PO-4471
  customer         who is waiting for it
  customer_country used to place the customer on the map
  customer_tier    standard, key or strategic
  tolerance_days   how many days late the customer accepts
  priority         standard, express or critical
  value_usd        value of the cargo
  product          what is in it
  vessel           the vessel it sails on
  schedule         the vessel's port calls with dates, in order:
                   "Shanghai 2026-12-20; Singapore 2026-12-25; Rotterdam 2027-01-08"
  origin           port where it is loaded (one of the calls)
  destination      port where it is unloaded (a later call)
  supplies         optional: customers this customer supplies, separated by ";"

A port of the graph's 30 real ones is written by name or UN/LOCODE. Any other
port gets its position once, in a schedule: "Gdansk (54.40 18.67) 2027-01-05";
later mentions can use the name alone. It joins the graph with NEAR links to
every port within 1,500 km, as in the demo graph, so it can be a fallback too.
The file becomes a separate Relate store with the same model as the demo graph
(Port, Route, Vessel, Shipment, Customer, Product; CALLS_AT, SAILS, NEAR,
ON_VESSEL, ORIGIN, DESTINATION, FOR, CONTAINS, SUPPLIES), so the same Cypher
queries answer "what if this port closes?" on your data.

Try it:  python -m ripple.byod data/sample_shipments.csv Rotterdam 3
"""

import csv
import hashlib
import io
import re
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

from . import db, mitigation, queries, workspace
from .generate import NEAR_KM, haversine_km

COLUMNS = ["shipment", "customer", "customer_country", "customer_tier", "tolerance_days", "priority",
           "value_usd", "product", "vessel", "schedule", "origin", "destination", "supplies"]
REQUIRED = [c for c in COLUMNS if c != "supplies"]
COLUMN_HELP = {
    "shipment": "your reference, e.g. PO-4471",
    "customer": "who is waiting for it",
    "customer_country": "places the customer on the map",
    "customer_tier": "standard, key or strategic",
    "tolerance_days": "how many days late the customer accepts",
    "priority": "standard, express or critical",
    "value_usd": "value of the cargo",
    "product": "what is in it",
    "vessel": "the vessel it sails on",
    "schedule": "the vessel's port calls with dates, in order: Shanghai 2026-12-20; Singapore 2026-12-25; ... "
                "A port outside the graph's 30 gets its position once: Gdansk (54.40 18.67) 2027-01-05",
    "origin": "port where it is loaded (a call of the schedule)",
    "destination": "port where it is unloaded (a later call)",
    "supplies": "optional: companies this customer supplies, separated by ;",
}
TIERS = {"standard", "key", "strategic"}
PRIORITIES = {"standard", "express", "critical"}
SAMPLE = db.STORE_PATH.parent / "sample_shipments.csv"
MAX_ROWS = 5000

# Copied from the demo graph: the real ports and which ones are close enough
# to stand in for each other.
PORTS = """MATCH (p:Port) RETURN p.code AS code, p.name AS name, p.country AS country, p.region AS region,
                  p.lat AS lat, p.lon AS lon, p.position_source AS position_source"""
NEAR = "MATCH (a:Port)-[n:NEAR]->(b:Port) WHERE a.code < b.code RETURN a.code AS a, b.code AS b, n.km AS km"

LOAD = [
    ("ports", "UNWIND $rows AS r CREATE (:Port {code: r.code, name: r.name, country: r.country, "
              "region: r.region, lat: r.lat, lon: r.lon, position_source: r.position_source, "
              "location: point({latitude: r.lat, longitude: r.lon})})"),
    ("near", "UNWIND $rows AS r MATCH (a:Port {code: r.a}), (b:Port {code: r.b}) "
             "CREATE (a)-[:NEAR {km: r.km}]->(b), (b)-[:NEAR {km: r.km}]->(a)"),
    ("routes", "UNWIND $rows AS r CREATE (:Route {id: r.id, name: r.name, transit_days: r.transit_days})"),
    ("calls", "UNWIND $rows AS r MATCH (rt:Route {id: r.route}), (p:Port {code: r.port}) "
              "CREATE (rt)-[:CALLS_AT {seq: r.seq, day: r.day}]->(p)"),
    ("vessels", "UNWIND $rows AS r MATCH (rt:Route {id: r.route}) "
                "CREATE (:Vessel {imo: r.imo, name: r.name, voyage_start: r.voyage_start})-[:SAILS]->(rt)"),
    ("customers", "UNWIND $rows AS r CREATE (:Customer {id: r.id, name: r.name, kind: 'customer', "
                  "tier: r.tier, country: r.country, sla_days: r.sla_days})"),
    ("supplies", "UNWIND $rows AS r MATCH (a:Customer {id: r.a}), (b:Customer {id: r.b}) "
                 "CREATE (a)-[:SUPPLIES]->(b)"),
    ("products", "UNWIND $rows AS r CREATE (:Product {sku: r.sku, name: r.name, category: 'imported'})"),
    ("shipments", "UNWIND $rows AS r "
                  "MATCH (v:Vessel {imo: r.vessel}), (o:Port {code: r.origin}), "
                  "(d:Port {code: r.destination}), (c:Customer {id: r.customer}) "
                  "CREATE (s:Shipment {id: r.id, departure: r.departure, eta: r.eta, status: 'in_transit', "
                  "priority: r.priority, value_usd: r.value_usd}), "
                  "(s)-[:ON_VESSEL]->(v), (s)-[:ORIGIN]->(o), (s)-[:DESTINATION]->(d), (s)-[:FOR]->(c)"),
    ("contains", "UNWIND $rows AS r MATCH (s:Shipment {id: r.shipment}), (p:Product {sku: r.sku}) "
                 "CREATE (s)-[:CONTAINS {qty: 1}]->(p)"),
]


class ImportError_(ValueError):
    """The file cannot be imported; `problems` lists what to fix, by line."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems[:5]))
        self.problems = problems


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


def known_ports() -> list[dict]:
    conn = db.connect()
    try:
        return [dict(r) for r in conn.execute(PORTS)]
    finally:
        conn.close()


def parse(text: str) -> dict:
    """Check the CSV and turn it into rows for the store. Raises ImportError_."""
    ports = known_ports()
    by_key = {p["code"].lower(): p["code"] for p in ports} | {p["name"].lower(): p["code"] for p in ports}
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        raise ImportError_([f"Missing column(s): {', '.join(missing)}. Expected: {', '.join(COLUMNS)}."])
    problems, rows = [], list(reader)
    if not rows:
        raise ImportError_(["The file has no shipment rows."])
    if len(rows) > MAX_ROWS:
        raise ImportError_([f"{len(rows)} rows: at most {MAX_ROWS} per file."])

    new_ports: dict[str, dict] = {}

    def port(name: str, line: int, lat: str | None = None, lon: str | None = None) -> str | None:
        key = name.strip().lower()
        code = by_key.get(key)
        if lat is not None and code is None:
            la, lo = float(lat), float(lon)
            if not (-90 <= la <= 90 and -180 <= lo <= 180):
                problems.append(f"line {line}: position of '{name.strip()}' is outside the map")
                return None
            code = "X-" + slug(name)[:20].upper()
            new_ports[code] = {"code": code, "name": name.strip(), "country": "", "region": "your data",
                               "lat": la, "lon": lo, "position_source": "your file"}
            by_key[key] = code
        if code is None:
            problems.append(f"line {line}: unknown port '{name.strip()}': use one of the graph's ports "
                            f"({', '.join(sorted(p['name'] for p in ports))}), or give its position once in "
                            f"a schedule, e.g. '{name.strip()} (54.40 18.67) 2027-01-05'")
        return code

    schedules, customers, supplies, products, shipments, contains = {}, {}, [], {}, [], []
    for line, r in enumerate(rows, start=2):
        r = {k: (v or "").strip() for k, v in r.items() if k}
        if not all(r.get(c) for c in REQUIRED):
            problems.append(f"line {line}: empty value in {', '.join(c for c in REQUIRED if not r.get(c))}")
            continue
        calls = []
        for part in [p for p in r["schedule"].split(";") if p.strip()]:
            m = re.fullmatch(r"\s*(.+?)\s*(?:\(\s*(-?\d+(?:\.\d+)?)\s*[,\s]\s*(-?\d+(?:\.\d+)?)\s*\))?"
                             r"\s+(\d{4}-\d{2}-\d{2})\s*", part)
            if not m:
                problems.append(f"line {line}: schedule entry '{part.strip()}' should be 'Port YYYY-MM-DD'")
                continue
            try:
                when = date.fromisoformat(m[4])
            except ValueError:
                problems.append(f"line {line}: '{m[4]}' is not a valid date")
                continue
            calls.append((port(m[1], line, m[2], m[3]), when))
        if len(calls) < 2 or any(c is None for c, _ in calls):
            if len(calls) < 2:
                problems.append(f"line {line}: the schedule needs at least two port calls")
            continue
        if any(b[1] < a[1] for a, b in zip(calls, calls[1:], strict=False)):
            problems.append(f"line {line}: the schedule's dates must be in order")
            continue
        vessel = r["vessel"]
        if schedules.setdefault(vessel, calls) != calls:
            problems.append(f"line {line}: vessel '{vessel}' has a different schedule on an earlier line")
            continue
        stops = [c for c, _ in calls]
        origin, destination = port(r["origin"], line), port(r["destination"], line)
        if origin is None or destination is None:
            continue
        if origin not in stops or destination not in stops or stops.index(origin) >= stops.index(destination):
            problems.append(f"line {line}: origin and destination must be calls of the schedule, "
                            "the origin before the destination")
            continue
        tier, priority = r["customer_tier"].lower(), r["priority"].lower()
        if tier not in TIERS:
            problems.append(f"line {line}: customer_tier must be one of {', '.join(sorted(TIERS))}")
        if priority not in PRIORITIES:
            problems.append(f"line {line}: priority must be one of {', '.join(sorted(PRIORITIES))}")
        try:
            tolerance, value = int(r["tolerance_days"]), int(float(r["value_usd"]))
        except ValueError:
            problems.append(f"line {line}: tolerance_days and value_usd must be numbers")
            continue
        cid = "C-" + slug(r["customer"])
        customers[cid] = {"id": cid, "name": r["customer"], "tier": tier, "country": r["customer_country"],
                          "sla_days": tolerance}
        for buyer in [b.strip() for b in r.get("supplies", "").split(";") if b.strip()]:
            supplies.append((cid, buyer))
        sku = "P-" + slug(r["product"])
        products[sku] = {"sku": sku, "name": r["product"]}
        when = dict(calls)
        sid = r["shipment"]
        if any(s["id"] == sid for s in shipments):
            problems.append(f"line {line}: shipment '{sid}' appears twice")
            continue
        shipments.append({"id": sid, "vessel": "V-" + slug(vessel), "origin": origin, "destination": destination,
                          "customer": cid, "departure": when[origin], "eta": when[destination],
                          "priority": priority, "value_usd": value})
        contains.append({"shipment": sid, "sku": sku})
    if problems:
        raise ImportError_(problems)

    # Companies named only in `supplies` still get a node, with neutral defaults.
    name_to_id = {c["name"].lower(): c["id"] for c in customers.values()}
    edges = []
    for a, buyer in supplies:
        b = name_to_id.get(buyer.lower())
        if b is None:
            b = "C-" + slug(buyer)
            customers[b] = {"id": b, "name": buyer, "tier": "standard", "country": "", "sla_days": 0}
            name_to_id[buyer.lower()] = b
        if a != b:
            edges.append({"a": a, "b": b})

    names = {p["code"]: p["name"] for p in ports} | {c: p["name"] for c, p in new_ports.items()}
    routes, calls_rows, vessels = [], [], []
    for vessel, calls in schedules.items():
        start = calls[0][1]
        rid = "R-" + slug(vessel)
        routes.append({"id": rid, "name": f"{names[calls[0][0]]} - {names[calls[-1][0]]}",
                       "transit_days": (calls[-1][1] - start).days})
        calls_rows += [{"route": rid, "port": p, "seq": i, "day": (d - start).days}
                       for i, (p, d) in enumerate(calls)]
        vessels.append({"imo": "V-" + slug(vessel), "name": vessel, "route": rid, "voyage_start": start})
    used = {c["port"] for c in calls_rows}
    return {"routes": routes, "calls": calls_rows, "vessels": vessels, "customers": list(customers.values()),
            "supplies": [dict(t) for t in {tuple(e.items()) for e in edges}], "products": list(products.values()),
            "shipments": shipments, "contains": contains, "new_ports": list(new_ports.values()),
            "ports_used": sorted(used), "first_day": min(d for c in schedules.values() for _, d in c),
            "last_day": max(d for c in schedules.values() for _, d in c)}


def build(text: str) -> Path:
    """Parse the CSV and write it as a Relate store (reused if the same file
    was imported before). Returns the store's path."""
    where = workspace.path().parent / "imports" / (hashlib.sha256(text.encode()).hexdigest()[:16] + ".relate")
    if where.exists():
        return where
    data = parse(text)
    conn = db.connect()
    try:
        data["ports"] = [dict(r) for r in conn.execute(PORTS)]
        data["near"] = [dict(r) for r in conn.execute(NEAR)]
    finally:
        conn.close()
    # Ports from the file: NEAR every port within reach, as in the demo graph.
    for i, new in enumerate(data["new_ports"]):
        for other in data["ports"] + data["new_ports"][:i]:
            km = haversine_km(new["lat"], new["lon"], other["lat"], other["lon"])
            if km <= NEAR_KM:
                data["near"].append({"a": new["code"], "b": other["code"], "km": round(km)})
    data["ports"] += data["new_ports"]
    tmp = where.with_suffix(".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    conn = db.connect(read_only=False, path=tmp)
    try:
        db.create_schema(conn)
        for key, cypher in LOAD:
            conn.execute(cypher, {"rows": data[key]})
    finally:
        conn.close()
    tmp.rename(where)
    return where


def summary(store: Path) -> dict:
    """Counts and the ports the data calls at, with the first vessel arrival at each."""
    conn = db.connect(path=store)
    try:
        counts = {r["label"]: r["n"] for r in conn.execute(
            "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n")}
        ports = [dict(r) for r in conn.execute("""
            MATCH (p:Port)<-[c:CALLS_AT]-(:Route)<-[:SAILS]-(v:Vessel)
            WITH p, min(v.voyage_start + duration({days: c.day})) AS first_arrival, count(*) AS calls
            RETURN p.code AS code, p.name AS name, first_arrival, calls ORDER BY calls DESC, name""")]
    finally:
        conn.close()
    return {"counts": counts, "ports": ports}


def analyze(store: Path, code: str, days: int, start: date) -> dict:
    """The same impact analysis as the demo graph's, on the imported store."""
    conn = db.connect(path=store)
    try:
        result = queries.port_closure(conn, code, days, start)
        if result["impacted"]:
            result["best_diversion"] = mitigation.best_diversion(conn, result)
    finally:
        conn.close()
    return result


if __name__ == "__main__":
    csv_path, port, days = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3
    store = build(Path(csv_path).read_text())
    code = next(p["code"] for p in known_ports() if port.lower() in (p["name"].lower(), p["code"].lower()))
    first = next(p["first_arrival"] for p in summary(store)["ports"] if p["code"] == code)
    queries.print_report(analyze(store, code, days, first - timedelta(days=0)))
