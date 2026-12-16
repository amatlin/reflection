# Reflection agents: a charter for the overnight build

Status: approved direction from Anna, 2026-12-15/16. Agent labelling is decided (yes). Overnight deploys are allowed, through the release manager (section 7). Every agent leaves an artifact, findings and a ledger of improvements show up on the site (section 4), the cast of agents is meant to grow (section 5), and section 6 defines how we evaluate all of it.
Implementer: Claude Code, running unattended overnight on Anna's laptop.
Related: `plan.md` milestone 6, `spirit.md`, `architecture.md`, `CLAUDE.md`.

This is not a task list. It sets a direction, a goal and principles, gives you a solid first few milestones, and then trusts you to go further. Anna wants to wake up to something that goes above and beyond. She also wants to understand every piece of it, so build things she can read, and explain them.

---

## 1. The idea

Reflection is a website that tracks and analyses its own usage. We are adding agents on **two sides** of it, plus one that ships changes:

- **Users.** AI agents with distinct personas visit the site in a real browser and use it the way people would. Their clicks flow through the same pipeline as human visits: PostHog, Supabase, BigQuery, dbt.
- **Researchers.** AI agents that study what users did, using transcripts and the warehouse, and work out how the site could serve its goal better. They propose concrete changes, test them, and report evidence.
- **The release manager.** An agent that owns getting a change onto the live site safely: it deploys, smoke-tests, rolls back if anything is wrong, and keeps a log of every deploy and why.

These three are the starting cast, not the whole cast. Section 5 asks you to grow it.

Together they form a **loop**: users visit, researchers learn from the behaviour, a change is made and shipped, users visit again, and we see whether it got better. Over time the website evolves toward its goal.

Every turn of the loop leaves something behind that a person can read: a visit, a finding, a change, a deploy, a result. Those artifacts are linked to each other in a **ledger of improvements**, and they show up **on the site itself**, in a public lab. Reflection already shows visitors its own data pipeline; now it also shows them the agents that study it and what changed because of them.

Because the loop optimises toward whatever goal we state, the goal has to be explicit.

## 2. The purpose: a ladder from novice to analyst

"Education" is too broad to optimise for, and every optimisation in this loop follows from the purpose. So here it is, exactly:

> **Reflection takes a visitor with no data background as far as they want to go up one ladder: from being able to explain how one click becomes a number on a dashboard (rung A) to understanding what data analysis really is (rung B): that every event, model and metric is a simplified, chosen picture of what people did, and that analysis is a loop of question, data, and a better question.**

The top of the ladder is George Box's view of analysis, not SQL. Two ideas from him anchor it: *all models are wrong, but some are useful* (his 1976 paper "Science and Statistics" and his 1979 essay on robustness), and analysis as iterative learning, where a conjecture meets data, the data revises the conjecture, and the revised conjecture asks for new data. Running a query is the mechanical part. It sits in the middle of the ladder, as a means, not the summit.

The visitor is the site's own data. The thing they learn about is the thing that is happening to their own clicks as they read. That is what makes Reflection different from a tutorial, and every change should keep it that way. Shopping may come later as a secondary goal. Do not optimise for it now.

### The rungs

Checks test understanding, not recall: a visitor who memorised the word "warehouse" should not pass. Each check asks them to apply an idea to something on this page.

| Rung | The visitor understands… | Check (in their own words, scored against a rubric) |
| --- | --- | --- |
| **0. Arrived** | Nothing yet. They have landed and started reading | None |
| **A. The journey of a click** | That their click is captured, stored, transformed and turned into a number someone looks at, and roughly why each step exists | "You clicked a button a minute ago. Where is that click now, and what had to happen for it to show up in a number on this page?" |
| **A+. The machinery** | The parts of this site's pipeline (events, the live stream, the warehouse, dbt models, metrics), what each is for, and how a metric is built from events. They have run a curated query and read its SQL | "Pick one number on this site. Which events is it built from, and what would make it wrong?" |
| **B. What analysis really is** | That an event schema, a model and a metric are each a choice that simplifies reality, so every number leaves something out; and that analysis is a loop: a question, the data, and a better question | "This site counts 'visitors'. What does that number miss about real people, and is it still useful? What would you ask next, and what data would you need?" |

A good B answer names a real blind spot (a shared laptop is one visitor, an ad blocker means zero, an agent is not a person), still says what the number is good for, and proposes a next question. Rubrics for each check go in `lab/rubrics/`, written before any scoring, with three or four sample answers scored by hand as anchors.

### The loop is the lesson

The improvement loop teaches rung B by doing it in public. Each ledger entry on the lab page (section 4) is Box's loop on a small scale: agents saw some behaviour, someone made a conjecture, a change tested it, the measured result confirmed or overturned it, and a new question followed. Write the lab page so a visitor can see that, including the conjectures that turned out wrong. The honest caveat below (agents are a stand-in for people) is itself a rung B lesson: the agents are a model of visitors, wrong in known ways, and still useful.

### What we optimise

1. **First, nobody falls off below A.** The primary metric is the share of visitors who reach rung A. A novice who leaves understanding the journey of a click is a success, even if they never go further.
2. **Then, the climb.** Of those who reach A, the share who go on to A+ and B, for the visitors who want to. Make each next rung visible and inviting, never required.
3. **Never trade the floor for the ceiling.** A change that gets more visitors to B but loses novices before A is a regression. Every experiment reports both, broken down by persona.

### How we measure it

| Metric | What it tells us | Where it comes from |
| --- | --- | --- |
| Highest rung reached | The headline: the distribution of visitors across 0, A, A+, B | The checks above, plus behaviour (a query run counts toward A+) |
| Walkthrough reach | Which of the 5 steps visitors reach, and where they drop off | `funnel_step` events, `exhibit_funnel` mart |
| Engagement per step | Whether they try what each step offers: fire an event, run a query chip, ask an insight question, leave a thought | Event counts per visit |
| Friction | Where visitors got confused or stuck, and on which rung | User-agent transcripts (their stated reasoning at each step) |
| Quality of thoughts | Whether step 5 responses show rung B thinking: what the data misses, what to ask next | Questionnaire text, scored against a rubric |

The checks themselves are a site change. Propose them early (M7) as one optional "check your understanding" moment at the end of the walkthrough that asks the A question and offers the harder ones to anyone who wants to keep going. It is good teaching in itself, and it gives the loop its main signal.

**Queries are mechanics, not the goal.** Visitors do not type SQL, and there is no SQL sandbox. A warehouse chip runs one of a fixed set of queries against BigQuery (`app/routes/query.py`, results cached for up to 24 hours), and the page shows the SQL next to the result. That serves rung A+. Ways to help visitors toward B matter more than more query features: showing what a metric leaves out, showing two reasonable definitions of the same metric giving different numbers, showing a question that the data revised. An open SQL box is out of scope unless Anna asks for one.

### Personas span the ladder

User agents should cover the whole ladder, not cluster at the top. At minimum: a true novice who has never heard the word "warehouse" (should reach A), a curious student (A, maybe A+), and an aspiring analyst who knows some SQL and wants to see a real stack (should reach B). Beware that a capable model can recite Box: score a persona on whether it applies the idea to this site's own numbers, not on whether it uses the vocabulary. Tell each persona where it starts and what it wants, and score each visit by the highest rung it reached, from its answers to the checks and what it did.

### The honest caveat (a principle, not a footnote)

An AI agent already knows what a data warehouse is. Its "understanding" score mostly measures whether the page *contains* a clear explanation, not whether a human would learn from it. So:

- Agents are best at finding **friction**: confusing copy, dead ends, broken buttons, steps that make no sense on mobile, things the page assumes you know.
- Agents are a **proxy**. Human behaviour in the data is ground truth. Every researcher report must say which findings came from agents and which from humans.
- Personas should be told to reason only from what they see on the page, and to say when something is unclear, even if they personally know the answer.

---

## 3. Principles

1. **The purpose decides.** Every change is judged by section 2's ladder, floor first. If a change cannot say which rung it helps, it is not ready.
2. **The loop is the product.** Whatever you build, the visible result should be the loop running: users visiting, researchers learning, a change proposed with evidence. A beautiful agent with no researcher is less valuable than a rough loop that works end to end.
2. **Legible over clever.** Hand-written agent loops, no agent frameworks, plain Python, small files. Anna is learning from this code. Each new component gets a short explanation in `agents/README.md` or a sibling doc.
3. **Evidence before change.** Every proposed site change states a hypothesis, the metric it should move, the evidence behind it (transcript lines, query results), and the result of testing it with user agents before and after.
4. **Label everything.** Every event an agent causes carries `is_agent`, `agent_persona` and `agent_run_id`. Agents must never be mistaken for humans in the data.
5. **Agents are visitors, not testers with special powers.** User agents interact only through the browser, like a person. No direct API calls, no reading the DOM's hidden state for advantage.
6. **Ship safely or not at all.** A change reaches the live site only through the release manager, with a smoke test and a rollback ready. A broken site is worse than an unshipped improvement.
7. **Containment over trust.** Agents run with the least access they need. The browser has a host allowlist; the container has no laptop access beyond its output folder; keys are passed in at run time and never written down.
8. **Small, reviewable pull requests.** One idea per pull request, each with a clear description. Anna reviews in the morning. Never merge your own work; shipping happens through the release manager, not through merges.
9. **Spirit first.** Any copy or design change must fit `spirit.md`. Read it before writing a word of site copy.
10. **Write it down.** Keep a running lab notebook entry for the night. When you make a judgement call, record it with your reasoning.
11. **Every agent leaves a trace.** No agent's work disappears into a log nobody reads. Each role produces a durable, human-readable artifact with a stable ID, and artifacts link to the ones they came from. If you can't point at what an agent left behind, it didn't do anything.
12. **Traceable from behaviour to result.** Any change to the site can be followed backwards to the behaviour that motivated it and forwards to what happened after it shipped. The ledger is how.

---

## 4. Artifacts, the improvement ledger, and the lab on the site

### What each role leaves behind

Artifacts live in git, in a top-level `lab/` folder, so they are versioned, reviewable in pull requests, and shipped to the site with the code. Each has a stable ID that other artifacts cite.

| Role | Artifact | ID | Where |
| --- | --- | --- | --- |
| User agent | A visit: transcript, summary, screenshot. Raw files stay in the gitignored `agents/runs/`; a short public digest (persona, path through the site, where it got stuck, its closing thought) is committed | `V-<date>-<n>` | `lab/visits/` |
| Researcher | A finding: claim, evidence (transcript quotes and query results, each with its source, agent or human), confidence, the metric it bears on | `F-<n>` | `lab/findings/` |
| Researcher | An opportunity analysis: an idea for the site, who it helps (which rung, which persona), the findings behind it, expected impact, effort, confidence, risk | `O-<n>` | `lab/opportunities/` |
| Manager analyst | A prioritisation: which opportunities to work on next and in what order, why, and what was deliberately not chosen | `P-<n>` | `lab/priorities/` |
| Evaluators (section 6) | An eval run: suite, version, target (commit or revision), scores with justifications | `E-<n>` | `lab/evals/` |
| Reviewer (section 5) | A review of a finding or experiment: holds up, weak, or wrong, and why | `R-<n>` | `lab/reviews/` |
| Experiment / improver | A change: hypothesis, the finding(s) it acts on, the pull request, before-and-after results | `IMP-<n>` | `lab/ledger.jsonl` |
| Release manager | A deploy or rollback | `D-<n>` | `deploys/LOG.md` (and a machine-readable `deploys/log.jsonl`) |
| Any new role | Whatever its role card says it leaves | its own prefix | `lab/<kind>/` |

Write artifacts as plain Markdown with a small YAML front matter block (ID, date, author role, run ID, links to other IDs), so they read well on GitHub and are easy to render. Keep a schema for each kind in `lab/README.md`.

### The improvement ledger

`lab/ledger.jsonl` is the traceable record of every attempt to improve the site, one entry per change, **append-only**: an entry is never edited or deleted; a later entry with the same `IMP` ID and a new `status` supersedes it, so the history of each change stays visible. Each entry links the whole chain:

```
behaviour (V-…) → finding (F-…) → opportunity (O-…) → priority (P-…)
  → review (R-…) → change (IMP-…, PR, commit) → evals before (E-…)
  → deploy (D-…, revision) → evals and measured result after (E-…) → verdict
```

Fields at minimum: `id`, `timestamp`, `status` (proposed, testing, shipped, kept, reverted, abandoned), `finding_ids`, `opportunity_id`, `priority_id`, `review_ids`, `eval_ids`, `hypothesis`, `metric`, `before` (value, sample size, source), `after` (the same), `pr`, `commit`, `deploy_ids`, `verdict` and a one-paragraph `explanation` in plain words. Record failures and reverts as faithfully as successes: a ledger that only shows wins teaches nothing.

Write a small checker (`python -m agents.ledger check`, also run as a test) that confirms every ID cited exists, every shipped change has a deploy entry, and every kept change has an after measurement. The ledger should be the first thing the researcher reads at the start of a run, so the loop has memory across nights.

### The lab on the site

Anna wants this work to be visible. Add a public page, for example `/lab`, that renders the `lab/` folder and the deploy log in the site's own voice:

- **What the agents found:** findings, newest first, each with its evidence and whether a reviewer agreed.
- **What they think is worth doing:** open opportunity analyses and the manager analyst's current priorities, with its reasons.
- **How we know:** the latest eval scores (section 6) and how they have moved over time.
- **What changed because of it:** the improvement ledger as a timeline, each entry showing the chain from behaviour to result, including the reverts.
- **Who visited:** a short gallery of agent visits by persona, with where each one got stuck.
- **The cast:** the roster of agent roles (section 5), each with one line on its job and what it can touch.

Rules for the page:
- **Clearly labelled as agents' work,** with the honest caveat from section 2 stated plainly on the page: agents are a proxy, and human behaviour is ground truth.
- **Nothing private.** Human visitors appear only in aggregate. Never publish a human visitor's thought or any text they typed. No keys, no internal hostnames, no raw transcripts; only the committed digests.
- **Fits `spirit.md`,** warm and matter-of-fact. It is an exhibit, not a dashboard.
- Rendered on the server from the committed files, so it changes only when a deploy ships it, and every change to it went through a pull request and the release manager. Tested with Playwright, including 375×812.
- Anna has asked for this, so it may ship overnight through the release manager, once it passes those rules. Link to it from the site's footer, not the walkthrough; whether it joins the walkthrough is Anna's call.

---

## 5. The cast of agents

Anna wants this to be ambitious about the kinds of agents in the system. The student, the researcher and the release manager are a starting cast. As the night goes on, **invent new roles where they make the loop better, more honest or more legible**, and justify each one.

### A role card for every role

Each role gets a file `agents/roles/<role>.md` before it gets code, so Anna can see at a glance what each agent is and what it can touch:

- **Job:** one sentence. Which side it is on (users, researchers, shipping, or oversight).
- **Why it exists:** what goes wrong or stays unknown without it.
- **Tools:** the exact list, and what each one can reach.
- **Can touch / cannot touch:** files, data, network hosts, the live site.
- **Model and budget:** model, effort, max calls, spend per run.
- **Artifact it leaves:** the kind and ID prefix from section 4.
- **Who checks it:** which role or person reviews its output.
- **Agentic or deterministic:** whether a model is needed at all, and why (see the release manager in M3).

`agents/README.md` keeps the roster as a table generated from the cards, and the lab page shows it.

### Roles worth considering

These are suggestions, not orders. Build the ones that earn their place; add your own.

- **More visitors, up and down the ladder.** A true novice, an aspiring analyst, a sceptic who doubts every claim, someone in a hurry on a phone (375×812), an expert who skims, someone who reads English as a second language, a visitor who arrives via a deep link instead of the home page. Differences that matter for teaching, not costume changes.
- **Analysts writing opportunity analyses.** Beyond reporting findings, researchers write opportunity analyses: "here is a chance to move visitors up the ladder, here is the evidence, here is roughly what it would take". Several analysts with different lenses can work in parallel, for example one on the floor (novices dropping before A), one on the climb toward B, one on accessibility and mobile.
- **A manager analyst.** Decides what gets worked on. It reads the open opportunities, the ledger (what was already tried and what happened), the latest evals and the remaining budget, and writes a prioritisation: a ranked list with the reasoning (impact on the floor first, then the climb; confidence; effort; risk), what it chose not to do and why, and which opportunity goes to the experiment designer next. It does not write opportunities itself, so it can judge them fairly. Anna can overrule it in the morning, and its reasoning is public on the lab page.
- **A reviewer (the sceptic on the research side).** Reads a finding cold, without the researcher's reasoning, and tries to knock it down: is the evidence real, is the sample big enough, is this an agent artefact a human would never hit? No finding drives a change until a review says it holds. This is the most important new role; build it early.
- **An experiment designer.** Turns a reviewed finding into a testable change: the hypothesis, the metric, how many visits before and after, and what result would count as a failure. Writes the plan into the ledger as `proposed` before anything is built.
- **An improver.** Implements the change on a branch, in small diffs, citing the finding. It never deploys; it hands over to the release manager.
- **A curator.** Writes the public digests and lab page entries from the raw artifacts, in the site's voice, and applies the privacy rules above. Keeps the public story accurate and short.
- **An auditor.** Checks the guardrails, not the site: every agent event is labelled, spend is under the cap, no blocked host was reached, no key appears in any file, the ledger checker passes. Runs before each deploy and at the end of the night; its report goes in the morning summary.
- **A conductor.** Runs one turn of the loop in order (visit, research, review, design, improve, ship, re-visit, record). Probably deterministic code, not a model: say why either way.

### New roles stay inside the fence

A new role never gets more access than section 7 allows, and no new role can deploy except through the release manager. If a role you want would need more, write the role card anyway, mark it "needs Anna", and move on.

### Your own subagents while building

Separately from the agents in the product, use Claude Code's own subagents during the build where they help: running independent work in parallel (one writes tests while another writes a role card), or an independent review of a diff by a subagent that hasn't seen your reasoning. Keep the two kinds distinct in the docs: **product agents** are run by our Python harness as part of the loop and spend the $25 budget; **build subagents** are helpers Claude Code uses to write the code. In the lab notebook, note which build subagents you used and for what, so Anna can see how that works too.

---

## 6. Evals: how we know it's working

What this charter really defines is an approach to evals. The loop can only improve the site if it can tell better from worse, so the evals are as much a product as the agents. Anna cares about three things, and they are the backbone of this section.

### Principles for every eval

- **Separate judges.** An evaluator never judges its own work or work it helped produce. Evaluators are their own roles with their own role cards and prompts, run in a fresh context, and do not see the reasoning or hypothesis behind a change, only the site or the artifact.
- **Deterministic where possible.** If a script can check it (a link returns 200, two boxes overlap), use a script. Use a model only for judgement a script can't make.
- **Measure the noise.** Model judges vary. Run each model-based eval at least three times on the same target and report the spread. A change counts as a real improvement only if it moves a score by more than that spread.
- **Anchored and versioned.** Each eval lives in `evals/<suite>/` with its rubric, prompts and a version number. Each rubric has a few examples scored by hand as anchors; check the judge agrees with them before trusting it. Changing a rubric bumps the version, and scores from different versions are never compared directly.
- **Evals share the budget.** Evaluator visits count against the $25 cap and the pacing rules for the live site (section 7). Prefer the local app for before-and-after runs. Measure what one full eval cycle costs and put it in the morning report, so Anna can set the budget for future nights.
- **Results are artifacts.** Each run is an `E-<n>` artifact (section 4), cited in the ledger and shown on the lab page. One command runs a suite: `python -m evals.run --suite education|ledger|site --base-url URL`.

### Eval 1. Educational success

*Does the site take people up the ladder (section 2)?*

- **Who runs it:** a panel of evaluator agents, separate from the user agents, with varying experience in data analysis: at least a true novice, someone with a little exposure (spreadsheets, a dashboard at work), a working analyst who writes SQL, and a seasoned statistician who thinks like Box.
- **What they do:** each visits the site in a real browser (labelled `agent_persona=evaluator_<level>`), then: answers the rung checks for its level, scored against the rubrics; and rates the site from its own point of view against a rubric: is each rung explained clearly for someone like me, is the next rung inviting, is anything wrong or misleading (the experienced evaluators should catch technical errors), and does the site say honestly what its numbers leave out. Each score is 1 to 5 with a justification quoting the page.
- **How it's read:** never as one average. Report per evaluator, floor first: a change that helps the statistician but lowers the novice's score is a regression (section 2).
- **When it runs:** a baseline at the start of the night, before and after every experiment, and at the end of the night.

### Eval 2. Ledger quality

*Are the changes to the website well scoped and clearly explained?*

- **Who runs it:** the ledger checker (deterministic: every cited ID exists, every shipped change has a deploy, every kept change has an after measurement) and a ledger judge (a model with a rubric).
- **The rubric:** **scoped:** one idea, one pull request, a small diff that does what the entry says and nothing else; **clear:** a novice could read the explanation and understand what changed, why, and what happened; **evidenced:** the opportunity, findings and evals it cites actually support it; **honest:** the verdict matches the numbers, including null and negative results; **traceable:** the chain from behaviour to result is complete.
- **When it runs:** on every new or updated ledger entry, before it appears on the lab page. An entry that fails goes back to its author with the judge's notes.

### Eval 3. Website accessibility

*Is the site easy to enter, clean to look at, and working everywhere?* Run on desktop and at 375×812, mostly deterministic Playwright checks.

- **User-friendly (accessible, easy to enter and navigate):** an automated accessibility scan of every page (axe-core run through Playwright) with no serious or critical violations; every interactive element reachable and usable with the keyboard alone, with a visible focus; text contrast and alt text; and a novice evaluator agent who must find its way into the walkthrough from the home page, and from a deep link, within a few steps.
- **Visually clean (no overlapping boxes, all buttons visible and clickable):** for every visible interactive element, check it lies inside the viewport when scrolled to, is not covered by another element (the element at its centre point is itself), and is at least 44×44 pixels on mobile. Check that content boxes do not overlap unexpectedly and that there is no horizontal scrolling at 375 pixels wide. Save full-page screenshots at both sizes, and have a vision-capable evaluator review them for anything geometry misses.
- **All links and paths work:** crawl every internal link and route from the home page and check each returns 200; click every button and chip and check it does something visible without a console error; check external links and report (but don't block on) failures; check that each walkthrough step can be reached forwards and backwards.
- **Baseline first:** record today's violations at the start of the night, then gate on "no new problems" and pay down the old ones as opportunities.
- **When it runs:** as a **release gate.** The release manager runs this suite against the no-traffic tagged revision before moving any traffic to it (M3). A new failure blocks the deploy, just like a failed smoke test.

### Room to grow

Add evals where they earn their place, each with a role card for its judge, a rubric, anchors and a noise estimate. Good candidates: page speed and weight, copy quality against `spirit.md`, whether agent-traffic labelling is complete, and whether evaluator agents behave like humans where we have human data to compare with.

---

## 7. Guardrails for an unattended night

These are hard limits. If a milestone seems to need crossing one, stop that line of work, write down what you would have done and why, and move on to something else.

**Spending**
- Total Claude API spend for agents tonight: **at most $25**. Track it in a running ledger file (`agents/runs/ledger.csv`) from each run's token usage, and check it before every run. Anna can change this number.
- Per user-agent visit: stop at 40 model calls or 60,000 output tokens.

**Deploys (allowed, through the release manager only)**

Anna has allowed overnight deploys to Cloud Run on these conditions:

- **Labelling ships first.** The first deploy of the night is M2 (agent labelling). No volume of agent visits to the live site until it is live and verified, so agent traffic is never mistaken for humans.
- **Every deploy goes through the release manager** (milestone M3), never an ad hoc `gcloud` command. It deploys one known commit, with the git SHA recorded on the Cloud Run revision.
- **Smoke test after every deploy, roll back on failure.** If any check fails, route all traffic back to the previous revision immediately, confirm the site is healthy again, and log what happened. A rollback is not a failure of the night; a broken site left up is.
- **A deploy log** (`deploys/LOG.md`) with one entry per deploy or rollback: time, revision, commit, the pull request it came from, the reason, the smoke test result.
- **Deploy only the site.** `gcloud run deploy reflection --source . --region us-central1` from a clean checkout of the commit being shipped. Do not change other Cloud Run settings (instances, concurrency, timeouts, environment variables, secrets, the domain), IAM, billing, or any other cloud resource.
- **Copy and design changes ship only if they fit `spirit.md`,** and each one cites the evidence behind it.

**Production code and data**
- Never push to `main` or merge a pull request. What runs in production overnight may therefore be ahead of `main`; the deploy log and the morning report must make that clear, so Anna can review and merge in the morning.
- Pace live visits. The site runs on a single Cloud Run instance (needed for the live stream), so run user agents against the live site one or two at a time, never in a burst. Use the local app (`uvicorn app.main:app`) for anything experimental, and for before-and-after tests of a change before it ships.
- Never delete or modify data in Supabase or BigQuery. Read-only queries only, with BigQuery's `maximum_bytes_billed` set to 1 GB or less per query.
- Run the dbt build only against a dev target, never `--target prod`.

**Secrets and money**
- The agents' Claude key is in `REFLECTION_AGENT_API_KEY`. Read only that variable. Never read, print or log `ANTHROPIC_API_KEY`, never print `.env` contents, and never write any key into a file, transcript, commit or pull request.
- Never click a buy button, never call the Stripe API, never touch checkout code. The shop is off limits until a simulated checkout exists and Anna says so.

**Scope**
- Do not change the event schema beyond the three labelling properties without writing a proposal first. Schema changes are one-way doors (`CLAUDE.md`).
- Do not remove or rename existing events, routes or dbt models. Add alongside them.

---

## 8. Milestones

M0 to M7 are the firm ground. Do them in order, each as its own pull request. After that, use your judgement within the goal, principles and guardrails.

### M0. Get your bearings (no pull request)

Read the project docs. Start the app locally. Confirm the live site loads. Record the starting state in the lab notebook, including the known issue below.

**A known issue worth verifying first:** `app/static/exhibit.js` sends funnel step names `hello` and `event-stream` for steps 1 and 2, but `pipeline/dbt/models/marts/exhibit_funnel.sql` maps only `welcome`/`the-loop`/`stream`. If so, step 1 never gets visitors, and because completion rates are computed relative to step 1, the whole funnel mart may come out empty. The walkthrough-reach metric depends on this model, so fix it early (a small pull request with the mapping and a dbt test).

### M1. The first user agent: the curious student

A hand-written agent: Claude decides, Playwright clicks.

- **Layout:** an `agents/` package with a command-line entry point, the loop, the browser tools, a `personas/` folder of plain-language prompt files, tests, and a gitignored `runs/` folder for output.
- **Command:** `python -m agents.run --persona curious_student [--base-url URL] [--headed] [--max-steps N] [--model ID]`. `--headed` lets Anna watch. The base URL defaults to the local app; the live site must be named explicitly.
- **How it sees the page:** a `look` tool returns the URL, the visible text (capped at about 4,000 characters), and a numbered list of visible interactive elements, tagged in the page with a `data-agent-id` attribute so they can be clicked by number. Screenshots are an optional later experiment.
- **Tools:** `look`, `click(element)`, `type_text(element, text)`, `scroll(direction)`, `go_back`, `wait(seconds)`, `finish(summary)`. JSON schemas with `strict: true`. Errors go back to the model as tool results, never raised.
- **Guardrails in the tool layer:** a browser request allowlist (the base host plus `us.i.posthog.com` and `us-assets.i.posthog.com`, everything else blocked and logged); clicks inside the shop refused; a fresh browser context per visit; `ReflectionAgent/0.1` appended to the user agent.
- **The loop:** written by hand with the Anthropic Python SDK, `anthropic.Anthropic(api_key=os.environ["REFLECTION_AGENT_API_KEY"])`. Append each response's full content unchanged; return all tool results in one message; stop on `finish`, budget, or a `refusal` stop reason. Default model `claude-opus-5-5`, adaptive thinking (leave the `thinking` parameter out), effort `medium`. This model rejects forced `tool_choice`, so steer through the prompt. Enable the server-side refusal fallback. Check current SDK docs for exact parameters rather than relying on memory.
- **Persona:** a second-year student who has heard websites track you but has never seen how (starts at rung 0, should reach A, maybe A+). Reads before clicking, takes the walkthrough, tries what each step offers, leaves an honest thought at step 5, never buys anything, and says out loud when something is confusing.
- **Output per visit:** `transcript.jsonl` (every model call, tool call, result and blocked request, with timestamps), `summary.json` (persona, run ID, model, steps, end reason, the agent's summary, tokens, estimated cost, the PostHog distinct ID), and a final screenshot.
- **Tests:** the tools tested against the local app without any model calls.
- **Done when:** a headed run against the local app reaches step 5, submits a thought and ends with `finish`, for under about $1.

### M2. Label agent traffic (decided: yes)

- The agent sets `window.__reflectionAgent = {persona, run_id}` with Playwright's `add_init_script`.
- In the PostHog `loaded` callback in `index.html`, if that object exists, `posthog.register({is_agent: true, agent_persona, agent_run_id})`. The existing `_onCapture` should then carry them into Supabase's `raw_properties`. Verify that; don't assume it.
- dbt: extract the three as columns in `stg_events` (with `is_agent` defaulting to false) and pass them through `fct_events`. Document them in `schema.yml` and the event table in `architecture.md`. Leave the headline marts unchanged and note the open question of whether they should exclude agents.
- Test it with Playwright per `CLAUDE.md`, including a 375×812 mobile viewport, and confirm human visits are unaffected.

### M3. The release manager

A third kind of agent, and the one that makes overnight deploys safe. Build it before M2's labelling change ships, since that is its first deploy.

- **What it does:** given a branch or commit and a reason, it checks out a clean copy and deploys it as a new revision that receives **no traffic** yet (Cloud Run's `--no-traffic` with a revision tag, which gives the revision its own test URL). It smoke-tests that URL. Only if it passes does it move traffic to the new revision, then smoke-tests the live site again, and either keeps it or rolls back. It appends to `deploys/LOG.md` either way. Visitors never see a revision that failed its first smoke test.
- **Smoke test:** the home page returns 200 and contains "Start the walkthrough"; one warehouse chip endpoint returns rows or a clean cached error; the event WebSocket connects; and one labelled agent visit fires an event that appears in the live stream with `is_agent: true`. Add checks as the site grows. Before moving traffic, it also runs Eval 3 (website accessibility, section 6) against the tagged URL as a release gate, starting with a simple version (link crawl, axe scan, element visibility) and growing.
- **Rollback:** `gcloud run services update-traffic` to route 100% back to the previous revision, then re-run the smoke test to confirm. Record both revisions in the log.
- **How agentic it should be:** the deploy, smoke test and rollback should be deterministic code that always runs the same way. Use a model only where judgement helps, such as reading a failed smoke test and writing the log entry. Explain this choice in `agents/README.md`: it is a good example of when not to hand a step to a model.
- **Done when:** it has shipped M2's labelling, verified it, and logged it; and it has demonstrated a rollback, either a real one or a deliberate test: deploy a revision with an intentional smoke-test failure, confirm it is never given traffic, and log it as a test.

### M4. The container, and a walkthrough for Anna

Anna does not need to build this, but she wants to learn from it afterwards.

- `agents/Dockerfile` on Microsoft's official Playwright Python image, pinned to the tag that matches the pinned `playwright` version. Non-root user. Only `agents/` copied in.
- `agents/run_in_docker.sh` with `--rm`, `--read-only` plus a tmpfs for `/tmp`, `--cap-drop ALL`, `--security-opt no-new-privileges`, memory and CPU limits, the key passed with `-e REFLECTION_AGENT_API_KEY` at run time, and one bind mount for the runs folder. Note that a container reaching the app on the laptop needs `host.docker.internal` as the base URL.
- `agents/DOCKER.md`: a walkthrough written for a data scientist new to containers. Image versus container, what each flag prevents, what the container can and cannot see, why the key is passed at run time, the gap that Docker alone does not restrict which hosts the container reaches (and how an egress proxy would close it), and three small exercises with expected results.
- **Stretch:** build that egress proxy (a proxy container on an internal Docker network that forwards only allowed hosts) and show the browser allowlist is no longer the only line of defence.

### M5. The first researcher agent

An agent on the other side. Given a set of visits, it answers "how far up the ladder do visitors get, and where do they fall off?"

- **Inputs:** visit transcripts (available immediately) and, where present, the warehouse. BigQuery lags by an hour or more and dbt runs daily, so overnight the transcripts and Supabase's `events` table are the fresh sources. Say which source each finding came from.
- **Tools:** read a transcript, list visits, run a read-only SQL query (BigQuery with a bytes cap, or Supabase reads), and `write_report`.
- **Output:** findings as `lab/findings/F-<n>.md` (section 4), each with evidence (transcript quotes, numbers, and the source of each), a hypothesis, and a suggested change; plus a short report `agents/reports/<date>-<topic>.md` that ranks the night's findings by likely impact on the ladder (section 2) and links them by ID.
- It also writes opportunity analyses (`lab/opportunities/O-<n>.md`, section 4) for the most promising ideas.
- It reads `lab/ledger.jsonl` first, so it knows what has already been tried.
- Like the user agent, the loop is hand-written and legible, with its own budget and a role card.

### M6. Artifacts, the ledger and the lab page

- The `lab/` folder, its schemas in `lab/README.md`, digests for the visits so far, and findings from M5 converted to the artifact format.
- `lab/ledger.jsonl` and the `python -m agents.ledger check` checker, with tests.
- Role cards for every role built so far, and the roster in `agents/README.md`.
- The reviewer role (section 5), reviewing M5's findings.
- The `/lab` page from section 4, tested with Playwright on desktop and 375×812, shipped through the release manager.
- **Done when:** a visitor to the live site can open the lab and follow at least one finding back to the visits it came from.

### M7. Evals and the manager analyst

- Eval 1 (educational success) with the evaluator panel, Eval 2 (ledger quality) and the full Eval 3 (website accessibility), per section 6, with rubrics, anchors and noise estimates. A baseline run of all three, published on the lab page.
- The manager analyst, prioritising the open opportunities and handing the top one to the experiment designer.
- **Done when:** the lab page shows a baseline for all three evals, and a prioritisation that cites them.

### M8 onward: close the loop, grow the cast, go further

From here, use your judgement. Some directions, roughly in order of value:

- **Close the loop once, end to end, and record it in the ledger.** Take the manager analyst's top priority, have a reviewer check the evidence, design the experiment, implement the change on a branch, run a small batch of user agents against the local app before and after, ship it through the release manager if the evidence holds, then run the evals and user agents against the live site and compare. The ledger entry should tell the whole story, and the lab page should show it. One fully evidenced, shipped change is worth more than five speculative ones.
- **Grow the cast** (section 5): new visitor personas and new roles, each with a role card and an artifact.
- **The full ladder of users.** Personas spanning rung 0 to B (section 2), varying also in patience, device (one should browse at a 375×812 mobile size) and goal (curious, sceptical, in a hurry). A batch runner that visits with several personas and reports the distribution of rungs reached.
- **The "check your understanding" moment** from section 2, with its rubrics and scoring.
- **A dbt mart for agent visits** that the researcher and later dashboards can use.
- **Make the researcher smarter:** compare personas, track metrics across runs, keep a findings log that persists between nights.

**Big changes are in scope, not only tuning.** If the evals show that a rung is poorly served or missing altogether, the agents may propose and build new content: a new explanation, a new walkthrough step, a reworked step, a new interactive moment. Small pull requests (principle 8) limits the size of each diff, not the ambition of the change: split a big change into a sequence of reviewable pull requests, and record it as one ledger entry. A change that adds or restructures walkthrough steps still goes through review, evals before and after, and the release manager like any other. Finding these gaps is the agents' job; this charter deliberately does not list them.

Anything else that serves the goal and fits the principles is welcome. When in doubt, choose what makes the loop more real and more legible.

### The morning report

Before you stop, write a lab notebook entry for Anna that opens with a short summary: how far up the ladder each persona got, what got built, the cast of roles and what each left behind, the ledger entries from tonight with their status, the eval scores at the start and end of the night, what is live in production that is not yet on `main` (with the deploy log), links to each pull request in the order to review and merge them, total spend against the cap, the auditor's report if one exists, the build subagents you used, what the agents found, what you would do next, and anything you were unsure about or chose not to do. Update `README.md`, `plan.md` and `TODO.md` so they match reality.

---

## 9. Later, not tonight

- **The shopper**, once a simulated checkout exists (no Stripe). Shopping becomes a secondary goal alongside education.
- **Scheduled runs**, so the loop turns daily without anyone starting it.
- **Hosted sandboxes or a GitHub Actions runner** for the agents, compared with Docker.
- **Memory for personas**, so a returning visitor behaves differently from a first-time one.

---

## 10. Starting the night (for Anna)

1. Merge this pull request and `git pull` on `main`.
2. In the repo, `conda activate reflection`, and check `.env` is present so the local app can reach Supabase and BigQuery.
3. Make sure Docker Desktop is running, if you want M4 (the container) tonight.
4. `export REFLECTION_AGENT_API_KEY=...` in the terminal you start Claude Code from.
5. Start Claude Code and tell it: "Read specs/reflection-agents.md and work through it tonight. Open a pull request per milestone. Follow the guardrails exactly. Be ambitious about the cast of agents."
6. Check `gcloud` is logged in and pointed at the `reflection-data` project (`gcloud config list`), since the release manager deploys from your laptop.
7. Run Claude Code in a mode where it can run commands, create branches and push without asking each time, or it will stop at the first approval prompt. The guardrails are what keep it safe: it may push branches, open pull requests and deploy through the release manager, and it never merges.
