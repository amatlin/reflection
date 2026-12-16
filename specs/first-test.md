# First test: building the simulator, one agent at a time

Status: agreed with Anna, 2026-12-16. Read this together with `specs/reflection-agents.md`. Where the two differ, this file wins for this test.

## What we are building

A **simulator** for Reflection: AI visitors use the site, AI analysts study what they did, and the site changes in response. Anna's longer-term question is *what does the website look like depending on the evals we set and the creative freedom we give to an orchestrator agent with N rollbacks and M resources?* Before any experiment like that, we get the pieces working and learn what they cost.

## This test

1. **One user agent** that visits the site in a real browser (`agents/`, built). Watch it, then run a few visits.
2. **One analyst agent** that reads those visits' transcripts and writes findings (next).
3. **Agent tagging** on every event a user agent causes (`is_agent`, `agent_persona`, `agent_run_id`).
4. **Cost measured** per visit, per analysis and per model call, from token usage.

Out of scope for now: an orchestrator, site changes, deploys, evaluator panels, more personas, a container. Default model: Haiku (`claude-haiku-5-5`), unless a measured result says it isn't good enough.

## Containment: a lean sandbox

Because everything in the simulator is ours, the analyst reads the visits' own records (transcripts and summaries) rather than the warehouse. That keeps the sandbox small:

| Piece | In the sandbox |
| --- | --- |
| Site | The local app on Anna's laptop, started with `.env.agents` (`SANDBOX=true`) |
| PostHog | Not reached. The page gets a placeholder key and the agent's browser blocks PostHog's servers. |
| Supabase (live stream) | A second Supabase project, so the stream works for agents without touching production |
| BigQuery | Read-only, production as is: the site only reads it |
| Shop | Not mounted |

The app refuses to start in sandbox mode if the Supabase project is production's or a Stripe key is set (`app/sandbox.py`).

Trade-off to keep in mind: the analyst sees each visitor's reasoning (their `thought` on every action), which a real analyst never gets. If the experiment later needs the analyst to work only from behavioural data, the warehouse route (a second PostHog project exporting to its own BigQuery dataset) can be added then.

What happens to a run's data: kept. Each visit's outputs stay in `agents/runs/<run_id>/`, and `agents/runs/ledger.csv` keeps the spend, so runs can be compared. Nothing is deleted.

## Anna's setup

1. A second Supabase project (the free plan allows two). Run `scripts/create_events_table.sql` in its SQL editor.
2. `cp .env.agents.example .env.agents` and fill in the sandbox Supabase URL and keys, and the BigQuery settings from `.env`. Never commit it or paste it into chat.
3. `export REFLECTION_AGENT_API_KEY=...` in the terminal that runs the agent.

## Done when

- A watched user-agent visit against the sandbox app reaches step 5 and ends cleanly, with every event tagged and visible in the sandbox Supabase table, and nothing in production.
- The analyst agent reads a set of visits and writes findings with evidence.
- A cost report: per visit, per analysis, per model call, and a projection of what N visits and M analyses would cost.
- A short note in `LAB_NOTEBOOK.md` with the numbers and what they mean for sizing the experiment.
