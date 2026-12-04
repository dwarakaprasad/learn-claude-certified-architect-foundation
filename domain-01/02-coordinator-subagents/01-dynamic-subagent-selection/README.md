# 1.2.1 Choose subagents per query, not the full pipeline every time

> **Exam:** D1 › 1.2 › S1, Task Statement 1.2: Orchestrate multi-agent systems with coordinator-subagent patterns
> **Skill in:** "Designing coordinator agents that analyze query requirements and dynamically select which
> subagents to invoke rather than always routing through the full pipeline"
> **Scenario:** Research desk of a healthcare market-intelligence firm (Northwind Insight, fictional)

## 1. The knowledge

**D1 › 1.2 › K3**: the coordinator's role covers "task decomposition, delegation, result aggregation, and
**deciding which subagents to invoke based on query complexity**." Teams often stop at the first three jobs.
Here the system has four subagents (search, analysis, synthesis, report), but a question like "who acquired
Lumora Health?" is one lookup. Analysis, synthesis and report add nothing to it except calls, tokens and
waiting time.

**D1 › 1.2 › K1**: in a hub-and-spoke system the coordinator manages all routing. That makes the coordinator
the one place where a per-query routing decision can be made. No subagent can decide to skip the stages
that come after it.

## 2. The negative side

### What was built
A fixed pipeline ([example.py:167-176](example.py#L167-L176)). Every query runs `search_agent` →
`analysis_agent` → `synthesis_agent` → `report_agent`. Teams build this first because it is simple,
predictable and gives every answer the same polished format.

### What goes wrong
The quick fact "Who acquired Lumora Health, and when did the deal close?" goes through all four stages.
The answer is correct, but it took **5 Claude calls, about 3,600 input and 2,200–2,900 output tokens, and
12–18 seconds**. The analyst gets a 1,300–1,900-character "report" on a one-line fact. In one run, the
report even included an "Unresolved item" section about an unrelated deal, because the report stage
always looks for something to structure.

### How to identify it
- **Symptoms:** simple queries cost and take about as much as complex ones, and every stage appears in the
  trace for every query. Users complain that answers are slow and padded.
- **Root cause (K3):** the coordinator decides nothing about the query. Routing is hard-coded, so the
  "deciding which subagents to invoke" part of the coordinator's job doesn't exist.
- **Fixes that fall short:**
  - *"Tell the report agent to be brief for simple questions."* This shortens the text but still pays for
    every stage.
  - *"Make every subagent faster or cheaper."* This optimises stages that shouldn't run at all.
  - *"Use a separate system for simple questions."* This duplicates infrastructure. Routing is the
    coordinator's job.

## 3. The positive side

`improved()` ([example.py:204-224](example.py#L204-L224)) adds one cheap routing call before any
delegation. The coordinator gets the query and a description of each subagent
([example.py:194-201](example.py#L194-L201)). It is forced to call `plan_route`
([example.py:182-192](example.py#L182-L192)), which returns a `complexity` and the list of `subagents` to
run. The code then runs only the selected stages. The subagents are the same functions in both versions.
The only addition is the analysis step that decides which of them to invoke.

```python
route = ...plan_route...         # {"complexity": "simple_fact", "subagents": ["search"], ...}
findings = search_agent(...)     # always needed
if "analysis" in selected: ...   # only when the query needs it
```

The broad investment-committee brief is still routed through all four stages. Dynamic selection doesn't
mean always using fewer stages. It means using the right stages for each query.

## Agent SDK parity

The exam's research-system scenario is built with the Claude Agent SDK, so here is how this example maps onto it.

| This example | Agent SDK equivalent |
|---|---|
| `search_agent`, `analysis_agent`, `synthesis_agent`, `report_agent` functions | One `AgentDefinition(description=..., prompt=..., tools=[...])` per subagent, passed as `ClaudeAgentOptions(agents={"search": ..., "analysis": ...})` |
| `naive()` calls every stage in code | A coordinator prompt that says "always run search, then analysis, then synthesis, then report" |
| `improved()`: a forced `plan_route` call, then only the selected stages | **Model-driven (the default):** the coordinator has `"Task"` in `allowed_tools` and chooses which subagents to spawn, guided by each `AgentDefinition.description`. Write descriptions that say when a subagent is needed ("only for briefs that weigh several sources"). **Deterministic:** run a routing step first (a Messages API call or a `query()` with `output_format` set to the route schema), then start the coordinator with only the selected subagents in `agents={...}` |
| `stats["stages"]` | Count the Task tool-use blocks (the tool may be named `Agent` in recent builds) in each `AssistantMessage`, or use a `SubagentStart` hook |
| Token and call totals from the `call()` wrapper | `ResultMessage.usage` and `total_cost_usd` for the whole run |

The skill stays the same: deciding which subagents to invoke is the coordinator's job (K3). The SDK changes only
where that decision lives, in the coordinator's prompt and the subagent descriptions rather than in an `if`
statement.

> Why these examples use the Messages API rather than the Agent SDK: see [the section README](../README.md#why-the-messages-api-and-not-the-agent-sdk).

## Run it

    .venv/bin/python domain-01/02-coordinator-subagents/01-dynamic-subagent-selection/example.py

Tool backends: hard-coded `CORPUS` and `search_corpus()` in example.py. Model: `claude-haiku-5-5` by default
(`ANTHROPIC_MODEL` overrides). About 60–70 s per run.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
route: simple_fact -> ['search'] (Single fact lookup: identify the acquirer of Lumora Health ...)
route: broad_brief -> ['search', 'analysis', 'synthesis', 'report'] (... investment committee brief ...)

mode      query        stages run                               calls   tokens in/out   secs
naive     quick fact   search > analysis > synthesis > report       5     3560/2215     12.0
naive     broad brief  search > analysis > synthesis > report       6    10305/6073     27.2
improved  quick fact   search                                       3     3213/651       5.0
improved  broad brief  search > analysis > synthesis > report       7    10058/6197     28.3

naive: quick-fact answer names Castellan and the close date: yes  (1296 characters)
improved: quick-fact answer names Castellan and the close date: yes  (594 characters)
```

I ran it three times and the pattern held every time. For the quick fact, routing cut output tokens by
about 70–80% and time by about 60–75%, and both versions answered correctly. The broad brief costs one
extra call (the routing call) and otherwise matches the naive version. The cost of the technique is that
single small call, and it pays off as soon as a meaningful share of queries is simple. In a single run,
the timings vary by a few seconds.

## Exam takeaways
- A coordinator that "always routes through the full pipeline" is the anti-pattern. Pick the answer in
  which the coordinator **analyses query requirements and selects subagents**.
- Simple queries costing as much as complex ones is a routing problem (K3). It is not a prompt-length
  problem or a model-speed problem.
- Dynamic selection still runs the full pipeline when the query needs it, so don't pick answers that
  remove stages for everyone.
