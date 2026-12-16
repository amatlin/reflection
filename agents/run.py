"""Command line: run one user-agent visit.

    python -m agents.run --persona curious_student --headed

The site address defaults to the local sandbox app. The live site has to be
named explicitly with --base-url.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import anthropic

from .loop import DEFAULT_MODEL, run_visit, total_spent

DEFAULT_BASE_URL = "http://localhost:8001"
RUN_CAP_DOLLARS = 10.0  # the charter's hard limit per run; see specs/reflection-agents.md


def check_key(model: str) -> None:
    """Fail early, in one line, if the agents' key can't be used.

    Looking up the model is free, so it confirms the key works before the
    browser opens or any money is spent.
    """
    key = os.environ.get("REFLECTION_AGENT_API_KEY", "").strip()
    if not key or key in ("...", "<key>"):
        sys.exit("REFLECTION_AGENT_API_KEY is not set. Export the agents' Claude API key "
                 "(it starts with sk-ant-api) in this terminal.")
    if key.startswith("sk-ant-oat"):
        sys.exit("REFLECTION_AGENT_API_KEY looks like a Claude Code sign-in token, not an API key. "
                 "Create an API key at console.anthropic.com (it starts with sk-ant-api).")
    if not key.startswith("sk-ant-api"):
        sys.exit("REFLECTION_AGENT_API_KEY doesn't look like a Claude API key (they start with "
                 "sk-ant-api). Check for quotes or a partial paste.")
    try:
        anthropic.Anthropic(api_key=key).models.retrieve(model)
    except anthropic.AuthenticationError:
        sys.exit("The API rejected REFLECTION_AGENT_API_KEY (401). The key may be revoked, "
                 "mistyped, or from a different organization. Create a fresh one in the Console.")
    except anthropic.NotFoundError:
        sys.exit(f"The key works, but model {model} isn't available to it.")
    except anthropic.APIConnectionError:
        sys.exit("Couldn't reach the Claude API. Check your internet connection.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one AI visitor to Reflection.")
    parser.add_argument("--persona", default="curious_student", help="A file name in agents/personas/, without .md")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--max-steps", type=int, default=40)
    parser.add_argument("--budget", type=float, default=0.50, help="Stop this visit after this many dollars.")
    parser.add_argument("--headed", action="store_true", help="Show the browser window so you can watch.")
    args = parser.parse_args()

    check_key(args.model)

    spent = total_spent()
    if spent + args.budget > RUN_CAP_DOLLARS:
        sys.exit(f"Spend so far is ${spent:.2f}; this visit could pass the ${RUN_CAP_DOLLARS:.0f} cap. "
                 "Start a new ledger or raise the cap on purpose.")

    summary = run_visit(
        persona=args.persona,
        base_url=args.base_url,
        model=args.model,
        effort=args.effort,
        max_steps=args.max_steps,
        budget_dollars=args.budget,
        headed=args.headed,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
