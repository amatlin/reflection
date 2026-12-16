"""What every staff agent (analyst, and later researcher and engineer) is told
about the site's purpose, read from the project's own documents.

The purpose lives in one place, not in each role's instructions:

- spirit.md: what the site is, who it's for, its tone, and what a visitor
  should walk away with. Changes to it go through Anna.
- the charter (specs/reflection-agents.md), sections 2 and 3: the purpose ladder
  with its example checks, and the four evals.

Edit those files and every staff agent sees the change on its next run.
Simulated visitors are never given this: a visitor who knows what the site is
trying to teach would perform learning instead of reacting honestly.

This text goes first in each staff agent's system prompt and never changes
within a run, so it is cached along with everything after it.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SPIRIT = REPO / "spirit.md"
CHARTER = REPO / "specs" / "reflection-agents.md"
CHARTER_SECTIONS = ("2", "3")  # the ladder, and the evals


def charter_sections(text: str, numbers=CHARTER_SECTIONS) -> str:
    """The charter's numbered top-level sections ("## 2. ..."), in order."""
    parts = re.split(r"(?m)^(?=## \d+\. )", text)
    keep = [p.strip().removesuffix("---").strip() for p in parts
            if re.match(r"## (\d+)\. ", p) and re.match(r"## (\d+)\. ", p).group(1) in numbers]
    if len(keep) != len(numbers):
        raise ValueError(f"Expected charter sections {numbers}; the charter's headings may have changed.")
    return "\n\n".join(keep)


def staff_context() -> str:
    return (
        "# The site's purpose (from spirit.md and the agents' charter)\n\n"
        + SPIRIT.read_text().strip()
        + "\n\n"
        + charter_sections(CHARTER.read_text())
    )
