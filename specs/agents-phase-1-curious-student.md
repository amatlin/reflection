# Spec: Reflection agents, phase 1 (the curious student)

Status: draft for Anna's review, 2026-12-15
Implementer: Claude Code, running on Anna's laptop
Related: `plan.md` milestone 6, `architecture.md`, `spirit.md`

## Read this first (for the implementer)

- Read `CLAUDE.md`, `plan.md`, `architecture.md` and `spirit.md` before starting. Their rules apply, especially: use the `reflection` conda environment, explain what you do and why as you go (this is a learning project), test frontend changes with Playwright, and update `README.md`, `plan.md`, `TODO.md` and `LAB_NOTEBOOK.md` with the work.
- Work on a branch and open a pull request per part (A, B, C below). Do not deploy. Anna deploys with `gcloud run deploy`.
- The Claude API key for the agent is in the shell variable `REFLECTION_AGENT_API_KEY`. Read only that variable. Never read, print or log `ANTHROPIC_API_KEY`, and never write any key to a file, a log or a transcript.
- Stop and ask Anna before anything that spends more than about $2 of API usage in one go, before any change to the event schema beyond what Part C describes, and before touching Stripe or the shop.

## Open decision: label agent traffic (Part C)

**Recommended: yes, include it in phase 1. Anna can strike Part C.**

Part C adds three properties to every event an agent causes (`is_agent`, `agent_persona`, `agent_run_id`) and exposes them as columns in dbt. This touches the event schema, which `CLAUDE.md` lists as a one-way door: once agent events are in the warehouse without labels, separating them later is guesswork. Without Part C, parts A and B still work, but agent visits look like human visitors in every metric.

## Goal

See one AI agent use reflection.sh the way a visitor would, end to end: it reads the page, takes the walkthrough, fires an event, runs a warehouse query and an insight question, leaves a thought, and its activity shows up in the live stream and later in BigQuery.

## Out of scope for phase 1

- The shopper persona and any checkout (phase 3).
- The data analyst agent (phase 2).
- Scheduling agents to run unattended.
- Any change to how the site looks to human visitors.

---

## Part A: the agent, run locally

### Layout

```
agents/
  README.md                  how to install, run and read the output
  requirements.txt           anthropic, playwright (pinned)
  run.py                     command-line entry point
  loop.py                    the agent loop (model call, tool dispatch, stop conditions)
  browser.py                 Playwright wrapper and the tools
  personas/
    curious_student.md       the persona's system prompt
  tests/
    test_browser_tools.py    tools tested against a local copy of the site, no model calls
  runs/                      output, one folder per run (gitignored)
```

Keep it plain Python. No agent framework: the point is for Anna to be able to read the loop.

### Command line

```
python -m agents.run --persona curious_student [--base-url URL] [--headed] [--max-steps N] [--model ID]
```

- `--base-url` defaults to `https://www.reflection.sh`. Use `http://localhost:8000` with `uvicorn app.main:app` for local testing.
- `--headed` shows the browser window with a small slow-motion delay, so Anna can watch the agent work. Headless is the default.
- `--max-steps` defaults to 40. A step is one model call.
- `--model` defaults to `claude-opus-5-5`.

### How the agent sees the page

The `look` tool returns plain text, not a screenshot:

1. The URL and page title.
2. The visible text of the page, collapsed whitespace, capped at about 4,000 characters. The walkthrough overlay is the main content when it is open.
3. A numbered list of visible, enabled interactive elements: buttons, links, inputs, textareas and elements with `role="button"`. Each line gives the number, the kind, and its label or placeholder, for example `[7] button "Next"` or `[12] textarea "what do you make of it?"`.

Implement the numbering by running JavaScript in the page that tags each element with a `data-agent-id` attribute, so `click(7)` can find the same element again. Re-number on every `look`. A click or type on a number from an old `look` should fail with a clear message telling the model to look again.

### Tools

Define each tool with a JSON schema, `strict: true` and `additionalProperties: false`.

| Tool | Input | Returns |
| --- | --- | --- |
| `look` | none | The page description above |
| `click` | `element` (int) | What changed: new URL, or "clicked, page did not navigate" |
| `type_text` | `element` (int), `text` (string, at most 500 characters) | Confirmation |
| `scroll` | `direction` ("up" or "down") | Confirmation |
| `go_back` | none | New URL |
| `wait` | `seconds` (1 to 10) | Confirmation. Lets the agent watch the live stream. |
| `finish` | `summary` (string) | Ends the run. The summary is the agent's own account of the visit. |

Tool errors are returned to the model as a `tool_result` with `is_error: true`, never raised.

### Guardrails in the tool layer

These are deliberately simple and are part of what phase 1 teaches.

- **Network allowlist in the browser.** Use Playwright request routing to allow only the base URL's host, `us.i.posthog.com` and `us-assets.i.posthog.com`, and abort every other request. Log each blocked request to the transcript.
- **No purchases.** Refuse a click on any element inside `#strip-shop` or with the class `shop-buy-btn`, returning an error that says the shop is off limits in this phase.
- **Fresh browser each run.** A new browser context per run, so no cookies or PostHog identity carry over between visits.
- **Budget.** Stop at `--max-steps`, and stop if total output tokens exceed 60,000. Either way the run ends with `ended_reason` recorded.
- **User agent.** Append `ReflectionAgent/0.1` to the browser's user agent string so agent visits are identifiable in request logs even without Part C.

### The loop

Write the loop by hand (not the SDK's tool runner) so it is easy to read and log:

1. Start with the persona system prompt and a first user message: "You have just arrived at {base_url}. Use the tools to explore. Call finish when you are done."
2. Call the model. Use the Anthropic Python SDK with `anthropic.Anthropic(api_key=os.environ["REFLECTION_AGENT_API_KEY"])`.
3. Append the full `response.content` to the message history, unchanged. Do not edit or remove earlier messages.
4. Run every `tool_use` block, and send all the results back in one user message.
5. Repeat until `finish` is called, the step or token budget runs out, or `stop_reason` is `refusal`.

Model settings:

- Model `claude-opus-5-5`, adaptive thinking (leave the `thinking` parameter out), `output_config: {"effort": "medium"}`, `max_tokens` 16000.
- Do not set `tool_choice` to `any` or `tool`. This model rejects forced tool use. Use the default and steer with the system prompt.
- Turn on the server-side refusal fallback (beta `server-side-fallback-2026-07-01`, `fallbacks: "default"`) and record in the transcript if it triggered.
- Check the current Anthropic SDK documentation for exact parameter names rather than relying on memory.

### The persona

`agents/personas/curious_student.md`, roughly:

> You are a second-year university student who has heard that every website tracks you but has never seen how. A friend sent you a link to Reflection. You are curious and a little sceptical. You read what is on the page before clicking. You take the walkthrough, try the buttons it mentions, and run at least one warehouse query and one insight question. At the last step you leave a short, honest thought (one to three sentences) in your own words about what you learned or what surprised you. You don't buy anything. When you feel you have seen enough, call finish with a few sentences about your visit.

Keep the persona file short and in plain language. Anna will edit it.

### Output

Each run writes `agents/runs/<UTC timestamp>-<persona>-<run_id>/`:

- `transcript.jsonl`: one line per event (model call, tool call, tool result, blocked request, error), with timestamps.
- `summary.json`: persona, run_id, model, base URL, steps, `ended_reason`, the agent's finish summary, input and output tokens, an estimated cost, and the PostHog distinct ID the browser was given (read it from `posthog.get_distinct_id()` in the page) so the visit can be found in the data.
- `final.png`: a screenshot at the end.

Print a short summary to the terminal at the end, including the run folder and the estimated cost.

### Tests

`agents/tests/test_browser_tools.py` starts the app locally with uvicorn, drives the tools directly with no model calls, and checks that: `look` lists the "Start the walkthrough" button; clicking it opens step 1; `type_text` fills the questionnaire; a request to a host outside the allowlist is blocked; a click on a shop buy button is refused. BigQuery and Supabase may be unreachable locally; the page must still render (the PR 2 fix makes that work).

### Done when

- `python -m agents.run --persona curious_student --headed` against reflection.sh finishes on its own with `ended_reason: finish`, having reached walkthrough step 5 and submitted a thought.
- The agent's events appear in the live stream on the site while it runs.
- The tests pass.
- A typical run costs under about $1. Report the actual figure.

---

## Part B: run the same agent in Docker

Claude Code builds this. Anna wants to learn from it afterwards, so the explanation matters as much as the container.

### Files

```
agents/Dockerfile
agents/run_in_docker.sh
agents/DOCKER.md
```

### Dockerfile

- Base it on Microsoft's official Playwright Python image, pinned to the exact tag that matches the `playwright` version in `agents/requirements.txt`.
- Install `agents/requirements.txt`. Copy only the `agents/` folder.
- Run as the image's non-root user.

### run_in_docker.sh

Builds the image and runs one visit with:

- `--rm`, so the container is deleted afterwards.
- `--read-only`, with a `--tmpfs /tmp` for scratch space.
- `--cap-drop ALL` and `--security-opt no-new-privileges`.
- `--memory 2g --cpus 2` (Chromium needs memory; adjust if needed and say why).
- `--shm-size 1g` if Chromium needs it.
- The key passed with `-e REFLECTION_AGENT_API_KEY`, which copies the value from Anna's shell at run time. It must never be baked into the image.
- One bind mount: `agents/runs` to the container's output folder, so transcripts land on the laptop. Nothing else from the laptop is visible.

### DOCKER.md, the walkthrough for Anna

Written for a data scientist new to containers, in the friendly mentor tone used in `spirit.md`. Cover:

1. Image versus container, explained with this Dockerfile.
2. Each `docker run` flag above: what it prevents and what would break without it.
3. What the container can and cannot see of the laptop, and why the API key is passed in at run time.
4. The gap: Docker alone does not limit which websites the container can reach. The browser allowlist from Part A is enforced inside the agent's own code, so a bug or a malicious page could bypass it. Explain how a real egress control would work (a proxy container on an internal Docker network that only forwards allowed hosts). Do not build it in phase 1; list it as a follow-up.
5. Three short exercises Anna can try, each with the expected result. For example: remove `--read-only` and have the agent write a file outside `/tmp`; mount nothing and confirm the run folder is empty afterwards; try to read `~/.ssh` from inside the container.

### Done when

`./agents/run_in_docker.sh curious_student` completes a visit with the same result as Part A, the transcript appears on the laptop, and `DOCKER.md` exists.

---

## Part C (open decision, recommended): label agent traffic

### Site change (tiny, invisible to humans)

1. In Part A, before the page loads, use Playwright's `add_init_script` to set `window.__reflectionAgent = {persona, run_id}`.
2. In `app/templates/index.html`, inside the PostHog `loaded` callback, if `window.__reflectionAgent` exists, call `posthog.register({is_agent: true, agent_persona: ..., agent_run_id: ...})`. Registered properties are attached to every later event.
3. No backend change is needed. `_onCapture` already copies non-`$` properties into `raw_properties`, so the three properties reach Supabase. Verify this rather than assume it.

### Warehouse change

- `stg_events.sql`: extract `is_agent` (boolean, default false), `agent_persona` and `agent_run_id` from `properties`.
- `fct_events.sql`: pass the three columns through.
- `schema.yml`: document them.
- Do not change `metrics_daily` or other marts yet. Whether headline metrics should exclude agents is a later decision for Anna.

### Docs

Add the three properties to the event schema table in `architecture.md`, and a lab notebook entry explaining the decision.

### Done when

After one agent run, the Supabase `events` rows for that run show `is_agent: true` in `raw_properties`, and after the next export and dbt build, `fct_events` has matching rows with `is_agent = true` and the run's `agent_run_id`. Anna's human visits have `is_agent = false`.

---

## Later phases (outline only, spec each separately)

### Phase 2: the data analyst agent

An agent that is given a run ID and answers "how did the curious student behave?" from the data, then writes a short report: path through the walkthrough, time per step, what it clicked, what it wrote.

- Tools: run a read-only SQL query, list tables, describe a table. Queries must be `SELECT` only, with BigQuery's `maximum_bytes_billed` set low.
- Data latency matters: BigQuery gets events hourly and dbt runs daily, so the analyst may need to read Supabase's `events` table for a run that just happened. Decide this when specifying phase 2.
- Depends on Part C. Without labels the analyst cannot find the agent's events reliably.

### Phase 3: the shopper

Needs a simulated checkout first: a small catalog, a cart, and an order event in the pipeline, with no Stripe involved. Then a shopper persona that browses and decides whether to buy. This is the start of the fake business.

### Follow-ups noted during phase 1

- Real egress control for the Docker setup (proxy container).
- Run the same agent in a hosted sandbox or a GitHub Actions runner, and compare.
- A memory file so a returning student behaves differently from a new one.
