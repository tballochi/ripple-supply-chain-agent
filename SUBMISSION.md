# Submission kit

## 1. Devpost description (draft, under 400 words)

### Inspiration
When a port closes, the cost lands far away: Baltimore was shut for 11 weeks in 2024, and Red Sea
attacks halved Suez trade in early 2024. The planner's question is not "what do the news say about
Rotterdam?" but "whose goods are on which ship, and who is waiting for them?". The answer is three
to seven hops from the event: a graph question, and the test of connected context.

### What it does
Ripple is an agent that follows a disruption through a Relate graph, hop by hop. Ask in plain
English ("Port of Rotterdam closed for 3 days", "the ransomware attack in Korea"): it walks ports,
routes, vessels, shipments, customers and the companies they supply, plays the ripple on an animated
map, ranks every late shipment with the exact path behind it, finds the best diversion, and says
who to call first, with a message ready to send to each customer. On the
same data, plain RAG finds 1 late shipment where the graph finds 29. Upload your own shipments as a
CSV and the same Cypher runs on your customers. Other agents use it too: over MCP, Claude analyzes,
simulates and saves a plan, which appears in the app's decision log next to the people's plans.
A risk radar reads today's real news; a weak-points page closes every port in turn.

### How we built it
Python and the embedded Relate engine: multi-hop Cypher with path variables, variable-length
SUPPLIES chains, date arithmetic, point distances, COLLECT subqueries, full-text and vector indexes
fused in one SEARCH query, and a shared writable store that the app and MCP agents both write to, each plan in one Relate
transaction (tested with six agents saving at once).
Every answer lists the queries Relate ran, replayable in Relate's CLI. Optional LLM (Groq) with a
deterministic fallback, Streamlit, an MCP server with 13 tools. Claude Code helped as a coding
assistant.

### Challenges we ran into
Making the comparison with plain RAG fair rather than a strawman: the baseline gets every record
as a document and the same hybrid search, and the vessel-outage case shows where it does well.

### Accomplishments that we're proud of
Every answer is explained by a path. Retrieval is measured on 33 questions (100% hybrid). 208 tests
run in CI on Linux, macOS and Windows, including one that regenerates the store and checks it matches the committed one.

### What we learned
Retrieval finds the starting point; relationships find the consequences.

### What's next for Ripple
Live vessel positions (AIS), inventory buffers at customers, and plans that update vessel schedules.

## 2. Demo video script (2 minutes)

**One message, said three times:** a port closes; the graph finds 29 late shipments, plain RAG on
the same data finds 1. Everything else in the video supports that sentence.

Before recording: open <https://ripple-supply-chain.streamlit.app> (or `streamlit run app.py`) a
few minutes early so it is awake, zoom the browser to 110 %, close other tabs, collapse nothing.
In LLM mode leave about 20 seconds between questions (Groq's free tier allows 8,000 tokens a
minute); in rule-based mode everything is instant.

| Time | On screen | Say |
|---|---|---|
| 0:00 to 0:10 | Home page, the title | "Baltimore's port closed for eleven weeks. The planner's question: who is hit, three hops later? Not in any document: in the relationships." |
| 0:10 to 0:24 | Click **Port of Rotterdam closed for 3 days**. The verdict card. | "Ripple walks a Relate graph: 29 shipments late, 26 customers, $5.8 million of cargo later than they tolerate. Plain RAG on the same data finds one." |
| 0:24 to 0:36 | **Graph vs plain RAG** tab | "Same data, same search: plain RAG finds 1 of 29, and none of the 9 customers hit through suppliers. Retrieval finds the start; relationships, the consequences." |
| 0:36 to 0:50 | **Impact** tab, **The ripple** plays | "Here is the ripple, hop by hop: the vessels due there, their cargo, customers in eleven countries, then the companies they supply. And the way out: Hamburg." |
| 0:50 to 0:58 | Open **Under the hood** | "No number comes from the LLM: three Cypher queries on Relate, a few milliseconds, replayable with Relate's CLI." |
| 0:58 to 1:10 | Type **the ransomware attack in Korea** | "No port in the question: hybrid search finds the alert, the alert mentions Busan, the graph does the rest. Thirteen late. Plain RAG: none." |
| 1:10 to 1:22 | Sidebar: **Your own data**, **Use the sample file** | "It's not just a demo graph: upload your own shipments as one CSV, and the same Cypher tells you which of your customers are hit." |
| 1:22 to 1:40 | Claude Code, over MCP: who to call first, simulate the diversion, **save_plan** | "It's also an agent for other agents. Over MCP, Claude asks Ripple who to call first, Tessera Retail, compares five diversions, and saves the Hamburg plan to the graph." |
| 1:40 to 1:50 | Back in the app, home, **Decision log**: the plan "saved by agent, via MCP" | "Back in the app, Claude's plan is already in the decision log: two agents, one Relate graph." |
| 1:50 to 2:00 | Sidebar: **Network weak points** | "And before anything happens, it closes every port in turn: Rotterdam is the weakest link. Ripple, on Relate. Thanks." |

## 3. Checklist: what you do yourself

GitHub
- [ ] Check the **tests** badge is green on the README.
- [x] Add the repo topics `relate` and `relate-neo4j-hackathon` (repo page → About → gear icon).
- [x] Add a one-line repo description and the live demo URL in About.
- [ ] Keep the repo public until judging ends.

Live demo
- [x] Deploy following [DEPLOY.md](DEPLOY.md): <https://ripple-supply-chain.streamlit.app>
- [x] Replace the "Live demo: coming soon" line in the README with the URL, commit and push.
- [x] Keep it awake: `.github/workflows/keep-awake.yml` visits it every 6 hours.
- [ ] Still open it yourself each morning from December 12 to 16.

Video
- [x] Screen capture recorded to the script (scripted with Playwright, the MCP clip with vhs).
- [ ] Record the voice and camera over it, edit in CapCut, under 2 minutes.
- [ ] Upload to YouTube as Public or Unlisted, check it plays logged out.

Devpost form
- [ ] Paste the description above (Inspiration ... What's next).
- [ ] Repo URL, video URL, live demo URL.
- [ ] Built with: `relate`, `python`, `cypher`, `streamlit`, `mcp`, `fastembed`, `groq`.
- [ ] Upload `docs/demo.gif` and the screenshots in `docs/` to the gallery.
- [ ] Confirm the "AI tools used" section is in the README (it is).
- [ ] Submit before **December 11, 2026, 6:00 PM PST**, then re-open the page to check it is
      saved.
