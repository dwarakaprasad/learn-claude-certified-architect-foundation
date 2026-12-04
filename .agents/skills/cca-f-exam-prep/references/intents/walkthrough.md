# Intent: Walk through an example

The user points at an example that already exists (a path, a skill folder, or "the 1.3 S1 example") and wants
to understand how it works, from the library it uses to the outcome it produces. The goal is
for the learner to **connect each line of code to the exam guide**. By the end they should be able to look at
`allowed_tools=["Task"]` and think "D1 › 1.3 › K1", and look at a sentence in a prompt and know which Skill
bullet it carries.

This intent is a guided tour of code that already exists. **Explain** is about the guide with no code, and
**Build** writes new code. If the example doesn't exist yet, say so and offer to build it.

## Before you start

1. **Find the example.** Resolve "1.3 S1" to `domain-0N/0M-<section>/0K-<skill>/` (S1 → `01-…`). If the user
   named a whole section that has several skill folders, list them and ask which one, or offer to go in order.
2. **Read everything it depends on.** Read the whole `example.py`, its README, the section README, and the
   task statement in `references/exam-guide.md`. Write down which K and S bullets the example exercises.
   Read `shared/cca_common.py` only as far as the example uses it.
3. **Check the API surface instead of guessing.** When you explain what an SDK parameter or message type does,
   it has to be correct for the installed version. If you are unsure about a field, look it up in the installed package
   (e.g. `.venv/lib/python3.*/site-packages/claude_agent_sdk/types.py`, or the `anthropic` package) before
   explaining it. `references/implementation-notes.md` covers the patterns these examples use and known
   quirks (e.g. the subagent tool appearing as `Agent` with `Task` as an alias).

## How to teach every stage

- **Show the code, then explain it.** Quote the relevant lines in a code block and link them with a clickable
  line reference (`[example.py:147-155](domain-01/.../example.py#L147-L155)`). Keep quotes short: quote the lines
  that matter, and summarise boilerplate in one sentence.
- **Pair knowledge with skill at the point where they meet in the code.** Whenever a line carries exam meaning,
  say so right there in this form: the code, then **"→ D1 › 1.3 › K1: '<key phrase>'"**, then one or two
  sentences on why this line is that knowledge applied. When a line is the Skill-in technique itself, name the S
  bullet, and name the K bullets it relies on. Don't leave the exam mapping for the end. Connecting the two as
  you go is the whole point of this intent.
- **Say what would break.** For important settings, say what happens if the value is removed or changed (for example, "drop
  `"Task"` from `allowed_tools` and the coordinator can't spawn anyone"). This is how the exam frames its
  questions, and it makes the setting easy to remember.
- **Separate guide content from SDK mechanics.** Some lines are only plumbing (parsing message types, regex
  checks). Call them plumbing, explain them briefly, and don't attach exam bullets to them.

## The stages

Go one stage per message by default, and end each one with a one-line check-in ("Next: the configuration.
Continue, or questions on this part?"). Pausing lets the learner take in one layer before the next arrives. If
the user asks for the whole walkthrough at once ("all in one go", "full walkthrough"), give all the stages in a
single answer with the same headings. Skip stages that don't apply (an example with no subagents has no
subagent prompts) and say that you skipped them.

### 0. Orientation (short, together with stage 1)

The citation (`D# › N.M › S#`) with the Skill bullet quoted, the scenario in one line, the naive and improved
sides in one line each, and the stages to come. A small map of the file helps: the line ranges for the data,
the configuration, the prompts, the run function and `main()`.

### 1. The library and its basics

Say which library the example uses and **why it suits this section** (see the SDK table in
`references/implementation-notes.md`). Then teach the basics of that API as they appear in this file:

- **Messages API (`anthropic`):** `client.messages.create(...)` as one stateless request. The `messages` list
  is the entire memory. Content blocks (`text`, `tool_use`, `tool_result`). `stop_reason` drives the loop.
  Tools are declared as JSON schemas, and the code runs them, not Claude.
- **Agent SDK (`claude_agent_sdk`):** `query(prompt=..., options=...)` runs a whole agent loop inside the
  Claude Code runtime and streams messages back as an async iterator. Cover the message types the file
  handles (`SystemMessage` init with its tool list, `AssistantMessage` with `TextBlock` / `ToolUseBlock`,
  `UserMessage` carrying `ToolResultBlock`s, `ResultMessage` with result, usage and errors) and fields like
  `parent_tool_use_id`, which tells the coordinator's turns apart from a subagent's.

Point to where each concept appears in the code. Leave out API features the example doesn't use.

### 2. The configuration

Go through every configuration object or call **one argument at a time**: what it is, the value used here, why
that value, what would break without it, and the bullet it maps to. Typical objects:

- **Agent SDK:** the `query(...)` call itself. `ClaudeAgentOptions(...)` (`model`, `max_turns`,
  `allowed_tools`, `agents`, and where present `hooks`, `mcp_servers`, `cwd`, `setting_sources`,
  `permission_mode`, `resume` / `fork_session`). Each `AgentDefinition(...)`: `description` (how the
  coordinator chooses the agent), `prompt` (the subagent's system prompt), and `tools` (what it may use; `[]`
  means it works only from its Task prompt). Also `HookMatcher`, `@tool` and `create_sdk_mcp_server` when used.
- **Messages API:** the `create` kwargs: `model`, `max_tokens` (and why it's sized that way), `system`, `tools`
  (name, description, `input_schema`) and `tool_choice`.

Note whether the configuration is **identical in the naive and improved runs**. Usually it is, which shows the
lesson lives elsewhere (often in the prompt). When the configuration *is* the lesson (hooks, tool
distribution, `tool_choice`), show the difference side by side.

### 3. The prompts

Quote every prompt the example sends: system prompts, the coordinator prompt, each subagent's `prompt`, tool
descriptions (they are prompts too, see D2 › 2.1), and the user message. For each one:

- **Highlight the sentences that carry the lesson** with bold or a `◀` marker, and explain what each does.
  Label **positive instructions** ("Cite the source ID for every figure") and **negative constraints**
  ("Do not infer beyond the evidence") as such, and say what failure each one prevents.
- **Show the naive vs improved difference as a diff** when the prompts differ, e.g. the one added rule.
  Explain why that sentence works: what the model can't know without it.
- **Explain what is deliberately *not* in the prompt.** The naive prompt is what a reasonable team would
  ship, not a strawman. Say why it looks fine and where its gap is.
- Connect to the guide's view of prompts. Where the guide prefers deterministic enforcement over prompt
  instructions (D1 › 1.4), say whether this example relies on the prompt and why that is acceptable here.

### 4. The base setup

The data and scaffolding that the scenario stands on: hard-coded backends, documents and fixtures, lookup
tables, check patterns, helpers. Explain **why the data is shaped this way**. In these examples the failure
comes from the situation (a limitation sitting next to each figure, tools scoped per entity, a long history),
so the data design is part of the lesson. Keep it to what the learner needs to follow the flow.

### 5. The flow

Trace one run from `main()` to the end, in execution order: which function runs, what is sent, what comes back,
where control branches. For agent examples, show who talks to whom as a short text sequence:

```text
coordinator ──Task(web-researcher, prompt=<sources>)──▶ web-researcher
coordinator ◀────────────── findings (tool result) ───── web-researcher
coordinator ──Task(synthesizer, prompt=<?>)───────────▶ synthesizer   ◀ the S1 handoff
```

Mark the point where the naive and improved runs diverge, and tie it to the bullet. Then cover how the code
**observes** the run (which messages it captures and how), since that is what the comparison relies on.

### 6. The outcomes

Explain what the comparison measures and why that metric reflects the skill and not luck. Then show the real
result. Use the README's "What you'll see" excerpt by default and say its date and model. Offer to run the
example live, saying roughly how long it takes and that it makes real API calls. Run it only if the user agrees.
Interpret the numbers honestly. If the naive side didn't fail on that run, or results vary between runs, say so
and explain when it does fail. Never claim more than the output shows.

### 7. Back to the exam

Close with a compact table that maps code to exam bullets, so the learner has the connections in one place:

| Code | What it does | Exam bullet |
|---|---|---|
| `allowed_tools=["Task"]` | lets the coordinator spawn subagents | D1 › 1.3 › K1 |

Add 2–3 exam takeaways: the rule of thumb and the tempting wrong answers this example rules out. Then offer
the next step: a quiz on this section, the walkthrough of the next skill folder, or a change to the example
to watch it break (e.g. "remove the handoff rule and re-run").
