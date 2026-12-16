"""The browser tools, against a real copy of the site. No model calls."""

from __future__ import annotations

import json

import pytest

from agents.browser import POSTHOG_INGEST_HOST, POSTHOG_SCRIPT_HOST, AgentBrowser
from agents.tools import format_look, run_tool

from .conftest import CHROMIUM, POSTHOG_JS


class RecordingBrowser(AgentBrowser):
    """An AgentBrowser that also records what the page sends to /api/events,
    and serves PostHog's script from a local file when offline."""

    @property
    def sent_events(self) -> list:
        if not hasattr(self, "_sent"):
            self._sent = []
        return self._sent

    def _route(self, route):
        request = route.request
        if request.url.endswith("/api/events") and request.method == "POST":
            self.sent_events.append(json.loads(request.post_data or "{}"))
        if POSTHOG_SCRIPT_HOST in request.url and POSTHOG_JS:
            route.fulfill(path=POSTHOG_JS, content_type="application/javascript")
            return
        super()._route(route)


def _browser(site_url, **kw):
    return RecordingBrowser(site_url, "test_persona", "run-test-1", executable_path=CHROMIUM, **kw)


def test_look_lists_text_and_numbered_elements(site_url):
    with _browser(site_url) as b:
        seen = b.look()
        assert "this website tracks and analyzes its own usage" in seen["text"]
        labels = [e["label"].lower() for e in seen["elements"]]
        assert any("start the walkthrough" in label for label in labels)
        assert [e["id"] for e in seen["elements"]] == list(range(1, len(seen["elements"]) + 1))
        assert "[1]" in format_look(seen)


def test_click_opens_the_walkthrough(site_url):
    with _browser(site_url) as b:
        start = next(e for e in b.look()["elements"] if "start the walkthrough" in e["label"].lower())
        text, is_error = run_tool(b, "click", {"thought": "let's go", "element": start["id"]})
        assert not is_error, text
        after = b.look()
        assert "1 / 5" in after["text"] or "how it works" in after["text"]


def test_unknown_element_is_an_error_not_a_crash(site_url):
    with _browser(site_url) as b:
        b.look()
        text, is_error = run_tool(b, "click", {"thought": "hmm", "element": 999})
        assert is_error and "No element 999" in text


def test_shop_clicks_are_refused(site_url):
    with _browser(site_url) as b:
        # Open the shop strip the way a visitor would, then try its controls.
        b.page.click('[data-strip-toggle="shop"]')
        b.page.wait_for_timeout(500)
        b.look()
        shop_ids = b.page.eval_on_selector_all(
            ".shop-content [data-agent-id]", "els => els.map(e => Number(e.dataset.agentId))")
        if not shop_ids:
            pytest.skip("shop not visible in this layout")
        text, _ = run_tool(b, "click", {"thought": "buy?", "element": shop_ids[0]})
        assert text.startswith("Refused")


def test_requests_outside_the_allowlist_are_blocked(site_url):
    with _browser(site_url) as b:
        b.page.evaluate("fetch('https://example.com/').catch(() => null)")
        b.page.wait_for_timeout(500)
        assert any("example.com" in r["url"] for r in b.blocked_requests)


def test_posthog_ingestion_is_blocked_by_default(site_url):
    # Checked without opening a page, so the test itself never sends to PostHog.
    assert POSTHOG_INGEST_HOST not in _browser(site_url).allowed_hosts
    assert POSTHOG_INGEST_HOST in _browser(site_url, send_to_posthog=True).allowed_hosts


@pytest.mark.skipif(not POSTHOG_JS, reason="needs a local copy of posthog-js (set POSTHOG_JS)")
def test_every_event_is_tagged_as_an_agent(site_url):
    with _browser(site_url) as b:
        b.page.wait_for_timeout(1500)
        start = next(e for e in b.look()["elements"] if "start the walkthrough" in e["label"].lower())
        run_tool(b, "click", {"thought": "go", "element": start["id"]})
        b.page.wait_for_timeout(1000)
        assert b.sent_events, "the page sent no events to /api/events"
        for event in b.sent_events:
            props = event["raw_properties"]
            assert props.get("is_agent") is True, event
            assert props.get("agent_persona") == "test_persona"
            assert props.get("agent_run_id") == "run-test-1"
        assert any(e["event_type"] == "$pageview" for e in b.sent_events)
        # PostHog tried to send the events to its own servers, and was blocked.
        assert any(POSTHOG_INGEST_HOST in r["url"] for r in b.blocked_requests)


@pytest.mark.skipif(not POSTHOG_JS, reason="needs a local copy of posthog-js (set POSTHOG_JS)")
def test_human_visits_are_unchanged(site_url):
    """A normal browser, with no agent tag: pageviews as before, no agent labels."""
    from playwright.sync_api import sync_playwright

    sent = []

    def route(r):
        if POSTHOG_SCRIPT_HOST in r.request.url:
            if r.request.url.endswith("array.js"):
                return r.fulfill(path=POSTHOG_JS, content_type="application/javascript")
            return r.abort()
        if POSTHOG_INGEST_HOST in r.request.url:
            return r.abort()
        if r.request.url.endswith("/api/events"):
            sent.append(json.loads(r.request.post_data or "{}"))
        r.continue_()

    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": CHROMIUM} if CHROMIUM else {}))
        # A normal desktop user agent: PostHog drops headless ones for humans, as before.
        context = browser.new_context(user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"))
        # Automated browsers announce themselves through navigator.webdriver, which
        # PostHog's bot filter also checks. Hide it so this looks like a person.
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false})")
        context.route("**/*", route)
        page = context.new_page()
        page.goto(site_url)
        page.wait_for_timeout(2000)
        browser.close()
    assert any(e["event_type"] == "$pageview" for e in sent)
    assert not any("is_agent" in e["raw_properties"] for e in sent)
