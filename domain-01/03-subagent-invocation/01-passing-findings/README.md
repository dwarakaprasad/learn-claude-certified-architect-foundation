# 1.3.1 Pass complete prior-agent findings to the synthesis subagent

> **Exam:** D1 › 1.3 › S1, Task Statement 1.3: Configure subagent invocation, context passing, and spawning
> **Skill in:** "Including complete findings from prior agents directly in the subagent's prompt (e.g.,
> passing web search results and document analysis outputs to the synthesis subagent)"
> **Scenario:** An investment committee asks whether fictional Asterion Grid is ready to scale. A web
> researcher analyses six public sources, a document analyst analyses six internal documents, and a
> synthesizer writes the committee's assessment.

## 1. The knowledge

**D1 › 1.3 › K2**: "subagent context must be explicitly provided in the prompt—subagents do not
automatically inherit parent context or share memory between invocations." The synthesizer is a fresh
agent. It hasn't seen the twelve sources, it wasn't there when the researchers reported, and it can't read
their results. **The only thing it knows about the research is the text the coordinator writes into its
Task prompt.** So the coordinator's handoff is the most important point in the pipeline: anything it
leaves out, shortens or rewords is lost or changed for every later step.

**D1 › 1.3 › K1**: the Task tool spawns subagents, and the coordinator's `allowedTools` must include
`"Task"` ([example.py:152](example.py#L152)). Because the handoff is a Task call, its full text is
available in the message stream as `ToolUseBlock.input["prompt"]`. That is what this example measures.

## 2. The negative side

### What was built

The coordinator's prompt ([example.py:207-219](example.py#L207-L219)) is what a team writes first:

> 1. Give the web sources below to web-researcher and the internal documents to document-analyst.
> 2. When both have reported, use synthesizer to write the readiness assessment for the investment committee.
> 3. Return the synthesizer's assessment as your final answer.

It says nothing about *how* the findings reach the synthesizer. It's easy to assume the team shares what
it has learned, the way a human team does. The coordinator decides what to pass, and writes the
synthesizer's prompt in its own words.

Every source carries a headline figure **and** a limitation that changes its weight
([example.py:43-95](example.py#L43-L95)). Examples: a 1.4 GWh backlog that is unaudited and includes
0.5 GWh of non-binding letters of intent; 92% pilot availability with three faulted sites excluded. An
assessment that keeps the figure but drops the limitation overstates the company.

### What happened (honestly: the failure did not show up)

Across six recorded runs at twelve sources:

| | naive handoff | improved handoff |
| --- | --- | --- |
| Researchers returned (chars) | 7,971 – 12,698 | 7,826 – 10,969 |
| Synthesizer's Task prompt (chars) | 2,828 – 5,841 | 8,660 – 10,651 |
| Researcher lines passed **word for word** | 0–19 of 44–79 | 59–81 of 67–91 |
| Source IDs / figures / limitations in the handoff | 12/12, 12/12, 12/12 every run | 12/12, 12/12, 12/12 every run |

The naive coordinator **rewrote** the findings: it shortened them to 30–60% of their length and kept few
original sentences (at most 19 of 79). But with Haiku 5.5 its rewrite was **lossless for every fact we checked**. Every
source ID, figure and limitation reached the synthesizer. We tested harder cases as well:

- **6 sources:** the naive handoff kept everything.
- **24 sources:** the naive handoff was 6,905 chars against 17,011 verbatim, and still kept all 24 IDs and
  limitations.

So this example does **not** show S1's failure with this model, and we didn't make the prompt worse to
force one.

What the runs do show is that the coordinator, not the evidence, decided what the synthesizer saw. In
run 9 the naive handoff opened with the coordinator's own framing: "note the March 2027 supplier expiry
and Q2 2027 bond fall close together". It also added grades the researchers hadn't given ("Weight: low",
"Mildly positive"). The synthesizer read the coordinator's interpretation of the findings, not the
findings themselves.

### When it does break

A rewritten handoff is reliable only while the coordinator has enough output budget and attention for
everything. In real systems that stops being true when:

- **findings get long:** pages of search results instead of twelve short notes. The coordinator can't
  rewrite everything and starts choosing;
- **the coordinator is cheaper or weaker** than the agents it coordinates;
- **the session gets long:** many research rounds, so earlier findings are far back in the coordinator's
  context;
- **the coordinator has an opinion:** "the bottom line is supply risk" quietly decides which caveats seem
  worth keeping.

In every one of these cases the losses look the same: **a figure survives and its qualifier doesn't.**
"1.4 GWh backlog" without "0.5 GWh non-binding" reads as strong demand.

### How to identify it

- **Symptom:** the final report states figures more confidently than the sources do, cites a source for a
  number but not its caveat, or leaves out a finding a researcher definitely returned.
- **Diagnosis (K2):** check the synthesizer's **Task prompt**, the text in the `ToolUseBlock`, against the
  researchers' **tool results**. If the caveat is in the tool result and missing from the Task prompt, the
  coordinator dropped it, and the synthesizer never had a chance. The script prints both
  ([example.py:257-295](example.py#L257-L295)).
- **Fixes that fall short:**
  - *"Tell the synthesizer to keep all caveats."* Its role prompt already says so
    ([example.py:131-137](example.py#L131-L137)). It can't keep what it never received.
  - *"Let the synthesizer read the researchers' output."* There is no shared memory (K2). Even with a
    shared file, the coordinator still decides what the synthesizer is told to read.
  - *"Use a bigger model for the synthesizer."* The loss happens before the synthesizer starts.

## 3. The positive side

The improved run adds one rule to the coordinator's prompt ([example.py:200-204](example.py#L200-L204)).
Nothing else changes:

> The synthesizer cannot see this conversation or the other agents' results: it receives only the Task
> prompt you write. Put BOTH agents' complete findings into the synthesizer's Task prompt, verbatim,
> including every source ID, figure, page reference and limitation.

The first sentence states K2 for the coordinator, which otherwise has no reason to know it. The second
says what to pass and in what form. The measured result was 59–81 of the researchers' lines arriving
word for word, so the synthesizer worked from the researchers' text rather than the coordinator's summary.
Completeness no longer depends on the coordinator's judgment in that run.

The cost: the improved handoff is about 2–3× longer. Token totals were similar in these runs because
most input is cached system prompt, but with long findings this is a real cost. It is the cost of the
synthesizer seeing the evidence.

## How the code observes it

| What we want to know | Where it comes from in the Agent SDK |
| --- | --- |
| What the synthesizer was told | The coordinator's `ToolUseBlock` named `Task`/`Agent` with `subagent_type == "synthesizer"`, field `input["prompt"]` ([example.py:168-174](example.py#L168-L174)) |
| What the researchers returned | The `ToolResultBlock` in the coordinator's next `UserMessage`, matched by `tool_use_id` ([example.py:176-183](example.py#L176-L183)) |
| What the synthesizer produced | The same, for the synthesizer's Task call. If the runtime ran it in the background, the result says only "Async agent launched…", so the script uses the subagent's last streamed message (`parent_tool_use_id` = that Task call) instead ([example.py:189-195](example.py#L189-L195)) |
| Did facts survive? | Regex checks per source for the ID, the headline figure and the limitation ([example.py:99-112](example.py#L99-L112)). They are deliberately loose, so a "missing" result really is missing |

The script **doesn't** measure the coordinator's final answer (`ResultMessage.result`). In S2 we saw the
coordinator add things to the synthesizer's output before returning it, so its final answer doesn't
tell you what the synthesizer received or produced.

## Run it

    .venv/bin/python domain-01/03-subagent-invocation/01-passing-findings/example.py

Tool backends: none. Twelve fictional source notes are string constants in `example.py`. The researchers,
synthesizer and coordinator are real Agent SDK calls. Model: `claude-haiku-5-5` by default
(`ANTHROPIC_MODEL` overrides). About 100–130 s for both runs.

## What you'll see

*Real run, 2026-12-03, claude-haiku-5-5. Trimmed. Same finding, before and after the naive coordinator.*

```text
--- What the two researchers returned to the coordinator ---
| **WEB-22** (CEO interview) | Order backlog of 1.4 GWh | Unaudited. Includes 0.5 GWh of non-binding
letters of intent. | Mildly positive. Excluding the LOIs leaves 0.9 GWh, which is still unaudited ...

--- Synthesizer's Task prompt, as the coordinator wrote it (4603 chars) ---
... (note the March 2027 supplier expiry and Q2 2027 bond fall close together) ...
- WEB-22 (CEO interview): Order backlog of 1.4 GWh. Unaudited. Includes 0.5 GWh of non-binding LOIs.
  Mildly positive; 0.9 GWh remains unaudited and not verified as binding.

COMPARISON (measured from the synthesizer's Task prompt and the assessment it returned)
naive:
  researchers returned:     7971 chars
  synthesizer Task prompt:  4603 chars | IDs 12/12, figures 12/12, limitations 12/12
  researcher lines passed word for word: 1/44
  synthesizer's assessment:             | IDs 12/12, figures 12/12, limitations 12/12
improved:
  researchers returned:     7826 chars
  synthesizer Task prompt:  8703 chars | IDs 12/12, figures 12/12, limitations 12/12
  researcher lines passed word for word: 77/77
  synthesizer's assessment:             | IDs 12/12, figures 12/12, limitations 12/12
```

The naive coordinator rewrote the WEB-22 row and kept the caveat. That held in every run. The two final
assessments reached the same verdict. The difference you can measure is *who wrote the synthesizer's
input*: the researchers (improved, 77 of 77 lines unchanged) or the coordinator (naive, 1 of 44).

## Exam takeaways

- The synthesis subagent knows only what is **in its Task prompt**. Pass prior agents' complete findings
  there. "It will pick them up from context" or "they share memory" are distractors (K2).
- If a downstream agent's output lacks a fact, compare its **Task prompt** with the upstream **tool
  results** before changing its instructions. The fix belongs in the handoff.
- A summary that keeps the number and drops its qualifier is the typical failure. Passing complete
  findings is how you prevent it, not an instruction to the receiving agent to "be careful".
