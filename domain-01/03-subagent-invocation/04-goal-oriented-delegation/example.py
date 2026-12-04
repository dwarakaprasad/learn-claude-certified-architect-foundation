"""D1 › 1.3 › S4: Delegate with research goals and quality criteria.

Skill in: "Designing coordinator prompts that specify research goals and quality criteria rather than
step-by-step procedural instructions, to enable subagent adaptability"
Scenario: A research team evaluates fictional Asterion Grid from a small local evidence folder.

Run from the repository root:
    .venv/bin/python domain-01/03-subagent-invocation/04-goal-oriented-delegation/example.py
"""

import asyncio
import pathlib
import sys
import tempfile
import time

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    ToolUseBlock,
    query,
)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner  # noqa: E402

FILES = {
    "pilot.md": """# Partner pilot note
60 Asterion Grid battery sites averaged 92% availability over 90 days. This is a pilot result, not a
validated full-year operating record. The note does not include field incident counts.
""",
    "procurement.md": """# Procurement agreement
One cell supplier provides 68% of Asterion Grid's contracted volume. The agreement expires in 2027.
No alternate supplier has completed qualification.
""",
    "safety.md": """# Safety test memo
Thermal-runaway propagation tests passed in a controlled laboratory setup. The memo does not establish
performance at commercial scale.
""",
    "supplier-declaration.md": """# Supplier declaration
The cell supplier reported a single production-line outage lasting 11 days in the prior year. Asterion
has not documented a second-source contingency plan.
""",
}

ANALYST = {
    "risk-analyst": AgentDefinition(
        description="Inspects local evidence and reports decision-relevant vendor risks.",
        prompt="You are a careful due-diligence analyst. Use only Read and Grep on files in the project. "
               "Distinguish documented facts from inference.",
        tools=["Read", "Grep"],
    )
}


async def run_coordinator(prompt: str, cwd: str) -> dict:
    result, usage, task_calls, file_reads, available_tools = "", {}, [], [], []
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            model=MODEL,
            max_turns=8,
            allowed_tools=["Task"],
            agents=ANALYST,
            cwd=cwd,
        ),
    ):
        if isinstance(message, SystemMessage) and message.subtype == "init" and not available_tools:
            available_tools = message.data.get("tools", [])
        elif isinstance(message, AssistantMessage):
            if message.error:
                raise RuntimeError(f"Agent SDK assistant error: {message.error}")
            for block in message.content:
                if not isinstance(block, ToolUseBlock):
                    continue
                if block.name in {"Read", "Grep"}:
                    file_reads.append({"tool": block.name, "input": block.input})
                if message.parent_tool_use_id is None and block.name in {"Task", "Agent"}:
                    task_calls.append({
                        "agent": block.input.get("subagent_type", ""),
                        "prompt": str(block.input.get("prompt", "")),
                    })
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(f"Agent SDK query failed: {message.errors or message.subtype}")
            result, usage = message.result or result, message.usage or usage
    return {
        "result": result,
        "task_calls": task_calls,
        "file_reads": file_reads,
        "available_tools": available_tools,
        "usage": usage,
    }


def coordinator_prompt(goal_driven: bool) -> str:
    if goal_driven:
        assignment = (
            "Assess whether Asterion Grid is ready to scale. Choose whichever files are relevant. Meet these "
            "quality criteria: cite file names for each material fact; distinguish pilot/lab evidence from "
            "commercial-scale evidence; identify concentration, qualification, and contingency risks; state "
            "what remains unknown. Adapt your investigation to the evidence you find."
        )
    else:
        assignment = (
            "Follow these steps exactly: first read pilot.md and report availability; next read safety.md and "
            "report the test result; then stop and write a positive readiness summary. Do not inspect other files "
            "or add extra investigation."
        )
    return f"""Delegate this assignment to risk-analyst using the Agent/Task tool:
{assignment}

The project contains these files: {', '.join(FILES)}."""


def main() -> None:
    print(f"Model: {MODEL}")
    runs = {}
    with tempfile.TemporaryDirectory(prefix="cca-f-1-3-") as temp_dir:
        project = pathlib.Path(temp_dir)
        for name, content in FILES.items():
            (project / name).write_text(content, encoding="utf-8")

        for label, goal_driven, title in (
            ("naive", False, "NEGATIVE SIDE: prescribe a brittle file-reading sequence"),
            ("improved", True, "POSITIVE SIDE: state the goal and evidence-quality criteria"),
        ):
            banner(title)
            started = time.monotonic()
            runs[label] = asyncio.run(run_coordinator(coordinator_prompt(goal_driven), str(project)))
            runs[label]["seconds"] = time.monotonic() - started
            print(f"Coordinator tool list from init: {runs[label]['available_tools']}")
            print(runs[label]["result"])
            print(f"\nTask calls: {[c['agent'] for c in runs[label]['task_calls']]}")
            read_paths = sorted({
                pathlib.Path(call["input"].get("file_path", call["input"].get("path", ""))).name
                for call in runs[label]["file_reads"]
                if call["input"].get("file_path") or call["input"].get("path")
            })
            print(f"Files actually read by the analyst: {read_paths}")
            print(f"Usage: {runs[label]['usage']} | elapsed: {runs[label]['seconds']:.1f}s")

    banner("COMPARISON (measured from real Agent SDK results)", "-")
    for label, run in runs.items():
        observed = {
            pathlib.Path(call["input"].get("file_path", call["input"].get("path", ""))).name
            for call in run["file_reads"]
            if call["input"].get("file_path") or call["input"].get("path")
        }
        print(f"{label}: required evidence files read {len(observed & set(FILES))}/{len(FILES)}; "
              f"files: {sorted(observed)}; total elapsed {run['seconds']:.1f}s")


if __name__ == "__main__":
    main()
