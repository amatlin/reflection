# Reflection's agents

Reflection is becoming a **simulator**: AI visitors use the site, AI analysts study
what they did, and over time the site changes to teach better. This folder holds
the agents. It starts with one: a user agent that visits the site in a real browser.

The plan for this first step is `specs/first-test.md`; the principles and hard
limits for all agent work are in `specs/reflection-agents.md`.

## Run a visit

One-time setup, in the `reflection` conda env:

```bash
python -m pip install -r requirements-agents.txt
python -m playwright install chromium
cp .env.agents.example .env.agents   # then fill in the sandbox Supabase project
```

Each time, in two terminals:

```bash
# 1. The site, in sandbox mode, on port 8001
REFLECTION_ENV_FILE=.env.agents python -m uvicorn app.main:app --port 8001

# 2. One visitor. --headed opens the browser so you can watch it.
export REFLECTION_AGENT_API_KEY=...        # the agents' own Claude key
python -m agents.run --persona curious_student --headed
```

Each visit writes a folder `agents/runs/<run_id>/` with:
- `transcript.jsonl`: every model call (with its cost), every tool call and result, every blocked request;
- `summary.json`: how the visit ended, the agent's own summary, tokens and dollars;
- `final.png`: the last screen it saw.

`agents/runs/ledger.csv` keeps one line per visit, and `run.py` refuses to start a
visit that could take total spend past the $10 cap.

## Run the data analyst

The analyst studies the visits from data, the way a product analyst would: it
queries a warehouse with SQL and writes findings, each backed by the query that
supports it.

```
# 1. Build the simulated warehouse (a local DuckDB file) from the sandbox
#    Supabase events and the visit folders in agents/runs/.
python -m agents.warehouse

# 2. Run the analyst. Same key, ledger and $10 cap as the visitors.
python -m agents.analyze
```

`agents/warehouse.duckdb` has three tables: `raw_events` (what the site
recorded, tagged with `agent_run_id`), `agent_steps` (each tool call a visitor
made, with its thought) and `visits` (one row per visit). It is rebuilt from
scratch each time and not committed. The analyst opens it read-only, with no
access to files or the network, and runs one SELECT at a time.

Each analysis writes `agents/analyses/<id>/`: `transcript.jsonl`,
`findings.jsonl` (one row per finding: claim, evidence query and result, visits,
ladder rung, evals, confidence), `report.md` and `summary.json`. Its
instructions are `agents/roles/data_analyst.md`.

## How it works

An agent is three things: a model, tools, and a loop.

| File | What it is |
| --- | --- |
| `loop.py` | The loop, by hand. Send the conversation and the tools to Claude; run the tools it asks for; send the results back; repeat until it calls `finish` or hits a limit (steps or dollars). |
| `tools.py` | The tools the model can use: `look`, `click`, `type_text`, `scroll`, `go_back`, `wait`, `finish`. Each action carries a one-sentence `thought`, so the transcript records *why* the visitor did things and where they were confused. |
| `browser.py` | The hands and eyes: Playwright driving Chromium. `look` numbers every visible clickable element so the model can say "click 7", and returns the text a person could see on screen. |
| `costs.py` | Dollars per call, from the token counts the API returns. |
| `personas/` | Who the visitor is, in plain words. One file per persona. |
| `run.py` | The command line. |

Choices worth knowing about:

- **Rules live in code, not just the prompt.** The prompt asks the agent never to
  shop; `browser.py` also refuses any click inside the shop, and the sandbox app has
  no checkout at all. A prompt is a request; code is a rule.
- **Errors go back to the model.** If a click misses or times out, the model gets the
  error as the tool's result and can try something else, like a person would.
- **The model only sees what a person sees.** It reads the visible text and the
  clickable things, not the page's code.
- **Haiku by default** (`claude-haiku-5-5`), the cheapest model, with `--model` to
  compare others. The conversation is prompt-cached, so each step pays full price
  only for what is new.

## Containment: the sandbox

Agents must never write to production data. In sandbox mode (`SANDBOX=true`):

- **PostHog:** the page gets a placeholder key and the agent's browser blocks
  PostHog's servers, so no agent event reaches PostHog. PostHog's script still
  loads, because it is what hands each event to the site's backend.
- **Supabase:** a second project, so the agent's events and thoughts go there and
  show up in the sandbox site's live stream.
- **BigQuery:** the site only reads from it, so the sandbox reads production.
- **The shop:** not mounted.
- **A start-up check** (`app/sandbox.py`) refuses to start if the Supabase project is
  production's or a Stripe key is set.

The browser itself only talks to the site, its web fonts and PostHog's script host. Every other
request is blocked and listed in the transcript.

## Agent tagging

The agent's browser sets `window.__reflectionAgent = {persona, run_id}` before any
page script runs. The page then registers `is_agent`, `agent_persona` and
`agent_run_id` with PostHog, so every event the agent causes carries them, and holds
back the first pageview until they are set. Human visits are unchanged. dbt
extracts the three into columns of `stg_events` and `fct_events`, for when agents
visit somewhere their events reach the warehouse.

## Tests

No model calls and no real data: the tests start the site in sandbox mode with a
made-up Supabase address, and a scripted stand-in plays the model.

```bash
python -m pytest agents/tests
```

The tagging tests need PostHog's browser script offline; they skip unless
`POSTHOG_JS` points at a copy of posthog-js's `dist/array.js` (`npm pack posthog-js`).
