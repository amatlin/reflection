"""Command line: run the data analyst agent over the simulated warehouse.

    python -m agents.warehouse     # refresh agents/warehouse.duckdb from the sandbox
    python -m agents.analyze

Uses the same key, ledger and $10 cap as the user agent.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyst import DEFAULT_MODEL, run_analysis
from .loop import total_spent
from .run import RUN_CAP_DOLLARS, check_key
from .warehouse import DEFAULT_DB


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the data analyst agent.")
    parser.add_argument("--role", default="data_analyst", help="A file name in agents/roles/, without .md")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--max-steps", type=int, default=30)
    parser.add_argument("--budget", type=float, default=0.50, help="Stop after this many dollars.")
    args = parser.parse_args()

    if not Path(args.db).exists():
        sys.exit(f"No warehouse at {args.db}. Build it first: python -m agents.warehouse")
    check_key(args.model)
    spent = total_spent()
    if spent + args.budget > RUN_CAP_DOLLARS:
        sys.exit(f"Spend so far is ${spent:.2f}; this analysis could pass the ${RUN_CAP_DOLLARS:.0f} cap.")

    summary = run_analysis(role=args.role, db_path=Path(args.db), model=args.model, effort=args.effort,
                           max_steps=args.max_steps, budget_dollars=args.budget)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
