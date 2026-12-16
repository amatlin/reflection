"""The start-up guard should refuse placeholder or malformed Supabase settings."""

from types import SimpleNamespace

import pytest

from app.sandbox import problems


def _problems(url, key="sb_publishable_x"):
    settings = SimpleNamespace(supabase_url=url, supabase_anon_key=key, stripe_secret_key="")
    return problems(settings, {})


@pytest.mark.parametrize("url", [
    "https://<sandbox-project-ref>.supabase.co",   # the example placeholder
    '"https://abc.supabase.co"',                   # quoted
    "https://supabase.com/dashboard/project/abc",  # dashboard link, not the API URL
])
def test_bad_url_is_refused(url):
    assert any("SUPABASE_URL" in p for p in _problems(url))


def test_real_looking_url_passes():
    assert _problems("https://abcdefghijklmnop.supabase.co") == []


def test_placeholder_key_is_refused():
    assert any("SUPABASE_ANON_KEY" in p for p in _problems("https://abc.supabase.co", "<publishable-key>"))
