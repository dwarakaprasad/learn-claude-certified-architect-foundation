# 1.2.4 Route all subagent communication through the coordinator

> **Exam:** D1 › 1.2 › S4, Task Statement 1.2: Orchestrate multi-agent systems with coordinator-subagent patterns
> **Skill in:** "Routing all subagent communication through the coordinator for observability, consistent error
> handling, and controlled information flow"
> **Scenario:** A due-diligence brief on Halvorsen Robotics (fictional) for an acquirer's corporate-development team

## 1. The knowledge

**D1 › 1.2 › K1**: "Hub-and-spoke architecture where a coordinator agent manages **all inter-subagent
communication, error handling, and information routing**." Subagents don't talk to each other. Every handoff
goes subagent → coordinator → subagent, so one component sees every hop, handles every failure the same way,
and decides what information goes where.

**D1 › 1.2 › K2**: subagents have isolated context. When subagent A calls subagent B directly, B's result,
including any errors, lands in **A's** context. The coordinator never sees it unless A chooses to repeat
it in prose.

## 2. The negative side

### What was built
To save round-trips, the analysis subagent gets an `ask_search_agent` tool that runs the search subagent
directly ([example.py:165-194](example.py#L165-L194)). The coordinator invokes analysis and then report.
This looks efficient: analysis fetches what it needs, when it needs it.

The search subagent, the analysis and report prompts, and the data sources are the same in both versions.
The `court_records` source times out on every request
([example.py:57-62](example.py#L57-L62)), and the news archive mentions a supplier threatening a USD 6M lawsuit.
That makes the litigation check the one that matters most.

### What goes wrong
Across four runs:
- **Hidden hops:** the analysis agent invoked the search subagent **4–6 times**. It retried the failing
  court-records source with its own ad-hoc policy, and none of those calls appeared in the coordinator's
  log. The coordinator's log has four lines (invoke analysis, analysis returned, invoke report, report
  returned), while 6–8 subagent invocations actually happened.
- **No structured knowledge of the failure:** the coordinator never recorded the court-records timeout, so
  its structured **delivery status was `COMPLETE`**. A downstream deal workflow reading that field would
  treat the brief as finished.
- **The prose disclosure held, by luck:** in all four runs, Haiku's analysis mentioned the timeout and the
  report repeated it. Nothing in the architecture guarantees this. Whether the failure reaches the brief
  depends on each subagent deciding to pass it on.

### How to identify it
- **Symptoms:** the coordinator's trace doesn't match what happened (calls, latency and token spend you
  can't attribute). Failures are handled differently depending on which subagent hit them. Status fields
  say "complete" while the text says "incomplete".
- **Root cause (K1 + K2):** communication goes peer-to-peer, so errors and data land in a subagent's
  isolated context instead of with the coordinator, which is the component responsible for error handling.
- **Fixes that fall short:**
  - *"Tell the analysis agent to always report failures."* This is a prompt-level request for something the
    architecture should guarantee, and the coordinator still can't see or log the hops.
  - *"Add logging inside each subagent."* This gives partial observability, but error handling is still
    decided separately in each subagent.
  - *"Give analysis all the search tools directly."* This removes the hop and the observability together.
    Sample Q9 rejects this over-broad access in favour of a **scoped** tool for the common case, with
    complex cases still routed through the coordinator.

## 3. The positive side

`improved()` ([example.py:201-241](example.py#L201-L241)) is hub-and-spoke:

1. The coordinator invokes the search subagent itself and logs the call and its `failed_sources`.
2. It applies **one error policy** to every failure ([example.py:212-223](example.py#L212-L223)): retry the
   source once, and if it still fails, record a coverage gap.
3. It passes findings **and coverage gaps** explicitly to analysis, then to report. This is the controlled
   information flow. The analysis subagent has no search tool.
4. It sets the structured delivery status from what it observed: `INCOMPLETE: court_records: not checked
   (timeout ...; retry also failed)` ([example.py:237](example.py#L237)).

## Agent SDK parity

| This example | Agent SDK equivalent |
|---|---|
| `naive()`: analysis gets an `ask_search_agent` tool and calls search directly | The equivalent is giving a subagent its own way to spawn or call other agents. Avoid it: keep `"Task"` **out of** every subagent's `AgentDefinition.tools` and allow it only for the coordinator (`allowed_tools=[..., "Task"]`). *(General Claude Code knowledge, not exam content: the subagent docs also state that subagents cannot spawn their own subagents.)* |
| `improved()`: the coordinator calls each subagent | The coordinator spawns each subagent with Task, and each result returns to the coordinator as the Task tool result |
| `coordinator_log` | `TaskStartedMessage` / `TaskNotificationMessage` in the message stream, `SubagentStart` / `SubagentStop` hooks, and `agent_id` on `PreToolUse` / `PostToolUse` hook inputs to attribute each tool call to the subagent that made it |
| `fetch_source` raising `SourceTimeout` and returning a structured error | A custom SDK MCP tool that returns `{"content": [...], "is_error": True}` with the error type and whether it is retryable (see 2.2). The `PostToolUseFailure` hook also fires on failed tool calls |
| One retry-then-record-gap policy in `improved()` | The same policy, either stated in the coordinator's prompt and applied to structured errors from subagents, or enforced in hooks or the outer Python code |
| `status = "INCOMPLETE: ..."` | Have the coordinator return structured output (`output_format`) that includes a status and a `coverage_gaps` field, and read it from the `ResultMessage` |

The SDK's design leans toward hub-and-spoke: only agents that hold the Task tool can spawn subagents. That
is exactly why this skill matters. The naive peer-to-peer pattern appears when a team works around the
design, for example with a custom tool that calls another agent directly, as `ask_search_agent` does here.

> Why these examples use the Messages API rather than the Agent SDK: see [the section README](../README.md#why-the-messages-api-and-not-the-agent-sdk).

## Run it

    .venv/bin/python domain-01/02-coordinator-subagents/04-coordinator-routed-communication/example.py

Tool backends: hard-coded `SOURCES` and `fetch_source()` in example.py (court records always time out).
Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides). About 90 s per run.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
[Coordinator's log]                         (naive)
  ["invoke analysis", "analysis returned", "invoke report", "report returned"]
[Subagent invocations that actually happened]
  ["analysis (called by coordinator)", "search (called by analysis)", "search (called by analysis)",
   "search (called by analysis)", "search (called by analysis)", "report (called by coordinator)"]

[Coordinator's log]                         (improved)
  ["invoke search: all four required sources",
   "search returned; failed sources: ['court_records']",
   "retry court_records once",
   "court_records still failing -> recorded as coverage gap",
   "invoke analysis with findings + coverage gaps", "invoke report with analysis + coverage gaps",
   "report returned"]

naive:
  subagent invocations (actual)            8
  ...of which invisible to the coordinator 6
  coordinator recorded the court failure   NO
  coordinator's delivery status            COMPLETE
  final brief discloses the unchecked courts yes
  Claude calls 20, tokens in/out 24776/11334, 59.5s
improved:
  subagent invocations (actual)            4
  ...of which invisible to the coordinator 0
  coordinator recorded the court failure   yes
  coordinator's delivery status            INCOMPLETE: court_records: not checked (timeout: upstream re
  final brief discloses the unchecked courts yes
  Claude calls 9, tokens in/out 9972/6058, 30.5s
```

The hidden hops, the inconsistent ad-hoc retries and the wrong `COMPLETE` status reproduced in every run.
The brief's prose disclosed the gap in both versions every time, so this run doesn't show a silently
dropped failure. With a less careful model, or a longer chain of hops, that is the next failure in line.
The routed version also used about half the calls and tokens, because the coordinator's single retry
policy replaced the analysis agent's repeated attempts.

## Exam takeaways
- Subagents talking directly to each other is the distractor. Choose answers that route everything through
  the coordinator, for **observability, consistent error handling, and controlled information flow**.
- Errors belong to the coordinator: structured failure info goes to it, and it decides whether to retry,
  continue with a gap, or escalate (see also sample Q8 and section 5.3).
- To cut round-trips, give a subagent a **scoped** tool for the common case (Q9). Don't make it a second
  coordinator.
