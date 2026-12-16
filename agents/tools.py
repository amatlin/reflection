"""The tools the user agent can call, and how each one is carried out.

A tool has two halves:
- a schema, which is all the model sees: a name, a description, and the shape
  of its input. The descriptions are part of the prompt, so they are written
  for the model.
- an implementation, which is ordinary Python calling the browser.

`strict: True` asks the API to guarantee the model's input matches the schema
exactly, so the code below never has to guess at malformed arguments.
"""

from __future__ import annotations

from .browser import AgentBrowser


# Every action carries a one-sentence "thought": what the visitor is thinking
# as they act. It costs a few tokens and gives the analyst agent the most
# useful thing in a transcript: why the visitor did what they did, and where
# they were confused.
THOUGHT = {
    "type": "string",
    "description": "One sentence, as yourself: what you're thinking as you do this.",
}


def _tool(name: str, description: str, properties: dict, required: list[str], thought: bool = True) -> dict:
    if thought:
        properties = {"thought": THOUGHT, **properties}
        required = ["thought", *required]
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


TOOLS = [
    _tool(
        "look",
        "See what is on the screen right now: the page address, the text you can see, "
        "and a numbered list of the things you can click or type into. Look again after "
        "anything that might change the page.",
        {},
        [],
    ),
    _tool(
        "click",
        "Click one of the numbered elements from your most recent look.",
        {"element": {"type": "integer", "description": "The element's number from look."}},
        ["element"],
    ),
    _tool(
        "type_text",
        "Type text into a numbered text box or input from your most recent look. "
        "Replaces anything already in it.",
        {
            "element": {"type": "integer", "description": "The element's number from look."},
            "text": {"type": "string", "description": "What to type."},
            "press_enter": {"type": "boolean", "description": "Press Enter afterwards."},
        },
        ["element", "text", "press_enter"],
    ),
    _tool(
        "scroll",
        "Scroll the page to see more of it.",
        {"direction": {"type": "string", "enum": ["up", "down"]}},
        ["direction"],
    ),
    _tool("go_back", "Go back to the previous page, like the browser's back button.", {}, []),
    _tool(
        "wait",
        "Wait a few seconds, for example for something to load or update.",
        {"seconds": {"type": "number", "description": "Between 0 and 10."}},
        ["seconds"],
    ),
    _tool(
        "finish",
        "End your visit. Use it when you are done, or if you are stuck and would leave.",
        {
            "summary": {
                "type": "string",
                "description": "In a few sentences, as yourself: what you did, what you understood, "
                "and what was confusing or got in your way.",
            }
        },
        ["summary"],
        thought=False,
    ),
]


def format_look(seen: dict) -> str:
    """Turn the browser's look result into plain text for the model."""
    lines = [
        f"Page: {seen['title']} ({seen['url']})",
        f"Scrolled {seen['scroll_percent']}% of the way down.",
        "",
        "What you can see:",
        seen["text"] or "(no text visible)",
        "",
        "Things you can interact with:",
    ]
    if not seen["elements"]:
        lines.append("(none visible; try scrolling)")
    for el in seen["elements"]:
        kind = el["tag"] + (f" type={el['type']}" if el["type"] else "")
        disabled = " (disabled)" if el["disabled"] else ""
        lines.append(f"[{el['id']}] {kind}: {el['label'] or '(no label)'}{disabled}")
    return "\n".join(lines)


def run_tool(browser: AgentBrowser, name: str, args: dict) -> tuple[str, bool]:
    """Carry out one tool call. Returns (result text, is_error).

    Errors are returned to the model as text rather than raised: a missing
    element or a timeout is information the agent can act on, like a person
    noticing a button didn't work.
    """
    try:
        if name == "look":
            return format_look(browser.look()), False
        if name == "click":
            return browser.click(args["element"]), False
        if name == "type_text":
            return browser.type_text(args["element"], args["text"], args.get("press_enter", False)), False
        if name == "scroll":
            return browser.scroll(args["direction"]), False
        if name == "go_back":
            return browser.go_back(), False
        if name == "wait":
            return browser.wait(args["seconds"]), False
        if name == "finish":
            return "Visit ended.", False
        return f"Unknown tool: {name}", True
    except Exception as exc:  # noqa: BLE001 - every failure goes back to the model
        return f"{type(exc).__name__}: {str(exc)[:300]}", True
