# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## If you are an autonomous agent

"Session Start", "Session Handoff" and "Ideas before code" below are for sessions
with Anna at the keyboard. If you
are one of Reflection's agents working on your own (an analyst, researcher,
engineer, or any role in `agents/roles/`), follow these instead:

- **Your rules are the charter, `specs/reflection-agents.md`, and your role file.**
  Where this file and the charter differ, the charter wins. The site's purpose and
  tone are in `spirit.md`; changes to `spirit.md` go to Anna, never directly.
- **Don't stop to ask what to work on** and don't wait for permission to write code
  inside your role. Do record what you did, as an artifact, per the charter.
- **Read little.** `LAB_NOTEBOOK.md` is long: read only its last entry, if any.
  Never read `archive/`.
- **Never touch production data.** Run dbt only with the default `dev` target
  (dataset `reflection_dev`); never `--target prod`, never write to the
  `reflection` dataset, Supabase production or PostHog. Use the agent sandbox
  (`REFLECTION_ENV_FILE=.env.agents`, see `agents/README.md`).
- **Never merge, force-push, or delete branches, tags, history or Cloud Run
  revisions.** Work on a branch and open a pull request.

## Project Overview

Reflection is a website that tracks and analyzes its own usage, then shows you how it did it. See `spirit.md` for project identity, purpose and tone, `architecture.md` for system design, `specs/reflection-agents.md` for the agents' charter, `TODO.md` for open work, and `LAB_NOTEBOOK.md` for decision history. `archive/` holds past plans and drafts: not current, don't follow it.

## Key Principles

- Read `spirit.md` before making design or copy decisions.
- The self-referential loop is the core feature. If it doesn't work, nothing else matters.
- Architecture should mirror a real company's data stack — not a toy.
- Events use structured, typed payloads. Validate at the API layer.
- **One-way doors** (get right early): event schema, data model, tracking contract.
- **Two-way doors** (pick what's fastest): frontend framework, hosting, database product, specific services.

## Developer Context

- The developer is a senior data scientist experienced in Python, SQL, and large-scale data infrastructure. Minimal frontend experience.
- Prefer Python backends and managed services. Minimize ops overhead.
- Frontend may be generated via AI tools, with manual customization as needed.
- **This is a learning project.** Always explain what you're doing and why — walk through commands, code, and infrastructure decisions in enough detail that the developer builds understanding as we go. Don't just do things silently.

## Environment

- **Always use conda** for virtual environments, not venv or pip virtualenvs. The conda environment for this project is `reflection`. Activate with `conda activate reflection`.

If you notice a tool permission being repeatedly approved for a safe, read-only, or routine operation, suggest adding it to `~/.claude/settings.json` under `permissions.allow`.

## Development

The project is built incrementally through milestones — each one should be demo-able. Speed over polish. Commit and push frequently — don't let work pile up locally.

**Ideas before code.** New features start as a working document (under `specs/`) and a line in `TODO.md`. Don't write code until the design is documented and the user asks for implementation.

On every commit and push, check whether `README.md` needs to be updated to reflect the changes.

**Track open work in `TODO.md`.** When new work surfaces during a session — bugs found, features deferred, ideas discussed but not implemented — propose adding them to `TODO.md`. When items are completed, remove them from `TODO.md` entirely — don't use checkboxes. Completed work goes in `LAB_NOTEBOOK.md`, not TODO. The lab notebook records history; `TODO.md` is the living checklist of what's left.

**Always test frontend changes with Playwright** before presenting them. Navigate to the page, verify the snapshot, click interactive elements, and test mobile (375×812). Don't share frontend work without verification.

## Session Start

At the beginning of every conversation, read these files in order before doing anything else:

1. `README.md` — what the project is and current state
2. `TODO.md` — open work
3. `LAB_NOTEBOOK.md` — what happened recently: read the last few entries (the file is oldest first and long), not the whole file
4. `spirit.md` — creative identity, purpose and tone
5. `architecture.md` — system design

Summarize what you learn and what seems like the natural next step, then ask the user what they'd like to work on.

## Session Handoff

When the user is wrapping up a session, document what was done and what's next in `LAB_NOTEBOOK.md`. Include enough context that a fresh conversation can pick up without re-reading the full transcript.
