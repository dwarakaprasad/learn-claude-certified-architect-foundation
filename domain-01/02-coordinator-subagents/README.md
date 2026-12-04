# 1.2 Orchestrate multi-agent systems with coordinator-subagent patterns

Once one agentic loop (1.1) isn't enough, you split the work. A **coordinator** plans the work, delegates
parts of it to specialist **subagents**, and combines what they return. This section covers that
architecture: who talks to whom, who decides what gets done, and how to avoid both gaps and duplicated work.
The mechanics of spawning subagents (the Task tool, `allowedTools`, passing context explicitly) are in 1.3.
Error propagation is covered in depth in 5.3.

The exam's setting for this section is **Scenario 3: Multi-Agent Research System**, in which a coordinator
delegates to web search, document analysis, synthesis and report subagents. All four examples here are
research systems of that shape. The coordinator logic is written by hand over the Messages API, so every
routing decision is visible in the code.

## Why the Messages API and not the Agent SDK

**What these examples use:** the Anthropic Python SDK (`anthropic`). Every Claude call is a
`client.messages.create(...)` request. The coordinator and every subagent are plain Python functions, and
each subagent starts its own fresh `messages` list. The Claude Agent SDK (`claude_agent_sdk`) is not used
in 1.2.

The exam's Scenario 3 says the research system is built "using the Claude Agent SDK", so this choice needs
explaining. These are the reasons:

1. **The coordinator's decisions are what you're learning here.** Every 1.2 skill is a decision the
   coordinator makes: which subagents to run (S1), who owns which slice (S2), whether coverage is
   sufficient (S3), and how a failure is handled and reported (S4). Written by hand, each decision is a
   line of Python you can read, link to and change. In the Agent SDK, most of these decisions live in the
   coordinator's prompt and in Task calls made inside the Claude Code process. The pattern is the same,
   but it's harder to see.
2. **The naive and improved versions must differ only in the technique.** In hand-written code, the
   difference between `naive()` and `improved()` is a few clearly marked lines. With the Agent SDK, the
   naive version would differ mostly in prompt wording, and that makes the comparison harder to trust.
3. **The comparisons need exact numbers.** Each example counts every subagent invocation, tool call and
   token through one `call()` wrapper, including the hidden peer-to-peer hops in S4. The Agent SDK reports
   usage per run (`ResultMessage`), and you can get per-subagent detail through hooks. For side-by-side
   numbers, the direct API is simpler and lighter.
4. **Section 1.2 doesn't test any API.** Its Knowledge and Skills bullets are about architecture:
   hub-and-spoke, isolated context, the coordinator's role, decomposition. SDK mechanics are tested in
   **1.3**: the Task tool, `allowedTools` including `"Task"`, explicit context passing, and parallel Task
   calls (exam appendix and preparation exercises 16–17). The 1.3 examples use the Agent SDK with real
   `AgentDefinition`s.
5. **Cost and speed.** Each Agent SDK run starts the Claude Code CLI with its own system prompt and
   built-in tools. Twelve multi-agent runs (four examples, naive and improved, several times each) are
   faster and cheaper over the Messages API. *(General knowledge, not exam content.)*

**On the exam, read these patterns as Agent SDK systems.** Each skill README has an **Agent SDK parity**
section that maps the example onto `AgentDefinition`, the Task tool, `allowed_tools`, hooks and structured
output:

| Skill | Agent SDK parity in one line |
|---|---|
| S1 | Subagent `description`s plus the coordinator's prompt decide which Task calls happen. For deterministic routing, run a routing step before the coordinator starts |
| S2 | Several Task calls in one response run in parallel. Each Task `prompt` carries the scope. Enforce the partition with per-agent `tools` or a `PreToolUse` hook |
| S3 | The refinement loop goes either in the coordinator's prompt or around `ClaudeSDKClient` turns with `output_format`. `max_turns` is only a guard |
| S4 | Only the coordinator holds `"Task"`. Get observability from Task messages, `SubagentStart`/`SubagentStop` hooks and `agent_id` on tool hooks. Errors come back as structured `is_error` results |

## Knowledge of

### D1 › 1.2 › K1: Hub-and-spoke architecture
> "Hub-and-spoke architecture where a coordinator agent manages all inter-subagent communication, error
> handling, and information routing"

The coordinator is the hub and each subagent is a spoke. There are no links between spokes: when synthesis
needs more search results, it goes back through the coordinator. This gives the system one complete trace of
what happened, one place where failures are handled with one policy, and one component that decides what
each subagent is told. Direct subagent-to-subagent calls look efficient, but they hide work and errors
inside individual subagents' contexts.

You'll see this in: [04-coordinator-routed-communication](04-coordinator-routed-communication/README.md),
[01-dynamic-subagent-selection](01-dynamic-subagent-selection/README.md)

### D1 › 1.2 › K2: Subagents have isolated context
> "How subagents operate with isolated context—they do not inherit the coordinator's conversation history
> automatically"

A subagent starts with an empty conversation. It knows only what the coordinator puts in its prompt: no
user history, no earlier results, nothing another subagent found. Two consequences follow. Anything a
subagent needs (constraints, prior findings, its scope) must be passed explicitly. And subagents can't
coordinate with each other on their own, so they can't avoid overlapping work or share errors unless the
coordinator arranges it. (Section 1.3 covers the mechanics of passing context.)

You'll see this in: [02-research-scope-partitioning](02-research-scope-partitioning/README.md),
[04-coordinator-routed-communication](04-coordinator-routed-communication/README.md)

### D1 › 1.2 › K3: What the coordinator is for
> "The role of the coordinator in task decomposition, delegation, result aggregation, and deciding which
> subagents to invoke based on query complexity"

The coordinator has four jobs. **Decomposition** splits the request into parts. **Delegation** gives each
part to the right subagent with the right context. **Aggregation** combines the results and judges whether
they are good enough. **Selection** decides how much of the system a given query needs. The last two are the
ones people tend to forget: teams build a coordinator that always runs every stage once and returns
whatever comes out.

You'll see this in: [01-dynamic-subagent-selection](01-dynamic-subagent-selection/README.md),
[02-research-scope-partitioning](02-research-scope-partitioning/README.md),
[03-iterative-refinement-loop](03-iterative-refinement-loop/README.md)

### D1 › 1.2 › K4: The risk of overly narrow decomposition
> "Risks of overly narrow task decomposition by the coordinator, leading to incomplete coverage of broad
> research topics"

If the coordinator's breakdown misses part of a broad topic, every subagent can succeed and the final report
is still incomplete. This is the failure in official sample Question 7: "AI in creative industries" was
split into three visual-arts subtasks, so music, writing and film were never researched. The diagnostic rule:
**when every subagent succeeded but the output is incomplete, look upstream at the coordinator**, not at the
subagents. The remedy is the evaluate-and-re-delegate loop in S3.

You'll see this in: [03-iterative-refinement-loop](03-iterative-refinement-loop/README.md),
[02-research-scope-partitioning](02-research-scope-partitioning/README.md)

## Skills in → examples

| # | Skill (exam wording, shortened) | Scenario | Folder |
|---|---|---|---|
| S1 | Coordinator analyses the query and dynamically selects subagents, rather than always running the full pipeline | Market-intelligence desk: quick fact vs investment-committee brief | [01-dynamic-subagent-selection](01-dynamic-subagent-selection/README.md) |
| S2 | Partition research scope across subagents to minimise duplication | EV battery supply chain, three parallel searchers | [02-research-scope-partitioning](02-research-scope-partitioning/README.md) |
| S3 | Iterative refinement: evaluate the synthesis for gaps, re-delegate targeted queries, re-synthesise until coverage is sufficient | Coastal cities and sea-level rise | [03-iterative-refinement-loop](03-iterative-refinement-loop/README.md) |
| S4 | Route all subagent communication through the coordinator | Due diligence on an acquisition target, court records time out | [04-coordinator-routed-communication](04-coordinator-routed-communication/README.md) |

## How the pieces fit

All four skills are the coordinator doing its job (K3) inside a hub-and-spoke system (K1). For each query it
**selects** how much of the pipeline to use (S1). It **partitions** the work so isolated subagents (K2)
don't repeat each other (S2). It **evaluates** what comes back and re-delegates until the topic is actually
covered (S3), which is the cure for narrow decomposition (K4). Because every message passes **through** it
(S4), it can see all of this, handle failures consistently, and report the true status of the result.
