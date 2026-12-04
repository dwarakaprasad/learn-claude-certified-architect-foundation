# 1.2.2 Partition research scope so parallel subagents don't duplicate work

> **Exam:** D1 › 1.2 › S2, Task Statement 1.2: Orchestrate multi-agent systems with coordinator-subagent patterns
> **Skill in:** "Partitioning research scope across subagents to minimize duplication (e.g., assigning distinct
> subtopics or source types to each agent)"
> **Scenario:** A strategy team's brief on the EV battery supply chain, from mine to recycling

## 1. The knowledge

**D1 › 1.2 › K3**: the coordinator owns "task decomposition, delegation". When it fans work out to parallel
subagents, deciding **who owns what** is part of the decomposition.

**D1 › 1.2 › K2**: subagents "operate with isolated context". Each of the three searchers sees only its
own assignment. It can't tell what the other two are fetching, so it can't avoid their documents. Any
deduplication has to be designed in by the coordinator beforehand.

**D1 › 1.2 › K4**: overly narrow decomposition leaves gaps. Duplication is a closely related failure. If
three searchers return the same documents, the system spends its search budget re-reading material
instead of covering the rest of the topic.

## 2. The negative side

### What was built
The coordinator splits the brief into three assignments in its own words
([example.py:231-243](example.py#L231-L243)). Three `searcher` subagents then run them in parallel over the
whole research index. The assignments look like a sensible split. In every run, Claude produced roughly
"upstream: mining and refining", "midstream: cell manufacturing" and "downstream: policy, automakers,
recycling".

### What goes wrong
A split in wording is not a split in the sources. All three searchers query the same index, and supply-chain
documents share vocabulary: "lithium", "China", "battery", "refining" appear across subtopics. Across three
runs, **6–10 documents were fetched and cited by two or more searchers**, while **3–8 of the 24 documents
were never found**. The upstream searcher cited cell-manufacturing documents, and the downstream searcher
cited refining documents.

### How to identify it
- **Symptoms:** the searchers' citation lists overlap, and the synthesis repeats the same facts from several
  "independent" agents. Some parts of the index (here, OEM strategy and some recycling documents) are thin
  or missing even though the searchers had budget left.
- **Root cause (K2 + K3):** isolated searchers can't coordinate among themselves. The coordinator wrote
  topics in prose, but nothing defined or enforced **which slice of the sources** each searcher owns.
- **Fixes that fall short:**
  - *"Deduplicate the results afterwards."* This hides the waste but doesn't recover the budget spent on
    duplicates, so coverage stays low.
  - *"Add more searchers."* Without partitioning, more searchers mean more overlap.
  - *"Let the searchers share their findings with each other."* This breaks hub-and-spoke (K1, S4) and
    still doesn't assign ownership.

## 3. The positive side

`improved()` ([example.py:272-302](example.py#L272-L302)) partitions along the index's own facets, the six
subtopic tags. This is the guide's "assigning distinct subtopics or source types to each agent":

1. The coordinator is forced to call `partition_scope` ([example.py:249-261](example.py#L249-L261)). Each
   agent gets a list of subtopics from a fixed enum.
2. `check_partition()` ([example.py:264-269](example.py#L264-L269)) verifies in code that every subtopic has
   **exactly one** owner. An invalid partition goes back to the coordinator as an `is_error` tool result.
3. Each searcher's prompt states its scope **and what is out of scope** ([example.py:291-299](example.py#L291-L299)).
4. Each searcher's `search_index` is limited to its own subtopics, so the partition holds at the source
   level ([example.py:122](example.py#L122), `allowed_subtopics`).

The searcher subagent, its prompt, its search budget and the brief are identical in both versions.

Note that steps 2 and 4 make zero overlap **guaranteed**, not just likely. That is deliberate. Following the
guide's general preference, a partition that matters is enforced in code rather than requested in a prompt.

## Agent SDK parity

| This example | Agent SDK equivalent |
|---|---|
| `run_parallel()` with a thread pool | The coordinator emits **several Task tool calls in one response**, and the SDK runs those subagents concurrently (preparation exercise 17 in the guide) |
| The assignment string passed to `searcher()` | The `prompt` argument of each Task call. That is **all** the subagent receives (K2), so the scope and the out-of-scope list must be written into it |
| `partition_scope` tool plus `check_partition()` | Ask the coordinator to produce the partition first (for example, a turn with `output_format` set to the partition schema) and validate it in Python before the spawning turn. Or check each Task call's prompt in a `PreToolUse` hook with `matcher="Task"`, and deny overlapping assignments with `permissionDecision: "deny"` |
| `search_index(..., allowed_subtopics)` limits sources per searcher | Expose one SDK MCP tool per slice of the index (`@tool` + `create_sdk_mcp_server`, for example `mcp__index__search_upstream`) and list only that agent's tool in its `AgentDefinition.tools`. Alternatively, a `PreToolUse` hook can use the `agent_type` / `agent_id` on the hook input to reject out-of-scope searches |
| `measure()` counts overlapping document ids | Log the tool results per `agent_id` in a `PostToolUse` hook, then compare |

What makes the difference is source-level enforcement. In the SDK you get it from per-agent `tools` lists or
hooks, not from wording in the prompt.

> Why these examples use the Messages API rather than the Agent SDK: see [the section README](../README.md#why-the-messages-api-and-not-the-agent-sdk).

## Run it

    .venv/bin/python domain-01/02-coordinator-subagents/02-research-scope-partitioning/example.py

Tool backends: hard-coded 24-document `CORPUS` and `search_index()` in example.py; the searchers run in
parallel threads. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides). About 20 s per run.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
assignment Searcher 1 (Upstream: mining and refining): Map the upstream EV battery supply chain ...
assignment Searcher 2 (Midstream: cell manufacturing and materials): ...
assignment Searcher 3 (Downstream: policy, automakers, and recycling): ...
...
assignment Agent 1: ['raw_materials', 'refining'] | Upstream mine-to-chemical stages ...
assignment Agent 2: ['cell_manufacturing', 'demand_oems'] | Midstream and demand side ...
assignment Agent 3: ['policy_trade', 'recycling'] | Policy and trade levers plus end-of-life ...

metric                                 naive    improved
doc fetches (all searchers)               40          38
distinct docs fetched                     16          22
docs fetched by 2+ searchers              10           0
docs cited by 2+ searchers                10           0
distinct docs cited                       16          22
subtopics covered (of 6)                   6           6
Claude calls (searchers)                   6           6
```

Across three runs the naive version always had overlap (6, 8 and 10 shared documents) and found 16–21
distinct documents. The partitioned version had zero overlap every time and found 20–22, at the same
number of calls. Both versions touched all six subtopics, so this example is about **duplication and
depth**, not about a missing subtopic. For the missing-subtopic failure, see K4 and
[03-iterative-refinement-loop](../03-iterative-refinement-loop/README.md).

## Exam takeaways
- When parallel subagents return overlapping results, the fix is **coordinator-side partitioning**, by
  distinct subtopics or source types. Don't pick post-hoc deduplication, more agents, or agents talking to
  each other.
- Subagents have isolated context (K2), so they can't avoid each other's work by themselves.
- A partition described only in prose leaks through shared vocabulary in a shared index. Make ownership
  explicit, and enforce it at the source where you can.
