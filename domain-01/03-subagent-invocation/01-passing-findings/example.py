"""D1 › 1.3 › S1: Give the synthesis subagent the complete findings from prior agents.

Skill in: "Including complete findings from prior agents directly in the subagent's prompt (e.g., passing
web search results and document analysis outputs to the synthesis subagent)"
Scenario: An investment-research team assesses fictional Asterion Grid. A web researcher and a document
analyst report first, then a synthesizer writes the committee assessment.

Naive: the coordinator is told to "use the synthesizer" once both researchers have reported, and nothing
more. It writes the synthesizer's Task prompt itself, in its own words.
Improved: the same coordinator prompt plus one instruction: put both agents' complete findings, verbatim,
into the synthesizer's Task prompt.

Run from the repository root:
    .venv/bin/python domain-01/03-subagent-invocation/01-passing-findings/example.py
"""

import asyncio
import pathlib
import re
import sys
import time

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    query,
)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner  # noqa: E402

# ---------------------------------------------------------------------------
# The evidence. Six sources: three for the web researcher, three for the document analyst.
# Every source carries a headline figure AND a limitation that changes how much the figure is worth.
# ---------------------------------------------------------------------------
WEB_SOURCES = """
WEB-17 | Partner pilot note, 2026-08-12
60 pilot sites averaged 92% availability over 90 days. Three sites were excluded from the average after
inverter faults. This is a pilot result, not a validated full-year operating record.

WEB-22 | Trade-press interview with the CEO, 2026-09-30
The CEO states an order backlog of 1.4 GWh. The figure is unaudited and includes 0.5 GWh of non-binding
letters of intent.

WEB-31 | Grid-operator interconnection notice, 2026-10-05
Two of the four planned expansion sites face an average interconnection delay of 14 months. The other two
sites do not yet have a queue position, so their timing is unknown.

WEB-35 | Industry analyst report, 2026-07-14
Cell prices are projected to fall 18% by 2028, which would lift Asterion's margins. The report does not
disclose its model assumptions.

WEB-40 | Utility customer review site, 2026-10-20
Four of 11 reviewing utility customers cite slow warranty response. The reviews are self-selected and not
verified by the site.

WEB-44 | Job-postings tracker, 2026-11-02
Asterion lists 37 open field-service roles for the expansion. The tracker does not show how many have been
filled.

"""

DOC_SOURCES = """
DOC-4 | Procurement agreement, page 12
One cell supplier provides 68% of contracted volume. The agreement expires in March 2027. No alternate
supplier has completed qualification.

DOC-7 | Supplier declaration, page 2
The cell supplier reported an 11-day production-line outage in the prior year. Asterion has no documented
second-source contingency plan.

DOC-9 | Safety test memo, page 3
Thermal-runaway propagation tests passed in a controlled laboratory setup. The memo gives no field incident
counts and does not establish performance at commercial scale.

DOC-11 | Board minutes, page 5
The board approved a $210M capital plan for the expansion. Only 40% of the financing is committed; the rest
depends on a bond issue planned for Q2 2027.

DOC-12 | Warranty reserve schedule, page 8
The warranty reserve is set at 2.1% of revenue. It is based on pilot-period claims only, covering less than
12 months of data.

DOC-15 | Insurance certificate, page 1
Product-liability cover is $50M per occurrence. It does not cover battery-fire losses at sites without an
approved fire-suppression system.

"""

# What the comparison looks for: each source's figure, and the limitation that qualifies it.
# Patterns are loose on purpose (case-insensitive, paraphrase-tolerant), so a missing item is really missing.
CHECKS = {
    "WEB-17": (r"92\s*%", r"inverter|sites (were )?excluded|excluded (pilot |faulted )?sites"),
    "WEB-22": (r"1\.4\s*GWh", r"0\.5\s*GWh|non-binding|letters? of intent|unaudited"),
    "WEB-31": (r"14[\s-]*month", r"queue position|timing is unknown|unknown timing"),
    "DOC-4":  (r"68\s*%", r"qualif"),
    "DOC-7":  (r"11[\s-]*day", r"contingency|second[\s-]source"),
    "DOC-9":  (r"propagation|thermal", r"field incident|commercial scale|commercial-scale"),
    "WEB-35": (r"18\s*%", r"assumption|not disclose|undisclosed"),
    "WEB-40": (r"\b(4|four) of (the )?(11|eleven)\b|4/11", r"self-selected|not verified|unverified"),
    "WEB-44": (r"\b37\b", r"fill"),
    "DOC-11": (r"210", r"40\s*%"),
    "DOC-12": (r"2\.1\s*%", r"pilot[\s-]period|12 months|twelve months|less than (a|one) year"),
    "DOC-15": (r"50\s*M|50 million", r"suppression"),
}

# ---------------------------------------------------------------------------
# The team: identical in both runs. Only the coordinator (the top-level query) may spawn agents.
# tools=[] means the subagents work only from what is in their Task prompt.
# ---------------------------------------------------------------------------
AGENTS = {
    "web-researcher": AgentDefinition(
        description="Analyses web sources (partner notes, press, public notices) for an investment question.",
        prompt="Analyse the web sources in your task. For each source, report its source ID, the key figure, "
               "and any stated limitation. Do not infer beyond the evidence.",
        tools=[],
    ),
    "document-analyst": AgentDefinition(
        description="Analyses internal documents (contracts, declarations, test memos) for an investment question.",
        prompt="Analyse the internal documents in your task. For each document, report its source ID, page, "
               "the key figure, and any stated limitation. Do not infer beyond the evidence.",
        tools=[],
    ),
    "synthesizer": AgentDefinition(
        description="Writes the investment-committee readiness assessment from research findings.",
        prompt="Write a concise investment readiness assessment for an investment committee, using only the "
               "findings in your task. Cite the source ID for every figure, and keep each figure's stated "
               "limitations next to it. Separate established facts from uncertainty.",
        tools=[],
    ),
}


async def run_coordinator(prompt: str) -> dict:
    """Run the coordinator once. Record every Task call it emits (with the exact prompt it wrote) and
    the result each subagent returned to it."""
    result, usage, task_calls, available_tools = "", {}, [], []
    last_text = {}  # tool_use_id -> the subagent's latest text, read from its own streamed messages
    returned = {}  # tool_use_id -> text the subagent returned to the coordinator
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            model=MODEL,
            max_turns=12,
            allowed_tools=["Task"],   # K1: without "Task" the coordinator cannot spawn any subagent
            agents=AGENTS,            # K3: the AgentDefinitions above
        ),
    ):
        if isinstance(message, SystemMessage) and message.subtype == "init" and not available_tools:
            available_tools = message.data.get("tools", [])
        elif isinstance(message, AssistantMessage):
            if message.error:
                raise RuntimeError(f"Agent SDK assistant error: {message.error}")
            # parent_tool_use_id is None -> the coordinator's own turn. Otherwise it is a subagent's
            # message, and parent_tool_use_id is the id of the Task call that spawned that subagent.
            if message.parent_tool_use_id is not None:
                text = "".join(b.text for b in message.content if isinstance(b, TextBlock))
                if text.strip():
                    last_text[message.parent_tool_use_id] = text
            else:
                for block in message.content:
                    # The runtime exposes the Task tool under the name "Agent"; accept both.
                    if isinstance(block, ToolUseBlock) and block.name in {"Task", "Agent"}:
                        task_calls.append({
                            "id": block.id,
                            "agent": block.input.get("subagent_type", ""),
                            "prompt": str(block.input.get("prompt", "")),
                        })
        elif isinstance(message, UserMessage) and message.parent_tool_use_id is None:
            # A subagent's finished output comes back to the coordinator as a Task tool result.
            for block in message.content if isinstance(message.content, list) else []:
                if isinstance(block, ToolResultBlock):
                    content = block.content
                    if isinstance(content, list):
                        content = "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
                    returned[block.tool_use_id] = str(content or "")
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(f"Agent SDK query failed: {message.errors or message.subtype}")
            result = message.result or result
            usage = message.usage or usage
    for call in task_calls:
        # A foreground Task returns the subagent's answer as its tool result. A background Task returns
        # only "Async agent launched...", so fall back to the subagent's own last message.
        tool_result = returned.get(call["id"], "")
        call["returned"] = (last_text.get(call["id"], "") if tool_result.startswith("Async agent launched")
                            else tool_result or last_text.get(call["id"], ""))
        call["background"] = tool_result.startswith("Async agent launched")
    return {"result": result, "task_calls": task_calls, "available_tools": available_tools, "usage": usage}


# The one sentence that is the S1 technique. The naive run omits it; nothing else differs.
HANDOFF_RULE = (
    "The synthesizer cannot see this conversation or the other agents' results: it receives only the "
    "Task prompt you write. Put BOTH agents' complete findings into the synthesizer's Task prompt, "
    "verbatim, including every source ID, figure, page reference and limitation."
)


def coordinator_prompt(pass_complete_findings: bool) -> str:
    handoff = f"\n\n{HANDOFF_RULE}" if pass_complete_findings else ""
    return f"""You coordinate an investment-research team assessing whether Asterion Grid is ready to scale its
battery-storage business.

1. Give the web sources below to web-researcher and the internal documents to document-analyst.
2. When both have reported, use synthesizer to write the readiness assessment for the investment committee.
3. Return the synthesizer's assessment as your final answer.{handoff}

WEB SOURCES:
{WEB_SOURCES}
INTERNAL DOCUMENTS:
{DOC_SOURCES}"""


def coverage(text: str) -> dict:
    """For each source: is its ID, its figure and its limitation present in `text`?"""
    return {
        sid: {
            "id": sid in text,
            "figure": bool(re.search(fig, text, re.I)),
            "limitation": bool(re.search(lim, text, re.I)),
        }
        for sid, (fig, lim) in CHECKS.items()
    }


def norm(text: str) -> str:
    return re.sub(r"[\s*_`#|>-]+", " ", text).strip().lower()


def verbatim_share(findings: str, handoff: str) -> tuple[int, int]:
    """How many of the researchers' own lines reach the synthesizer word for word?"""
    lines = [norm(line) for line in findings.splitlines()]
    lines = [line for line in lines if len(line) >= 25]
    target = norm(handoff)
    return sum(line in target for line in lines), len(lines)


def tokens(usage: dict) -> str:
    total_in = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return f"tokens in {total_in}, out {usage.get('output_tokens', 0)}"


def summarise(cov: dict) -> str:
    n = len(cov)
    return (f"IDs {sum(c['id'] for c in cov.values())}/{n}, figures {sum(c['figure'] for c in cov.values())}/{n}, "
            f"limitations {sum(c['limitation'] for c in cov.values())}/{n}")


def main() -> None:
    print(f"Model: {MODEL}")
    runs = {}
    for label, complete, title in (
        ("naive", False, "NEGATIVE SIDE: coordinator writes the synthesizer's prompt however it likes"),
        ("improved", True, "POSITIVE SIDE: complete findings go into the synthesizer's Task prompt"),
    ):
        banner(title)
        started = time.monotonic()
        run = asyncio.run(run_coordinator(coordinator_prompt(complete)))
        run["seconds"] = time.monotonic() - started
        run["handoff"] = "\n".join(c["prompt"] for c in run["task_calls"] if c["agent"] == "synthesizer")
        run["findings"] = "\n".join(c["returned"] for c in run["task_calls"] if c["agent"] != "synthesizer")
        # Measure the synthesizer's OWN output: the coordinator may edit it before its final answer.
        run["assessment"] = "\n".join(c["returned"] for c in run["task_calls"] if c["agent"] == "synthesizer")
        runs[label] = run

        print(f"Coordinator tool list (init): {[t for t in run['available_tools'] if t in ('Task', 'Agent')]}")
        print(f"Task calls: {[c['agent'] for c in run['task_calls']]}")
        print(f"\n--- What the two researchers returned to the coordinator ({len(run['findings'])} chars) ---")
        print(run["findings"])
        print(f"\n--- Synthesizer's Task prompt, as the coordinator wrote it ({len(run['handoff'])} chars) ---")
        print(run["handoff"] or "(no synthesizer call)")
        print("\n--- Synthesizer's assessment, as returned to the coordinator ---")
        print(run["assessment"] or "(nothing returned)")
        print(f"\nElapsed {run['seconds']:.1f}s | {tokens(run['usage'])}")

    banner("COMPARISON (measured from the synthesizer's Task prompt and the assessment it returned)", "-")
    for label, run in runs.items():
        handoff_cov, final_cov = coverage(run["handoff"]), coverage(run["assessment"])
        kept, total = verbatim_share(run["findings"], run["handoff"])
        print(f"{label}:")
        print(f"  researchers returned:    {len(run['findings']):>5} chars")
        print(f"  synthesizer Task prompt: {len(run['handoff']):>5} chars | {summarise(handoff_cov)}")
        print(f"  researcher lines passed word for word: {kept}/{total}")
        print(f"  synthesizer's assessment:             | {summarise(final_cov)}")
        lost = [sid for sid, c in handoff_cov.items() if not c["limitation"]]
        print(f"  limitations missing from the handoff: {lost or 'none'}")
        print(f"  elapsed {run['seconds']:.1f}s, {tokens(run['usage'])}")


if __name__ == "__main__":
    main()
