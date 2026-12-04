"""D1 › 1.3 › S3: Spawn independent subagents in one coordinator response.

Skill in: "Spawning parallel subagents by emitting multiple Task tool calls in a single coordinator response"
Scenario: A research team checks supplier risk, safety, and regulation for fictional Asterion Grid.

Run from the repository root:
    .venv/bin/python domain-01/03-subagent-invocation/03-parallel-spawning/example.py
"""

import asyncio
import pathlib
import sys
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

AGENTS = {
    "supplier-risk": AgentDefinition(
        description="Checks supplier concentration and qualification risk.",
        prompt="Assess only the supplier-risk evidence in your task. Report facts, their source labels, "
               "and a short implication.",
        tools=[],
    ),
    "safety-reviewer": AgentDefinition(
        description="Checks safety validation and field-performance evidence.",
        prompt="Assess only the safety evidence in your task. Report facts, their source labels, "
               "and a short implication.",
        tools=[],
    ),
}

ASSIGNMENTS = """
Assess Asterion Grid's readiness to expand its battery-storage product.
Independent evidence: one cell supplier accounts for 68% of contracted volume, with no alternate qualified.
Separately, lab propagation tests passed, but there are no field incident counts or full-year results.
"""


async def run_coordinator(prompt: str) -> dict:
    result, usage, batches, available_tools = "", {}, {}, []
    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(model=MODEL, max_turns=8, allowed_tools=["Task"], agents=AGENTS),
    ):
        if isinstance(message, SystemMessage) and message.subtype == "init" and not available_tools:
            available_tools = message.data.get("tools", [])
        elif isinstance(message, AssistantMessage):
            if message.error:
                raise RuntimeError(f"Agent SDK assistant error: {message.error}")
            if message.parent_tool_use_id is None:
                calls = [
                    block for block in message.content
                    if isinstance(block, ToolUseBlock) and block.name in {"Task", "Agent"}
                ]
                if calls:
                    batch_id = message.message_id or message.uuid or f"response-{len(batches)}"
                    batch = batches.setdefault(batch_id, {"agents": [], "prompts": []})
                    batch["agents"].extend(block.input.get("subagent_type", "") for block in calls)
                    batch["prompts"].extend(str(block.input.get("prompt", "")) for block in calls)
        elif isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(f"Agent SDK query failed: {message.errors or message.subtype}")
            result, usage = message.result or result, message.usage or usage
    return {
        "result": result,
        "batches": list(batches.values()),
        "available_tools": available_tools,
        "usage": usage,
    }


def coordinator_prompt(parallel: bool) -> str:
    if parallel:
        instruction = (
            "The two assignments are independent. Your next assistant response must emit exactly two Agent "
            "tool calls, one to supplier-risk and one to safety-reviewer, in the SAME response and before "
            "waiting for any result. Do not split them across assistant responses. After both return, synthesize "
            "their findings into a readiness summary."
        )
    else:
        instruction = (
            "Handle one assignment at a time: invoke supplier-risk and wait for its result, then invoke "
            "safety-reviewer and wait. Finally synthesize."
        )
    return f"""You coordinate research for an investment committee. Follow this work-order policy:
{instruction}

Use the configured subagents and keep their assignments distinct.

{ASSIGNMENTS}"""


def main() -> None:
    print(f"Model: {MODEL}")
    runs = {}
    for label, parallel, title in (
        ("naive", False, "NEGATIVE SIDE: wait for each independent result before spawning the next"),
        ("improved", True, "POSITIVE SIDE: emit all independent Task calls in one response"),
    ):
        banner(title)
        started = time.monotonic()
        runs[label] = asyncio.run(run_coordinator(coordinator_prompt(parallel)))
        runs[label]["seconds"] = time.monotonic() - started
        print(f"Coordinator tool list from init: {runs[label]['available_tools']}")
        print(runs[label]["result"])
        print(f"\nAgent calls per coordinator response: {[batch['agents'] for batch in runs[label]['batches']]}")
        print(f"Responses containing multiple Task calls: "
              f"{sum(len(batch['agents']) > 1 for batch in runs[label]['batches'])}")
        print(f"Usage: {runs[label]['usage']} | elapsed: {runs[label]['seconds']:.1f}s")

    banner("COMPARISON (computed from actual Task tool blocks)", "-")
    for label, run in runs.items():
        counts = [len(batch["agents"]) for batch in run["batches"]]
        print(f"{label}: {sum(counts)} Task calls across {len(counts)} coordinator responses; "
              f"largest same-response batch {max(counts, default=0)}")


if __name__ == "__main__":
    main()
