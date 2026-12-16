"""The agent loop, written by hand.

This is the whole of "an agent": a model, a set of tools, and a loop.

    1. Send the conversation so far to the model, with the tools it may use.
    2. The model replies, usually asking to use one or more tools.
    3. Run those tools in the browser and send the results back.
    4. Repeat until the model calls `finish`, or a limit is hit.

Everything the model knows about the visit is in `messages`. Nothing is
hidden: the transcript this writes is the conversation itself, plus costs.
"""

from __future__ import annotations

import json
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic

from .browser import AgentBrowser
from .costs import call_cost
from .tools import TOOLS, run_tool

AGENTS_DIR = Path(__file__).parent
PERSONAS_DIR = AGENTS_DIR / "personas"
RUNS_DIR = AGENTS_DIR / "runs"

DEFAULT_MODEL = "claude-haiku-5-5"

SYSTEM_PROMPT = """You are visiting a website in a real web browser, playing the visitor
described below. Act as that person would: read, click, type and scroll through the
tools you have. You can only see the page by calling look, and only act through the
other tools. Look again after anything that changes the page.

Stay in character. Your thoughts are recorded so the site's makers can learn where
visitors get confused, so be honest and specific about what is clear and what is not.

When you are done, or would leave, call finish with a short summary in your own words.

{persona}"""


def new_run_id(persona: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{persona}-{secrets.token_hex(2)}"


def _block_to_dict(block) -> dict:
    return block.model_dump(mode="json", exclude_none=True) if hasattr(block, "model_dump") else dict(block)


def run_visit(
    persona: str,
    base_url: str,
    model: str = DEFAULT_MODEL,
    effort: str = "medium",
    max_steps: int = 40,
    budget_dollars: float = 0.50,
    headed: bool = False,
    executable_path: str | None = None,
    client: anthropic.Anthropic | None = None,
) -> dict:
    """Run one visit. Returns the summary, which is also written to disk."""
    persona_text = (PERSONAS_DIR / f"{persona}.md").read_text()
    run_id = new_run_id(persona)
    out_dir = RUNS_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # The agents' own key, kept separate from any other Claude key on the machine.
    client = client or anthropic.Anthropic(api_key=os.environ["REFLECTION_AGENT_API_KEY"].strip())
    system = SYSTEM_PROMPT.format(persona=persona_text)
    messages: list[dict] = [
        {"role": "user", "content": f"You have just opened {base_url} in your browser. Begin."}
    ]

    calls: list[dict] = []
    spent = 0.0
    end_reason = "max_steps"
    final_summary = None
    started = time.time()

    with AgentBrowser(base_url, persona, run_id, headed=headed, executable_path=executable_path) as browser, \
            open(out_dir / "transcript.jsonl", "w") as transcript:

        def log(kind: str, **data) -> None:
            transcript.write(json.dumps({"t": round(time.time() - started, 2), "kind": kind, **data}) + "\n")
            transcript.flush()

        log("start", run_id=run_id, persona=persona, model=model, effort=effort, base_url=base_url)

        for step in range(1, max_steps + 1):
            response = client.messages.create(
                model=model,
                max_tokens=4096,
                system=system,
                tools=TOOLS,
                messages=messages,
                output_config={"effort": effort},
                # Cache the conversation so far: each step re-sends everything
                # before it, and cached tokens cost a tenth as much.
                cache_control={"type": "ephemeral"},
            )
            cost = call_cost(model, response.usage)
            spent += cost["dollars"]
            calls.append({"step": step, "stop_reason": response.stop_reason, **cost})
            log("model", step=step, stop_reason=response.stop_reason, cost=cost,
                content=[_block_to_dict(b) for b in response.content])

            # The reply goes back into the conversation unchanged, thinking included.
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "refusal":
                end_reason = "refusal"
                break

            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if not tool_uses:
                # The model answered without acting. Nudge it once per step.
                messages.append({"role": "user", "content": "Please continue using your tools, or call finish."})
                continue

            results = []
            for use in tool_uses:
                text, is_error = run_tool(browser, use.name, use.input)
                log("tool", step=step, name=use.name, input=use.input, result=text, is_error=is_error)
                results.append({"type": "tool_result", "tool_use_id": use.id, "content": text, "is_error": is_error})
                if use.name == "finish":
                    final_summary = use.input.get("summary")
            # All results for one reply go back together, in one message.
            messages.append({"role": "user", "content": results})

            if final_summary is not None:
                end_reason = "finished"
                break
            if spent >= budget_dollars:
                end_reason = "budget"
                break

        browser.screenshot(str(out_dir / "final.png"))
        for blocked in browser.blocked_requests:
            log("blocked_request", **blocked)
        distinct_id = browser.posthog_distinct_id()
        log("end", end_reason=end_reason, spent=round(spent, 6))

    summary = {
        "run_id": run_id,
        "persona": persona,
        "model": model,
        "effort": effort,
        "base_url": base_url,
        "end_reason": end_reason,
        "steps": len(calls),
        "seconds": round(time.time() - started, 1),
        "agent_summary": final_summary,
        "posthog_distinct_id": distinct_id,
        "blocked_requests": len(browser.blocked_requests),
        "tokens": {
            key: sum(c[key] for c in calls)
            for key in ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens")
        },
        "cost_dollars": round(spent, 6),
        "cost_per_step": round(spent / max(len(calls), 1), 5),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    _append_ledger(summary)
    return summary


def _append_ledger(summary: dict) -> None:
    """One line per visit in runs/ledger.csv: the running record of spend."""
    path = RUNS_DIR / "ledger.csv"
    fields = ["run_id", "persona", "model", "effort", "end_reason", "steps", "cost_dollars"]
    new = not path.exists()
    with open(path, "a") as f:
        if new:
            f.write(",".join(fields) + "\n")
        f.write(",".join(str(summary[k]) for k in fields) + "\n")


def total_spent() -> float:
    path = RUNS_DIR / "ledger.csv"
    if not path.exists():
        return 0.0
    lines = path.read_text().strip().splitlines()[1:]
    return sum(float(line.rsplit(",", 1)[1]) for line in lines if line)
