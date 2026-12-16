"""The agent loop, with a scripted stand-in for the model. No API calls, no cost.

The fake model "decides" a fixed sequence: look, click the walkthrough button,
finish. That is enough to check the loop's plumbing: tool calls go to the
browser, results come back in one message, the visit ends on finish, and the
transcript, summary and spend ledger are written.
"""

from __future__ import annotations

import json

from anthropic.types import Message, ToolUseBlock, Usage

from agents import loop

from .conftest import CHROMIUM


class FakeModel:
    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        self.messages = self

    def create(self, **request):
        self.requests.append(request)
        step = self.script.pop(0)
        blocks = step(request) if callable(step) else step
        return Message.model_construct(
            id=f"msg_{len(self.requests)}", type="message", role="assistant", model=request["model"],
            content=blocks, stop_reason="tool_use", stop_sequence=None,
            usage=Usage.model_construct(input_tokens=1000, output_tokens=100,
                                        cache_read_input_tokens=0, cache_creation_input_tokens=0),
        )


def tool(name, **inp):
    return ToolUseBlock(id=f"toolu_{name}", type="tool_use", name=name, input=inp)


def click_start(request):
    """Find the walkthrough button's number in the last look result, like the model would."""
    look_result = request["messages"][-1]["content"][0]["content"]
    line = next(l for l in look_result.splitlines() if l.startswith("[") and "start the walkthrough" in l.lower())
    number = int(line.split("]")[0].lstrip("["))
    return [tool("click", thought="That looks like the place to begin.", element=number)]


def test_a_scripted_visit_runs_end_to_end(site_url, tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "RUNS_DIR", tmp_path)
    fake = FakeModel([
        [tool("look", thought="What is this site?")],
        click_start,
        [tool("finish", summary="I started the walkthrough.")],
    ])

    summary = loop.run_visit("curious_student", site_url, client=fake, executable_path=CHROMIUM)

    assert summary["end_reason"] == "finished"
    assert summary["steps"] == 3
    assert summary["agent_summary"] == "I started the walkthrough."
    # 3 calls x (1000 input x $0.10 + 100 output x $0.50) per million tokens
    assert abs(summary["cost_dollars"] - 3 * (1000 * 0.10 + 100 * 0.50) / 1e6) < 1e-9

    run_dir = tmp_path / summary["run_id"]
    events = [json.loads(l) for l in (run_dir / "transcript.jsonl").read_text().splitlines()]
    kinds = [e["kind"] for e in events]
    assert kinds[0] == "start" and kinds[-1] == "end"
    clicks = [e for e in events if e["kind"] == "tool" and e["name"] == "click"]
    assert clicks and not clicks[0]["is_error"]
    assert (run_dir / "final.png").exists()
    assert "curious_student" in (tmp_path / "ledger.csv").read_text()

    # Every request carried the same tools and system prompt (cache-friendly),
    # and each tool result went back in the very next user message.
    assert all(r["tools"] == fake.requests[0]["tools"] for r in fake.requests)
    second = fake.requests[1]["messages"]
    assert second[-1]["role"] == "user" and second[-1]["content"][0]["type"] == "tool_result"


def test_the_visit_stops_at_its_budget(site_url, tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "RUNS_DIR", tmp_path)
    fake = FakeModel([[tool("look", thought="hm")]] * 10)
    summary = loop.run_visit("curious_student", site_url, client=fake, executable_path=CHROMIUM,
                             budget_dollars=0.0002)
    assert summary["end_reason"] == "budget"
    assert summary["steps"] < 10
