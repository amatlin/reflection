"""What each model call costs, from the token counts the API reports.

Prices are US dollars per million tokens, from Anthropic's published prices
(December 2026). Check them before trusting a total: prices change.
Cache reads and writes are priced relative to the input price.
"""

from __future__ import annotations

# model: (input, output) per million tokens
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # prompts up to 100K tokens; see LONG_PROMPT_PRICES
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}

# Claude Haiku 5.5 charges more when a single prompt is over 100K tokens.
LONG_PROMPT_PRICES = {"claude-haiku-5-5": (100_000, 0.50, 2.50)}

# Cache prices as a multiple of the input price.
CACHE_READ_MULTIPLIER = {"claude-haiku-5-5": 0.1, "claude-sonnet-5-5": 0.05, "claude-opus-5-5": 0.05}
CACHE_WRITE_MULTIPLIER = 1.25  # 5-minute cache writes


def call_cost(model: str, usage) -> dict:
    """Dollar cost of one API call, broken down, from response.usage."""
    if model not in PRICES:
        raise KeyError(f"No price for {model}; add it to agents/costs.py")
    fresh = usage.input_tokens or 0
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
    cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
    output = usage.output_tokens or 0

    price_in, price_out = PRICES[model]
    prompt_size = fresh + cache_read + cache_write
    if model in LONG_PROMPT_PRICES and prompt_size > LONG_PROMPT_PRICES[model][0]:
        _, price_in, price_out = LONG_PROMPT_PRICES[model]

    per = 1_000_000
    dollars = (
        fresh * price_in / per
        + cache_read * price_in * CACHE_READ_MULTIPLIER.get(model, 0.1) / per
        + cache_write * price_in * CACHE_WRITE_MULTIPLIER / per
        + output * price_out / per
    )
    return {
        "input_tokens": fresh,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": cache_write,
        "output_tokens": output,
        "dollars": round(dollars, 6),
    }
