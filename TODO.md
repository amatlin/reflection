# TODO

Open work items for Reflection. The [lab notebook](LAB_NOTEBOOK.md) tracks what's been done; this tracks what's left.

## Site

- Add a `/health` endpoint that reports each service's status (Supabase, BigQuery freshness, PostHog export lag)
- Keep-alive plan so the stack survives long idle periods (dbt workflow and Supabase both stop when untouched)
- Delete the old Railway project
- Replace the Narcissus image (walkthrough step 1) with something educational
- Pick better / more interesting insight questions for the analytics strip
- Consider replacing hex visitor IDs with generated names
- The site's insight summaries call `claude-sonnet-4-20250514` (app/services/claude_client.py); check it is still served and consider a current model
- Fix exhibit_funnel step mapping: exhibit.js sends "hello" and "event-stream", which the mart does not map
- Decide whether headline marts should exclude agent traffic

## Agents

- More personas (e.g. a dashboard-literate professional, an impatient skimmer), 3 visits each, then the first data analyst run; cost measured
- Move pre-fix visits (before the sandbox worked) out of the analyst's data
- Spec for the improvement team (analyst, researcher, engineer, PM) working against evals with N chances and M budget
- User researcher role: transcripts, exit interviews, comprehension checks
- Engineer agent with write access, in a container, on a branch with a local preview; real egress control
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

## Ideas carried over from plan.md (archived 2026-12-16)

- Public gallery of analyses on Reflection's BigQuery data, linked from the walkthrough (was milestone 7, "Sandbox"; renamed to avoid clashing with the agent sandbox)
- Blog post: write-up on the site at `/blog`, cross-posted
- UMAP map of embedded thoughts (pipeline scaffolded, waits for 50+ responses)
- Community submissions to the gallery
