"""The agent's hands and eyes: a real browser, driven by Playwright.

The model never touches the browser directly. It asks for an action through a
tool (see tools.py), and this module carries it out the way a person would:
looking at what is on screen, clicking, typing, scrolling.

Three safety rails live here, in code rather than in the prompt, because a
prompt is a request and code is a rule:

1. A host allowlist. The browser may load the site itself, its web fonts and
   PostHog's script. Sending events to PostHog is blocked unless a run explicitly allows
   it. Every other request is blocked and recorded.
2. The shop is off limits. Clicks inside the shop are refused.
3. Every visit starts with a fresh browser context: no cookies or memory from
   an earlier visit.

The browser also tags the visit as an agent, before any page script runs, by
setting window.__reflectionAgent. The site's PostHog setup reads it and labels
every event with is_agent, agent_persona and agent_run_id.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

# PostHog's script host. The page needs the script even in the sandbox: it is
# what hands each event to the site's own backend and live stream.
POSTHOG_SCRIPT_HOST = "us-assets.i.posthog.com"
# PostHog's ingestion host, where events are sent to PostHog itself. Blocked
# unless a run is meant to reach production analytics (send_to_posthog=True).
POSTHOG_INGEST_HOST = "us.i.posthog.com"
# The site's web fonts, so the agent sees the page as a person does.
FONT_HOSTS = {"fonts.googleapis.com", "fonts.gstatic.com"}

AGENT_USER_AGENT_SUFFIX = "ReflectionAgent/0.1"

# How much visible text one look returns, so a long page can't flood the context.
MAX_TEXT_CHARS = 4000

# Clicks on these (or inside them) are refused: the agents never shop.
SHOP_SELECTOR = ".shop-content, .shop-card, .shop-buy-btn, [id*='checkout'], [class*='checkout']"

# What counts as something a visitor can interact with.
INTERACTIVE_SELECTOR = (
    "a[href], button, input, textarea, select, summary, "
    "[role=button], [role=link], [role=tab], [onclick], [data-strip-toggle]"
)

# Runs inside the page. Numbers every visible interactive element with a
# data-agent-id attribute (so the model can say "click 7") and collects the
# text a person could see in the current viewport.
_LOOK_JS = """
([selector, maxChars]) => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const onScreen = (r) => r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 && r.top < vh && r.left < vw;
  const visible = (el) => {
    const s = getComputedStyle(el);
    return s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity || '1') > 0;
  };

  document.querySelectorAll('[data-agent-id]').forEach(el => el.removeAttribute('data-agent-id'));
  const elements = [];
  let n = 0;
  for (const el of document.querySelectorAll(selector)) {
    const r = el.getBoundingClientRect();
    if (!onScreen(r) || !visible(el)) continue;
    n += 1;
    el.setAttribute('data-agent-id', String(n));
    const label = (el.innerText || el.value || el.getAttribute('aria-label') ||
                   el.getAttribute('placeholder') || el.getAttribute('title') || '').trim().replace(/\\s+/g, ' ');
    elements.push({
      id: n,
      tag: el.tagName.toLowerCase(),
      type: el.getAttribute('type') || null,
      label: label.slice(0, 80),
      disabled: !!el.disabled,
    });
  }

  const parts = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let total = 0;
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const text = node.textContent.trim().replace(/\\s+/g, ' ');
    if (!text) continue;
    const parent = node.parentElement;
    if (!parent || !visible(parent)) continue;
    if (['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(parent.tagName)) continue;
    if (!onScreen(parent.getBoundingClientRect())) continue;
    parts.push(text);
    total += text.length + 1;
    if (total > maxChars) break;
  }

  const doc = document.documentElement;
  const scrollable = Math.max(doc.scrollHeight - vh, 0);
  return {
    url: location.href,
    title: document.title,
    text: parts.join('\\n').slice(0, maxChars),
    elements,
    scroll_percent: scrollable ? Math.round(100 * window.scrollY / scrollable) : 100,
  };
}
"""


@dataclass
class AgentBrowser:
    """One visit's browser. Use as a context manager."""

    base_url: str
    persona: str
    run_id: str
    headed: bool = False
    viewport: dict = field(default_factory=lambda: {"width": 1280, "height": 800})
    executable_path: str | None = None
    send_to_posthog: bool = False
    blocked_requests: list[dict] = field(default_factory=list)

    _pw: Playwright | None = None
    _browser: Browser | None = None
    _context: BrowserContext | None = None
    page: Page | None = None

    # ── lifecycle ──

    def __enter__(self) -> "AgentBrowser":
        self._pw = sync_playwright().start()
        launch_args = {"headless": not self.headed}
        if self.executable_path:
            launch_args["executable_path"] = self.executable_path
        self._browser = self._pw.chromium.launch(**launch_args)

        # A throwaway page tells us the browser's normal user agent, so we can
        # append our own marker to it rather than replace it.
        probe = self._browser.new_page()
        default_ua = probe.evaluate("navigator.userAgent")
        probe.close()

        self._context = self._browser.new_context(
            viewport=self.viewport,
            user_agent=f"{default_ua} {AGENT_USER_AGENT_SUFFIX}",
        )
        tag = json.dumps({"persona": self.persona, "run_id": self.run_id})
        self._context.add_init_script(f"window.__reflectionAgent = {tag};")
        self._context.route("**/*", self._route)
        self.page = self._context.new_page()
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self._settle()
        return self

    def __exit__(self, *exc) -> None:
        for closer in (self._context, self._browser):
            try:
                if closer:
                    closer.close()
            except Exception:
                pass
        if self._pw:
            self._pw.stop()

    # ── the allowlist ──

    @property
    def allowed_hosts(self) -> set[str]:
        hosts = {urlparse(self.base_url).hostname or "", POSTHOG_SCRIPT_HOST, *FONT_HOSTS}
        if self.send_to_posthog:
            hosts.add(POSTHOG_INGEST_HOST)
        return hosts

    def _route(self, route) -> None:
        url = route.request.url
        parsed = urlparse(url)
        if parsed.scheme in ("data", "blob", "about") or parsed.hostname in self.allowed_hosts:
            route.continue_()
            return
        self.blocked_requests.append({"time": time.time(), "url": url[:200]})
        route.abort()

    # ── what the tools call ──

    def look(self) -> dict:
        return self.page.evaluate(_LOOK_JS, [INTERACTIVE_SELECTOR, MAX_TEXT_CHARS])

    def click(self, element: int) -> str:
        target = self._element(element)
        if target.evaluate(f"el => !!el.closest({json.dumps(SHOP_SELECTOR)})"):
            return "Refused: the shop is off limits for agents. Nothing was clicked."
        before = self.page.url
        target.click(timeout=5000)
        self._settle()
        after = self.page.url
        return f"Clicked element {element}." + (f" The page is now {after}." if after != before else "")

    def type_text(self, element: int, text: str, press_enter: bool = False) -> str:
        target = self._element(element)
        if target.evaluate(f"el => !!el.closest({json.dumps(SHOP_SELECTOR)})"):
            return "Refused: the shop is off limits for agents. Nothing was typed."
        target.fill(text, timeout=5000)
        if press_enter:
            target.press("Enter")
            self._settle()
        return f"Typed {len(text)} characters into element {element}."

    def scroll(self, direction: str) -> str:
        step = int(self.viewport["height"] * 0.8)
        self.page.mouse.wheel(0, step if direction == "down" else -step)
        self.page.wait_for_timeout(400)
        return f"Scrolled {direction}."

    def go_back(self) -> str:
        response = self.page.go_back(wait_until="domcontentloaded")
        self._settle()
        return "Went back." if response else "There was no earlier page to go back to."

    def wait(self, seconds: float) -> str:
        seconds = max(0.0, min(float(seconds), 10.0))
        self.page.wait_for_timeout(int(seconds * 1000))
        return f"Waited {seconds:g} seconds."

    def screenshot(self, path: str) -> None:
        self.page.screenshot(path=path, full_page=False)

    def posthog_distinct_id(self) -> str | None:
        try:
            return self.page.evaluate("() => window.posthog && posthog.get_distinct_id ? posthog.get_distinct_id() : null")
        except Exception:
            return None

    # ── helpers ──

    def _element(self, element: int):
        locator = self.page.locator(f'[data-agent-id="{int(element)}"]')
        if locator.count() == 0:
            raise LookupError(f"No element {element} on screen. Call look to see the current elements.")
        return locator.first

    def _settle(self) -> None:
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        self.page.wait_for_timeout(500)
