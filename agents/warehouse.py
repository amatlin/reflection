"""Build the simulated warehouse: a local DuckDB file the analyst agent queries.

In production, events flow PostHog -> BigQuery -> dbt -> marts, and an analyst
writes SQL against the warehouse. The sandbox has no PostHog export and no
BigQuery dataset of its own, so this script plays the part of the batch export:
it copies the raw material into one DuckDB file, agents/warehouse.duckdb.

Three tables, all rebuilt from scratch each time (like a full refresh):

- raw_events   every event the site recorded in the sandbox Supabase project:
               the same rows the live event stream shows, one per pageview,
               click or walkthrough step. agent_run_id / agent_persona are
               lifted out of raw_properties, where the page's agent tagging
               put them.
- agent_steps  one row per tool call a user agent made, from its transcript,
               with the agent's own thought at that moment. Real analytics
               never has this column; a simulator does.
- visits       one row per user-agent visit, from its summary.json: persona,
               model, steps, seconds, cost, how it ended, its own summary.

Joining raw_events.agent_run_id to visits.run_id ties what the site saw to what
the visitor did and thought.

    REFLECTION_ENV_FILE=.env.agents python -m agents.warehouse

DuckDB is an in-process database: a single file, no server, SQL close to
BigQuery's. It reads production nothing; it only reads the sandbox.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import duckdb

AGENTS_DIR = Path(__file__).parent
RUNS_DIR = AGENTS_DIR / "runs"
DEFAULT_DB = AGENTS_DIR / "warehouse.duckdb"

# Long tool results (a whole page of text from `look`) are cut to keep the
# table readable and query results small enough to hand to a model.
MAX_RESULT_CHARS = 2000


def fetch_sandbox_events(env_file: str = ".env.agents", production_env_file: str = ".env") -> list[dict]:
    """Read every row of the sandbox Supabase `events` table, read-only.

    Refuses to read if the settings look like production: the warehouse is
    for agent traffic only.
    """
    from dotenv import dotenv_values
    from supabase import create_client

    env = dotenv_values(env_file)
    prod = dotenv_values(production_env_file) if Path(production_env_file).exists() else {}
    url, key = env.get("SUPABASE_URL") or "", env.get("SUPABASE_ANON_KEY") or ""
    if (env.get("SANDBOX") or "").lower() != "true":
        sys.exit(f"{env_file} does not say SANDBOX=true; refusing to read events from it.")
    if not url or not key:
        sys.exit(f"{env_file} needs SUPABASE_URL and SUPABASE_ANON_KEY.")
    if url == (prod.get("SUPABASE_URL") or ""):
        sys.exit(f"SUPABASE_URL in {env_file} is the production project; refusing.")

    client = create_client(url, key)
    rows, page = [], 1000  # Supabase returns at most 1000 rows per request
    while True:
        batch = (client.table("events").select("*").order("id")
                 .range(len(rows), len(rows) + page - 1).execute().data)
        rows.extend(batch)
        if len(batch) < page:
            return rows


def read_runs(runs_dir: Path = RUNS_DIR) -> tuple[list[dict], list[dict]]:
    """Visits and their tool calls, from the run folders on disk."""
    visits, steps = [], []
    for summary_path in sorted(runs_dir.glob("*/summary.json")):
        summary = json.loads(summary_path.read_text())
        visits.append(summary)
        transcript = summary_path.parent / "transcript.jsonl"
        if not transcript.exists():
            continue
        call = 0
        for line in transcript.read_text().splitlines():
            record = json.loads(line)
            if record.get("kind") != "tool":
                continue
            call += 1
            inp = dict(record.get("input") or {})
            steps.append({
                "run_id": summary["run_id"],
                "step": record.get("step"),
                "call": call,
                "seconds": record.get("t"),
                "tool": record.get("name"),
                "thought": inp.pop("thought", None),
                "input": json.dumps(inp),
                "result": str(record.get("result", ""))[:MAX_RESULT_CHARS],
                "is_error": bool(record.get("is_error")),
            })
    return visits, steps


SCHEMA = """
create table raw_events (
    id bigint, timestamp timestamptz, event_type varchar, page_path varchar,
    element_id varchar, element_tag varchar, element_text varchar, visitor_id varchar,
    raw_properties json, is_agent boolean, agent_persona varchar, agent_run_id varchar
);
create table agent_steps (
    run_id varchar, step integer, call integer, seconds double, tool varchar,
    thought varchar, input json, result varchar, is_error boolean
);
create table visits (
    run_id varchar, persona varchar, model varchar, effort varchar, end_reason varchar,
    steps integer, seconds double, cost_dollars double, agent_summary varchar,
    visitor_id varchar
);
"""

TABLE_NOTES = {
    "raw_events": "Every event the site recorded in the sandbox (Supabase events table). "
                  "Agent visits carry agent_run_id = visits.run_id.",
    "agent_steps": "One row per tool call a user agent made, with its thought at that moment. "
                   "step = model turn; call = order within the visit.",
    "visits": "One row per user-agent visit. visitor_id = raw_events.visitor_id for that visit.",
}


def build(db_path: Path, events: list[dict], visits: list[dict], steps: list[dict]) -> dict:
    """Write the three tables to a fresh DuckDB file. Returns row counts."""
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    con.execute(SCHEMA)
    for table, note in TABLE_NOTES.items():
        con.execute(f"comment on table {table} is '{note}'")

    for e in events:
        props = e.get("raw_properties") or {}
        con.execute(
            "insert into raw_events values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [e.get("id"), e.get("timestamp"), e.get("event_type"), e.get("page_path"),
             e.get("element_id"), e.get("element_tag"), e.get("element_text"), e.get("visitor_id"),
             json.dumps(props), bool(props.get("is_agent", False)),
             props.get("agent_persona"), props.get("agent_run_id")],
        )
    for s in steps:
        con.execute("insert into agent_steps values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [s["run_id"], s["step"], s["call"], s["seconds"], s["tool"], s["thought"],
                     s["input"], s["result"], s["is_error"]])
    for v in visits:
        con.execute("insert into visits values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [v.get("run_id"), v.get("persona"), v.get("model"), v.get("effort"),
                     v.get("end_reason"), v.get("steps"), v.get("seconds"), v.get("cost_dollars"),
                     v.get("agent_summary"), v.get("posthog_distinct_id")])
    counts = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLE_NOTES}
    con.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Build agents/warehouse.duckdb from the sandbox.")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--env-file", default=os.environ.get("REFLECTION_ENV_FILE", ".env.agents"))
    args = parser.parse_args()

    events = fetch_sandbox_events(args.env_file)
    visits, steps = read_runs()
    counts = build(Path(args.db), events, visits, steps)
    print(json.dumps({"db": args.db, **counts}, indent=2))


if __name__ == "__main__":
    main()
