# Ripple, for judges

Where to look for each judging criterion. Everything below works in the
[live demo](https://ripple-supply-chain.streamlit.app) with no key and no install
(if Streamlit shows "Zzzz", click *Yes, get this app back up* and wait about 30 seconds).
The [2-minute video](https://youtu.be/o9d0Nr-Q50Q) shows the same path.

## The 5-minute path

1. Open the live demo and click **Port of Rotterdam closed for 3 days**.
2. **The ripple** tab: the closure spreads hop by hop: ships, customers in 11 countries, the
   companies they supply, then the way out through Hamburg.
3. **Graph vs plain RAG** tab: 29 late shipments through the graph, 1 with plain RAG, on the same
   data and the same question.
4. **Who to call** tab: 35 customers ranked, the action for each, a message ready to send, and
   the CSV.
5. **Under the hood**: the Cypher queries Relate ran, with their parameters, row counts and times.
6. Back on top, ask **the ransomware attack in Korea**: no port is named, and hybrid search finds
   the alert, then `MENTIONS` leads to Busan.
7. In the sidebar, open **Your own data** and click **Use the sample file**.

## Criterion by criterion

### Relate and connected context (30)

| What to look at | Where |
|---|---|
| 4 to 7 hops in one Cypher query, with path variables: port → route → vessel → shipment → customer → `SUPPLIES*1..3` | `ripple/queries.py`; **Under the hood** in the app |
| Every answer explained by the exact path behind it | **Impacted shipments** tab, pick a shipment |
| The same question, graph against plain RAG on the same records | **Graph vs plain RAG** tab; `ripple/plain_rag.py` |
| Hybrid retrieval: full-text and vector indexes fused in one `SEARCH` query | `ripple/retrieval.py`, `ripple/db.py` |
| Geography with `point()` values and `point.distance()` | ask "typhoon in the South China Sea" |
| Embedded, directory-mode store committed in the repo: nothing to start or load | `data/ripple.relate/`; README, "How Relate is used" |
| Agents writing to one graph: each plan is **one Relate transaction**, tested with 6 agent processes at once | `ripple/workspace.py`, `tests/test_workspace.py` |
| LLM-written Cypher refused unless `EXPLAIN` shows it read-only | `ripple/lookup.py` |
| Every query replayable in Relate's own CLI, and Relate's MCP server on the same store | **Under the hood**; README |

### Functionality and completeness (25)

| What to look at | Where |
|---|---|
| Disruptions by port, several ports, vessel, sea area, news incident; follow-ups ("and if it lasts a week?") | **Ask Ripple**; README, "Try these" |
| Diversion simulator: before and after, value protected | **Mitigation** tab |
| Plans written back to the graph, by the app or by agents over MCP, in one decision log | **Save this plan to the decision log**, in the Mitigation tab |
| Your own CSV becomes a Relate store, and new ports join with their position | **Your own data**; `ripple/byod.py` |
| Works with no LLM key; a refused key falls back to rules and says why | sidebar "Use LLM"; `tests/test_agent.py` |
| 208 tests; CI does a fresh install on Ubuntu, macOS and Windows, then starts the app | `.github/workflows/tests.yml` |

### Usefulness (20)

| What to look at | Where |
|---|---|
| For the supply chain planner or control tower on the day a port closes | README, top |
| Who to call first, what to propose, the message to send, the list as CSV | **Who to call** tab; `ripple/actions.py` |
| A risk radar on today's real news (GDACS, Google News), simulated on the graph | home page, **Live news** |
| Weak points: every port closed in turn, ranked by what depends on it | **Network weak points** |
| Why it matters: Baltimore shut 11 weeks, Suez trade halved in early 2024 | README, "Why it matters" |

### Documentation and reproducibility (15)

| What to look at | Where |
|---|---|
| 5 commands, Python 3.12+, no server, no key; or one click in GitHub Codespaces | README, "Setup" |
| LLM provider, model, and where to put your own key | README, "LLM key" |
| Troubleshooting table | README, "Troubleshooting" |
| The store is regenerated in CI and must match the committed one | `tests/test_store_up_to_date.py` |
| Retrieval measured on 33 questions with known answers | `python -m ripple.evaluate` |
| AI use disclosed | README, "AI tools used" |

### Creativity (10)

| What to look at | Where |
|---|---|
| The ripple animation, hop by hop, built from the graph's own paths | **The ripple** tab |
| An agent that both answers people and serves other agents: 13 MCP tools, including `save_plan` | `ripple/mcp_server.py`, `.mcp.json` |
| A fair baseline, not a strawman: plain RAG gets every record and the same hybrid search, and the vessel case shows where it does well | **Graph vs plain RAG** |

## Honest limits

Routes, vessels, shipments and customers are synthetic (no public source says whose cargo is on
which ship); ports, positions and news are real. The delay model is simple on purpose. See README,
"Limitations and next steps".
