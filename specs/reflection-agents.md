# Reflection agents: a charter

Status: direction and principles from Anna, 2026-12-15/16.
For: Claude Code, running unattended on Anna's laptop, over many short runs.
Related: `spirit.md`, `architecture.md`, `CLAUDE.md`. Current step: `specs/first-test.md`, one agent on each side in a sandbox, before any larger run.

This charter has no task list, on purpose. It says what the site is for, how we will know it is getting better, the principles to work by and the limits not to cross. What to build, in what order, and which agents to create are yours to decide. Anna wants to wake up to something that goes above and beyond, and she wants to understand every piece of it.

---

## 1. The idea

Reflection is a website that tracks and analyses its own usage. Agents work on **two sides** of it:

- **Users:** agents that visit the site in a real browser and use it the way people would. Their clicks flow through the same pipeline as human visits.
- **Analysts and researchers:** agents that study what users did, look for opportunities to serve the site's purpose better, decide what is worth doing, and test whether changes worked.

Together they form a **loop**: users visit, analysts learn from the behaviour, the site changes, users visit again, and we see whether it got better. Over time the website evolves toward its purpose, so the purpose has to be explicit.

**Any roles this charter names are only a guideline.** Users, analysts, a manager analyst, evaluators and the rest illustrate the idea. Define, merge, rename or replace roles as you see fit, as long as the principles hold: for example, nobody judges their own work.

## 2. The purpose: a ladder from novice to analyst

> **Reflection takes a visitor with no data background as far as they want to go up one ladder: from being able to explain how one click becomes a number on a dashboard (rung A) to understanding what data analysis really is (rung B): that every event, model and metric is a simplified, chosen picture of what people did, and that analysis is a loop of question, data, and a better question.**

The top of the ladder is George Box's view of analysis, not SQL: *all models are wrong, but some are useful*, and analysis as iterative learning, where a conjecture meets data and the data revises the conjecture. Running a query is mechanics. It sits in the middle of the ladder, as a means, not the summit.

The visitor is the site's own data: what they learn about is what is happening to their own clicks as they read. That is what makes Reflection different from a tutorial. Shopping may come later as a secondary goal; do not optimise for it now.

### The rungs

| Rung | The visitor understands… | An example check |
| --- | --- | --- |
| **0. Arrived** | Nothing yet | None |
| **A. The journey of a click** | That their click is captured, stored, transformed and turned into a number someone looks at, and roughly why each step exists | "You clicked a button a minute ago. Where is that click now, and what had to happen for it to show up in a number on this page?" |
| **A+. The machinery** | The parts of this site's pipeline, what each is for, and how a metric is built from events; they have run a curated query and read its SQL | "Pick one number on this site. Which events is it built from, and what would make it wrong?" |
| **B. What analysis really is** | That an event schema, a model and a metric are each a choice that simplifies reality, so every number leaves something out; and that analysis is a loop of question, data and a better question | "This site counts 'visitors'. What does that number miss about real people, and is it still useful? What would you ask next?" |

Checks test understanding, not recall: each asks the visitor to apply an idea to something on this site. A capable model can recite Box, so judge whether an answer applies the idea, not whether it uses the vocabulary.

### What we optimise

1. **The floor first:** nobody falls off below A. A novice who leaves understanding the journey of a click is a success.
2. **Then the climb:** make each next rung visible and inviting, never required.
3. **Never trade the floor for the ceiling.** A change that gets more visitors to B but loses novices before A is a regression.

### The honest caveat

An AI agent already knows what a data warehouse is, so its "understanding" mostly measures whether the page *contains* a clear explanation, not whether a human would learn from it. Agents are best at finding friction: confusing copy, dead ends, broken buttons, assumed knowledge. They are a **proxy**; human behaviour in the data is ground truth, and every claim must say which it rests on. That caveat is itself a rung B lesson: the agents are a model of visitors, wrong in known ways, and still useful.

---

## 3. How we know it's working: evals

This charter is really an approach to evals. The loop can only improve the site if it can tell better from worse, so evals are as much a product as the agents. Anna cares about four things:

1. **Educational success.** Evaluator agents with varying experience in data analysis, from a true novice to a seasoned statistician, visit the site and rate it from their own point of view, and answer the checks for their level. Read per evaluator, floor first, never as one average.
2. **Ledger quality.** Each recorded change to the website is well scoped and clearly explained: one idea, a change that does what it says and nothing else, an explanation a novice could follow, evidence that supports it, and an honest result, including null and negative ones.
3. **Website accessibility.**
   - **User-friendly:** accessible, easy to enter and easy to navigate.
   - **Visually clean:** no overlapping boxes, all buttons visible and clickable.
   - **Working:** all links and paths work.

   Check on desktop and on a phone-sized screen (375×812). These checks must pass before a change reaches visitors.
4. **The site's feel.** Does the site feel **interactive and engaging, and authoritative without being too serious**? Engaging: visitors want to try things and keep going, and learn by doing rather than only reading. Authoritative: the facts are right and stated with confidence, so visitors believe it. Not too serious: it is warm and human, with room for play that helps understanding. Judged by people at every level of the ladder, since what feels engaging to a novice and to a statistician differs.

How you build them is up to you. Every eval follows these rules:

- **Separate judges.** No agent judges its own work or work it helped produce. Judges see the site or the artifact, not the reasoning behind a change.
- **Deterministic where possible.** If a script can check it, use a script. Use a model only for judgement.
- **Know the noise.** Model judges vary. Measure how much, and claim an improvement only when it is bigger than the noise.
- **Anchored and versioned.** Rubrics are written before scoring, calibrated against examples scored by hand, and versioned. Scores from different versions are not compared directly.
- **Results are artifacts,** published like everything else (section 4).

---

## 4. Principles

**The work**

1. **The purpose decides.** Every change is judged by the ladder, floor first. If a change can't say which rung it helps, it isn't ready.
2. **The loop is the product.** A rough loop that runs end to end beats a polished piece with nothing around it.
3. **Evidence before change.** Every change states a hypothesis, the evals or metrics it should move, the evidence behind it, and the result of testing it before and after.
4. **Creative license.** The agents may redo the website as far as the evals call for, not only adjust what exists. That includes its structure, the walkthrough, the copy and the visual design. New content, new steps and new interactive moments are all in scope when the evidence points there. What makes this safe is the evals, restorability (section 5) and the hard limits, not caution about scope. Keep each pull request reviewable by splitting big changes, not by shrinking the idea.
5. **Spirit first.** In Anna's words, the website should be **interactive and engaging, and authoritative without being too serious.** Visitors learn by doing things, not only by reading; the facts are right and stated with confidence; and there is room for warmth and play, as long as it serves understanding rather than cleverness for its own sake. Site copy and design also fit `spirit.md`: warm, matter-of-fact, no hype. A redesign can change everything about how the site looks and reads, but not its character. If the evidence says `spirit.md` itself should change, propose that to Anna rather than doing it.

**The agents**

6. **Be ambitious about the cast.** Create whatever kinds of agents make the loop better, more honest or more legible: more kinds of visitors, more kinds of analysts, judges, builders and whatever else earns its place. Claude Code's own subagents, used while building, are welcome too. Keep the two kinds distinct, and note which build subagents you used and why.
7. **Every role is legible.** Before an agent role gets code, it gets a short role card that a person can read at a glance. The card covers:
   - its job, and why it exists;
   - its tools, and what it can and cannot touch;
   - its model and budget;
   - the artifact it leaves;
   - who checks its work;
   - whether it needs a model at all.

   Prefer deterministic code wherever judgement isn't needed.
8. **Ideas compete, and someone else chooses.** Analysts write opportunity analyses: the idea, who it helps on the ladder, the evidence, the expected impact, the effort and the risk. Someone who didn't write them, such as a manager analyst, prioritises them and records what it chose not to do and why. Anna can overrule it.
9. **Agents are visitors.** User agents interact only through the browser, like a person.
10. **Label everything.** Every event an agent causes is labelled with `is_agent`, `agent_persona` and `agent_run_id`, so agents are never mistaken for humans in the data. Labelling is live and verified before agents visit the live site in any volume.
11. **Legible over clever.** Hand-written loops, plain Python, small files, no agent frameworks. Anna learns from this code. Explain what you build, including where and how agents run and how they are contained, in docs written for a data scientist new to agents.

**The record**

12. **Every agent leaves a trace.** Each role leaves a durable, human-readable artifact with a stable ID, kept in git and linked to the artifacts it came from. If you can't point at what an agent left behind, it didn't do anything.
13. **A traceable ledger of improvements.** One append-only record where each change to the site can be followed back to the behaviour that motivated it, and forward through the decision, the change, the deploy and the measured result to a verdict. Reverts and failures are recorded as faithfully as wins. The ledger is the loop's memory across runs.
14. **The work is visible on the site.** Findings, the ledger, the cast and eval results show up on the site, in its own voice, clearly labelled as agents' work, with the honest caveat stated. The improvement loop is itself Box's loop in public; let visitors see it, wrong conjectures included.
15. **Write it down.** Keep a lab notebook entry for each run and record judgement calls with their reasoning. Before you stop, open it with a summary for Anna:
    - what is live in production but not yet on `main`;
    - the pull requests, in the order to review them;
    - spend against the cap, broken down by role, and what one full eval cycle cost;
    - how the evals moved;
    - what the agents found and decided;
    - anything you were unsure about.

16. **Each run is one of many.** Anna will do numerous short runs to flesh out the evals, so make runs cheap, repeatable and comparable. Spend where it buys signal: choose the model and effort for each role on purpose, and check whether a cheaper setup gives the same eval signal. Track spend as you go, and when the cap is near, stop cleanly with the record and the report complete rather than mid-step. Report results in the same shape every run, so one run can be set beside another.

**Shipping**

17. **Ship safely or not at all.** Deploys are allowed. Every deploy:
    - ships one known commit;
    - is verified (smoke tests and the accessibility checks) before visitors get it;
    - is rolled back immediately if anything fails;
    - is logged with its commit, reason and result.

    A rollback is not a failure; a broken site left up is.
18. **Small, reviewable pull requests,** each with a clear description. Never merge your own work.

---

## 5. Hard limits

These bound every run. If something you want to do needs crossing one, don't: write down what you would have done and why, and move on.

**Money**
- Total Claude API spend by agents: **at most $10 per run**, tracked from token usage and checked before every agent call. Every agent has its own budget within that, so nothing runs away. Anna can change the cap.
- Never click a buy button, call the Stripe API or touch checkout code.

**Restorability**
- Before changing anything, record the starting point in the lab notebook: the commit on `main`, any checkpoint tag Anna made, and the Cloud Run revision serving traffic.
- Never do anything that would prevent returning to that point: no force pushes, no deleting or rewriting branches, tags or history, no deleting Cloud Run revisions. Data can't be rolled back, which is one more reason data stays read-only and agent events stay labelled.

**Production**
- Never push to `main` or merge. Production may run ahead of `main` after a run; say so clearly.
- Deploy only the site, and only from a clean checkout of a known commit. Change no Cloud Run settings, environment variables, secrets, domain, IAM, billing or other cloud resource.
- Pace live visits: the site runs on a single instance, so visit the live site one or two agents at a time, never in a burst. Experiment against the local app.

**Data**
- Agents run against the agent sandbox (`SANDBOX=true`: no PostHog, a separate Supabase project, BigQuery read-only; see `specs/first-test.md`), never writing to production data. Don't run dbt against production during agent work.
- Never delete or modify data in production Supabase or BigQuery. Read-only queries, with BigQuery's `maximum_bytes_billed` at 1 GB or less.
- Don't change the event schema beyond the three agent labels without a written proposal: schema changes are one-way doors (`CLAUDE.md`). Don't remove or rename existing events or dbt models, since they are the data contract. Pages and routes may change in a redesign, as long as old URLs redirect to their new home.
- No SQL sandbox: visitors never type their own SQL.
- On the public site, human visitors appear only in aggregate. Never publish a human visitor's text, a key, an internal hostname or a raw transcript.

**Secrets**
- The agents' key is in `REFLECTION_AGENT_API_KEY`. Read only that. Never read, print or log `ANTHROPIC_API_KEY` or `.env` contents, and never write a key into any file, transcript, commit or pull request.
- Agents run with the least access they need, and their browsing is limited to the site and the hosts it needs.

---

## 6. Starting a run (for Anna)

1. Merge this pull request and `git pull` on `main`.
2. In the repo, `conda activate reflection`, and check `.env` is present so the local app can reach Supabase and BigQuery.
3. Start Docker Desktop, so the agents can run in containers if Claude Code chooses to.
4. `export REFLECTION_AGENT_API_KEY=...` in the terminal you start Claude Code from.
5. Check `gcloud` is logged in and pointed at the `reflection-data` project (`gcloud config list`), since deploys run from your laptop.
6. Start Claude Code in a mode where it can run commands, create branches and push without asking each time, and tell it: "Read specs/reflection-agents.md. Work by its principles, stay inside its hard limits, and be ambitious."
