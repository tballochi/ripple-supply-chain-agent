<p align="center"><img src="assets/logo.gif" width="112" alt="Ripple logo: a green node, then three hops joined one by one, each smaller than the last"></p>

<h1 align="center">Ripple</h1>

<p align="center"><b>When a port closes, who is hurt three hops away?</b><br>
A supply chain disruption agent on a <a href="https://relatedb.ai">Relate</a> graph.</p>

<p align="center">
<a href="https://ripple-supply-chain.streamlit.app"><img src="https://static.streamlit.io/badges/streamlit_badge_black_white.svg" alt="Open the live demo in Streamlit" height="32"></a>
<a href="https://codespaces.new/tballochi/ripple-supply-chain-agent"><img src="https://github.com/codespaces/badge.svg" alt="Open in GitHub Codespaces" height="32"></a>
</p>

<p align="center"><b>Built for</b> the supply chain planner or control tower who, the day a port closes,
must know within the hour which customers to call, in what order, and what to propose.</p>

<p align="center">
<a href="https://github.com/tballochi/ripple-supply-chain-agent/actions/workflows/tests.yml"><img src="https://github.com/tballochi/ripple-supply-chain-agent/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
· <b>Live demo:</b> <a href="https://ripple-supply-chain.streamlit.app">ripple-supply-chain.streamlit.app</a> · <b>Video (2 min):</b> <a href="https://youtu.be/o9d0Nr-Q50Q">youtu.be/o9d0Nr-Q50Q</a> · Relate by Neo4j Hackathon
</p>

![Ripple demo: Rotterdam closed for 3 days](docs/demo.gif)

> **For judges, in 2 minutes:** open the [live demo](https://ripple-supply-chain.streamlit.app)
> (if Streamlit shows "Zzzz", click *Yes, get this app back up* and wait about 30 seconds), click
> **Port of Rotterdam closed for 3 days**, then the **Graph vs plain RAG** tab: 29 late shipments
> found through the graph, 1 by plain RAG on the same data. Then open **Under the hood** to see the
> Cypher queries Relate ran, and try **the ransomware attack in Korea** (no port named).
> **[JUDGES.md](JUDGES.md)** maps each judging criterion to what to look at and where.

## In 30 seconds

- **Ask in plain English**: "Port of Rotterdam closed for 3 days", "the ransomware attack in Korea",
  "typhoon in the South China Sea", then follow up: "and if it lasts a week?".
- **Ripple walks the graph**: port → routes → vessels due during the closure → cargo on board or not
  loaded yet → customers → the companies they supply, up to 3 supplier tiers. Every answer comes
  with **the exact path** that explains it.
- **It plays the ripple, hop by hop**: the closed port, the late cargo, the customers waiting for
  it in 11 countries, the companies they supply, then the way out (Hamburg), on an animated map.
- **Your own data**: upload one CSV of your shipments with each vessel's port calls; Ripple builds
  a Relate graph from it and the same Cypher tells you which of *your* customers a closure reaches.
- **It finds 29 delayed shipments where plain RAG finds 1**, on the same data and the same question.
- **It says who to call first**: every affected customer ranked (direct ones beyond tolerance first,
  then those hit through their suppliers), the action for each, a message ready to send built from
  the graph path, and the list as a CSV.
- **It acts**: a risk radar ranks today's news by exposure before you ask, a simulator finds the
  best diversion (Rotterdam → Hamburg protects $2.9M), and kept plans are written back to the graph.
- **Agents share one graph**: another agent (Claude, through the MCP server) can analyze, simulate
  and `save_plan`; its plan lands in the same decision log as the ones people keep in the app.
- **It runs anywhere**: 5 commands, no database server, no API key needed (an LLM is optional),
  and every capability is also an **MCP server** for other agents.
- **It reads the real news**: switch the radar to **Live news** and today's real events (GDACS
  hazards, Google News headlines on strikes, closures and cyber incidents) are matched to the ports
  of the graph and simulated on it. The ports and their positions are real (Wikidata, Natural
  Earth); vessels, shipments and customers are synthetic.

![Impact map: Rotterdam closed, the late shipments and the customers they reach](docs/impact-map.png)

## Why it matters

Ports do close, and the cost lands far from the port. The Port of Baltimore was shut for
[11 weeks](https://www.cbsnews.com/baltimore/news/main-channel-to-port-of-baltimore-fully-restored-11-weeks-after-key-bridge-collapse/)
after the Key Bridge collapse in 2024. Attacks in the Red Sea cut the trade going through the
Suez Canal by [50% in early 2024](https://www.imf.org/en/Blogs/Articles/2024/03/07/Red-Sea-Attacks-Disrupt-Global-Trade)
(IMF PortWatch). On such a day a planner has hours, not weeks, to find out which orders, which
customers and which of *their* customers are hit, and what to do first. That is what Ripple answers.

## Why a graph

"Port of Rotterdam closed for 3 days." The late shipments are not the ones whose documents mention
Rotterdam. They are the ones on **vessels** sailing **routes** that call at Rotterdam **during those
3 days**, still carrying cargo to Rotterdam **or a later port**. Then come the **customers** waiting
for that cargo, and the **companies they supply**. That is a 4 to 7 hop question.

Ripple answers each question both ways, in the **Graph vs plain RAG** tab. Plain RAG gets every
record (shipments, vessels, routes, customers, ports, news) as a text document and the same hybrid
word + meaning search, and retrieves the top 10:

| Question | | Delayed shipments | Affected customers | Customers via suppliers | Explained by a path |
|---|---|---:|---:|---:|---:|
| Port of Rotterdam closed for 3 days | **Ripple** | **29** | **26** | **9** | **29** |
| | plain RAG | 1 | 3 | 0 | 0 |
| The ransomware attack in Korea | **Ripple** | **13** | **12** | **9** | **13** |
| | plain RAG | 0 | 0 | 0 | 0 |
| Typhoon near Shanghai, terminals shut for 5 days | **Ripple** | **17** | **15** | **10** | **17** |
| | plain RAG | 1 | 1 | 0 | 0 |
| Storm in the North Sea for 2 days (5 ports) | **Ripple** | **34** | **29** | **7** | **34** |
| | plain RAG | 0 | 0 | 0 | 0 |
| MV Silver Spirit is out of service for 4 days | **Ripple** | **5** | **5** | **8** | **5** |
| | plain RAG | 5 | 5 | 0 | 0 |

The last row is the honest control: a vessel's shipments are one hop away, so plain RAG finds them
too. It still cannot reach the companies those customers supply, or explain why.
Reproduce it: `python -m ripple.plain_rag "Port of Rotterdam closed for 3 days"`.

![Graph vs plain RAG on the same data: 29 late shipments against 1](docs/graph-vs-rag.png)

**Retrieval is measured too.** `python -m ripple.evaluate` runs 33 questions with known answers:

| Set-up | Port or vessel named | Country, sea area, radius | News incident, no port named | Pasted headline | Off-topic (must find nothing) | **All** |
|---|---:|---:|---:|---:|---:|---:|
| names only | 5/5 | 5/5 | 3/12 | 0/5 | 6/6 | **58%** |
| + full-text index | 5/5 | 5/5 | 9/12 | 5/5 | 6/6 | **91%** |
| + vector index | 5/5 | 5/5 | 12/12 | 5/5 | 6/6 | **100%** |
| hybrid (Ripple) | 5/5 | 5/5 | 12/12 | 5/5 | 6/6 | **100%** |

The vector index finds incidents described without any port name; the full-text index keeps Ripple
above 90% when the embedding model is unavailable (checked in CI).

## Setup (5 commands)

**No install needed to try it:** the live demo runs at
**<https://ripple-supply-chain.streamlit.app>** (it may take a few seconds to wake up), or
[open it in GitHub Codespaces](https://codespaces.new/tballochi/ripple-supply-chain-agent): the
dev container installs everything and starts the app in a preview tab. To run it yourself:

```bash
git clone https://github.com/tballochi/ripple-supply-chain-agent.git && cd ripple-supply-chain-agent
python3 -m venv .venv && source .venv/bin/activate      # Python 3.12 or 3.13 (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
python -m ripple.embeddings --download                  # optional: ~70 MB model for search by meaning
streamlit run app.py
```

The Relate store is committed in `data/ripple.relate`: nothing to start or load.

**LLM key (optional, bring your own).** Every feature runs without a key, in a deterministic
rule-based mode; the LLM only reads free-form questions and writes the explanation from the graph
paths. To turn it on: `cp .env.example .env`, then set `GROQ_API_KEY` (provider Groq, model
`openai/gpt-oss-120b`, free tier at <https://console.groq.com/keys>) or `MISTRAL_API_KEY` (model
`mistral-small-latest`). Restart the app; the sidebar shows "Use LLM". If the key is refused or out of quota, Ripple says so
under the answer and falls back to the rule-based mode: nothing breaks.

**Tests:** `python -m pytest` (208 tests). CI runs this fresh install on **Ubuntu, macOS and
Windows**, Python 3.12 and 3.13, then starts the app and renders the Rotterdam question; it also
lints and checks that the committed store matches the generator.

**Troubleshooting**

| Symptom | Fix |
|---|---|
| `python3: command not found` or Python older than 3.12 | Install Python 3.12+ from python.org; on Windows use `py -3.12 -m venv .venv` |
| `storage locked: ... .cypherlite.writer` | Another Ripple process writes to the same workspace; it waits up to 15 s, then close the other app or set `RIPPLE_WORKSPACE` to another folder |
| `wrong or malformed lock role` (Windows) | The clone converted line endings; the repo's `.gitattributes` prevents it, so re-clone, or run `git config core.autocrlf false` and re-clone |
| Search by meaning is off ("full-text search only") | Run `python -m ripple.embeddings --download` once (about 70 MB); everything else works without it |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |
| The live demo shows "Zzzz" | Click *Yes, get this app back up* and wait about 30 seconds |
| The answer says "The LLM was not used" | The key in `.env` was refused or is over quota: check it, or turn off "Use LLM" in the sidebar |

## Try these

| Question | Shows |
|---|---|
| `Port of Rotterdam closed for 3 days` | 4-hop impact, on board vs not loaded yet, ripple through suppliers, best diversion |
| then `and if it lasts a week?`, `what about Antwerp instead?`, `and Hamburg too?` | follow-ups that reuse, replace or extend the scenario |
| `The ransomware attack in Korea` | no port named: hybrid search finds the news alert, `MENTIONS` leads to Busan |
| `Typhoon in the South China Sea`, `storm within 500 km of Singapore` | geography with Relate point values |
| `Hurricane in the Gulf of Mexico` | no port of the graph there: Ripple says so and names the closest |
| `MV Silver Spirit is out of service for 4 days` | a vessel outage |
| `Which customers buy sneakers?` (LLM mode) | a free question answered with checked, read-only Cypher |

Or open the app with no question: the **risk radar** lists today's alerts by exposure, each with an
**Analyze** button. Switch it to **Live news** for today's real events (needs internet; free
sources, no key): `python -m ripple.live` does the same in the terminal.

![Live radar: real headlines simulated on the graph](docs/live-radar.png)

## What it does

1. **Understands the question.** Port, vessel and country names; sea areas and radii with
   `point.distance()`; news incidents with hybrid retrieval (Relate's full-text and vector indexes,
   fused by reciprocal rank), then `(Alert)-[:MENTIONS]->(Port)`. Follow-ups reuse the last plan.
2. **Walks the graph.** One Cypher query goes `Port <- Route <- Vessel <- Shipment -> Customer`,
   computes each vessel's arrival from its voyage start and the route's port calls, and keeps the
   cargo still to be delivered there or later. A variable-length path `-[:SUPPLIES*1..3]->`
   follows the ripple. Several ports at once are combined, each shipment counted once.
3. **Ranks and explains.** Score = days late × priority × customer tier, doubled beyond the
   customer's tolerance. With an LLM (Groq free tier), the model picks one of two fixed queries and
   writes the explanation from the returned paths only; an invented shipment gets the text rejected.
   Without a key, a deterministic rule-based mode gives the same analysis.
4. **Acts.** The diversion simulator uses `NEAR` and shared routes (`CALLS_AT`) to compute
   before/after delays, breaches avoided and extra distance. The risk radar runs that analysis on
   every serious alert of the last 3 days, from the scenario's news or from today's real news
   (`ripple/live.py`: GDACS orange and red hazards within a radius of a port found with
   `point.distance()`, and headlines that name a port).
5. **Remembers.** Analyses become `(:Episode)-[:ABOUT]->(:Port)` and kept diversions become
   `(:Plan)-[:RESCUES]->(:Shipment)` in a writable copy of the graph, so the agent recalls earlier
   analyses and the decision log shows the customers each plan protects.

## Architecture

```mermaid
flowchart LR
    Q["Question<br/>(or a follow-up)"] --> R["Retrieval<br/>names, sea areas (point.distance)<br/>hybrid alert search (full-text + vector, RRF)"]
    R --> P{"Plan<br/>LLM, rules or follow-up"}
    P -->|port_closure / vessel_outage| G["Graph queries (Cypher)<br/>multi-hop impact + paths<br/>ripple via SUPPLIES*1..3"]
    P -->|free question| L["LLM-written Cypher<br/>checked with EXPLAIN, read-only"]
    G --> M["Mitigation<br/>best diversion via NEAR + CALLS_AT"]
    M --> E["Explanation<br/>LLM grounded on paths, or rules"]
    G --> B["Plain RAG baseline<br/>same data as text, top-k"]
    E --> UI["Streamlit UI<br/>radar · impact · graph · RAG · mitigation"]
    B --> UI
    L --> UI
    DB[("Relate store, read-only<br/>data/ripple.relate")] --- R
    DB --- G
    WS[("Workspace copy, writable<br/>Episodes + Plans")] --- UI
    DB --- MCP["MCP server<br/>13 tools"]
    WS --- MCP
    MCP --> A["Any MCP agent<br/>analyzes, simulates, save_plan"]
    CSV["Your shipments (CSV)"] --> IMP[("Imported Relate store<br/>same model, same queries")]
    IMP --- UI
```

## Graph model

423 nodes and 1,536 relationships, generated by `ripple/generate.py` with a fixed seed. The
workspace copy adds the agent's `Episode` and `Plan` nodes and the real news as `LiveAlert` nodes.
Port positions come from `data/ports.csv`, where each port is pinned to a Wikidata item or a
Natural Earth record (`python -m ripple.ports_source` rebuilds it).

```mermaid
flowchart LR
    Shipment["Shipment (200)"] -->|ON_VESSEL| Vessel["Vessel (40)"]
    Vessel -->|SAILS| Route["Route (14)"]
    Route -->|"CALLS_AT {seq, day} (75)"| Port["Port (30)<br/>location: point"]
    Port -->|"NEAR {km} (102)"| Port
    Shipment -->|ORIGIN / DESTINATION| Port
    Shipment -->|FOR| Customer["Customer (60)"]
    Customer -->|"SUPPLIES (72)"| Customer
    Shipment -->|"CONTAINS {qty} (397)"| Product["Product (25)"]
    Alert["Alert (54)<br/>embedding: vector"] -->|"MENTIONS (50)"| Port
    Episode["Episode (workspace)"] -.->|ABOUT| Port
    Plan["Plan (workspace)"] -.->|"DIVERTS_FROM / DIVERTS_TO"| Port
    Plan -.->|RESCUES| Shipment
    LiveAlert["LiveAlert (workspace)"] -.->|MENTIONS| Port
```

## How Relate is used

**Mode: directory store, embedded.** Relate runs as a Python library inside the app and the MCP
server, with no server. The graph is committed as a directory store, `data/ripple.relate/`, with
the readable JSON codec. Why: judges clone and run it with nothing to load, the graph can be read
and diffed in git, and CI regenerates it and checks it matches. The app opens it read-only; the
agent's memory and kept plans go to a writable copy (`.ripple/workspace.relate/`) that the app and
MCP agents share, and an imported CSV becomes its own store under `.ripple/imports/`.

Relate is visible in the app, not only behind it:

- **Under the hood**, on every answer: the Cypher queries Relate ran, with their parameters, row counts
  and times (Rotterdam: 3 queries, about 6 ms), and for each one a command that replays it with
  Relate's own CLI on the committed store. A test checks the CLI returns the same rows.
- **Network weak points**: every port closed in turn with the same multi-hop analysis (91 queries,
  about 70 ms for the whole network), plus one dependence query that counts the customers relying
  on each port through `-[:SUPPLIES*0..3]->`.
- **Inside the graph**: the data model, counts and indexes read live from Relate
  (`CALL db.schema.nodeTypeProperties()`, `SHOW INDEXES`), and a read-only Cypher console.

| ![Network weak points](docs/weak-points.png) | ![Inside the graph](docs/inside-graph.png) |
|---|---|
| ![Under the hood: the Cypher behind an answer](docs/under-the-hood.png) | ![Who to call: customers ranked, the action for each, a message ready to send](docs/who-to-call.png) |

| Relate feature | Where |
|---|---|
| Embedded store, directory layout with the readable JSON codec, opened read-only by the app | `ripple/db.py`, `data/ripple.relate` |
| A second, writable copy for memory and decisions, read while another session writes | `ripple/workspace.py` |
| Transactions (`autocommit = False`, `commit`, `rollback`) and the writer lock, so the app and MCP agents share one graph safely | `ripple/workspace.py`, `tests/test_workspace.py` |
| Multi-hop pattern with a path variable, `nodes(p)`, `relationships(p)`, `startNode()` to return the explanation | `ripple/queries.py` |
| Variable-length path `-[:SUPPLIES*1..3]->` with `length(p)` | `ripple/queries.py` |
| `CREATE VECTOR INDEX`, `CREATE FULLTEXT INDEX`, `SEARCH ... SCORE AS`, fused in `CALL () { ... UNION ALL ... }` | `ripple/db.py`, `ripple/retrieval.py` |
| Typed vectors `vector(r.vector, 384, FLOAT32)` | `ripple/generate.py` |
| Spatial values `point({latitude, longitude})`, `CREATE POINT INDEX`, `point.distance()` | `ripple/generate.py`, `ripple/retrieval.py` |
| Date arithmetic `v.voyage_start + duration({days: call.day})`, `duration.inDays()` | `ripple/queries.py` |
| `COLLECT { }` and `EXISTS { }` subqueries, `FOREACH`, `UNWIND $rows ... CREATE` | across `ripple/` |
| `EXPLAIN` to check LLM-written Cypher (syntax and read-only query type) before it runs | `ripple/lookup.py` |
| `CALL db.schema.nodeTypeProperties()` for the schema given to the LLM and to MCP agents | `ripple/lookup.py`, `ripple/mcp_server.py` |
| `SHOW INDEXES`, schema and pattern counts for the live data model page | `ripple/explore.py` |
| Zero-to-three hop `-[:SUPPLIES*0..3]->` inside `COLLECT { }` to measure each port's dependence | `ripple/resilience.py` |
| Relate's CLI to replay any query of an answer, parameters written as literals | `ripple/queries.py` |
| Uniqueness constraints on every key | `ripple/db.py` |

<details>
<summary><b>MCP server: 13 tools</b></summary>

Register it in any MCP client (a project-level `.mcp.json` is included):

```json
{ "mcpServers": { "ripple": { "command": ".venv/bin/python", "args": ["-m", "ripple.mcp_server"] } } }
```

`analyze_disruption`, `port_closure_impact`, `vessel_outage_impact`, `simulate_diversion`,
`compare_with_plain_rag`, `risk_radar`, `live_radar`, `recall_analyses`, `save_plan`, `list_plans`,
`search_alerts`, `get_schema`, `read_cypher`. Each impacted shipment comes with its `path`, so the
calling agent can explain its answer too.

`save_plan` lets an agent act, not only read: it keeps a diversion as a `Plan` node in the shared
workspace graph, marked `saved_by: "agent via MCP"` with the agent's one-line reason. The app's
decision log shows it next to the plans people keep there. The app and the MCP server are separate
processes writing to the same Relate store. Relate lets one writer in at a time (the others wait
for its lock), and each plan is written as **one Relate transaction** (`autocommit = False`, then
`commit()` or `rollback()`): the `Plan` node and all its `RESCUES` links land together, or not at
all if a port or shipment is missing. A test starts six agents in six processes saving plans at the
same moment and checks that all six are there, each with all its links
(`tests/test_workspace.py`).

Relate's own MCP server also serves the same store, read-only (`read_cypher` with a `statement`
argument, and `get_schema`; writes are refused). It needs the
[`relate` CLI](https://relatedb.ai/docs/get-started/install/):

```json
{ "mcpServers": { "relate": { "command": "relate",
  "args": ["serve", "--mcp", "stdio", "--database", "data/ripple.relate", "--read-only"] } } }
```
</details>

<details>
<summary><b>Explore the graph yourself with the Relate CLI</b></summary>

The committed store opens with Relate's CLI too (tested with v1.1.0, read-only, so it stays
unchanged):

```bash
relate --database data/ripple.relate --read-only --mode table \
  "MATCH (p:Port {name: 'Rotterdam'})<-[:CALLS_AT]-(r:Route)<-[:SAILS]-(v:Vessel)
   RETURN r.name AS route, count(v) AS vessels ORDER BY vessels DESC"
relate query --database data/ripple.relate --read-only     # interactive shell
```
</details>

<details>
<summary><b>Command line</b></summary>

```bash
python -m ripple.agent "Port of Rotterdam closed for 3 days"   # full answer (add --no-llm)
python -m ripple.radar                                         # today's alerts by exposure
python -m ripple.mitigation Rotterdam Hamburg 3                # one diversion, before/after
python -m ripple.plain_rag "The ransomware attack in Korea"    # graph vs plain RAG
python -m ripple.evaluate                                      # retrieval scores
python -m ripple.lookup "which customers buy sneakers?"        # free question (LLM key needed)
python -m ripple.generate                                      # rebuild the data
```
</details>

<details>
<summary><b>Project layout</b></summary>

```
ripple/generate.py     synthetic data + load into Relate
ripple/queries.py      multi-hop impact queries, paths, ranking, combined disruptions
ripple/retrieval.py    free text -> ports / vessels (names, geography, hybrid alert search)
ripple/agent.py        understand -> query -> explain, LLM or rules, follow-ups, memory
ripple/mitigation.py   diversion simulator
ripple/actions.py      who to call first, and a message per customer (call list, CSV)
ripple/radar.py        risk radar of today's alerts
ripple/live.py         real news (GDACS, Google News) matched to ports, stored as LiveAlerts
ripple/ports_source.py real port positions from Wikidata and Natural Earth -> data/ports.csv
ripple/workspace.py    writable copy of the graph: Episodes and Plans (saved in the app or by agents)
ripple/byod.py         your own shipments (CSV) -> a Relate store with the same model
ripple/lookup.py       free questions: LLM-written, checked, read-only Cypher
ripple/plain_rag.py    plain RAG baseline for the comparison
ripple/evaluate.py     retrieval scores on 33 questions
ripple/viz.py          static and interactive graph drawings
ripple/geo.py          map data: late shipments as arcs, customers by country, the radar on a globe
ripple/resilience.py   network weak points: every port closed in turn, dependence per port
ripple/explore.py      the data model read from Relate, read-only Cypher console
ripple/mcp_server.py   MCP tools
app.py                 Streamlit UI
tests/                 208 tests
```
</details>

## Limitations and next steps

- **Synthetic network, real ports and news.** Port positions come from open data and the live
  radar reads real events, but routes, vessels, shipments and customers are invented: no public
  source says whose cargo is on which ship. A company has that data: the **Your own data** page
  runs the same analysis on its shipments (one CSV; a port outside the graph's 30 is added with its position, e.g. `Gdansk (54.40 18.67)`). Real events are simulated on the network as it stands
  on its fixed "today", 1 December 2026, so every run gives the same answers to the same news.
- **Live news matching is simple.** A headline counts when it names a port of the graph (or a
  known alias such as Long Beach for Los Angeles) and a disruption word; "looms", "could" or
  "talks" make it a threat (medium, 1 day by default). Google News RSS is a free public feed with
  no service guarantee; when a source fails, the news fetched earlier is used.
- **A deliberately simple delay model.** A vessel waits until the port reopens; no berth queues or
  knock-on congestion. Diversions use fixed speeds (800 km/day at sea, 500 km/day by road or feeder,
  transfers up to 600 km). Several disruptions are combined with each shipment's largest delay.
- **Current voyages only.** A closure starting after early December finds fewer vessels scheduled.
- **The workspace is local.** Plans and memory live in `.ripple/` on the machine running the app
  (on a hosted demo, until it restarts).
- **Next:** live vessel positions (AIS), inventory buffers at customers, and plans that update the
  vessels' schedules.

## AI tools used

- **During development:** [Claude Code](https://claude.com/claude-code) (Anthropic) as a coding
  assistant, under my direction: I chose the problem, the graph model, the analyses and the
  architecture, and reviewed every change; Claude Code helped write and refactor code, tests and
  documentation, and scripted the screen capture of the demo video.
- **At runtime, optionally:** an LLM through the free tier of Groq (`openai/gpt-oss-120b`), or
  Mistral (`mistral-small-latest`), for planning, explanations and free questions.
- **Embeddings:** `BAAI/bge-small-en-v1.5`, run locally with fastembed.

## License

MIT, see [LICENSE](LICENSE).
