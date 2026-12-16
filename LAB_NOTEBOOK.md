# Lab Notebook

A chronological record of how Reflection's ideas and decisions evolved, oldest first. March 2026 (the idea, the art framing, Railway hosting, building the walkthrough) is in [archive/LAB_NOTEBOOK-2026-03.md](archive/LAB_NOTEBOOK-2026-03.md).

---

## 2026-10-05 — Six months idle: everything stopped

Came back after ~6 months (last commit 2026-03-30) to find the site down. Diagnosis:

- **Railway:** the trial expired 2026-04-15, which stopped the service. This is why the site was down. DNS was fine: `www.reflection.sh` still pointed at Railway (`hi6tzv2n.up.railway.app`).
- **GitHub Actions dbt cron:** GitHub disabled it on 2026-05-30 (`disabled_inactivity`) because scheduled workflows are turned off after 60 days with no repo activity. All 66 runs before that succeeded, so the BigQuery key still worked as of late May.
- **GCP billing:** checked: active. `reflection-data` is linked to a paid (Direct) billing account with a valid card; $0.00 spent so far in October. So BigQuery itself was never cut off. Set a $5/month budget alert (50/90/100% email thresholds).
- **Supabase:** was paused for inactivity (free plan). Resumed from the dashboard on 2026-10-05; same project, so URL and keys are unchanged.
- **PostHog export:** not yet checked. It may have been paused after repeated failures.

### Key learning

Every piece of the stack quietly stops when left alone: the trial ends, the cron gets disabled, the database pauses. "Pick what's fastest" was right for hosting as a two-way door, but the question we skipped was *what happens when nobody touches this for six months?* For an art project meant to keep running unattended, that's the question that matters.

### Why Railway in the first place

The lab notebook never compared Railway against alternatives. Hosting was "TBD, two-way door," and Railway was the fastest path: upload code, get a URL, with an always-on process that suited the in-memory WebSocket broadcast and caches. Cloud Run was viable (GCP billing was already on for BigQuery) but would have meant learning service accounts and container registries, and dealing with scale-to-zero, all in the first week.

### Decision: move hosting to Cloud Run

- Same GCP project and bill as BigQuery, and no trial to expire.
- Estimated cost ~$0–2/month (scale-to-zero; BigQuery usage fits in the free allowance) vs. ~$5/month flat on Railway Hobby.
- No code changes needed: the Dockerfile already listens on `$PORT`, `bigquery_client.py` already falls back to the default login (the service account replaces the `BIGQUERY_KEY_JSON` key), and `stream.js` already reconnects WebSockets.
- Constraints: `--max-instances 1` (the in-process broadcast needs one shared process), `--concurrency 250` (each WebSocket counts as a request), `--timeout 3600`. Cold starts after idle periods wipe the in-memory caches; that's acceptable.
- $5/month budget alert. It only emails; it doesn't stop spending.

Full step-by-step guide: [`cloud_run_migration.md`](cloud_run_migration.md). Added `.gcloudignore` so `.env` and keys never get uploaded.

## 2026-10-05 — Cloud Run migration complete

Walked through `cloud_run_migration.md` steps 3–10. The app is now running on Cloud Run.

### What was done

1. **Enabled GCP APIs:** Cloud Run, Cloud Build, Artifact Registry, Secret Manager.
2. **Created service account** `reflection-web@reflection-data.iam.gserviceaccount.com` with BigQuery dataViewer, jobUser, and Secret Manager secretAccessor roles. The app runs *as* this account — no more pasted `BIGQUERY_KEY_JSON` key.
3. **Stored 6 secrets** in Secret Manager (Supabase, Anthropic, Stripe, OpenAI keys).
4. **Deployed** with `gcloud run deploy --source .` — Cloud Build built the Docker image, Cloud Run started serving at `https://reflection-1033782295536.us-central1.run.app`.
5. **Set artifact cleanup policy** — keeps latest 3 container images, deletes older ones after 7 days.
6. **Domain verification** — verified `reflection.sh` via Google Search Console TXT record.
7. **Domain mapping** — created Cloud Run mapping for `www.reflection.sh`, updated Namecheap CNAME from `hi6tzv2n.up.railway.app` → `ghs.googlehosted.com`, deleted the `_railway-verify.www` TXT record. SSL cert provisioning in progress.
8. **Re-enabled dbt cron** — GitHub Actions workflow was disabled for inactivity; re-enabled and triggered a manual run.

### Smoke test results

- Homepage loads on Cloud Run URL with visitor greeting
- Supabase streaming works — live events populating
- Warehouse/analytics chips fail (expected — dbt tables don't exist yet until the cron run completes)
- Only console error: missing favicon (harmless)

### Still TODO

- Confirm dbt build succeeds and warehouse/analytics chips work
- Confirm DNS propagation and SSL cert for `www.reflection.sh`
- Check PostHog → BigQuery batch export status
- Update `README.md` and `architecture.md` hosting sections
- Delete Railway project once Cloud Run is stable
- Redeploying is now: `gcloud run deploy reflection --source . --region us-central1`

## 2026-10-06 — Reframing: art → education

### The decision

Concluded that "data science as art" felt forced. The site's real strength is educational — it's a production-grade data stack that anyone can see end-to-end. Dropped the Duchamp/Warhol/Seinfeld lineage, the water metaphor, the first-person voice, and the Narcissus illustration. The new framing: warm but matter-of-fact, explaining what happens to your data as it flows through the pipeline.

### What changed

**`spirit.md` — complete rewrite.** New sections: The Concept (every website tracks you, this one shows you how), Who It's For (curious visitors, students, people who know part of the stack), The Tone (warm but matter-of-fact), What a Visitor Should Walk Away With (high-level pipeline understanding with the option to dig deeper).

**Walkthrough copy (index.html) — all 5 steps rewritten:**
- Step 1: "how it works" (was "hello") — explains the walkthrough will follow your data through the pipeline
- Step 2: "event stream" — names PostHog, explains event → database → WebSocket technically
- Step 3: "warehouse" — names BigQuery and dbt, explains batch export and transformation
- Step 4: "analytics" — explains metrics computation and LLM summaries
- Step 5: "modeling" — explains embeddings and UMAP plainly

**User-facing renames:** "Enter the exhibit" → "Start the walkthrough", "exhibit completion" → "walkthrough completion", "entered exhibit step" → "entered walkthrough step" (in stream humanization and insight chip labels).

**Homepage description:** "this website tracks and analyzes its own usage" replacing "every action you take here is recorded and visible to everyone."

**Deleted:** `grant/` directory (5 files), `museum_idea.md`.

**Docs updated:** README.md (educational framing, Cloud Run hosting), plan.md (new milestone 6 for simulated agent traffic, removed art references), architecture.md (Railway → Cloud Run, exhibit → walkthrough throughout), CLAUDE.md (updated project description), TODO.md (outage recovery items marked done, new reframing and agent sections).

### What didn't change (yet)

- Code identifiers: CSS classes (`exhibit-*`), JS variables, hash routes (`#exhibit-1`), event name `funnel_step` — all kept as-is. User-facing copy is updated; internal names are a future cleanup.
- Narcissus image slot: kept in HTML but needs a replacement image.
- `copy/` working files: still have old text.

### Also in this session

- **Cloud Run migration completed** — site deployed and serving from `https://reflection-1033782295536.us-central1.run.app` and `https://www.reflection.sh`. SSL cert issued successfully (the cert issue that plagued Railway is resolved).
- **dbt build re-enabled and succeeded** — GitHub Actions workflow re-enabled, manual run completed. Warehouse and analytics chips working.
- **Agent research completed** — investigated 4 approaches for simulating user traffic (pure Playwright, Claude computer use, browser agent frameworks, hybrid). Recommended hybrid: Playwright for browser mechanics, Claude for decision-making at each step and questionnaire text generation. Cost: ~$0.50-$2/day for 20 agents. Added as milestone 6 in plan.md.

### Next session

- Design agent personas and build the hybrid agent system
- Replace Narcissus image with something educational
- Check PostHog → BigQuery batch export status
- Delete Railway project

## 2026-12-15 to 2026-12-16 — Agents on both sides of the site

Reflection became a testbed for learning about agents: AI visitors use the site, AI analysts study them, and eventually a team of agents improves the site against evals. Anna's framing: "basically building a simulator".

- **Charter** (`specs/reflection-agents.md`): principles only. The site's purpose is a ladder from rung A (a novice can explain how one click becomes a number on a dashboard) to rung B (what data analysis really is, after George Box). Four evals: educational success, ledger quality, accessibility, and the site's feel. Hard limits: $10 per run, never merge, never touch production data, always restorable.
- **Revived the stack:** the site was returning 500 on empty metrics (fixed); the dbt cron and Supabase were restored.
- **Agent sandbox** (`SANDBOX=true` via `.env.agents`): a second Supabase project; PostHog's script loads but ingestion is blocked; checkout not mounted; BigQuery read-only. A start-up guard refuses unsafe settings. Gotchas: posthog-js drops events from automated browsers unless `opt_out_useragent_filter`; supabase-py had to go from 2.11 to 2.34 for `sb_publishable_` keys; the sandbox needs an `anon_insert` RLS policy.
- **First user agent** (`agents/`): a hand-written tool loop on Claude Haiku 5.5 driving Playwright, with a `thought` on every action. Maya, a curious student, completes the walkthrough end to end for about $0.003–0.004 per visit.
- **Data analyst** (PR 10): a local DuckDB "warehouse" built from sandbox events and visit logs; the analyst queries it read-only and writes findings with evidence and an opportunity. Staff agents read the site's purpose from `spirit.md` and the charter; visitors never see it.
- **Cleanup** (PR 11): stale March docs and `plan.md` archived; dbt's dev target moved to `reflection_dev`; CLAUDE.md gained rules for autonomous agents.
- **Next:** more personas for comparison, run the analyst, then a spec for the team (analyst, researcher, engineer, PM) improving the site with N chances and M budget, judged by evals the team doesn't run.
