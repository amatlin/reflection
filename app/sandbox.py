"""Guard rails for the agent sandbox.

The agent sandbox lets AI visitors use a local copy of the site without
writing anything to production. Production has three places that receive data:

- PostHog (event capture). In the sandbox the page gets a placeholder PostHog
  key, and the agent's browser blocks PostHog's ingestion host, so no event
  leaves the laptop. PostHog's script still loads, because the page relies on
  it to hand every event to our own backend (the `_onCapture` hook).
- Supabase (the live event stream). The sandbox uses a second Supabase
  project, so the agent's events and thoughts land there.
- BigQuery (the warehouse). The site only ever reads from it (the query and
  insight chips), so the sandbox may read production BigQuery as is.

When the app starts with SANDBOX=true, check_sandbox() compares its settings
with the production settings in .env and refuses to start if anything would
write to production. A mistake here would quietly mix agent traffic into real
data, so we fail loudly instead. See specs/first-test.md.
"""

from __future__ import annotations

import re
from pathlib import Path

from dotenv import dotenv_values

# What the page gets instead of the real PostHog key in the sandbox.
SANDBOX_POSTHOG_KEY = "phc_sandbox_no_capture"

# A Supabase API URL is a bare origin such as https://<project-ref>.supabase.co.
# The example placeholder, quotes, spaces or a dashboard link with a path all fail
# later as an unreadable DNS or HTTP error, so we catch them here.
SUPABASE_URL_PATTERN = re.compile(r"^https?://[a-z0-9.-]+(:[0-9]+)?/?$")


class SandboxError(RuntimeError):
    pass


def problems(settings, production_env: dict) -> list[str]:
    """Return a list of reasons these settings are not a safe sandbox."""
    found = []
    url = settings.supabase_url
    if not url:
        found.append("SUPABASE_URL is empty: point it at the sandbox Supabase project")
    elif url == (production_env.get("SUPABASE_URL") or ""):
        found.append("SUPABASE_URL is the production project (same as in .env)")
    elif not SUPABASE_URL_PATTERN.match(url):
        found.append(f"SUPABASE_URL does not look like https://<project-ref>.supabase.co (got {url!r}): "
                     "copy the Project URL from the sandbox project (Project Settings > Data API)")
    key = settings.supabase_anon_key
    if not key:
        found.append("SUPABASE_ANON_KEY is empty: the site reads and writes events with it "
                     "(Supabase dashboard > Project Settings > API Keys > the publishable key, or the legacy anon key)")
    elif "<" in key or key.strip() != key or key.startswith(("'", '"')):
        found.append("SUPABASE_ANON_KEY looks like a placeholder or has quotes/spaces around it")
    if settings.stripe_secret_key:
        found.append("STRIPE_SECRET_KEY is set; the sandbox has no shop")
    return found


def check_sandbox(settings, production_env_path: str = ".env") -> None:
    """Raise SandboxError if sandbox mode is on but settings would write to production."""
    if not settings.sandbox:
        return
    production_env = dotenv_values(production_env_path) if Path(production_env_path).exists() else {}
    found = problems(settings, production_env)
    if found:
        raise SandboxError("Refusing to start the agent sandbox:\n  - " + "\n  - ".join(found))
