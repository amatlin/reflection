# The improvement team: agents that make a website better against evals

> **DRAFT for Anna to correct.** Written 2026-12-16 from what Anna talked through by voice on a walk,
> as relayed by the project's coordinator, plus her typed messages that day. Some of it is paraphrase,
> and some of it is filled in by Claude. Nothing in here gets built until Anna has read it and said so.
> Where it says **[Anna?]**, the choice is hers.

This spec sits under the charter (`specs/reflection-agents.md`). The charter says *how* agents
behave: its principles and hard limits. This spec says *what the experiment is*: the setup, the
team, its tools, and how runs are scored and compared. Where the two differ, the charter wins
until Anna changes it.

---

## 1. The question

In Anna's words (from the call):

> "I'd like this project to be about websites that are initialized at some state, and then given a
> set of evals or metrics or some other notion of what is good, the team of agents gets a number of
> chances and a budget to improve the experience of that website."

Reflection is the first website. It is deliberately imperfect: "a toy for us to start with", to
refine the system of agents. The thing we are building is the **system**: a team, its tools, its
rules and its scoring, that could be pointed at another website later.

Her research question, later on the same call:

> "Given some set of evaluations, and constraints, in the name of the number of users, the number
> of team agents that we have, some kind of monetary budget ... how do we go from a website that is
> suboptimal to a website that looks much better? Without any human involvement? And how many
> trials do we need of refinement of evals to get there?"

So there are **two loops**:

- **The inner loop: a run.** The team improves the site against a fixed set of evals, within its
  constraints (visitors, team agents, chances, dollars), **with no human involvement**. Nobody
  approves a step during a run.
- **The outer loop: refining the evals.** After a run, we look at what the team produced. If the
  site "scored well" but isn't actually better, the evals were wrong, and we refine them and run
  again. The second half of the question is **how many outer-loop trials it takes** before the evals
  are good enough that a run, left alone, reliably produces a much better site.

The outer loop is where the human is: Anna reads the result and changes the evals, between runs
only (Anna confirmed this as her current thinking, 2026-12-16). A later experiment could hand that
to an agent too.

The constraints are the experiment's knobs: the evals, the number of visitors, the number and kind
of team agents, the creative freedom, N chances and M dollars.

## 1b. The stance: see what is possible

*From the call, 2026-12-16, for Anna to confirm on reading.* Anna: "my goal is to see what is
possible, with a team of agents that's given a set of principles, guidelines, evaluations, and what
they can do within those constraints ... I think you're being way too careful." On wide latitude:
"Yeah, absolutely. That's the whole point."

So the default is **wide creative freedom**. The team may write new educational content, add new
sections and interactive pieces, rewrite the walkthrough, or restructure the whole site, as long as
it fits `spirit.md` and is scored on the evals. The site's goal is education, so making new
educational material is the main event, not an edge case.

Only a few hard lines remain. They are the ones that keep results trustworthy and production safe:
- **The scorer stays out of the team's reach.** The team can't see, prompt or edit the judges, their visitors or their rubrics.
- **The engineer works in the sandbox,** in a container, never on the live site or production data.
- The charter's hard limits on money, secrets and restorability.

Everything else is a principle or a guideline the team weighs, not a rule it must ask about.

## 2. The setup, as a loop

If you know reinforcement learning, this is close to an episode. If you know A/B testing, it is
close to a sequence of experiments with a holdout.

| Piece | In this project |
| --- | --- |
| **Environment** | The website at a known starting state: a git commit, running locally in the agent sandbox. |
| **Simulated users** | Visitor agents with personas (Maya, the curious student, and more). They use the site through a real browser and never see its purpose. |
| **Goal** | The site's purpose ladder (`spirit.md`, charter section 2): floor first, then the climb. |
| **Score** | The evals and metrics (section 3). Scored by judges *outside* the team. |
| **A chance (a round)** | One full round: a batch of visitors, the analyst and researcher read the results, one change is chosen, the engineer makes it, the next batch tests it (section 5). A run gets **N** of them, for example 10. |
| **Budget** | **M** dollars of model spend for the whole run, all roles included, within the charter's $10 cap. |
| **Outcome** | The site at the end, its score after each chance, and the ledger of what changed and why. |

A **run** starts from a recorded state and ends when the N chances or the M dollars run out, or the
team decides to stop. Runs are cheap and repeatable, so we can set one beside another.

## 3. Two kinds of "good", and who measures them

Anna: *"we have some notion of evals that are not measurable, but also some metrics that are
measurable ... we don't want the internal team agents to be the ones running the evals."*

**Measurable metrics** (deterministic code, no model):
- Visit outcomes from the simulated warehouse: completion of the walkthrough, where visitors stop, errors, time per step.
- Accessibility checks: every page loads, every link and route works, every button is visible and clickable, nothing overlaps, on desktop and at 375×812.

**Judged evals** (a model, with a fixed rubric):
- Educational success: evaluator visitors of different data experience answer the ladder's checks after a visit.
- The site's feel: "interactive and engaging, and authoritative without being too serious."
- Ledger quality: is each change well scoped, clearly explained, honestly reported?

**The separation.** There are two sets of signals:
- **The team's own signals.** The analyst and researcher study visits and write findings. That is the team doing its job: understanding the site and finding opportunities.
- **The official score.** Run by a separate **scorer**, after each chance, with its own visitors and judges that the team can't see, prompt or edit. The team sees the score, not the rubric's inner workings or the judges' visits.

This is a held-out test set. If the team could see and tune against the scorer, it would learn to
please the scorer instead of improving the site (Goodhart's law). The same principle is in the
charter: nobody judges their own work.

**[Anna?]** How much of the scorer's output does the team see after each chance: the scores only, the
scores plus one-line reasons, or nothing until the run ends?

## 4. The team and its toolkits

Each role gets a role card (charter principle 7) before it gets code. Roles are a starting point,
not a fixed cast.

| Role | Job | Toolkit (what it can touch) | Exists today? |
| --- | --- | --- | --- |
| **Visitors** (outside the team) | Use the site in character | Browser tools: look, click, type, scroll, go back, wait, finish. Blocked from production hosts and the shop. | Yes: `agents/loop.py`, one persona |
| **Data analyst** | Understand the website and its visitors' experience across many visits; find opportunities | Read-only SQL on the simulated warehouse; `write_finding` | Built, PR 10, not yet run |
| **User researcher** | Understand individual experiences in depth: why visitors did what they did | Read transcripts and screenshots; exit interviews (asks a visitor follow-up questions in character, after its visit); `write_finding` | No |
| **Product manager / team lead** | Read the channel, decide what to try next, write a brief, spend the budget. Replaces the charter's "manager analyst" | Read the channel and the ledger; `write_brief`; sees remaining N and M; may stop the run | No |
| **Engineer** | Turn a brief into a change on the site | A container with the repo on a branch: shell, file edits, run the site locally, run the accessibility checks, take screenshots of a preview. No production credentials. | No |
| **Scorer** (outside the team) | Score the site after each chance | Its own visitors (evaluator personas), the accessibility scripts, rubric judges | Partly: visitors exist; the rest is new |
| **Release manager** (optional) | Deploy a scored change to the live site | Deploy and rollback, per charter principle 17 | No. **[Anna?]** In or out of the first runs? |

**The team channel.** Researcher and analyst post findings; the PM posts briefs; the engineer posts
what it changed; the scorer posts scores. One append-only file per run, `agents/channel/<run>.jsonl`,
with every entry linked to the entries it came from. It is the run's shared memory and the raw
material for the ledger. Findings already have this shape (PR 10).

## 5. One chance, step by step

1. **Observe.** Visitors visit (a few personas, a few visits each). The warehouse is rebuilt.
2. **Understand.** The analyst and researcher study the visits and post findings with opportunities.
3. **Decide.** The PM reads the channel and the ledger, picks one opportunity, and writes a brief: the change, the rung it should help, the signal it should move, and what would count as failure.
4. **Change.** The engineer builds it on a branch in its container, and runs the site and the accessibility checks locally. A failing check sends it back, at the cost of the engineer's budget, not a chance.
5. **Score.** The scorer runs on the changed site and posts the score next to the previous one.
6. **Keep or revert.** If the score is worse beyond noise, the change is reverted. Either way, the ledger records what happened.

## 6. Where things run

- **This chat (Claude in the project)** is for thinking: specs, design and review.
- **The repo is the handoff.** Specs, role cards, code and results all live in git.
- **Claude Code on Anna's laptop** does the hands-on work: pulling, running agents, building the engineer's container. Anna doesn't copy commands from chat.
- **The engineer runs in a Docker container.** It is the first agent that writes code, so it gets the container the earlier agents didn't need. It mounts a clone of the repo on a branch, has no `.env`, no `.mcp.json` and no cloud credentials, and its network is limited to the hosts it needs. The site it changes runs in the sandbox, so no change reaches visitors unless the release manager ships it.

## 7. What a run reports, and what the outer loop records

The same shape every time, so runs can be compared:
- the starting commit and the ending branch;
- the score after each chance, with the noise level;
- spend per role and per chance;
- the channel and the ledger;
- what the team tried, kept and reverted, and why.

The outer loop keeps its own short record, `specs/evals-log.md`: for each trial, the eval version
used, the run(s) it scored, Anna's verdict on the resulting site ("much better", "better on paper
only", ...), and what changed in the evals for the next trial. Counting those trials is the second
half of the research question.

## 8. What we will vary across runs

- which evals the scorer uses, and their weights;
- the orchestrator's (PM's) freedom over the team itself: fixed roles, or free to rewrite role instructions, add or drop roles, and reallocate budget mid-run (a dial, turned between runs);
- how many visitors per round, and how many rounds per run;
- N (chances) and M (budget);
- the model and effort per role (Haiku by default; does a stronger PM or engineer change the outcome?);
- which roles exist (with or without the researcher, for example).

## 8b. Baselines: is the team worth it?

*From the call, 2026-12-16, for Anna to confirm.* Anna: "the comparison here ... is to have a team
of agents against [Claude Fable 5.2], a really good model. And see what the results are with the
evals or just with the human eye."

Three conditions, each starting from the same site, with the same spirit, evals and budget:

1. **One shot.** The best single model (Claude Fable 5.2 today) improves the site in one go: no
   iteration, no visitor feedback.
2. **Solo with feedback.** The same model alone, iterating with the same rounds of visitor feedback
   the team gets.
3. **The team.** The full team, iterating with feedback.

Judged by the outside scorer and by Anna's own eye, ideally side by side without knowing which site
came from which condition. If (1) matches (3), the team isn't earning its cost yet.

## 8c. Open ideas from the call (not decisions)

- **Keeping metrics comparable while the site changes.** Quizzes mean little for model visitors
  ("a Haiku model will know all of these things"). Candidates: site-specific tasks that only this
  site can answer, an end-of-visit survey or rating, and side-by-side comparisons of old and new
  versions instead of absolute scores.
- **A measurable goal beyond education.** The site could offer a (fake) course or membership in a
  community of learners, with enrolment as the metric: a mock payment step where visitors may drop
  off, and no real Stripe or Shopify. Variants: a deliberately buried link to a paid community, or
  a free community with part of the content.
- **Incentives follow the evals.** Watching how the team's behaviour changes with the metrics it is
  given is itself a result.

## 9. Open questions for Anna

1. Is section 1 your question, in your words? Anything missing?
2. How much of the scorer's output does the team see (section 3)?
2b. **How much free rein does the orchestrator get over the agents' definitions during a run?** Your question from the call: it depends on the goal of the exercise. Suggestion: start with fixed roles, then turn the dial up across runs and compare.
2c. **What is a step?** Proposed above: one round (visitors, analysis, one change, re-test), with about 10 rounds per run. Or several changes per round, or more visits (10–50) before any change?
3. Release manager: in the first runs, or previews only?
4. Starting values for N and M? Suggestion: N = 3 chances, M = $2.
5. Should the PM be allowed to stop a run early?
6. The charter calls the prioritiser a "manager analyst". Rename it to product manager / team lead there too?

## 10. For Claude Code on Anna's laptop

**Do nothing below until Anna has approved this spec** (she will say so, and merge it).
These are steps for *building* the system, so Anna approves them. Once it is built, a run itself
needs no human (section 1).

Then, in order, checking with Anna at each step:
1. `git pull` on `main`. `conda activate reflection`. Install with `python -m pip install -r requirements-agents.txt`.
2. Write role cards (charter principle 7) for the researcher, PM, engineer and scorer, in `agents/roles/`, for Anna to review.
3. Build the team channel and the PM. Run one chance by hand with the existing visitor and analyst, without an engineer, to test the loop.
4. Build the scorer's deterministic part: the accessibility scripts.
5. Build the engineer's container. Explain it to Anna as you go: the Dockerfile, mounts, network and what it can't reach.
6. One full run at N = 1, then compare runs.
