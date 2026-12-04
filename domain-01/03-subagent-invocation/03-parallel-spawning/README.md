# 1.3.3 Spawn independent subagents in parallel

> **Exam:** D1 › 1.3 › S3, Task Statement 1.3: Configure subagent invocation, context passing, and spawning
> **Skill in:** "Spawning parallel subagents by emitting multiple Task tool calls in a single coordinator
> response rather than across separate turns"
> **Scenario:** An investment committee wants a readiness view on fictional Asterion Grid. A supplier-risk
> reviewer and a safety reviewer each check one independent piece of evidence.

## 1. The knowledge

**D1 › 1.3 › K1**: "The Task tool as the mechanism for spawning subagents, and the requirement that
allowedTools must include "Task"." Each subagent starts when the coordinator emits a Task `tool_use` block.
So the coordinator's **response shape** decides the schedule:

- **One response with two Task blocks.** The runtime gets both requests together and can run both subagents
  at once. The coordinator's next turn starts after both results are back.
- **Two responses with one Task block each.** The second subagent can't start until the first has finished,
  its result has gone back to the coordinator, and the coordinator has generated a new response.

It's the same idea as parallel tool calls in 1.1, applied to subagents.

**D1 › 1.3 › K3**: "The AgentDefinition configuration including descriptions, system prompts, and tool
restrictions". The two reviewers are defined once ([example.py:28-41](example.py#L28-L41)), each scoped
to one kind of evidence by its prompt and given `tools=[]`. That makes it clear the two assignments are
independent: neither needs the other's output. Parallelism only makes sense when that's true.

## 2. The negative side

### What was built

The coordinator gets a numbered work-order policy: "invoke supplier-risk and wait for its result, then
invoke safety-reviewer and wait. Finally synthesize." ([example.py:91-95](example.py#L91-L95)). Teams
write this when they picture the workflow as a checklist. It looks orderly and is easy to audit, and
nothing breaks: both reviewers run, and the report is fine.

Note that the serial order here is **instructed**. It stands for a procedure a team wrote down, not
something the model chose by itself. Without any ordering instruction, a capable model will often batch
independent calls on its own. The point is that a policy like this quietly costs you the parallelism.

### What goes wrong

Nothing in the output is wrong, and that is why it's easy to miss. The cost is in latency:

| Run | Task calls per coordinator response | Wall-clock |
| --- | --- | --- |
| naive, run 1 | `[['supplier-risk'], ['safety-reviewer']]` | 43.3 s |
| naive, run 2 | `[['supplier-risk'], ['safety-reviewer']]` | 48.5 s |

The second review waited for the first, and then for an extra coordinator turn. With two subagents that
costs about 20–30 s. With five independent research streams, the delay is the *sum* of all of them
instead of the slowest one.

### How to identify it

- **Symptom:** total time ≈ the sum of the subagents' times. In the transcript, each coordinator
  `AssistantMessage` contains one Task block, and a tool result arrives between them.
- **Diagnosis (K1):** spawning is a tool call, and tool calls in separate responses can't overlap. So the
  question to ask is *how many Task blocks are in one coordinator response?*
  [run_coordinator](example.py#L50-L80) answers it by grouping the coordinator's `ToolUseBlock`s by their
  parent message ([example.py:61-70](example.py#L61-L70)). Only messages with `parent_tool_use_id is None`
  count, because those are the coordinator's own turns and not a subagent's.
- **Fixes that fall short:**
  - *"Add more subagents."* More agents emitted one per turn still run one at a time.
  - *"Trust the final report."* A report that names both reviewers proves both ran. It doesn't show they
    ran at the same time. Only the message structure (or timings) shows that.
  - *"Make one subagent do both checks."* That removes the wait, but it also removes the specialisation and
    the separate contexts that 1.2 and K3 are about.

## 3. The positive side

The improved policy ([example.py:84-90](example.py#L84-L90)) says the two assignments are independent and
asks for both Agent tool calls "in the SAME response and before waiting for any result", with synthesis
after both return. Nothing else changes: the same agents, evidence and `allowed_tools=["Task"]`.

| Run | Task calls per coordinator response | Wall-clock |
| --- | --- | --- |
| improved, run 1 | `[['supplier-risk', 'safety-reviewer']]` | 25.5 s |
| improved, run 2 | `[['supplier-risk', 'safety-reviewer']]` | 16.6 s |

Both reviewers were spawned from one response, and the run took about half as long. This is the
measurement preparation exercise 17 asks for: "Measure the latency improvement compared to sequential
execution."

> **History of this example:** an earlier version of this README, recorded with an older runtime build,
> reported that the improved prompt still produced one call per response. The 2026-12-03 runs below
> batch reliably. Behaviour depends on the model and the runtime, which is why the script measures the
> message structure every run instead of assuming it.

## How the code observes it

| What we want to know | Where it comes from in the Agent SDK |
| --- | --- |
| Can the coordinator spawn at all? | `ClaudeAgentOptions(allowed_tools=["Task"], agents=AGENTS)` ([example.py:54](example.py#L54)). The `init` `SystemMessage` lists `Task` among the available tools |
| Which calls came from the coordinator? | `AssistantMessage.parent_tool_use_id is None`. Subagent messages carry the id of the Task call that spawned them |
| Were they in the same response? | Several `ToolUseBlock`s named `Task`/`Agent` in **one** `AssistantMessage.content`, grouped by `message_id` ([example.py:67-70](example.py#L67-L70)) |
| Which subagent? | `block.input["subagent_type"]`. The assignment itself is `block.input["prompt"]` |

## Run it

    .venv/bin/python domain-01/03-subagent-invocation/03-parallel-spawning/example.py

Tool backends: none. The two evidence facts are a string constant in `example.py`, and both reviews are
real Agent SDK subagent calls. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides). About
60–75 s for both runs.

## What you'll see

*Two real runs, 2026-12-03, claude-haiku-5-5. Trimmed.*

```text
NEGATIVE SIDE: wait for each independent result before spawning the next
Agent calls per coordinator response: [['supplier-risk'], ['safety-reviewer']]
Responses containing multiple Task calls: 0
elapsed: 48.5s            (run 1: 43.3s)

POSITIVE SIDE: emit all independent Task calls in one response
Agent calls per coordinator response: [['supplier-risk', 'safety-reviewer']]
Responses containing multiple Task calls: 1
elapsed: 16.6s            (run 1: 25.5s)

COMPARISON (computed from actual Task tool blocks)
naive: 2 Task calls across 2 coordinator responses; largest same-response batch 1
improved: 2 Task calls across 1 coordinator responses; largest same-response batch 2
```

Both runs gave the same shape: serial for the work-order policy, one batch for the improved prompt. The
two final reports reached the same verdict ("not ready to expand") with similar conditions, so the
technique changed when the work happened, not its quality. Timings vary by ±10 s with API load. The
roughly 2× difference held in both runs.

## Exam takeaways

- Independent subagents → **several Task calls in one coordinator response**. The distractor is "spawn
  them one per turn" or a procedural "first A, then B" instruction for work that has no dependency.
- Parallelism is shown by the **message structure** (several Task blocks in one `AssistantMessage`) or by
  wall-clock time, never by a final report that mentions every agent.
- Only parallelise work that is really independent. If B needs A's findings, A must finish first, and its
  findings then have to be passed in B's prompt (S1).
