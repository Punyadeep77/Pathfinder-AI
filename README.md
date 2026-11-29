🧭 Pathfinder AI

Purpose: Introduce Pathfinder, its local quick start, and its verified status summary.

An evidence-driven career decision-intelligence platform.
Pathfinder takes a person's situation in plain language — skills, education or experience, interests, what they don't want, time available — and evaluates career directions against structured seed role data. Every result comes with evidence. Career discussion retrieves verified local evidence and can use a local Ollama endpoint; when unavailable, it uses a deterministic fallback. The LLM never makes a decision.
Status: terminal and Streamlit rule-based flows are implemented. The Streamlit presentation layer provides guest entry, conversational clarification, evidence-based recommendation cards, reachable-with-preparation paths, compact exploration, and evidence discussion. Seed-data ETL/SQLite, opt-in market ingestion, supportive salary ML, and local RAG/Ollama integration with fallback are implemented; scraping and live updates are not. See [Current State](docs/CURRENT_STATE.md) for verified details and environment-limited checks.
Why it exists
People choosing a career get conflicting advice ("learn DSA", "DSA doesn't matter", "AI is the future"). The problem is not missing information — it is missing personalized, evidence-based decision-making. Pathfinder asks:
Given this person's actual profile, constraints, preferences, timeline and market reality, which career directions make sense right now?
Core principles (frozen)
Discover before you learn — the user does not have to pick a target career first.
Evidence before recommendation — every verdict has traceable reasons and a data source.
What you don't want matters as much as what you want — a fundamental conflict excludes a role; it is not a small score penalty.
Reality over motivation — if the timeline or skills make a path unrealistic, Pathfinder says so and shows the closest realistic alternative.
The LLM explains; it does not decide.
Not a chatbot, not a career quiz, not a roadmap generator, not a skill-gap calculator.
How it works (target flow)
text
Natural-language input
      ↓
Input understanding  →  user type (student / fresher / working professional / career switcher)
      ↓
Extraction (skills, education, timeline, interests, positive & negative preferences)
      ↓
Missing-information check  →  ask ONLY what is genuinely missing
      ↓
Career Identity
      ↓
Market Reality  (role data and available evidence)
      ↓
Verdict Engine  (rule-based, explainable)
      ↓
Presentation
   ├─ Primary recommendations
   ├─ Excluded / low-priority paths (and why)
   └─ Explore More Options (clearly separate from the verdict)
      ↓
Optional local Ollama discussion (explains verified results only; deterministic fallback when unavailable)
Data pipeline (separate from decision logic):
text
Sources → Scraper → Raw data → Validate → Clean → Normalize (titles, skills)
       → Structured dataset → SQLite → Analytics / ML → Decision engines
Decision engines depend on normalized data, never on a specific source. Swapping seed data for scraped data must not change engine code.
Example situations
User	What Pathfinder should show
Graduate with Python/Pandas skills and two certifications	Current position, compatible roles across domains, required stacks, gaps, timeline, market evidence
2nd/3rd-year student who doesn't know the direction	Career directions discovered from interests, dislikes, skills, stage and time; why each fits
Working professional wanting a higher salary	Transferable skills, target roles, transition difficulty, gaps, realistic timeline
The current UI uses the detected user type to decide required clarification; user-type-specific dashboards are not implemented.
Update Market Data (proposed V2)
The local pipeline builds raw sources through validation, cleaning, normalization, staging, and curated promotion. It logs rejected market rows with reasons and keeps the last valid dataset if a staged build fails. No scraper, update action, or dataset versioning workflow exists yet.
Multi-domain
The schema and engines are domain-neutral. Technology is first because data is available; healthcare, law and other domains are added by adding data, not by changing engines.
Current Status

| Area | Status | Notes |
| --- | --- | --- |
| Natural-language input | Implemented+verified | Regex/CSV-vocabulary extraction, user-type detection, and targeted clarification; branch parsing and multiple timelines have confirmed gaps. |
| Career Identity, Reality, Verdict | Implemented+verified | Rule-based evidence and ranking; aliases normalize before proficiency-aware matching, related role families receive deterministic interest evidence, hard exclusions precede ranking, and Reachable With Preparation remains non-primary. |
| Negative preferences | Implemented+verified | Five structured negative preferences can exclude a conflicting role from primary recommendations. |
| Seed data | Implemented+verified | 29 roles (24 IT, 5 manufacturing/engineering) and 111 skills; market values are seed values. |
| ETL → SQLite | Implemented+verified | `python pipeline.py` regenerates and loads 29 roles and 111 skills. |
| Streamlit UI/dashboard | Implemented+verified | Guest demo entry, conversational clarification, deterministic analysis/results, primary recommendation evidence and compact exploration are covered by AppTest. Server binding remains environment-limited in this sandbox. |
| Optional empirical market ingestion | Implemented+verified | `python -m scripts.ingest_market_data` validates, maps, reports coverage/unmapped titles, and aggregates the supplied tech-job CSV; controlled demand scores are not overwritten. |
| Salary ML | Implemented+verified | Source-aware salary-range model with benchmarked error; unseen role families return no model evidence rather than an estimate. |
| Scraper and live updates | Not implemented | No live collection or automatic updates. |
| Grounded RAG and local Ollama | Implemented; endpoint environment-dependent | Retrieves local verified evidence and attempts a 30-second local Ollama call; deterministic fallback is used when Ollama is unavailable. |

Data provenance is limited: source URLs, licenses, raw source files, and supplied dates are unknown or unavailable in the repository. See [MARKET_DATA.md](docs/MARKET_DATA.md).
Known limitations (kept honest)
Extraction is deterministic and controlled-vocabulary based; uncommon wording or skills outside the taxonomy may require clarification.
Recommendations outside the current technology-heavy and small mechanical/manufacturing seed coverage remain weak.
Ranking weights are manually chosen and not yet validated against real data.
The supplied market-posting file maps only reviewed lexical title variants and is skewed toward data roles; its posting counts are evidence only, not demand-score replacements.
Salary ML covers only role families present in its training data; other roles intentionally show no model evidence.
Tech stack (V2 is local-first and costs ₹0)
Area	Choice
Language / data	Python, Pandas, NumPy
Storage	SQLite (SQLAlchemy only if it earns its place)
Collection	requests/BeautifulSoup, Scrapy or Playwright where a source needs it
Analytics / ML	scikit-learn, used for evaluated supportive salary-range estimates only
LLM	Optional local Ollama integration with deterministic evidence-discussion fallback
UI	Streamlit + Plotly
Quality	pytest, Git/GitHub
No paid APIs, no cloud services, no secrets required to run. Anything beyond this list needs a recorded decision in docs/DECISIONS.md.
Not in scope for V2 (this is V3): production infrastructure, continuous scraping, authentication, scale, commercial features.
Quick start

```bash
# From a clone of this repository
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Regenerates seed data and SQLite: run in a throwaway copy if preserving local data matters.
python pipeline.py
python main.py
streamlit run app.py --server.headless true
python -m pytest -q
```

The commands after installation completed in a throwaway copy using its copied environment. A fresh-venv `pip install -r requirements.txt` could not be verified here because DNS/network access could not resolve `altair==6.2.2`; Streamlit could not bind a port in this sandbox. No `.env.example` is present or required for current local use.
Repository layout
text
config/     constants, settings, logging
data/       seed/ raw/ processed/ database/   (generated data is git-ignored)
docs/       DECISIONS.md, ARCHITECTURE.md, CURRENT_STATE.md, PROJECT_CONTEXT.md
scripts/    dataset generators
src/
  context/    understanding: extraction, user type, constraints, clarification
  engines/    identity, reality, verdict   (pure rules, no I/O, no LLM)
  models/     dataclasses shared across layers
  services/   orchestration (the only layer the UI calls)
  presentation/ Streamlit theme, branding, renderers and pure verdict view models
  database/   connection, schema, loader, queries
  utils/      ETL, validation, preprocessing
tests/
Layering rule: UI → services → engines/context → models/database. Engines never import the LLM, the UI or the scraper.
Engineering guarantees
Explainable decisions: verdicts come from deterministic rules with visible evidence.
Validated data only: data failing validation is rejected, not silently fixed.
Fail safe: unavailable local Ollama falls back to deterministic, evidence-grounded discussion; staged dataset builds retain the last valid curated dataset on failure.
Reproducible (partial): direct dependencies are pinned and the test suite passes in the workspace; fresh-install verification was blocked by unavailable network access.
Private by default: user input stays on the local machine; raw user text is not written to logs.
Further roadmap
Improve input understanding and constraint coverage.
Add an Update Market Data action, dataset versioning, and source collection.
Add evaluated ML only where justified.
Improve optional local LLM explanation/discussion over verified evidence.
License / Author
Author: Punyadeep Kaushik. License: to be decided before the repository is made public.
