# 1.2.3 Iterative refinement: evaluate the synthesis, re-delegate the gaps, re-synthesise

> **Exam:** D1 › 1.2 › S3, Task Statement 1.2: Orchestrate multi-agent systems with coordinator-subagent patterns
> **Skill in:** "Implementing iterative refinement loops where the coordinator evaluates synthesis output for
> gaps, re-delegates to search and analysis subagents with targeted queries, and re-invokes synthesis until
> coverage is sufficient"
> **Scenario:** A city-resilience consultancy asks "How are coastal cities adapting to sea-level rise?"

## 1. The knowledge

**D1 › 1.2 › K4**: "overly narrow task decomposition by the coordinator, leading to **incomplete coverage of
broad research topics**." A broad question has more aspects than a first pass will find. Here those aspects
are engineered defences, nature-based defences, finance and insurance, managed retreat, equity and
governance, and early warning and data. The guide's sample Question 7 is about this failure: every
subagent succeeds, and the report still covers only part of the topic.

**D1 › 1.2 › K3**: the coordinator owns "result aggregation". Aggregation includes judging whether the
aggregated result is good enough, and if not, delegating again.

## 2. The negative side

### What was built
A single pass ([example.py:197-203](example.py#L197-L203)). The search subagent researches the question, the
synthesis subagent writes a cited summary, and the coordinator returns it. This is the natural first build,
and every subagent in it works correctly.

### What goes wrong
The question's own words ("coastal cities", "sea-level rise", "adapting") match the engineering documents
best. Documents on other aspects use their own vocabulary: "municipal bonds", "buyouts", "mangroves",
"tide gauges". The single pass always produced a fluent, well-cited report, but across three runs it covered
**only 4, 2 and 4 of the 6 aspects**. Finance, managed retreat and equity were the aspects most often
missing. A city client would read it as a complete answer.

### How to identify it
- **Symptoms:** the report is coherent and every claim is cited, but whole aspects of the question are
  absent. Every subagent's log shows success. This is the same pattern as sample Q7.
- **Root cause (K4 + K3):** nobody checks the aggregated result against what the question needs. One pass
  inherits whatever the first searches happened to retrieve.
- **Fixes that fall short:**
  - *"Tell the synthesis agent to mention what's missing."* It can only work with the sources it was given,
    and it can't fetch more (sample Q7, option A, is this distractor).
  - *"Make the search agent's queries broader."* Broader queries match the dominant vocabulary even more.
    The gaps need targeted queries, not broader ones.
  - *"Run more searches up front."* This spends budget blindly instead of on the gaps that actually exist.

## 3. The positive side

`improved()` ([example.py:233-264](example.py#L233-L264)) keeps the same first pass and adds the loop from the
skill bullet:

1. **Evaluate the synthesis for gaps.** The coordinator is forced to call `assess_coverage`
   ([example.py:209-223](example.py#L209-L223)). It returns the aspects already covered, up to three gaps
   with a `targeted_query` each "in the vocabulary that sources on this aspect would use", and a
   `sufficient` flag.
2. **Re-delegate with targeted queries.** One search subagent per gap, run in parallel.
3. **Re-invoke synthesis** with everything found so far.
4. **Repeat until coverage is sufficient.** The coordinator's `sufficient` verdict ends the loop. A round
   that finds no new sources also ends it, because the index has nothing more to offer
   ([example.py:254-259](example.py#L254-L259)). `MAX_ROUNDS` is only a runaway guard.

The subagents, their prompts and the search budget are identical in both versions.

## Agent SDK parity

| This example | Agent SDK equivalent |
|---|---|
| `search_agent` and `synthesis_agent` | `AgentDefinition`s for `searcher` and `synthesizer`; the coordinator spawns them with Task |
| `naive()`: one pass | A single `query()` whose coordinator prompt says "search, then synthesise" |
| `improved()`: the `while` loop | **Model-driven:** put the loop in the coordinator's prompt ("after synthesis, list missing aspects, spawn searchers with targeted queries, re-synthesise until coverage is sufficient"). The coordinator keeps all rounds in its own context. **Code-driven (closer to this example):** use `ClaudeSDKClient`, keep one session open, and after each synthesis send a turn whose structured output (`output_format` with the `assess_coverage` schema) your Python reads to decide whether to send another round |
| `assess_coverage` forced tool | A JSON schema in `output_format`, or an SDK MCP tool the coordinator must call |
| `MAX_ROUNDS` guard and "no new sources" stop | `max_turns` in `ClaudeAgentOptions` as the runaway guard, plus your own stop check in the outer loop |

The skill is the same in both forms: the coordinator evaluates the synthesis, re-delegates targeted work,
and stops when coverage is sufficient. The code-driven form makes the stop condition testable. The
model-driven form is shorter, but the stop decision then rests entirely on the coordinator's judgement,
which this example shows can be too strict.

> Why these examples use the Messages API rather than the Agent SDK: see [the section README](../README.md#why-the-messages-api-and-not-the-agent-sdk).

## Run it

    .venv/bin/python domain-01/02-coordinator-subagents/03-iterative-refinement-loop/example.py

Tool backends: hard-coded 18-document `CORPUS` and an IDF-ranked `search_index()` in example.py.
Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides). About 60 s per run.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
  coordinator: sufficient=False gaps=['Financing mechanisms: how adaptation is paid for (municipal bonds, ...
  new sources this round: ['F01', 'M03', 'Q01', 'W03']
  coordinator: sufficient=False gaps=['Governance and decision-making: who decides, cross-jurisdiction ...
  new sources this round: ['F02', 'M01', 'Q02', 'Q03']
  coordinator: sufficient=False gaps=['Actual funding and cost-sharing mechanisms (national/state grants, ...
  new sources this round: ['F03']

aspect (docs cited in final report)   naive               improved
engineered defences                   E01, E02, E03       E01, E02, E03
nature-based defences                 N01                 N03
finance and insurance                 -- MISSING          F01, F02, F03
managed retreat                       -- MISSING          M01, M03
equity and governance                 -- MISSING          Q01, Q02, Q03
early warning and data                -- MISSING          W02, W03

naive: aspects covered 2/6, rounds 1, stop: single pass, Claude calls 3, tokens in/out 2622/1458, 8.2s
improved: aspects covered 6/6, rounds 4, stop: round guard, Claude calls 27, tokens in/out 33279/11964, 54.4s
```

Across the final three runs, the loop took coverage from 2–4 of 6 aspects to **6 of 6 every time**.

Two observations, both honest:
- **The coordinator never declared coverage "sufficient".** Haiku keeps asking for material this index
  doesn't hold, such as named city case studies and federal grant programmes. So the loop ended at the
  round guard or on "no new sources", never on the `sufficient` verdict. In production you would give the
  coordinator explicit sufficiency criteria (for example, "each required aspect backed by at least one
  source") so it can stop sooner.
- **The loop has a real cost:** about 9× the calls and 10× the tokens of a single pass. Exam answers still
  favour the loop when completeness matters, because a cheap report with missing aspects is the failure in
  sample Q7. The cost explains why the loop stops on sufficiency rather than running a fixed number of rounds.

## Exam takeaways
- When every subagent succeeds but the report misses whole aspects, look at the **coordinator**. In the
  short term, decomposition (K4). In the long term, the missing evaluate-and-re-delegate loop (S3).
- The loop is: evaluate synthesis for gaps → targeted re-delegation → re-synthesise → stop when coverage is
  **sufficient**. A fixed iteration count is not a stop condition, only a guard.
- Adding gap-finding instructions to the synthesis agent is not enough, because synthesis can't fetch
  new sources.
