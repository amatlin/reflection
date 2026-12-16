"""The simulated warehouse and the data analyst loop. No API calls, no cost."""

from __future__ import annotations

import json

import pytest

from agents import analyst, loop, warehouse

from .test_loop import FakeModel, tool

RUN_ID = "20261216-192932-curious_student-15e0"


@pytest.fixture
def db(tmp_path):
    """A warehouse built from one fake visit and the events the site saw during it."""
    run_dir = tmp_path / "runs" / RUN_ID
    run_dir.mkdir(parents=True)
    (run_dir / "summary.json").write_text(json.dumps({
        "run_id": RUN_ID, "persona": "curious_student", "model": "claude-haiku-5-5", "effort": "medium",
        "end_reason": "finished", "steps": 2, "seconds": 9.5, "cost_dollars": 0.0004,
        "agent_summary": "I fired an event.", "posthog_distinct_id": "visitor-1",
    }))
    (run_dir / "transcript.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"t": 0, "kind": "start"},
        {"t": 2.0, "kind": "tool", "step": 1, "name": "look", "input": {"thought": "What is this?"},
         "result": "page text", "is_error": False},
        {"t": 5.0, "kind": "tool", "step": 2, "name": "click", "input": {"thought": "Fire it.", "element": 3},
         "result": "clicked", "is_error": False},
        {"t": 9.5, "kind": "end"},
    ]))
    tagged = {"is_agent": True, "agent_persona": "curious_student", "agent_run_id": RUN_ID}
    events = [
        {"id": 1, "timestamp": "2026-12-16T19:29:33+00:00", "event_type": "$pageview", "page_path": "/",
         "visitor_id": "visitor-1", "raw_properties": tagged},
        {"id": 2, "timestamp": "2026-12-16T19:29:38+00:00", "event_type": "fire_event", "page_path": "/",
         "visitor_id": "visitor-1", "raw_properties": {**tagged, "step": 3}},
        {"id": 3, "timestamp": "2026-12-16T19:30:00+00:00", "event_type": "test", "raw_properties": {}},
    ]
    visits, steps = warehouse.read_runs(tmp_path / "runs")
    path = tmp_path / "warehouse.duckdb"
    counts = warehouse.build(path, events, visits, steps)
    assert counts == {"raw_events": 3, "agent_steps": 2, "visits": 1}
    return path


def test_the_warehouse_joins_what_the_site_saw_to_what_the_visitor_did(db):
    con = analyst.connect_read_only(db)
    text, is_error = analyst.run_sql(con, """
        select v.persona, count(e.id) as events, max(s.thought) filter (where s.tool = 'click') as click_thought
        from visits v
        join raw_events e on e.agent_run_id = v.run_id
        join agent_steps s on s.run_id = v.run_id
        group by 1""")
    assert not is_error
    assert "curious_student | 4 | Fire it." in text  # 2 events x 2 steps
    assert analyst.run_sql(con, "select count(*) from raw_events where not is_agent")[0].endswith("1")


@pytest.mark.parametrize("sql", [
    "delete from raw_events",
    "select 1; drop table visits",
    "select * from read_csv('/etc/passwd')",
    "copy visits to 'out.csv'",
])
def test_the_analyst_cannot_change_the_warehouse_or_reach_outside_it(db, sql):
    con = analyst.connect_read_only(db)
    _, is_error = analyst.run_sql(con, sql)
    assert is_error
    assert analyst.run_sql(con, "select count(*) from visits")[0].endswith("1")


def test_a_scripted_analysis_writes_findings_and_a_report(db, tmp_path, monkeypatch):
    monkeypatch.setattr(analyst, "ANALYSES_DIR", tmp_path / "analyses")
    monkeypatch.setattr(loop, "RUNS_DIR", tmp_path / "runs")
    sql = "select count(*) as visits from visits"
    fake = FakeModel([
        [tool("run_sql", question="How many visits?", sql=sql)],
        [tool("write_finding", title="Only one visit", claim="There is one visit so far.", opportunity="Run more visits.",
              evidence_sql=sql, evidence_result="1", run_ids=[RUN_ID], ladder_rung="none",
              evals=["educational_success"], confidence="low")],
        [tool("finish", summary="Too little data yet.")],
    ])

    summary = analyst.run_analysis(db_path=db, client=fake)

    assert summary["end_reason"] == "finished"
    assert summary["findings"] == 1 and summary["queries"] == 1
    # The schema is in the system prompt, and the query result came back to the model.
    system = fake.requests[0]["system"]
    assert system.startswith("# The site's purpose") and "## raw_events (3 rows)" in system
    assert "DRAFT" not in system  # the note to Anna stays out of the prompt
    out = tmp_path / "analyses" / summary["run_id"]
    records = [json.loads(l) for l in (out / "transcript.jsonl").read_text().splitlines()]
    query = next(r for r in records if r["kind"] == "tool" and r["name"] == "run_sql")
    assert query["result"] == "visits\n1" and not query["is_error"]
    finding = json.loads((out / "findings.jsonl").read_text())
    assert finding["title"] == "Only one visit" and finding["run_ids"] == [RUN_ID]
    assert "Only one visit" in (out / "report.md").read_text()
    assert "data_analyst" in (tmp_path / "runs" / "ledger.csv").read_text()


def test_staff_agents_get_the_purpose_from_the_shared_documents_and_visitors_do_not():
    from agents import shared
    context = shared.staff_context()
    assert "all models are wrong" in context            # spirit.md
    assert "### The rungs" in context                   # charter section 2
    assert "Ledger quality" in context                  # charter section 3
    assert "## 4. Principles" not in context            # and nothing more of the charter
    persona = (loop.PERSONAS_DIR / "curious_student.md").read_text()
    assert "rung" not in (loop.SYSTEM_PROMPT + persona).lower()
