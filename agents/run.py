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

from .loop import DEFAULT_MODEL, run_visit, total_spent

DEFAULT_BASE_URL = "http://localhost:8001"
RUN_CAP_DOLLARS = 10.0  # the charter's hard limit per run; see specs/reflection-agents.md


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

    if "REFLECTION_AGENT_API_KEY" not in os.environ:
        sys.exit("Set REFLECTION_AGENT_API_KEY first (the agents' own Claude key).")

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
