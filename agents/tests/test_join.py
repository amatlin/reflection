"""The Reflection Lab pages: the funnel works, and it never asks for payment details."""

from __future__ import annotations

import urllib.request


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.geturl(), r.read().decode()


def test_the_funnel_pages_load_and_say_they_are_a_demo(site_url):
    for path in ("/join", "/join/checkout?plan=member", "/join/welcome?plan=member"):
        _, html = get(site_url + path)
        assert "nothing is charged" in html
        # No card, email or other personal field anywhere in the funnel.
        assert "<input" not in html and "<form" not in html


def test_free_skips_checkout_and_unknown_plans_go_back(site_url):
    assert get(site_url + "/join/checkout?plan=free")[0].endswith("/join/welcome?plan=free")
    assert get(site_url + "/join/checkout?plan=gold")[0].endswith("/join")


def test_the_only_entrance_is_the_quiet_link_at_the_end_of_the_walkthrough(site_url):
    _, html = get(site_url + "/")
    assert html.count('href="/join"') == 1 and 'id="join-cta-link"' in html


def test_funnel_events_are_validated(site_url):
    import json
    def post(body):
        req = urllib.request.Request(site_url + "/api/events", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code
    assert post({"event_type": "enrolled", "raw_properties": {"plan": "gold", "price": 1}}) == 422
    assert post({"event_type": "plan_selected", "raw_properties": {"plan": "member", "price": 0}}) == 422
    assert post({"event_type": "join_cta_clicked", "raw_properties": {}}) == 422
