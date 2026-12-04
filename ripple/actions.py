"""What a planner does next: who to call first, and what to tell them.

The impact analysis lists shipments; a planner works by customer. This module
turns one analysis (queries.port_closure or vessel_outage, with the best
diversion when there is one) into:

- a call list: one row per affected customer, ranked by urgency, including the
  customers hit only through their suppliers (the SUPPLIES ripple);
- a short message to each of them, written from the graph paths, with no LLM,
  so every figure in it comes from Relate.
"""

import csv
import io
from datetime import date

TIER_WEIGHT = {"strategic": 3, "key": 2, "standard": 1}


def _day(value) -> str:
    return value.strftime("%d %b") if isinstance(value, date) else str(value)


def call_list(result: dict) -> list[dict]:
    """One row per customer, most urgent first. Direct customers are ranked by
    the score of their worst shipment (delay x priority x tier, doubled beyond
    tolerance); customers hit through a supplier come after them."""
    best = result.get("best_diversion") or {}
    after = {s["shipment"]: s for s in best.get("shipments", [])}
    fallback = (best.get("fallback") or {}).get("name")
    rows: dict[str, dict] = {}
    for s in result.get("impacted", []):
        row = rows.setdefault(s["customer_id"], {
            "customer_id": s["customer_id"], "customer": s["customer"], "tier": s["tier"], "hit": "direct",
            "shipments": [], "max_delay_days": 0, "beyond_tolerance": False, "value_usd": 0,
            "score": 0.0, "covered_by_diversion": [], "paths": [],
        })
        row["shipments"].append(s["shipment"])
        row["max_delay_days"] = max(row["max_delay_days"], s["delay_days"])
        row["beyond_tolerance"] |= bool(s["sla_breached"])
        row["value_usd"] += s["value_usd"]
        row["score"] = max(row["score"], s["score"])
        row["paths"].append(s["path"])
        row.setdefault("new_eta", s["new_eta"])
        row["new_eta"] = max(row["new_eta"], s["new_eta"])
        row.setdefault("sla_days", s["sla_days"])
        sim = after.get(s["shipment"])
        if sim and sim["delay_after"] < sim["delay_before"]:
            row["covered_by_diversion"].append((s["shipment"], sim["delay_after"]))
    for d in result.get("downstream", []):
        if d["customer_id"] in rows:
            continue
        rows[d["customer_id"]] = {
            "customer_id": d["customer_id"], "customer": d["customer"], "tier": d["tier"],
            "hit": f"through {d['via_customer']}",
            "shipments": [d["via_shipment"]], "max_delay_days": d["delay_days"], "beyond_tolerance": False,
            "value_usd": 0, "score": d["delay_days"] * TIER_WEIGHT.get(d["tier"], 1) / (1 + d["supplier_hops"]),
            "covered_by_diversion": [], "paths": [d["path"]], "via": d["via_customer"],
            "supplier_hops": d["supplier_hops"],
        }
    ranked = sorted(rows.values(), key=lambda r: (r["hit"] != "direct", -r["beyond_tolerance"],
                                                  -r["score"], -r["value_usd"], r["customer"]))
    for rank, row in enumerate(ranked, 1):
        row["rank"] = rank
        row["fallback"] = fallback
        row["action"] = _action(row, fallback)
    return ranked


def _action(row: dict, fallback: str | None) -> str:
    """The level (Call now, Inform, Warn) follows the ranking; the advice says
    whether the best diversion fixes it."""
    if row["hit"] != "direct":
        return f"Warn: {row['via']} will deliver late; check your stock of their goods."
    covered = row["covered_by_diversion"]
    fixed = covered and len(covered) == len(row["shipments"])
    if fixed and all(after == 0 for _, after in covered):
        fix = f"on time if the vessel diverts to {fallback}; confirm the new delivery."
    elif fixed:
        fix = f"diverting to {fallback} cuts the delay; agree the new date."
    elif row["beyond_tolerance"]:
        fix = "no diversion fixes it; agree a new date or an alternative."
    else:
        fix = "within what they tolerate; share the new date."
    return ("Call now: " if row["beyond_tolerance"] else "Inform: ") + fix


def message(row: dict, disruption: dict) -> str:
    """A short, factual note to one customer, built from the graph paths."""
    where = disruption.get("name", "the port")
    days = disruption.get("days")
    what = (f"the closure of the port of {where}" + (f" for {days} days" if days else "")
            if disruption.get("kind") == "port_closure" else f"the outage of {where}")
    if row["hit"] != "direct":
        return (f"Dear {row['customer']} team,\n\n"
                f"Because of {what}, a delivery to your supplier {row['via']} ({row['shipments'][0]}) "
                f"is {row['max_delay_days']} day(s) late. Their deliveries to you may slip as well. "
                f"We are following it and will update you.\n\n"
                f"Why we think so: {row['paths'][0]}\n")
    n, ids = len(row["shipments"]), ", ".join(row["shipments"])
    shipments = f"your shipment {ids}" if n == 1 else f"{n} of your shipments ({ids})"
    lines = [f"Dear {row['customer']} team,", "",
             f"Because of {what}, {shipments} would arrive up to {row['max_delay_days']} day(s) late, "
             f"by {_day(row['new_eta'])}."]
    if row["covered_by_diversion"]:
        covered = ", ".join(s for s, _ in row["covered_by_diversion"])
        on_time = all(a == 0 for _, a in row["covered_by_diversion"])
        lines.append(f"Our plan is to divert the vessel to {row['fallback']}, which would bring {covered} "
                     f"{'back on time' if on_time else 'closer to its date'}. We will confirm today.")
    elif row["beyond_tolerance"]:
        lines.append("We know this is beyond the delay you can absorb; let us agree a new date or an "
                     "alternative today.")
    lines += ["", "Route of the delay: " + row["paths"][0], ""]
    return "\n".join(lines)


def call_list_csv(rows: list[dict], disruption: dict) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["rank", "customer", "tier", "how hit", "action", "shipments", "max delay (days)",
                "new ETA", "beyond tolerance", "cargo value (USD)", "path", "message"])
    for r in rows:
        w.writerow([r["rank"], r["customer"], r["tier"], r["hit"], r["action"], " ".join(r["shipments"]),
                    r["max_delay_days"], _day(r.get("new_eta", "")), "yes" if r["beyond_tolerance"] else "no",
                    r["value_usd"], r["paths"][0], message(r, disruption)])
    return out.getvalue()
