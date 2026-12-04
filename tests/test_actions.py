"""Checks on the call list: who to call first, and what to tell them."""

import csv
import io

import pytest

from ripple import actions, agent, db, queries


@pytest.fixture(scope="module")
def rotterdam():
    conn = db.connect()
    try:
        return agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False)["results"][0]
    finally:
        conn.close()


def test_every_affected_customer_is_on_the_list_once(rotterdam):
    rows = actions.call_list(rotterdam)
    s = rotterdam["summary"]
    assert len(rows) == s["customers"] + s["downstream_customers"]
    assert len({r["customer_id"] for r in rows}) == len(rows)
    assert [r["rank"] for r in rows] == list(range(1, len(rows) + 1))


def test_direct_customers_beyond_tolerance_come_first(rotterdam):
    rows = actions.call_list(rotterdam)
    kinds = [(r["hit"] == "direct", r["beyond_tolerance"]) for r in rows]
    assert kinds == sorted(kinds, reverse=True)
    assert rows[0]["customer"] == "Tessera Retail"  # the critical shipment S0138


def test_the_diversion_shapes_the_advice_and_the_message(rotterdam):
    first = actions.call_list(rotterdam)[0]
    assert "Hamburg" in first["action"]
    text = actions.message(first, rotterdam["disruption"])
    assert "S0138" in text and "Hamburg" in text and "Rotterdam <-[CALLS_AT]-" in text


def test_customers_hit_through_suppliers_get_a_warning(rotterdam):
    indirect = [r for r in actions.call_list(rotterdam) if r["hit"] != "direct"]
    assert indirect and all(r["action"].startswith("Warn") for r in indirect)
    assert "your supplier" in actions.message(indirect[0], rotterdam["disruption"])


def test_the_csv_has_one_line_per_customer(rotterdam):
    rows = actions.call_list(rotterdam)
    lines = list(csv.DictReader(io.StringIO(actions.call_list_csv(rows, rotterdam["disruption"]))))
    assert len(lines) == len(rows) and lines[0]["customer"] == rows[0]["customer"]


def test_a_vessel_outage_works_without_a_diversion():
    conn = db.connect()
    try:
        imo = next(iter(conn.execute("MATCH (v:Vessel)<-[:ON_VESSEL]-(:Shipment) RETURN v.imo AS imo LIMIT 1")))["imo"]
        result = queries.vessel_outage(conn, imo, 4)
    finally:
        conn.close()
    rows = actions.call_list(result)
    assert rows and "outage" in actions.message(rows[0], result["disruption"])
