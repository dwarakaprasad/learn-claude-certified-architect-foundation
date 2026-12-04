"""Shared helpers for the CCA-F example applications.

Copied to <repo>/shared/cca_common.py. Examples import it with:

    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
    from cca_common import MODEL, client, banner, show

Keep this file small: examples must stay readable on their own, so anything
that *is* the skill being demonstrated (loops, hooks, validation, routing...)
belongs in the example, never here.
"""

from __future__ import annotations

import json
import os
import pathlib
import textwrap

from dotenv import load_dotenv

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / ".env")

DEFAULT_MODEL = "claude-haiku-5-5"
MODEL = os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL)


def client():
    """Anthropic client using ANTHROPIC_API_KEY from the environment or .env."""
    import anthropic

    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set. Add it to the repo's .env file.")
    return anthropic.Anthropic()


def banner(title: str, char: str = "=") -> None:
    """Print a section header so before/after runs are easy to tell apart."""
    line = char * max(60, len(title) + 4)
    print(f"\n{line}\n  {title}\n{line}")


def show(label: str, value, width: int = 100) -> None:
    """Print a labelled value; dicts/lists as JSON, long text wrapped."""
    if isinstance(value, (dict, list)):
        body = json.dumps(value, indent=2, default=str)
    else:
        body = "\n".join(
            textwrap.fill(p, width) if len(p) > width else p
            for p in str(value).splitlines()
        )
    print(f"\n[{label}]\n{textwrap.indent(body, '  ')}")


def text_of(message) -> str:
    """Concatenate the text blocks of an Anthropic Messages API response."""
    return "".join(b.text for b in message.content if getattr(b, "type", "") == "text")
