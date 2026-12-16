"""Shared test setup: a real copy of the site, in sandbox mode, on a spare port.

No model calls and no real data: the sandbox app points at a made-up Supabase
address, so event writes fail harmlessly, and BigQuery reads fail without
credentials, which the site already handles.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

# PostHog's browser script. A real run loads it from PostHog's script host.
# For offline tests, point POSTHOG_JS at a local copy of posthog-js's
# dist/array.js (e.g. from `npm pack posthog-js`); tests that need it skip
# without it.
POSTHOG_JS = os.environ.get("POSTHOG_JS")

# Where Chromium lives, if Playwright's default location doesn't have it.
CHROMIUM = os.environ.get("AGENT_CHROMIUM")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def site_url():
    port = _free_port()
    env = {
        **os.environ,
        "REFLECTION_ENV_FILE": "/dev/null",
        "SANDBOX": "true",
        "SUPABASE_URL": "https://sandbox-test.invalid",
        "SUPABASE_SERVICE_ROLE_KEY": "test",
        "SUPABASE_ANON_KEY": "eyJtest.eyJtest.sig",
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=REPO, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait(timeout=10)
