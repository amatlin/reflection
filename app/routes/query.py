"""Endpoints for running fixed SQL queries and insights against BigQuery."""

from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException
from google.cloud.bigquery import QueryJobConfig

from app.config import settings
from app.services.bigquery_client import get_client

# The dataset is a setting so the agent sandbox reads its own warehouse.
# Visitors see these queries, so keep them readable.
_DS = f"{settings.bigquery_project or 'reflection-data'}.{settings.bigquery_dataset}"

router = APIRouter(prefix="/api")

# ── Fixed warehouse queries ──

WAREHOUSE_QUERIES: dict[str, str] = {
    "events-by-type": f"""SELECT
  event_name,
  COUNT(*) AS events,
  COUNT(DISTINCT visitor_id) AS visitors
FROM `{_DS}.fct_events`
GROUP BY event_name
ORDER BY events DESC
LIMIT 100""",
    "visitors-this-week": f"""SELECT
  DATE(event_timestamp) AS day,
  COUNT(DISTINCT visitor_id) AS visitors
FROM `{_DS}.fct_events`
WHERE DATE(event_timestamp) >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
GROUP BY day
ORDER BY day DESC""",
    "exhibit-completion": f"""SELECT
  step_name,
  step_number,
  unique_visitors,
  ROUND(completion_rate, 2) AS completion_rate
FROM `{_DS}.exhibit_funnel`
ORDER BY step_number""",
}

# ── Fixed insight queries (hardcoded SQL + display question) ──

INSIGHT_QUERIES: dict[str, dict] = {
    "exhibit-completion": {
        "question": "how many visitors complete the walkthrough?",
        "sql": f"""SELECT
  step_name,
  unique_visitors,
  ROUND(completion_rate, 2) AS completion_rate
FROM `{_DS}.exhibit_funnel`
ORDER BY step_number""",
    },
    "most-common-event": {
        "question": "what's the most common event?",
        "sql": f"""SELECT
  event_name,
  COUNT(*) AS count
FROM `{_DS}.fct_events`
GROUP BY event_name
ORDER BY count DESC
LIMIT 10""",
    },
    "mobile-percentage": {
        "question": "what percentage of visitors are on mobile?",
        "sql": f"""SELECT
  device_type,
  COUNT(DISTINCT visitor_id) AS visitors,
  ROUND(100.0 * COUNT(DISTINCT visitor_id) / SUM(COUNT(DISTINCT visitor_id)) OVER(), 1) AS pct
FROM `{_DS}.fct_events`
GROUP BY device_type
ORDER BY visitors DESC""",
    },
}

# ── Module-level caches (key -> {data, expires_at}) ──

_warehouse_cache: dict[str, dict] = {}
_insight_cache: dict[str, dict] = {}
_CACHE_TTL = 86400  # 24 hours


# ── Helpers ──

def _run_sql(sql: str) -> dict:
    """Execute a SQL query and return results dict."""
    client = get_client()
    job_config = QueryJobConfig()
    job_config.maximum_bytes_billed = 100 * 1024 * 1024  # 100 MB safety limit

    start = time.time()
    job = client.query(sql, job_config=job_config, timeout=10)
    result = job.result(timeout=10)
    duration_ms = int((time.time() - start) * 1000)

    columns = [field.name for field in result.schema]
    rows = []
    for row in result:
        rows.append([_serialize(row[col]) for col in columns])

    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "duration_ms": duration_ms,
    }


def _serialize(val):
    """Convert BigQuery values to JSON-safe types."""
    if val is None:
        return None
    if hasattr(val, "isoformat"):
        return val.isoformat()
    if isinstance(val, (int, float, str, bool)):
        return val
    return str(val)


# ── Endpoints ──

@router.get("/warehouse/{key}")
async def warehouse_query(key: str):
    if key not in WAREHOUSE_QUERIES:
        raise HTTPException(status_code=404, detail=f"Unknown warehouse query: {key}")

    # Check cache
    now = time.time()
    cached = _warehouse_cache.get(key)
    if cached and cached["expires_at"] > now:
        return {**cached["data"], "cached": True}

    sql = WAREHOUSE_QUERIES[key]
    try:
        data = _run_sql(sql)
        data["sql"] = sql
        data["cached"] = False
        _warehouse_cache[key] = {"data": data, "expires_at": now + _CACHE_TTL}
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/insights/{key}")
async def insight_query(key: str):
    if key not in INSIGHT_QUERIES:
        raise HTTPException(status_code=404, detail=f"Unknown insight: {key}")

    # Check cache
    now = time.time()
    cached = _insight_cache.get(key)
    if cached and cached["expires_at"] > now:
        return {**cached["data"], "cached": True}

    entry = INSIGHT_QUERIES[key]
    sql = entry["sql"]
    question = entry["question"]

    try:
        data = _run_sql(sql)
        data["sql"] = sql
        data["question"] = question
        data["cached"] = False

        # Generate Claude summary of the results
        from app.services.claude_client import summarize_results
        data["summary"] = summarize_results(question, data["columns"], data["rows"])

        _insight_cache[key] = {"data": data, "expires_at": now + _CACHE_TTL}
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
