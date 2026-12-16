# First test: one agent on each side, in a sandbox

Status: agreed with Anna, 2026-12-16. Read this together with `specs/reflection-agents.md`. Where the two differ, this file wins for this test.

## Why a test first

Before any big experiment, we want two agents working end to end and real numbers on what they cost. Anna's longer-term question is: *what does the website look like depending on the evals we set and the creative freedom we give to an orchestrator agent with N rollbacks and M resources?* This test doesn't answer that. It measures what we need in order to size that experiment.

## Scope

- **One user agent** that visits the site in a real browser.
- **One analyst agent** that studies what the user agent did, from the pipeline's data, and writes findings.
- **Agent tagging** on every event the user agent causes (`is_agent`, `agent_persona`, `agent_run_id`).
- **Cost measured** per visit, per analysis, and per model call, from token usage.

Out of scope for this test: an orchestrator, site changes, deploys, evaluator panels, more personas. Default model: Haiku (`claude-haiku-5-5`), unless a measured result says it isn't good enough.

## Containment: one agent sandbox, apart from production

Anna's choice. All agent runs use their own data stack, never production's. Runs are kept apart within it by `agent_run_id`.

| Piece | Production (untouched) | Agent sandbox |
| --- | --- | --- |
| Site | reflection.sh on Cloud Run | The local app on Anna's laptop, started with the sandbox settings |
| Event capture | PostHog project for reflection.sh | A second PostHog project |
| Live stream store | Supabase project, `events` table | A second Supabase project with the same `events` table (`scripts/create_events_table.sql`) |
| Warehouse | BigQuery dataset `reflection` | BigQuery dataset `reflection_agents`, fed by the sandbox PostHog project's batch export |
| dbt | `prod` target, dataset `reflection` | A `sandbox` target writing to `reflection_agents` |

Things the implementation needs to handle, found while reading the code:

- The local app reads `.env`, which points at production. The sandbox settings must come from a separate file (for example `.env.agents`) or environment variables, which override `.env` in `app/config.py`. The app must refuse to start in agent mode if any setting still points at production.
- Several queries hard-code the production dataset (`reflection-data.reflection…` in `app/routes/query.py` and the dbt source in `pipeline/dbt/models/staging/schema.yml`). Make the dataset a setting so the sandbox app and dbt read `reflection_agents`.
- In `pipeline/dbt/profiles.yml`, today the `dev` and `prod` targets both write to the production dataset `reflection`. Add a `sandbox` target for `reflection_agents`, and don't run dbt against `dev` or `prod` during agent work.
- PostHog's batch export runs hourly, so the warehouse lags. The analyst can read the sandbox Supabase table straight away and the warehouse later. It should say which source each finding came from.

What happens to a run's data afterwards:
- **Kept and archived.** Sandbox data is kept, labelled by run. Each run's outputs (transcripts, summaries, the analyst's findings, the cost ledger) are committed under `agents/runs/<run_id>/` or a digest of them, so every run can be compared with the next. Nothing in the sandbox is deleted during the test.
- Production data is never written to by an agent.

## What Anna sets up (about 15 minutes, once)

1. A second PostHog project (for example "reflection-agents"). Note its project API key.
2. In that project, a batch export to BigQuery, project `reflection-data`, dataset `reflection_agents`, hourly, the same way as the production export.
3. A second Supabase project (the free plan allows two). Run `scripts/create_events_table.sql` in its SQL editor. Note its URL and keys.
4. Put those values in `.env.agents` on your laptop (gitignored, never committed or pasted into chat).

## Done when

- A user agent visit against the sandbox app reaches step 5 and ends cleanly, with every event tagged.
- The tagged events show up in the sandbox Supabase table, and after the export runs, in `reflection_agents`. None appear in production.
- The analyst agent reads that run and writes findings with evidence, each one saying whether it came from Supabase, the warehouse or the transcript.
- A cost report for the run: per visit, per analysis, per model call, tokens and dollars, and a projection of what N visits and M analyses would cost.
- A short note in `LAB_NOTEBOOK.md` with the numbers, what surprised us, and what that means for sizing the bigger experiment.
