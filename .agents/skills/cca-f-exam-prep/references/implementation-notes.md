# Implementation notes per domain

How to make each part of the exam *real* in Python, plus traps learned while building these examples.
Installed: `anthropic` (Messages API) and `claude-agent-sdk` (drives the bundled Claude Code CLI; uses
`ANTHROPIC_API_KEY` from the environment, which `cca_common` loads from `.env`).

## Choosing the SDK

| Use the **Anthropic SDK** (`client().messages.create`) when… | Use the **Agent SDK** (`claude_agent_sdk.query` / `ClaudeSDKClient`) when… |
|---|---|
| the lesson is the loop, prompt, schema or tool design itself: you want every request visible | the lesson is a Claude Code / Agent SDK feature: subagents (`agents=`, Task tool), hooks, sessions/resume/fork, CLAUDE.md, rules, skills, slash commands, MCP config, built-in tools, plan mode, `-p` in CI |
| 1.1, 1.2 (hand-written coordinator), 1.4, 1.6, 2.1–2.3, 4.x, 5.x | 1.3, 1.5, 1.7, 2.4, 2.5, all of 3.x |

Some sections can go either way: pick whichever makes the skill bullet most visible. Hand-rolled
coordinators over the Messages API are fine for 1.2 because the coordinator logic is the lesson. For
1.3 use real `AgentDefinition`s, because the exam asks about `allowedTools` including `"Task"`.

## Domain 1: agentic architecture

- **Loops (1.1):** write the `while True` loop inline. Branch on `response.stop_reason`. Append the
  assistant `response.content` *as is*, then a user turn of `tool_result` blocks matched by
  `tool_use_id`. For a safety cap, use a high number and label it a guard, never the stop condition.
- **Subagents (1.3):** `ClaudeAgentOptions(agents={"web-researcher": AgentDefinition(description=..., prompt=..., tools=[...])}, allowed_tools=[..., "Task"])`.
  Recent Claude Code builds may expose the subagent tool as `Agent` with `Task` as an alias. Print
  the tool list from the init `SystemMessage` and explain whichever name appears. To prove
  parallel spawning, inspect `AssistantMessage.content` for several `ToolUseBlock`s in one message.
- **Hooks (1.5):** `hooks={"PreToolUse": [HookMatcher(matcher="process_refund", hooks=[fn])], "PostToolUse": [...]}`.
  A hook fn is `async def fn(input_data, tool_use_id, context) -> dict`. To block a call, return
  `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`.
  PostToolUse can rewrite the output the model sees via `updatedMCPToolOutput` / `additionalContext`.
  If unsure of a field, check the installed SDK's `types.py` instead of guessing.
- **Sessions (1.7):** capture `session_id` from the init `SystemMessage` or `ResultMessage`, then resume with
  `ClaudeAgentOptions(resume=sid)`. Fork with `resume=sid, fork_session=True`, or `claude_agent_sdk.fork_session(sid)`.
  Use `cwd=` pointing to a temp project dir so sessions don't mix with the user's own.

## Domain 2: tools and MCP

- Custom tools in the Agent SDK: `@tool(name, description, schema)` + `create_sdk_mcp_server(name, tools=[...])`,
  passed as `mcp_servers={"crm": server}`. Tools then appear as `mcp__crm__get_customer`; allow them by that name.
- Structured MCP errors (2.2): return `{"content": [{"type": "text", "text": json.dumps({...})}], "is_error": True}`
  with `errorCategory`, `isRetryable` and a human-readable message.
- 2.4 (Claude Code config): write a real `.mcp.json` into a temp project with `${ENV_VAR}` expansion.
  For a stdio server, write a small Python MCP server script (the `mcp` package ships with the SDK)
  and run with `setting_sources=["project"]`. No external SaaS needed.
- `tool_choice` (2.3): Messages API `tool_choice={"type": "any"}` / `{"type": "tool", "name": ...}` / `"auto"`.

## Domain 3: Claude Code configuration (make it real, not described)

Define a small, realistic project as string constants in `example.py` (a few source files, CLAUDE.md,
`.claude/rules/`, `.claude/skills/`, `.claude/commands/`), write it into a `tempfile.TemporaryDirectory()` at runtime, and
run the Agent SDK with `cwd=<tmp>` and `setting_sources=["project"]` (add `"local"` / `"user"` only when
the lesson is about hierarchy, and then point `user`-level config at a fake HOME via `env={"HOME": tmp_home}`.
Never read or write the learner's real `~/.claude`).

- 3.1 hierarchy: show an instruction in a fake user-level file not reaching a "teammate" session, then moved to project level.
- 3.2 skills and commands: real `SKILL.md` with `context: fork`, `allowed-tools`, `argument-hint`, invoked via prompt `/skill-name args`.
- 3.3 path rules: `.claude/rules/*.md` with `paths:` globs. Edit a matching vs a non-matching file and compare behaviour.
- 3.4 plan mode: `permission_mode="plan"` vs `"acceptEdits"`.
- 3.6 CI: run `claude -p "<prompt>" --output-format json --json-schema ...` via `subprocess` (the real CLI, as in a CI job),
  or the SDK with `output_format`. Feed it a realistic diff held as a string constant.
- Always restrict `allowed_tools` and use a temp `cwd`, so the demo can't modify the learner's repo.

## Domain 4: prompts and structured output

- Structured output via a tool with `input_schema` plus forced `tool_choice`. Validate with `jsonschema`.
- 4.4 retry loop: send the validation errors back as a user message and show attempt counts.
- 4.5 batches: the real Message Batches API (`client.messages.batches.create/retrieve/results`). Keep it to
  a few requests, use `custom_id` correlation, and poll every ~10 s with a printed status and a timeout (exit
  cleanly with the batch id if it isn't done, and say how to fetch results later). Batches can take
  minutes, so tell the user before running.
- 4.6 multi-pass review: separate calls with independent context, no shared history between reviewer instances.

## Domain 5: context and reliability

- Long conversations (5.1): build a realistic multi-turn history (support chat with order numbers, amounts,
  dates) and show progressive summarisation losing facts vs a persistent "case facts" block.
- Large codebases (5.4): use a real codebase that is already present, e.g. the installed `anthropic` package
  in `.venv/lib/python3.*/site-packages/anthropic`, copied to a temp dir and explored with the Agent SDK's
  Grep/Glob/Read tools.
- Confidence and escalation (5.2, 5.5): compute the decision in code from the model's structured output,
  so the threshold logic is visible.

## Cost and runtime

The default model is `claude-haiku-5-5`. A typical example should make fewer than 15 calls and finish in about
a minute. Print `usage` totals at the end of each run so learners see the token impact of a technique (e.g. 5.4,
3.3, 4.5).

## Lessons from built examples

- **Make multi-step scenarios truly multi-hop.** Claude batches independent tool calls in one round. If one tool
  returns the answer for everything (e.g. "all flag changes across all services"), the investigation collapses to two
  rounds and step-count problems never show. Scope tools per entity, as real systems are (logs, flags, deploys *per
  service*; orders *per customer*), so each result names the next thing to look up.
- **Measure the skill, not the model's insight.** A comparison metric like "named the true root cause" mixes loop
  correctness with investigation depth. Measure what the skill controls (finished on `end_turn`, unrun tool calls,
  repeated lookups, required report sections present), and discuss model depth separately and honestly in the README.
- **Size `max_tokens` for the real output.** Full reports easily exceed 1–1.5k tokens. Too low a limit gives
  `stop_reason="max_tokens"`, which a correct loop rightly treats as an error. That is a real lesson worth noting, but
  it shouldn't be the accidental outcome of a demo.
- **Run the example 2–3 times** before writing "What you'll see", and report what varied.
