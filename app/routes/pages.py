from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.sandbox import SANDBOX_POSTHOG_KEY
from app.services.bigquery_client import get_last_export_time, get_latest_metrics, get_response_count

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def tracking_context() -> dict:
    """What the shared tracking snippet (_tracking.html) needs."""
    return {
        # In the agent sandbox the page never gets the real key (app/sandbox.py).
        "posthog_api_key": SANDBOX_POSTHOG_KEY if settings.sandbox else settings.posthog_api_key,
        "posthog_host": settings.posthog_host,
    }


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    last_export_iso = get_last_export_time()
    metrics = get_latest_metrics()
    response_count = get_response_count()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            **tracking_context(),
            "last_export_iso": last_export_iso or "",
            "dbt_cron_hour_utc": settings.dbt_cron_hour_utc,
            "metrics": metrics,
            "response_count": response_count,
        },
    )
