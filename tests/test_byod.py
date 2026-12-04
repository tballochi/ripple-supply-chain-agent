"""Bring your own data: a CSV of shipments becomes a Relate store that the
same impact queries run on."""

from datetime import date

import pytest

from ripple import byod


@pytest.fixture(autouse=True)
def own_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("RIPPLE_WORKSPACE", str(tmp_path / "workspace.relate"))


HEADER = ",".join(byod.COLUMNS)
SCHEDULE = "Shanghai 2027-01-04; Singapore 2027-01-11; Rotterdam 2027-01-27; Hamburg 2027-01-29"


def row(**changes):
    values = {"shipment": "PO-1", "customer": "Acme", "customer_country": "Germany", "customer_tier": "key",
              "tolerance_days": "1", "priority": "express", "value_usd": "100000", "product": "pumps",
              "vessel": "MV Test", "schedule": SCHEDULE, "origin": "Shanghai", "destination": "Hamburg",
              "supplies": "Beta Retail"} | changes
    return ",".join(f'"{values[c]}"' for c in byod.COLUMNS)


def test_the_sample_file_imports_and_rotterdam_hits_it():
    store = byod.build(byod.SAMPLE.read_text())
    info = byod.summary(store)
    assert info["counts"]["Shipment"] == len(byod.SAMPLE.read_text().strip().splitlines()) - 1
    rotterdam = next(p for p in info["ports"] if p["code"] == "NLRTM")
    result = byod.analyze(store, "NLRTM", 3, rotterdam["first_arrival"])
    assert result["summary"]["shipments"] > 0
    assert all(r["path"].startswith("Rotterdam") for r in result["impacted"])


def test_a_closure_follows_the_supplies_column():
    store = byod.build(HEADER + "\n" + row() + "\n")
    result = byod.analyze(store, "NLRTM", 3, date(2027, 1, 26))
    [late] = result["impacted"]
    assert late["shipment"] == "PO-1" and late["delay_days"] == 2 and late["sla_breached"]
    assert [d["customer"] for d in result["downstream"]] == ["Beta Retail"]


@pytest.mark.parametrize("bad, expected", [
    (row(destination="Atlantis"), "unknown port"),
    (row(origin="Hamburg", destination="Shanghai"), "origin before the destination"),
    (row(schedule="Shanghai 2027-01-04"), "at least two port calls"),
    (row(customer_tier="gold"), "customer_tier"),
    (row(value_usd="lots"), "must be numbers"),
])
def test_problems_are_reported_by_line(bad, expected):
    with pytest.raises(byod.ImportError_) as error:
        byod.parse(HEADER + "\n" + bad + "\n")
    assert any(expected in p and p.startswith("line 2") for p in error.value.problems)


def test_a_missing_column_is_named():
    with pytest.raises(byod.ImportError_) as error:
        byod.parse("shipment,customer\nPO-1,Acme\n")
    assert "vessel" in error.value.problems[0]


def test_a_port_outside_the_graph_joins_with_its_position():
    gdansk = "Hamburg 2027-01-03; Gdansk (54.40 18.67) 2027-01-06"
    text = "\n".join([HEADER, row(schedule=gdansk, origin="Hamburg", destination="Gdansk", supplies=""),
                      row(shipment="PO-2", customer="Baltic", vessel="MV Two",
                          schedule="Rotterdam 2027-01-02; Gdansk 2027-01-05", origin="Rotterdam",
                          destination="Gdansk", supplies="")])
    store = byod.build(text)
    assert "Gdansk" in {p["name"] for p in byod.summary(store)["ports"]}
    result = byod.analyze(store, "X-GDANSK", 3, date(2027, 1, 4))
    assert result["summary"]["shipments"] == 2
    assert {"Hamburg", "Rotterdam"} <= {a["name"] for a in result["alternatives"]}  # NEAR, within 1,500 km


def test_an_unknown_port_without_a_position_says_how_to_add_it():
    text = "\n".join([HEADER, row(schedule="Hamburg 2027-01-03; Gdansk 2027-01-06", origin="Hamburg",
                                  destination="Gdansk")])
    with pytest.raises(byod.ImportError_) as error:
        byod.parse(text)
    assert "give its position once" in error.value.problems[0]
