"""The Reflection Lab: a demo membership with a free and a paid tier.

It exists to give the site a measurable goal next to its educational one:
how many visitors join, which tier they pick, and where they drop off.
It is a demo. Nothing is charged, no card is asked for, and nothing about the
visitor is stored beyond the usual events. The pages say so plainly.

Funnel and events (sent from the pages through PostHog's _onCapture hook, like
every other event on the site):

    join_cta_viewed / join_cta_clicked   the link at the end of the walkthrough
    join_page_viewed                     /join, the two tiers
    plan_selected                        {plan, price}
    checkout_viewed                      /join/checkout (paid tier only)
    enrolled                             {plan, price} on the welcome page
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.routes.pages import templates, tracking_context

router = APIRouter()

PLANS = {
    "free": {
        "id": "free",
        "name": "Lab, free",
        "price": 0,
        "price_label": "free",
        "pitch": "Join the community of people learning how data really works.",
        "includes": [
            "the community forum",
            "one live-data challenge a month",
        ],
    },
    "member": {
        "id": "member",
        "name": "Lab member",
        "price": 12,
        "price_label": "$12 / month",
        "pitch": "Everything in the free tier, and the full course.",
        "includes": [
            "the community forum",
            "every live-data challenge, with worked answers",
            "the full course: from one click to a dashboard, and what the numbers leave out",
            "the dbt models and queries behind this site, explained line by line",
        ],
    },
}


def _page(request: Request, stage: str, plan: dict | None = None) -> HTMLResponse:
    return templates.TemplateResponse("join.html", {
        "request": request, "stage": stage, "plans": PLANS, "plan": plan, **tracking_context(),
    })


@router.get("/join", response_class=HTMLResponse)
async def join(request: Request):
    return _page(request, "plans")


@router.get("/join/checkout", response_class=HTMLResponse)
async def checkout(request: Request, plan: str = "member"):
    if plan not in PLANS:
        return RedirectResponse("/join")
    if PLANS[plan]["price"] == 0:
        return RedirectResponse(f"/join/welcome?plan={plan}")
    return _page(request, "checkout", PLANS[plan])


@router.get("/join/welcome", response_class=HTMLResponse)
async def welcome(request: Request, plan: str = "free"):
    if plan not in PLANS:
        return RedirectResponse("/join")
    return _page(request, "welcome", PLANS[plan])
