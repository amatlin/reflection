"""The data analyst agent: queries the simulated warehouse and writes findings.

Same shape as the user agent's loop (agents/loop.py): a model, tools, a loop.
What changes is the world it acts on. The user agent acts on a browser; the
analyst acts on a database, through one read-only tool, run_sql, and records
what it learns through write_finding. It works like a human analyst would:
ask a question, query, look at the result, refine, and only then claim
something, with the query that backs it.

    python -m agents.warehouse          # build agents/warehouse.duckdb first
    python -m agents.analyze

Each analysis writes agents/analyses/<analysis_id>/: transcript.jsonl (the
whole conversation, with costs), findings.jsonl (one row per finding),
report.md (the same, for people) and summary.json. Spend goes in the same
ledger as visits, so the $10 cap covers both sides.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic
import duckdb

from .costs import call_cost
from .loop import _append_ledger, _block_to_dict
from .shared import staff_context
from .warehouse import DEFAULT_DB, TABLE_NOTES

AGENTS_DIR = Path(__file__).parent
ROLES_DIR = AGENTS_DIR / "roles"
ANALYSES_DIR = AGENTS_DIR / "analyses"

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_ROWS = 50
MAX_RESULT_CHARS = 6000

LADDER_RUNGS = ["A", "A+", "B", "none"]
EVALS = ["educational_success", "ledger_quality", "accessibility", "feel"]

SYSTEM_PROMPT = """{purpose}

# Your work

You are an analyst on the Reflection website. Simulated visitors (AI agents playing
personas) have used a sandbox copy of the site. Their activity is in a DuckDB warehouse
you can query with run_sql.

{role}

# The warehouse

{schema}"""


# --- tools -----------------------------------------------------------------

def _tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {"type": "object", "properties": properties, "required": required,
                         "additionalProperties": False},
    }


TOOLS = [
    _tool(
        "run_sql",
        f"Run one read-only SQL query (DuckDB dialect) against the warehouse. Returns at most "
        f"{MAX_ROWS} rows as a table. Only SELECT / WITH / DESCRIBE / SUMMARIZE are allowed.",
        {
            "question": {"type": "string", "description": "One sentence: what you want to learn from this query."},
            "sql": {"type": "string"},
        },
        ["question", "sql"],
    ),
    _tool(
        "write_finding",
        "Record one finding: what you now understand about the website and its visitors, the "
        "evidence for it, and the opportunity it opens. Write it only once a query result supports it.",
        {
            "title": {"type": "string", "description": "A short headline."},
            "claim": {"type": "string", "description": "What you now understand, in two or three plain sentences."},
            "opportunity": {"type": "string",
                            "description": "What could be better for visitors, roughly how much it would matter, "
                                           "and what to test or measure next. 'None' if none."},
            "evidence_sql": {"type": "string", "description": "The query whose result supports the claim."},
            "evidence_result": {"type": "string", "description": "What that query returned, briefly."},
            "run_ids": {"type": "array", "items": {"type": "string"},
                        "description": "The visits (run_id) the finding rests on."},
            "ladder_rung": {"type": "string", "enum": LADDER_RUNGS,
                            "description": "Which rung of the site's purpose ladder this affects."},
            "evals": {"type": "array", "items": {"type": "string", "enum": EVALS},
                      "description": "Which of the project's evals this bears on."},
            "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        },
        ["title", "claim", "opportunity", "evidence_sql", "evidence_result", "run_ids", "ladder_rung", "evals", "confidence"],
    ),
    _tool(
        "finish",
        "End the analysis with a short summary: what you looked at, what you found, and what "
        "you would look at next with more data.",
        {"summary": {"type": "string"}},
        ["summary"],
    ),
]

READ_ONLY = re.compile(r"^\s*(select|with|describe|summarize|show)\b", re.IGNORECASE)


def connect_read_only(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Open the warehouse so that no query can change it or reach outside it."""
    return duckdb.connect(str(db_path), read_only=True, config={"enable_external_access": False})


def run_sql(con: duckdb.DuckDBPyConnection, sql: str) -> tuple[str, bool]:
    """Run one query; return (text table, is_error)."""
    sql = sql.strip().rstrip(";")
    if ";" in sql:
        return "One statement at a time, please.", True
    if not READ_ONLY.match(sql):
        return "Only SELECT, WITH, DESCRIBE, SUMMARIZE or SHOW queries are allowed.", True
    try:
        cursor = con.execute(sql)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(MAX_ROWS + 1)
    except duckdb.Error as e:
        return f"{type(e).__name__}: {e}", True
    lines = [" | ".join(columns)]
    for row in rows[:MAX_ROWS]:
        lines.append(" | ".join("NULL" if v is None else str(v) for v in row))
    if len(rows) > MAX_ROWS:
        lines.append(f"(more than {MAX_ROWS} rows; showing the first {MAX_ROWS}. Aggregate or add a LIMIT.)")
    if len(rows) == 0:
        lines.append("(no rows)")
    text = "\n".join(lines)
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + "\n(cut: result too long; select fewer or shorter columns)"
    return text, False


def describe_warehouse(con: duckdb.DuckDBPyConnection) -> str:
    """The schema, as text for the system prompt: tables, notes, columns, row counts."""
    parts = []
    for table, note in TABLE_NOTES.items():
        cols = con.execute(
            "select column_name, data_type from information_schema.columns "
            "where table_name = ? order by ordinal_position", [table]).fetchall()
        count = con.execute(f"select count(*) from {table}").fetchone()[0]
        col_text = ", ".join(f"{c} {t.lower()}" for c, t in cols)
        parts.append(f"## {table} ({count} rows)\n{note}\nColumns: {col_text}")
    return "\n\n".join(parts)


# --- the loop --------------------------------------------------------------

def new_analysis_id(role: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{role}-{secrets.token_hex(2)}"


def run_analysis(
    role: str = "data_analyst",
    db_path: Path = DEFAULT_DB,
    model: str = DEFAULT_MODEL,
    effort: str = "medium",
    max_steps: int = 30,
    budget_dollars: float = 0.50,
    client: anthropic.Anthropic | None = None,
) -> dict:
    # Notes to people in <!-- comments --> are not sent to the model.
    role_text = re.sub(r"<!--.*?-->", "", (ROLES_DIR / f"{role}.md").read_text(), flags=re.S).strip()
    analysis_id = new_analysis_id(role)
    out_dir = ANALYSES_DIR / analysis_id
    out_dir.mkdir(parents=True, exist_ok=True)

    con = connect_read_only(Path(db_path))
    client = client or anthropic.Anthropic(api_key=os.environ["REFLECTION_AGENT_API_KEY"].strip())
    system = SYSTEM_PROMPT.format(purpose=staff_context(), role=role_text, schema=describe_warehouse(con))
    messages: list[dict] = [{"role": "user", "content": "Begin your analysis."}]

    calls, findings = [], []
    spent, end_reason, final_summary = 0.0, "max_steps", None
    started = time.time()

    with open(out_dir / "transcript.jsonl", "w") as transcript:

        def log(kind: str, **data) -> None:
            transcript.write(json.dumps({"t": round(time.time() - started, 2), "kind": kind, **data}) + "\n")
            transcript.flush()

        log("start", analysis_id=analysis_id, role=role, model=model, effort=effort, db=str(db_path))

        for step in range(1, max_steps + 1):
            response = client.messages.create(
                model=model, max_tokens=8192, system=system, tools=TOOLS, messages=messages,
                output_config={"effort": effort}, cache_control={"type": "ephemeral"},
            )
            cost = call_cost(model, response.usage)
            spent += cost["dollars"]
            calls.append({"step": step, **cost})
            log("model", step=step, stop_reason=response.stop_reason, cost=cost,
                content=[_block_to_dict(b) for b in response.content])
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "refusal":
                end_reason = "refusal"
                break
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if not tool_uses:
                messages.append({"role": "user", "content": "Please continue using your tools, or call finish."})
                continue

            results = []
            for use in tool_uses:
                if use.name == "run_sql":
                    text, is_error = run_sql(con, use.input["sql"])
                elif use.name == "write_finding":
                    findings.append({"analysis_id": analysis_id, "n": len(findings) + 1, **use.input})
                    text, is_error = f"Finding {len(findings)} recorded.", False
                elif use.name == "finish":
                    final_summary = use.input["summary"]
                    text, is_error = "Analysis finished.", False
                else:
                    text, is_error = f"Unknown tool {use.name}", True
                log("tool", step=step, name=use.name, input=use.input, result=text, is_error=is_error)
                results.append({"type": "tool_result", "tool_use_id": use.id, "content": text, "is_error": is_error})
            messages.append({"role": "user", "content": results})

            if final_summary is not None:
                end_reason = "finished"
                break
            if spent >= budget_dollars:
                end_reason = "budget"
                break

        log("end", end_reason=end_reason, spent=round(spent, 6), findings=len(findings))
    con.close()

    with open(out_dir / "findings.jsonl", "w") as f:
        for finding in findings:
            f.write(json.dumps(finding) + "\n")
    (out_dir / "report.md").write_text(render_report(analysis_id, final_summary, findings))

    summary = {
        "run_id": analysis_id,  # ledger key; analyses and visits share one ledger
        "persona": role,
        "model": model,
        "effort": effort,
        "end_reason": end_reason,
        "steps": len(calls),
        "seconds": round(time.time() - started, 1),
        "findings": len(findings),
        "queries": sum(1 for _ in _tool_calls(out_dir, "run_sql")),
        "agent_summary": final_summary,
        "tokens": {k: sum(c[k] for c in calls)
                   for k in ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens")},
        "cost_dollars": round(spent, 6),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    _append_ledger(summary)
    return summary


def _tool_calls(out_dir: Path, name: str):
    for line in (out_dir / "transcript.jsonl").read_text().splitlines():
        record = json.loads(line)
        if record.get("kind") == "tool" and record.get("name") == name:
            yield record


def render_report(analysis_id: str, summary: str | None, findings: list[dict]) -> str:
    lines = [f"# Analysis {analysis_id}", "", summary or "(The analyst did not finish.)", ""]
    for f in findings:
        lines += [
            f"## {f['n']}. {f['title']}",
            "",
            f["claim"],
            "",
            f"**Opportunity:** {f['opportunity']}",
            "",
            f"- Rung: {f['ladder_rung']} · Evals: {', '.join(f['evals']) or 'none'} · Confidence: {f['confidence']}",
            f"- Visits: {', '.join(f['run_ids']) or 'none'}",
            f"- Evidence: {f['evidence_result']}",
            "",
            "```sql",
            f["evidence_sql"],
            "```",
            "",
        ]
    return "\n".join(lines)
