# 1.1 Design and implement agentic loops for autonomous task execution

An agent is a loop: your code calls Claude, runs the tools it asks for, feeds the results back, and repeats
until Claude says it's done. This section is about writing that loop correctly. Every other Domain 1
section (coordinators, subagents, hooks, sessions) is built on top of it.

## Knowledge of

### D1 › 1.1 › K1: The agentic loop lifecycle
> "sending requests to Claude, inspecting stop_reason ("tool_use" vs "end_turn"), executing requested tools,
> and returning results for the next iteration"

Each API response carries a `stop_reason` explaining why Claude stopped generating. `"tool_use"` means the
response contains one or more `tool_use` blocks (name, input, `id`) that your code must execute before calling
Claude again. `"end_turn"` means Claude has finished its turn. The loop is: call → inspect `stop_reason` → run
tools → return results → call again, until `end_turn`. *(General API knowledge: other stop reasons such as
`max_tokens` exist too. The exam frames the loop around these two.)*

You'll see this in: [01-stop-reason-loop-control](01-stop-reason-loop-control/README.md), [03-loop-termination-anti-patterns](03-loop-termination-anti-patterns/README.md)

### D1 › 1.1 › K2: Tool results are appended to conversation history
> "How tool results are appended to conversation history so the model can reason about the next action"

Claude is stateless between calls, so the `messages` list is its only memory. After each tool round you append
Claude's assistant turn exactly as returned (including its `tool_use` blocks), then a user turn holding one
`tool_result` per call, matched by `tool_use_id`. If a result is missing, the next call can't see what the tool
returned: Claude repeats the call, guesses, or contradicts the data.

You'll see this in: [02-tool-results-in-context](02-tool-results-in-context/README.md)

### D1 › 1.1 › K3: Model-driven decisions vs pre-configured sequences
> "The distinction between model-driven decision-making (Claude reasons about which tool to call next based
> on context) and pre-configured decision trees or tool sequences"

In a pre-configured flow, the developer hard-codes the order of tool calls. In a model-driven flow, Claude picks
the next step from what it has learned so far, so it can adapt when a lookup reveals something unexpected.
That adaptability is what makes it an agent. It also means only Claude knows how many steps a task takes, which
is why the loop must defer to `stop_reason`. Code-level constraints still have their place where rules must
be guaranteed (see 1.4 and 1.5).

You'll see this in: [01-stop-reason-loop-control](01-stop-reason-loop-control/README.md), [03-loop-termination-anti-patterns](03-loop-termination-anti-patterns/README.md)

## Skills in → examples

| # | Skill (exam wording, shortened) | Scenario | Folder |
|---|---|---|---|
| S1 | Loop continues on `"tool_use"`, terminates on `"end_turn"` | Electronics retailer support: laptop order never arrived | [01-stop-reason-loop-control](01-stop-reason-loop-control/README.md) |
| S2 | Add tool results to context between iterations | Streaming service billing: charged twice | [02-tool-results-in-context](02-tool-results-in-context/README.md) |
| S3 | Avoid termination anti-patterns (NL parsing, iteration caps, text-as-done) | SRE on-call triage: checkout error spike | [03-loop-termination-anti-patterns](03-loop-termination-anti-patterns/README.md) |

## How the pieces fit

S1 decides *when* the loop runs, S2 makes sure each iteration *knows what happened* in the previous one, and S3
rules out the shortcuts that look like loop control but aren't. Together they give a loop that runs exactly as
long as the task needs and lets Claude build on every result.
