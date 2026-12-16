# TODO

Open work items for Reflection. The [lab notebook](LAB_NOTEBOOK.md) tracks what's been done; this tracks what's left.

## Outage recovery (2026-10-05)

- ~~Migrate hosting Railway → Cloud Run~~ (done)
- ~~Re-enable the `dbt build` GitHub Actions workflow~~ (done, re-triggered)
- ~~DNS/SSL for reflection.sh~~ (done, working on Cloud Run)
- Confirm dbt build succeeds and warehouse/analytics chips work
- Check PostHog → BigQuery batch export; re-enable if paused
- Confirm Supabase `events` table still has data
- Update architecture.md hosting sections; delete Railway project
- Add a `/health` endpoint that reports each service's status (Supabase, BigQuery freshness, PostHog export lag)
- Keep-alive plan so the stack survives long idle periods (dbt workflow and Supabase both stop when untouched)

## Reframing (2026-10-06)

- Replace Narcissus image with something new (slot exists in walkthrough step 1)
- Rewrite copy/ working files to match new educational tone
- Pick better / more interesting insight questions for the analytics strip
- Update architecture.md to remove art references
- Consider replacing hex visitor IDs with generated names

## Simulated traffic — AI agents

- First test per specs/first-test.md: user agent built (agents/); next a watched visit on Anna's laptop, then the analyst agent; user visits work end to end (2026-12-16). Data analyst built (agents/warehouse.py, agents/analyst.py): Anna to edit agents/roles/data_analyst.md and run it, cost measured. Later: user researcher role (transcripts, exit interview, comprehension check), a shared findings channel, and an engineer agent with write access in a container
- The site's insight summaries call `claude-sonnet-4-20250514` (app/services/claude_client.py); check it is still served and consider a current model
- Then size the larger experiment (evals x orchestrator freedom x N rollbacks x M resources) from the test's numbers
- Fix exhibit_funnel step mapping: exhibit.js sends "hello" and "event-stream", which the mart does not map
- Decide whether headline marts should exclude agent traffic
- Real egress control for the agent container (proxy on an internal Docker network)
- Shopper persona after a simulated checkout exists
- Schedule agents to run daily with staggered timing

## Mobile

- Test on real iOS/Android devices (only verified via Playwright viewport resize)

## Payments

- Stripe sandbox to live mode
- End-to-end purchase test

## Modeling step (UMAP visualization)

Pipeline scaffolding is in place (embed_and_fit.py, /api/umap/coordinates endpoint). Placeholder shows response counter until 50+ exist. Agents should generate enough responses to unblock this.

- Frontend: D3 or Plotly scatter plot in the modeling strip (after 50 responses)
- Wire embed_and_fit.py to daily cron alongside dbt
- Content moderation strategy before showing user-submitted text
