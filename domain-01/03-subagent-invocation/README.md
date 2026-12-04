# 1.3 Configure subagent invocation, context passing, and spawning

Section 1.2 was about the *architecture* of a multi-agent system: hub-and-spoke, who decides what, and
coverage. This section covers the *mechanics* of one delegation:

- how a coordinator is allowed to spawn a subagent at all;
- what that subagent can see;
- how findings cross from one agent to the next without losing evidence or attribution;
- how several subagents are started at once;
- how the assignment is worded.

The exam's setting is again **Scenario 3: Multi-Agent Research System**: a coordinator with web-research,
document-analysis and synthesis subagents. All four examples use one fictional company, Asterion Grid, a
battery-storage business considering expansion, so the evidence stays familiar from example to example.

## Why the Agent SDK here (and not the Messages API, as in 1.2)

1.2 wrote the coordinator by hand over the Messages API because the coordinator's *decisions* were the
lesson. 1.3 tests the SDK mechanics themselves: the Task tool, `allowedTools` containing `"Task"`,
`AgentDefinition`, and Task calls emitted in one response. So every example here is a real
`claude_agent_sdk.query(...)` run in which Claude is the coordinator and spawns real subagents.
Preparation exercises 16–18 describe this setup.

The catch is that the coordinator is now a model, not Python. What it passes to a subagent is whatever it
*writes* in the Task call. The examples therefore measure that written text directly, instead of trusting
the final report.

## The Agent SDK pieces these examples use

| Piece | What it is | Where you see it |
| --- | --- | --- |
| `AgentDefinition(description, prompt, tools)` | One subagent type. The **description** tells the coordinator when to use it, the **prompt** is its system prompt, and **tools** is what it may use (`[]` = nothing, it works only from its Task prompt) | every `example.py`, near the top |
| `ClaudeAgentOptions(agents={...}, allowed_tools=["Task"])` | Registers the subagent types and pre-approves the Task tool for the coordinator. `allowed_tools` is a *permission* allowlist: the `init` message still lists other built-in tools, but only the allowed ones run without a prompt | `run_coordinator()` in every example |
| The Task tool | How the coordinator spawns a subagent: a `ToolUseBlock` with `input = {"subagent_type": ..., "description": ..., "prompt": ...}`. Recent runtimes call the tool `Agent` and accept `Task` as an alias, so the code accepts both names | all four |
| `AssistantMessage.parent_tool_use_id` | `None` for the coordinator's own turns. For a subagent's messages, it's the id of the Task call that spawned it. This is how the code tells the coordinator's actions apart from the subagents' | all four |
| Task tool **result** | What the subagent hands back. The coordinator sees only this, never the subagent's internal turns | S1, S2 |
| `ResultMessage.result` | The **coordinator's** final answer. It may rewrite or add to a subagent's output, so it isn't a reliable measure of what a subagent produced | S1, S2 (see "Traps" below) |

## Knowledge of

### D1 › 1.3 › K1: The Task tool, and `allowedTools` must include `"Task"`

> "The Task tool as the mechanism for spawning subagents, and the requirement that allowedTools must
> include "Task" for a coordinator to invoke subagents"

Defining subagents isn't enough. A subagent only runs when the coordinator emits a Task tool call, so the
coordinator must be allowed to use Task. If `"Task"` is missing from `allowedTools`, a team can define
perfect specialists and still see the coordinator do all the work itself. That symptom points straight to
K1. Because spawning *is* a tool call, it follows the tool-call rules from 1.1. Several Task blocks in
one response can run together, which is S3. The arguments of the call are everything the subagent gets,
which is K2. *(General Claude Code knowledge, not exam content: the tool appears as `Agent` in current
runtimes, with `Task` still accepted. Check the `init` tool list when debugging.)*

You'll see this in: all four examples ([S3](03-parallel-spawning/README.md) is about it directly).

### D1 › 1.3 › K2: Subagent context must be passed explicitly

> "That subagent context must be explicitly provided in the prompt—subagents do not automatically inherit
> parent context or share memory between invocations"

A subagent starts with its own system prompt and the Task prompt the coordinator writes. It does not see:

- the coordinator's conversation;
- the documents the coordinator was given;
- what an earlier subagent returned;
- anything from its own earlier invocations.

So a synthesis agent knows only the findings that were written into its prompt, in the form they were
written. When a downstream agent "misses" a fact, the first question is: *was it in that agent's Task
prompt?* Often the reasoning is fine and the problem is context passing. The fix is in the handoff, not in
the downstream agent's instructions.

You'll see this in: [S1](01-passing-findings/README.md), [S2](02-structured-context/README.md) and
[S4](04-goal-oriented-delegation/README.md).

### D1 › 1.3 › K3: AgentDefinition: description, system prompt, tool restrictions

> "The AgentDefinition configuration including descriptions, system prompts, and tool restrictions for
> each subagent type"

Each subagent type is defined once:

- its **description** is what the coordinator reads when it picks an agent (1.2 S1);
- its **prompt** sets role-level behaviour that holds on every call;
- its **tools** limit what it can do, such as read-only `Read`/`Grep` for an analyst, or no tools for a
  synthesizer that should work only from what it's given.

Keep this separate from the **per-call Task prompt**, which carries this assignment and its evidence. The
two layers interact. S2 shows a coordinator's Task prompt overriding an output format set in the
`AgentDefinition`, so rules that must hold on every call need one clear owner.

You'll see this in: all four ([S4](04-goal-oriented-delegation/README.md) relies on tool restrictions
directly).

### D1 › 1.3 › K4: Fork-based sessions for divergent exploration

> "Fork-based session management for exploring divergent approaches from a shared analysis baseline"

Sometimes you want to try two approaches from the *same* starting point. For example, after an agent has
read a codebase or a data room, you might want to compare "acquire" against "partner", or two different
refactors. A **fork** copies the session so far, and each branch continues independently from that shared
baseline. Neither branch sees the other's later turns, and the original session isn't changed. This
differs from:

- **a fresh session**, which loses the baseline and makes you pay to rebuild it;
- **a Task subagent**, which starts empty and gets only its prompt (K2);
- **resuming** the same session, which continues one history instead of branching it.

In the Agent SDK you capture the `session_id` and start a branch with
`ClaudeAgentOptions(resume=session_id, fork_session=True)`. *(API detail is general SDK knowledge.
Session resumption and forking are covered in depth in 1.7.)* None of the four 1.3 skill bullets needs a
fork, so there is no runnable fork example in this section.

## Skills in → examples

| # | Skill (exam wording, shortened) | Scenario | Did the naive version fail? | Folder |
| --- | --- | --- | --- | --- |
| S1 | Pass complete prior-agent findings to the synthesis subagent | Investment-readiness assessment from 12 sources | **No, not with Haiku 5.5.** The coordinator kept every fact while rewriting the findings in its own words. The README explains when this breaks | [01-passing-findings](01-passing-findings/README.md) |
| S2 | Separate content from metadata in handoffs | Source-attributed diligence briefing, with near-duplicate documents | **Often.** Prose notes dropped source URLs in 10 of 14 runs. JSON kept them, once the schema had one owner | [02-structured-context](02-structured-context/README.md) |
| S3 | Emit several Task calls in one coordinator response | Two independent risk reviews | **Yes, every run.** Serial: 43–48 s. Batched: 17–26 s | [03-parallel-spawning](03-parallel-spawning/README.md) |
| S4 | Delegate with goals and quality criteria, not procedures | Readiness assessment from an evidence folder | **Yes, every run.** 2 of 4 files read compared with 4 of 4 | [04-goal-oriented-delegation](04-goal-oriented-delegation/README.md) |

## How the pieces fit

A coordinator that can delegate (`allowedTools` includes `"Task"`, K1) works with a team of well-defined
specialists (`AgentDefinition`, K3). When several research streams don't depend on each other, it starts
them in **one** response (S3), and gives each a **goal and a quality bar** rather than a script (S4). The
specialists can't see anything the coordinator didn't write down (K2). So when their results go to
synthesis, the coordinator passes the **complete findings** (S1) in a **structured form** that keeps each
claim tied to its source (S2). If the team later wants to compare two strategies from the same analysis,
it forks the session instead of starting over (K4).

## Traps found while building these examples

These are general lessons from the real runs, not exam content, but they make the exam's reasoning
concrete:

- **Measure at the boundary.** The coordinator's final answer once added source URLs back into a briefing
  whose synthesizer never received them, because the coordinator had the original records. Measuring
  `ResultMessage.result` would have hidden the loss. The S1 and S2 scripts measure the synthesizer's own
  output and the exact Task prompt it was given.
- **The runtime may background a subagent.** Sometimes the Task tool result was only "Async agent
  launched…", and the real output arrived later in the subagent's own messages, matched by
  `parent_tool_use_id`. The S1 and S2 scripts handle both cases.
- **Per-call prompts override role prompts.** Even with the output format set in the `AgentDefinition`,
  the coordinator sometimes wrote its own schema into the Task prompt and fields disappeared (S2).
- **Behaviour changes between runtime builds.** An earlier S3 recording didn't batch. Today's runs do.
  Every example measures behaviour on each run instead of assuming it.
