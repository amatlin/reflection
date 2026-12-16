# Reflection agents: a charter for the overnight build

Status: approved direction from Anna, 2026-12-15. Agent labelling is decided (yes).
Implementer: Claude Code, running unattended overnight on Anna's laptop.
Related: `plan.md` milestone 6, `spirit.md`, `architecture.md`, `CLAUDE.md`.

This is not a task list. It sets a direction, a goal and principles, gives you a solid first few milestones, and then trusts you to go further. Anna wants to wake up to something that goes above and beyond. She also wants to understand every piece of it, so build things she can read, and explain them.

---

## 1. The idea

Reflection is a website that tracks and analyses its own usage. We are adding agents on **two sides** of it:

- **Users.** AI agents with distinct personas visit the site in a real browser and use it the way people would. Their clicks flow through the same pipeline as human visits: PostHog, Supabase, BigQuery, dbt.
- **Researchers.** AI agents that study what users did, using transcripts and the warehouse, and work out how the site could serve its goal better. They propose concrete changes, test them, and report evidence.

Together they form a **loop**: users visit, researchers learn from the behaviour, the site changes, users visit again, and we see whether it got better. Over time the website evolves toward its goal.

Because the loop optimises toward whatever goal we state, the goal has to be explicit.

## 2. The goal: education

For now, Reflection's goal is **education**. Shopping may come later as a secondary goal. Do not optimise for it now.

From `spirit.md`: a visitor should leave with a high-level picture of how data flows through a modern analytics pipeline (**capture, store, transform, analyse**), and the option to dig deeper into any piece. The tone is warm but matter-of-fact. No hype, no cleverness for its own sake.

### How we measure it

Pick and refine these, but keep the goal measurable.

| Metric | What it tells us | Where it comes from |
| --- | --- | --- |
| Walkthrough reach | Share of visitors reaching each of the 5 steps, and where they drop off | `funnel_step` events, `exhibit_funnel` mart |
| Engagement per step | Whether visitors try what each step offers: fire an event, run a query chip, ask an insight question, leave a thought | Event counts per visit |
| Understanding | Whether a visitor can explain the four stages afterwards, in their own words | A short "check your understanding" exit question (see below), scored against a rubric |
| Friction | Where visitors got confused, stuck, or hit something broken | User-agent transcripts (their stated reasoning at each step) |
| Quality of thoughts | Whether the step 5 responses show reflection on the pipeline | Questionnaire text, scored against a rubric |

A useful addition for humans and agents alike: an optional "check your understanding" moment at the end of the walkthrough, such as "In one or two sentences, what happens to a click after you make it?". It is good teaching in itself, and it gives the loop a learning signal. Propose it as a pull request with the scoring rubric.

### The honest caveat (a principle, not a footnote)

An AI agent already knows what a data warehouse is. Its "understanding" score mostly measures whether the page *contains* a clear explanation, not whether a human would learn from it. So:

- Agents are best at finding **friction**: confusing copy, dead ends, broken buttons, steps that make no sense on mobile, things the page assumes you know.
- Agents are a **proxy**. Human behaviour in the data is ground truth. Every researcher report must say which findings came from agents and which from humans.
- Personas should be told to reason only from what they see on the page, and to say when something is unclear, even if they personally know the answer.

---

## 3. Principles

1. **The loop is the product.** Whatever you build, the visible result should be the loop running: users visiting, researchers learning, a change proposed with evidence. A beautiful agent with no researcher is less valuable than a rough loop that works end to end.
2. **Legible over clever.** Hand-written agent loops, no agent frameworks, plain Python, small files. Anna is learning from this code. Each new component gets a short explanation in `agents/README.md` or a sibling doc.
3. **Evidence before change.** Every proposed site change states a hypothesis, the metric it should move, the evidence behind it (transcript lines, query results), and the result of testing it with user agents before and after.
4. **Label everything.** Every event an agent causes carries `is_agent`, `agent_persona` and `agent_run_id`. Agents must never be mistaken for humans in the data.
5. **Agents are visitors, not testers with special powers.** User agents interact only through the browser, like a person. No direct API calls, no reading the DOM's hidden state for advantage.
6. **Containment over trust.** Agents run with the least access they need. The browser has a host allowlist; the container has no laptop access beyond its output folder; keys are passed in at run time and never written down.
7. **Small, reviewable pull requests.** One idea per pull request, each with a clear description. Anna reviews in the morning. Never merge your own work.
8. **Spirit first.** Any copy or design change must fit `spirit.md`. Read it before writing a word of site copy.
9. **Write it down.** Keep a running lab notebook entry for the night. When you make a judgement call, record it with your reasoning.

---

## 4. Guardrails for an unattended night

These are hard limits. If a milestone seems to need crossing one, stop that line of work, write down what you would have done and why, and move on to something else.

**Spending**
- Total Claude API spend for agents tonight: **at most $25**. Track it in a running ledger file (`agents/runs/ledger.csv`) from each run's token usage, and check it before every run. Anna can change this number.
- Per user-agent visit: stop at 40 model calls or 60,000 output tokens.

**Production**
- Never deploy. Never run `gcloud run deploy` or change any cloud resource.
- Never push to `main` or merge a pull request.
- At most **20 user-agent visits to the live site** (reflection.sh) tonight, so agent traffic does not swamp real metrics. Do everything else against a local copy (`uvicorn app.main:app`).
- Never delete or modify data in Supabase or BigQuery. Read-only queries only, with BigQuery's `maximum_bytes_billed` set to 1 GB or less per query.
- Run the dbt build only against a dev target, never `--target prod`.

**Secrets and money**
- The agents' Claude key is in `REFLECTION_AGENT_API_KEY`. Read only that variable. Never read, print or log `ANTHROPIC_API_KEY`, never print `.env` contents, and never write any key into a file, transcript, commit or pull request.
- Never click a buy button, never call the Stripe API, never touch checkout code. The shop is off limits until a simulated checkout exists and Anna says so.

**Scope**
- Do not change the event schema beyond the three labelling properties without writing a proposal first. Schema changes are one-way doors (`CLAUDE.md`).
- Do not remove or rename existing events, routes or dbt models. Add alongside them.

---

## 5. Milestones

The first four are the firm ground. Do them in order, each as its own pull request. After that, use your judgement within the goal, principles and guardrails.

### M0. Get your bearings (no pull request)

Read the project docs. Start the app locally. Confirm the live site loads. Record the starting state in the lab notebook, including the known issue below.

**A known issue worth verifying first:** `app/static/exhibit.js` sends funnel step names `hello` and `event-stream` for steps 1 and 2, but `pipeline/dbt/models/marts/exhibit_funnel.sql` maps only `welcome`/`the-loop`/`stream`. If so, step 1 never gets visitors, and because completion rates are computed relative to step 1, the whole funnel mart may come out empty. The education metric depends on this model, so fix it early (a small pull request with the mapping and a dbt test).

### M1. The first user agent: the curious student

A hand-written agent: Claude decides, Playwright clicks.

- **Layout:** an `agents/` package with a command-line entry point, the loop, the browser tools, a `personas/` folder of plain-language prompt files, tests, and a gitignored `runs/` folder for output.
- **Command:** `python -m agents.run --persona curious_student [--base-url URL] [--headed] [--max-steps N] [--model ID]`. `--headed` lets Anna watch. The base URL defaults to the local app; the live site must be named explicitly.
- **How it sees the page:** a `look` tool returns the URL, the visible text (capped at about 4,000 characters), and a numbered list of visible interactive elements, tagged in the page with a `data-agent-id` attribute so they can be clicked by number. Screenshots are an optional later experiment.
- **Tools:** `look`, `click(element)`, `type_text(element, text)`, `scroll(direction)`, `go_back`, `wait(seconds)`, `finish(summary)`. JSON schemas with `strict: true`. Errors go back to the model as tool results, never raised.
- **Guardrails in the tool layer:** a browser request allowlist (the base host plus `us.i.posthog.com` and `us-assets.i.posthog.com`, everything else blocked and logged); clicks inside the shop refused; a fresh browser context per visit; `ReflectionAgent/0.1` appended to the user agent.
- **The loop:** written by hand with the Anthropic Python SDK, `anthropic.Anthropic(api_key=os.environ["REFLECTION_AGENT_API_KEY"])`. Append each response's full content unchanged; return all tool results in one message; stop on `finish`, budget, or a `refusal` stop reason. Default model `claude-opus-5-5`, adaptive thinking (leave the `thinking` parameter out), effort `medium`. This model rejects forced `tool_choice`, so steer through the prompt. Enable the server-side refusal fallback. Check current SDK docs for exact parameters rather than relying on memory.
- **Persona:** a second-year student who has heard websites track you but has never seen how. Reads before clicking, takes the walkthrough, tries what each step offers, leaves an honest thought at step 5, never buys anything, and says out loud when something is confusing.
- **Output per visit:** `transcript.jsonl` (every model call, tool call, result and blocked request, with timestamps), `summary.json` (persona, run ID, model, steps, end reason, the agent's summary, tokens, estimated cost, the PostHog distinct ID), and a final screenshot.
- **Tests:** the tools tested against the local app without any model calls.
- **Done when:** a headed run against the local app reaches step 5, submits a thought and ends with `finish`, for under about $1.

### M2. Label agent traffic (decided: yes)

- The agent sets `window.__reflectionAgent = {persona, run_id}` with Playwright's `add_init_script`.
- In the PostHog `loaded` callback in `index.html`, if that object exists, `posthog.register({is_agent: true, agent_persona, agent_run_id})`. The existing `_onCapture` should then carry them into Supabase's `raw_properties`. Verify that; don't assume it.
- dbt: extract the three as columns in `stg_events` (with `is_agent` defaulting to false) and pass them through `fct_events`. Document them in `schema.yml` and the event table in `architecture.md`. Leave the headline marts unchanged and note the open question of whether they should exclude agents.
- Test it with Playwright per `CLAUDE.md`, including a 375×812 mobile viewport, and confirm human visits are unaffected.

### M3. The container, and a walkthrough for Anna

Anna does not need to build this, but she wants to learn from it afterwards.

- `agents/Dockerfile` on Microsoft's official Playwright Python image, pinned to the tag that matches the pinned `playwright` version. Non-root user. Only `agents/` copied in.
- `agents/run_in_docker.sh` with `--rm`, `--read-only` plus a tmpfs for `/tmp`, `--cap-drop ALL`, `--security-opt no-new-privileges`, memory and CPU limits, the key passed with `-e REFLECTION_AGENT_API_KEY` at run time, and one bind mount for the runs folder. Note that a container reaching the app on the laptop needs `host.docker.internal` as the base URL.
- `agents/DOCKER.md`: a walkthrough written for a data scientist new to containers. Image versus container, what each flag prevents, what the container can and cannot see, why the key is passed at run time, the gap that Docker alone does not restrict which hosts the container reaches (and how an egress proxy would close it), and three small exercises with expected results.
- **Stretch:** build that egress proxy (a proxy container on an internal Docker network that forwards only allowed hosts) and show the browser allowlist is no longer the only line of defence.

### M4. The first researcher agent

An agent on the other side. Given a set of visits, it answers "how well is the site teaching, and where does it get in the way?"

- **Inputs:** visit transcripts (available immediately) and, where present, the warehouse. BigQuery lags by an hour or more and dbt runs daily, so overnight the transcripts and Supabase's `events` table are the fresh sources. Say which source each finding came from.
- **Tools:** read a transcript, list visits, run a read-only SQL query (BigQuery with a bytes cap, or Supabase reads), and `write_report`.
- **Output:** `agents/reports/<date>-<topic>.md`, with findings ranked by likely impact on the education metrics. Each finding has evidence (transcript quotes, numbers), a hypothesis, and a suggested change.
- Like the user agent, the loop is hand-written and legible, with its own budget.

### M5 onward: close the loop, then go further

From here, use your judgement. Some directions, roughly in order of value:

- **Close the loop once, end to end.** Take the top finding, implement the change on a branch, run a small batch of user agents against the local app before and after, and write up the comparison. One fully evidenced change is worth more than five speculative ones.
- **A cast of users.** Three to five personas that differ in ways that matter for education: background knowledge, patience, device (one should browse at a 375×812 mobile size), and goal (curious, sceptical, in a hurry). A batch runner that visits with several personas and summarises.
- **The "check your understanding" moment** from section 2, with its rubric and scoring.
- **Make the loop visible on the site, in its own spirit.** Reflection shows visitors its own data pipeline; it could also show them that agents visit and study it. A small section, clearly labelled, in the site's tone. Propose it; don't ship it without Anna.
- **A dbt mart for agent visits** that the researcher and later dashboards can use.
- **Make the researcher smarter:** compare personas, track metrics across runs, keep a findings log that persists between nights.

Anything else that serves the goal and fits the principles is welcome. When in doubt, choose what makes the loop more real and more legible.

### The morning report

Before you stop, write a lab notebook entry for Anna that opens with a short summary: what got built, links to each pull request in the order to review them, total spend against the cap, what the agents found, what you would do next, and anything you were unsure about or chose not to do. Update `README.md`, `plan.md` and `TODO.md` so they match reality.

---

## 6. Later, not tonight

- **The shopper**, once a simulated checkout exists (no Stripe). Shopping becomes a secondary goal alongside education.
- **Scheduled runs**, so the loop turns daily without anyone starting it.
- **Hosted sandboxes or a GitHub Actions runner** for the agents, compared with Docker.
- **Memory for personas**, so a returning visitor behaves differently from a first-time one.

---

## 7. Starting the night (for Anna)

1. Merge this pull request and `git pull` on `main`.
2. In the repo, `conda activate reflection`, and check `.env` is present so the local app can reach Supabase and BigQuery.
3. Make sure Docker Desktop is running, if you want M3 tonight.
4. `export REFLECTION_AGENT_API_KEY=...` in the terminal you start Claude Code from.
5. Start Claude Code and tell it: "Read specs/reflection-agents.md and work through it tonight. Open a pull request per milestone. Follow the guardrails exactly."
6. Run Claude Code in a mode where it can run commands, create branches and push without asking each time, or it will stop at the first approval prompt. The spec's guardrails are what keeps it safe: it may push branches and open pull requests, never merge or deploy.
