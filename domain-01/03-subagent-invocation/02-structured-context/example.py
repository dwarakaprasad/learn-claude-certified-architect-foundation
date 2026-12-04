"""D1 › 1.3 › S2: Keep source metadata separate from content when passing findings between agents.

Skill in: "Using structured data formats to separate content from metadata (source URLs, document names,
page numbers) when passing context between agents to preserve attribution"
Scenario: A research team prepares a source-attributed briefing on fictional Asterion Grid for a
diligence file. Two versions of the same supply agreement and two safety memos are in the evidence, so a
claim cited to the wrong document is a real error, not a cosmetic one.

Both runs already apply S1: the coordinator passes the researchers' complete findings to the synthesizer.
Naive: researchers return a prose research note and are told to cite their sources.
Improved: researchers return a JSON array in which every finding has a `content` field and a separate
`metadata` object (source_id, document_name, source_url, page, date). The format has one owner (the agent
definitions): the coordinator is told not to restate it, and passes the JSON on unchanged.

Run from the repository root:
    .venv/bin/python domain-01/03-subagent-invocation/02-structured-context/example.py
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
# Source records, as a document store would return them. Note the near-duplicates:
# SRC-PA-2023 vs SRC-PA-2026 (same agreement, different years, different figures) and
# SRC-SAF-9 vs SRC-SAF-14 (two safety memos). Pages are distinct, so a page cited next to a figure tells
# us which document the claim was attributed to.
# ---------------------------------------------------------------------------
PUBLIC_RECORDS = """
source_id: SRC-WEB-17
document_name: Partner pilot note
source_url: https://partners.example.invalid/asterion/pilot-note-2026-08
page: n/a (web page)
date: 2026-08-12
text: 60 pilot sites averaged 92% availability over 90 days. This is a pilot result, not a validated
full-year operating record.

source_id: SRC-WEB-31
document_name: Grid-operator interconnection notice
source_url: https://gridop.example.invalid/notices/2026-1005
page: n/a (web page)
date: 2026-10-05
text: Two of the four planned expansion sites face an average interconnection delay of 14 months.
"""

INTERNAL_RECORDS = """
source_id: SRC-PA-2023
document_name: Cell supply agreement (original, 2023)
source_url: internal://legal/asterion/supply-agreement-2023.pdf
page: 9
date: 2023-03-01
text: The cell supplier is contracted for 45% of Asterion's cell volume.

source_id: SRC-PA-2026
document_name: Cell supply agreement, Amendment 2 (2026)
source_url: internal://legal/asterion/supply-agreement-amendment-2.pdf
page: 12
date: 2026-04-18
text: The supplier's share is raised to 68% of contracted volume. The agreement expires in March 2027. No
alternate supplier has completed qualification.

source_id: SRC-SAF-9
document_name: Safety test memo 9 (laboratory)
source_url: internal://safety/asterion/memo-09.pdf
page: 3
date: 2026-02-10
text: Thermal-runaway propagation tests passed in a controlled laboratory setup.

source_id: SRC-SAF-14
document_name: Safety incident memo 14 (field)
source_url: internal://safety/asterion/memo-14.pdf
page: 7
date: 2026-09-22
text: Two thermal events were recorded at pilot sites; neither propagated beyond one module. Root-cause
analysis is still open.
"""

SOURCES = {  # source_id -> (url, page, a pattern for the claim that should be attributed to it)
    "SRC-WEB-17":  ("https://partners.example.invalid/asterion/pilot-note-2026-08", None, r"92\s*%"),
    "SRC-WEB-31":  ("https://gridop.example.invalid/notices/2026-1005", None, r"14[\s-]*month"),
    "SRC-PA-2023": ("internal://legal/asterion/supply-agreement-2023.pdf", "9", r"45\s*%"),
    "SRC-PA-2026": ("internal://legal/asterion/supply-agreement-amendment-2.pdf", "12", r"68\s*%"),
    "SRC-SAF-9":   ("internal://safety/asterion/memo-09.pdf", "3", r"laborator|propagation tests? passed"),
    "SRC-SAF-14":  ("internal://safety/asterion/memo-14.pdf", "7", r"two thermal events|2 thermal events"),
}
DOCUMENT_NAMES = (  # distinctive part of each document_name
    r"pilot note", r"interconnection notice", r"original,? 2023|2023 (original|agreement)",
    r"amendment 2", r"memo 9|test memo", r"memo 14|incident memo",
)

# ---------------------------------------------------------------------------
# The researchers' output format is the technique. Everything else is identical.
# ---------------------------------------------------------------------------
PROSE_FORMAT = ("Return a concise research note on what your sources say about the assignment. "
                "Cite your sources.")

STRUCTURED_FORMAT = (
    "Return ONLY a JSON array, one object per finding:\n"
    '{"content": "<the finding in one or two sentences>", '
    '"metadata": {"source_id": "...", "document_name": "...", "source_url": "...", "page": "...", "date": "..."}}\n'
    "Copy every metadata value exactly as it appears in the source record. Keep metadata out of `content`."
)


def build_agents(structured: bool) -> dict:
    output_format = STRUCTURED_FORMAT if structured else PROSE_FORMAT
    return {
        "web-researcher": AgentDefinition(
            description="Analyses public web sources for a diligence question.",
            prompt="You analyse the public source records in your task. Report only what the records state. "
                   + output_format,
            tools=[],
        ),
        "document-analyst": AgentDefinition(
            description="Analyses internal contracts and memos for a diligence question.",
            prompt="You analyse the internal document records in your task. Report only what the records state. "
                   + output_format,
            tools=[],
        ),
        "synthesizer": AgentDefinition(
            description="Writes a source-attributed diligence briefing from research findings.",
            prompt="Write a short diligence briefing from the findings in your task. After every factual claim, "
                   "cite its document name, page and source URL. Never cite a source you were not given.",
            tools=[],
        ),
    }


def coordinator_prompt(structured: bool) -> str:
    handoff = ("The researchers' output format is set in their agent definitions: do not restate or change it "
               "in their Task prompts. Pass both researchers' JSON arrays to synthesizer unchanged, in its "
               "Task prompt."
               if structured else
               "Pass both researchers' complete findings to synthesizer in its Task prompt.")
    return f"""You coordinate a diligence research team. Question: what are Asterion Grid's main operating and
supply risks as it scales?

1. Give the public records to web-researcher and the internal records to document-analyst.
2. When both have reported, use synthesizer to write a source-attributed briefing for the diligence file.
   {handoff}
3. Return the synthesizer's briefing as your final answer.

PUBLIC RECORDS:
{PUBLIC_RECORDS}
INTERNAL RECORDS:
{INTERNAL_RECORDS}"""


async def run_coordinator(prompt: str, agents: dict) -> dict:
    """Run the coordinator once. Record each Task call it emits (with the exact prompt it wrote) and the
    text each subagent returned to the coordinator."""
    result, usage, task_calls, available_tools = "", {}, [], []
    last_text = {}  # tool_use_id -> the subagent's latest text, read from its own streamed messages
    returned = {}  # tool_use_id -> the subagent's own output
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(model=MODEL, max_turns=12, allowed_tools=["Task"], agents=agents),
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
                    if isinstance(block, ToolUseBlock) and block.name in {"Task", "Agent"}:
                        task_calls.append({
                            "id": block.id,
                            "agent": block.input.get("subagent_type", ""),
                            "prompt": str(block.input.get("prompt", "")),
                        })
        elif isinstance(message, UserMessage) and message.parent_tool_use_id is None:
            # A subagent's output comes back to the coordinator as a Task tool result.
            for block in message.content if isinstance(message.content, list) else []:
                if isinstance(block, ToolResultBlock):
                    content = block.content
                    if isinstance(content, list):
                        content = "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
                    returned[block.tool_use_id] = str(content or "")
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(f"Agent SDK query failed: {message.errors or message.subtype}")
            result, usage = message.result or result, message.usage or usage
    for call in task_calls:
        # A foreground Task returns the subagent's answer as its tool result. A background Task returns
        # only "Async agent launched...", so fall back to the subagent's own last message.
        tool_result = returned.get(call["id"], "")
        call["returned"] = (last_text.get(call["id"], "") if tool_result.startswith("Async agent launched")
                            else tool_result or last_text.get(call["id"], ""))
        call["background"] = tool_result.startswith("Async agent launched")
    return {"result": result, "task_calls": task_calls, "available_tools": available_tools, "usage": usage}


def attribution(text: str) -> dict:
    """Measure attribution in a handoff or briefing.

    urls:       how many of the six source URLs appear
    fabricated: URLs that appear but belong to no source
    names/pages: how many document names / page numbers appear
    paired:     for each source's claim, is there a line that states the claim AND names that source
                (its ID, its URL, or its page number)? Line-based, so use it on prose, not on pretty-printed JSON.
    misattributed: claims whose lines cite only another source's page (e.g. 68% next to page 9)
    """
    known_urls = {url for url, _, _ in SOURCES.values()}
    pages = [page for _, page, _ in SOURCES.values() if page]
    found_urls = set(re.findall(r"(?:https?|internal)://[^\s)\]\"'>,|`]+", text))
    found_urls = {u.rstrip(".;:") for u in found_urls}
    lines = text.splitlines()
    paired, misattributed = {}, []
    for sid, (url, page, claim) in SOURCES.items():
        claim_lines = [line for line in lines if re.search(claim, line, re.I)]
        page_pat = rf"(?:\bp\.?\s*|page\s*){page}\b" if page else None

        def names_source(line: str) -> bool:
            return sid in line or url in line or bool(page_pat and re.search(page_pat, line, re.I))

        paired[sid] = any(names_source(line) for line in claim_lines)
        if claim_lines and not paired[sid]:
            other_pages = [p for s, (_, p, _) in SOURCES.items() if s != sid and p]
            if any(re.search(rf"(?:\bp\.?\s*|page\s*){p}\b", line, re.I) for line in claim_lines for p in other_pages):
                misattributed.append(sid)
    return {
        "urls": len(found_urls & known_urls),
        "names": sum(bool(re.search(name, text, re.I)) for name in DOCUMENT_NAMES),
        "pages": sum(bool(re.search(rf"(?:\bp\.?\s*|page\W{{0,4}}){page}\b", text, re.I)) for page in pages),
        "n_pages": len(pages),
        "fabricated": sorted(found_urls - known_urls),
        "paired": sum(paired.values()),
        "unpaired": [sid for sid, ok in paired.items() if not ok],
        "misattributed": misattributed,
    }


def tokens(usage: dict) -> str:
    total_in = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return f"tokens in {total_in}, out {usage.get('output_tokens', 0)}"


def main() -> None:
    print(f"Model: {MODEL}")
    runs = {}
    for label, structured, title in (
        ("naive", False, "NEGATIVE SIDE: researchers return prose notes that cite their sources"),
        ("improved", True, "POSITIVE SIDE: findings travel as JSON with content and metadata separated"),
    ):
        banner(title)
        started = time.monotonic()
        run = asyncio.run(run_coordinator(coordinator_prompt(structured), build_agents(structured)))
        run["seconds"] = time.monotonic() - started
        synth_calls = [c for c in run["task_calls"] if c["agent"] == "synthesizer"]
        run["handoff"] = "\n".join(c["prompt"] for c in synth_calls)
        # Measure the synthesizer's OWN output: the coordinator may edit it before its final answer.
        run["briefing"] = "\n".join(c["returned"] for c in synth_calls)
        runs[label] = run
        print(f"Task calls: {[c['agent'] for c in run['task_calls']]}")
        for call in run["task_calls"]:
            if call["agent"] != "synthesizer":
                print(f"\n--- {call['agent']}: Task prompt written by the coordinator ---")
                print(call["prompt"])
                print(f"\n--- {call['agent']}: what it returned to the coordinator ---")
                print(call["returned"])
        print(f"\n--- Synthesizer's Task prompt ({len(run['handoff'])} chars) ---")
        print(run["handoff"] or "(no synthesizer call)")
        print("\n--- Synthesizer's briefing, as returned to the coordinator ---")
        print(run["briefing"] or "(nothing returned)")
        print(f"\nElapsed {run['seconds']:.1f}s | {tokens(run['usage'])}")

    banner("COMPARISON (measured from the synthesizer's Task prompt and the briefing it returned)", "-")
    n = len(SOURCES)
    for label, run in runs.items():
        print(f"{label}:")
        h, b = attribution(run["handoff"]), attribution(run["briefing"])
        print(f"  synthesizer's Task prompt: source URLs {h['urls']}/{n} | document names {h['names']}/{n} "
              f"| page numbers {h['pages']}/{h['n_pages']}")
        print(f"  synthesizer's briefing:    source URLs {b['urls']}/{n} | document names {b['names']}/{n} "
              f"| page numbers {b['pages']}/{b['n_pages']}")
        print(f"                             claims cited next to their own source {b['paired']}/{n} "
              f"| misattributed {b['misattributed'] or 'none'} | fabricated URLs {b['fabricated'] or 'none'}")
        print(f"  elapsed {run['seconds']:.1f}s, {tokens(run['usage'])}")


if __name__ == "__main__":
    main()
