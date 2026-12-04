"""Checks on the writable workspace: memory and decisions."""

import pytest

from ripple import agent, db, mitigation, queries, workspace


@pytest.fixture
def ws(tmp_path, monkeypatch):
    monkeypatch.setenv("RIPPLE_WORKSPACE", str(tmp_path / "workspace.relate"))
    monkeypatch.setenv("RIPPLE_NO_EMBEDDINGS", "1")
    return tmp_path / "workspace.relate"


@pytest.fixture(scope="module")
def conn():
    connection = db.connect()
    yield connection
    connection.close()


def test_the_committed_store_is_never_written(ws, conn):
    before = (db.STORE_PATH / "graph.json").read_bytes()
    workspace.record_episode(agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False))
    assert (db.STORE_PATH / "graph.json").read_bytes() == before and ws.exists()


def test_episodes_are_recalled_by_port_newest_first(ws, conn):
    for days in (3, 7):
        workspace.record_episode(agent.answer(conn, f"Port of Rotterdam closed for {days} days", use_llm=False))
    workspace.record_episode(agent.answer(conn, "Typhoon near Shanghai", use_llm=False))
    rotterdam = workspace.recall(["NLRTM"], [])
    assert [r["days"] for r in rotterdam] == [7, 3] and rotterdam[0]["about"] == ["Rotterdam"]
    assert len(workspace.recall(["CNSHA"], [])) == 1


def test_a_plan_links_to_real_ports_and_shipments(ws, conn):
    out = agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False)
    sim = mitigation.simulate_diversion(conn, "NLRTM", "DEHAM", 3, out["results"][0])
    plan_id = workspace.save_plan(sim, out["question"])
    [plan] = workspace.list_plans()
    assert plan["id"] == plan_id and (plan["closed"], plan["fallback"]) == ("Rotterdam", "Hamburg")
    assert plan["shipments_rescued"] == sim["shipments_rescued"] and plan["customers_protected"]


def test_workspace_is_rebuilt_when_the_data_changes(ws, conn):
    workspace.record_episode(agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False))
    (ws.parent / (ws.name + ".base")).write_text("older data")
    assert workspace.recall(["NLRTM"], []) == []  # fresh copy, memory dropped


def test_agent_recalls_earlier_analyses_when_asked_to_remember(ws, conn):
    agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False, remember=True)
    out = agent.answer(conn, "Port of Rotterdam closed for 7 days", use_llm=False, remember=True)
    assert out["earlier"] and out["earlier"][0]["days"] == 3
    assert "Earlier analyses" in out["explanation"]


def _rotterdam_sim(conn, fallback="DEHAM"):
    out = agent.answer(conn, "Port of Rotterdam closed for 3 days", use_llm=False)
    return mitigation.simulate_diversion(conn, "NLRTM", fallback, 3, out["results"][0])


def test_a_plan_with_a_missing_shipment_is_rolled_back_whole(ws, conn):
    sim = _rotterdam_sim(conn)
    sim["shipments"] = sim["shipments"] + [{**sim["shipments"][0], "shipment": "S9999",
                                            "delay_before": 3, "delay_after": 0}]
    with pytest.raises(RuntimeError, match="not in the graph"):
        workspace.save_plan(sim, "broken plan")
    # the transaction was rolled back: no Plan node, not even without its links
    assert workspace.list_plans() == []
    assert workspace.read("MATCH (p:Plan) RETURN count(p) AS n")[0]["n"] == 0


def _save_in_another_process(args):
    import os
    where, saved_by = args
    os.environ["RIPPLE_WORKSPACE"] = where
    os.environ["RIPPLE_NO_EMBEDDINGS"] = "1"
    c = db.connect()
    try:
        result = queries.port_closure(c, "NLRTM", 3)
        sim = mitigation.simulate_diversion(c, "NLRTM", "DEHAM", 3, result)
    finally:
        c.close()
    return workspace.save_plan(sim, "Port of Rotterdam closed for 3 days", saved_by=saved_by)


def test_several_agents_saving_at_once_lose_nothing(ws, conn):
    """Six agents, each in its own process, save a plan at the same time into
    the same Relate store: every plan is there, each with all its links."""
    import multiprocessing as mp
    workspace.ensure()
    sim = _rotterdam_sim(conn)
    with mp.get_context("spawn").Pool(6) as pool:
        ids = pool.map(_save_in_another_process, [(str(ws), f"agent {i}") for i in range(6)])
    plans = {p["id"]: p for p in workspace.list_plans()}
    assert set(ids) == set(plans) and len(plans) == 6
    assert {p["saved_by"] for p in plans.values()} == {f"agent {i}" for i in range(6)}
    links = workspace.read("MATCH (p:Plan)-[r:RESCUES]->() RETURN p.id AS id, count(r) AS n")
    assert {row["n"] for row in links} == {sim["shipments_rescued"]} and len(links) == 6
