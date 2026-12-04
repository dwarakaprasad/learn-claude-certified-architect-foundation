# 1.3.2 Separate content from metadata when passing findings between agents

> **Exam:** D1 › 1.3 › S2, Task Statement 1.3: Configure subagent invocation, context passing, and spawning
> **Skill in:** "Using structured data formats to separate content from metadata (source URLs, document
> names, page numbers) when passing context between agents to preserve attribution"
> **Scenario:** A diligence team writes a source-attributed briefing on fictional Asterion Grid's operating
> and supply risks. The evidence includes **two versions of the same supply agreement** (45% in 2023, 68%
> in the 2026 amendment) and **two safety memos** (a lab pass and two field events), so every claim has to
> stay tied to the right document.

## 1. The knowledge

**D1 › 1.3 › K2**: "subagent context must be explicitly provided in the prompt". Attribution is context too.
A synthesizer can only cite a URL, document name or page that appears in its Task prompt. Each hop
(source record → researcher → coordinator → synthesizer) is a chance for the *locator* to drop off while
the *claim* survives, because prose keeps what reads well and a URL doesn't read well.

**D1 › 1.3 › K3**: "The AgentDefinition configuration including descriptions, system prompts, and tool
restrictions". The researcher's **AgentDefinition prompt** is the natural place for an output contract,
because it holds on every call. But the **Task prompt** the coordinator writes for each call is read at
the same time, and it can contradict the contract. This example ran into exactly that, as described below.

S2 builds on S1. In **both** runs here the coordinator passes the researchers' complete findings to the
synthesizer, so the only difference is *the format the findings travel in*.

## 2. The negative side

### What was built

The researchers' role prompt ends with a reasonable instruction any team would write
([example.py:112-113](example.py#L112-L113)):

> Return a concise research note on what your sources say about the assignment. Cite your sources.

The coordinator passes "both researchers' complete findings" to the synthesizer
([example.py:152](example.py#L152)). The synthesizer must "cite its document name, page and source URL"
after every claim, and "never cite a source you were not given" ([example.py:140-141](example.py#L140-L141)).
Every source record carries all five metadata fields ([example.py:47-94](example.py#L47-L94)).

### What goes wrong

The researchers do cite their sources, in the way people cite in prose: `SRC-PA-2026 (p. 12,
2026-04-18)`. They keep the ID, page and date, because those read naturally. They drop the URL and usually
the document name, because those don't. Across 14 runs, measured in the synthesizer's Task prompt:

| | all 6 URLs reached the synthesizer | some or all URLs lost | document names (range) |
| --- | --- | --- | --- |
| naive (prose notes) | 4 of 14 runs | **10 of 14 runs** (0/6 in 7 runs, 2/6 in 3 runs) | 1–6 of 6 |
| improved (JSON, one schema owner) | 3 of 3 runs | 0 of 3 runs | 6 of 6 |

When URLs were missing, the synthesizer behaved correctly and said so: "The findings I was given identify
each source by source_id, page … and date. They do not include document names or URLs, and I have not
supplied any." It never made up a URL (0 fabricated in all runs). The briefing simply couldn't meet the
diligence file's citation standard, and nothing upstream reported that.

What did **not** happen: the near-duplicate documents were never mixed up in the naive runs. Prose notes
kept IDs and pages next to their figures, and IDs are distinctive here. The loss was **incomplete
attribution**, not wrong attribution. With less distinctive identifiers, such as "the supply agreement"
or "the safety memo", the same flattening could cause wrong attribution too.

### How to identify it

- **Symptom:** a well-written report whose citations are uneven (some have URLs, some only IDs), or a
  synthesizer that says it "was not given" a locator. Auditors can't trace a claim back to a page.
- **Diagnosis (K2):** compare the source records with the synthesizer's **Task prompt**. If the URL is in
  the record and missing from the handoff, it was lost upstream: here, in the researcher's prose. The
  synthesizer can't recover it, and was right not to invent it.
- **Fixes that fall short:**
  - *"Tell the synthesizer to cite URLs."* It already must ([example.py:140-141](example.py#L140-L141)).
    You can't cite what you weren't given.
  - *"Tell researchers to cite more carefully in prose."* That helps somewhat, but prose has no fixed
    slots, so each run chooses differently (here, 4 of 14 runs happened to keep every URL).
  - *"Let the coordinator add the URLs back."* The coordinator *did* this once, in its final answer, because
    it still had the original records. That hid the loss from anyone reading only the final output. It is
    a patch over the handoff, not a fix.

## 3. The positive side

The improved researchers return a JSON array in which **content and metadata are separate fields**
([example.py:115-120](example.py#L115-L120)):

```json
{"content": "The supplier's share is raised to 68% of contracted volume under Amendment 2. ...",
 "metadata": {"source_id": "SRC-PA-2026", "document_name": "Cell supply agreement, Amendment 2 (2026)",
              "source_url": "internal://legal/asterion/supply-agreement-amendment-2.pdf",
              "page": "12", "date": "2026-04-18"}}
```

Each locator now has its own slot, so dropping it would leave an empty field instead of a slightly shorter
sentence. The coordinator passes the arrays to the synthesizer unchanged. In every run of the final version,
all six URLs and document names reached the synthesizer, and the briefing cited each claim with its
document name, page and URL.

### One owner for the format (what the first improved version got wrong)

In the first 11 improved runs, the coordinator kept writing its **own** output schema into each
researcher's Task prompt, with different field names every time. One run asked for `"finding",
"source_id", "source_url", "date", "page", "quote_or_basis", "limitations"`, with no `document_name`. The
researcher followed the Task prompt instead of its AgentDefinition, and in 2 of those 11 runs metadata was
lost even in the "structured" version. That is K3 in practice: the per-call prompt competes with the role
prompt. The fix ([example.py:148-150](example.py#L148-L150)) gives the format one owner. "The
researchers' output format is set in their agent definitions: do not restate or change it in their Task
prompts." After that change, 3 of 3 runs were complete.

### What structure doesn't fix

Structure keeps a claim and its metadata **together**. It doesn't make the claim **true to** that
metadata. In one improved run, the document analyst filed "rose from 45% in the original 2023 agreement to
68% … under Amendment 2" under **SRC-PA-2023**'s metadata. That sentence uses two sources under one
locator. The synthesizer noticed and wrote "That figure comes from the 2026 amendment, so I attribute it
to SRC-PA-2026 here". With the metadata in fixed fields, the mismatch was detectable. In prose it would
have looked fine. A useful rule to add: **one finding per source; comparisons belong to the synthesizer.**

## How the code observes it

| What we want to know | Where it comes from |
| --- | --- |
| What each researcher was asked | The coordinator's Task `ToolUseBlock.input["prompt"]` (printed per researcher) |
| What each researcher returned | The Task `ToolResultBlock`, or the subagent's last streamed message if the runtime ran it in the background ([example.py:196-214](example.py#L196-L214)) |
| What the synthesizer was given | The synthesizer's Task prompt: counts of the six URLs, document names and page numbers ([example.py:218-255](example.py#L218-L255)) |
| Did the briefing attribute correctly? | Per claim: does the line stating it name its own source? Is another document's page cited instead (misattributed)? Is any URL invented (fabricated)? |

## Run it

    .venv/bin/python domain-01/03-subagent-invocation/02-structured-context/example.py

Tool backends: none. Six fictional source records with full metadata are string constants in
`example.py`. All agents are real Agent SDK calls. Model: `claude-haiku-5-5` by default
(`ANTHROPIC_MODEL` overrides). About 80–110 s for both runs.

## What you'll see

*Real run, 2026-12-03, claude-haiku-5-5. Trimmed.*

```text
NEGATIVE SIDE: researchers return prose notes that cite their sources
--- document-analyst: what it returned to the coordinator ---
  - SRC-PA-2023 (p. 9, 2023-03-01): "The cell supplier is contracted for 45% of Asterion's cell volume."
  - SRC-PA-2026 (p. 12, 2026-04-18, Amendment 2): "The supplier's share is raised to 68% of contracted volume."
--- Synthesizer's briefing ---
  **Citation note:** The findings I was given identify each source by source_id, page (for internal
  records), and date. They do not include document names or URLs, and I have not supplied any.

POSITIVE SIDE: findings travel as JSON with content and metadata separated
--- Synthesizer's briefing ---
  - Amendment 2 raises the supplier's share to 68% of contracted volume. (SRC-PA-2026, Cell supply
    agreement, Amendment 2 (2026), p. 12, internal://legal/asterion/supply-agreement-amendment-2.pdf)

COMPARISON (measured from the synthesizer's Task prompt and the briefing it returned)
naive:
  synthesizer's Task prompt: source URLs 0/6 | document names 1/6 | page numbers 4/4
  synthesizer's briefing:    source URLs 0/6 | document names 1/6 | page numbers 4/4
                             claims cited next to their own source 6/6 | misattributed none | fabricated URLs none
improved:
  synthesizer's Task prompt: source URLs 6/6 | document names 6/6 | page numbers 4/4
  synthesizer's briefing:    source URLs 6/6 | document names 6/6 | page numbers 4/4
                             claims cited next to their own source 6/6 | misattributed none | fabricated URLs none
```

The naive result varies from run to run, because prose leaves the choice of what to keep to the
researcher. 10 of 14 runs lost URLs, and 4 kept them all. The structured result didn't vary once the
format had one owner. In both versions the claims stayed linked to their source IDs. What prose lost was
the *locators* a reader needs to check a claim.

## Exam takeaways

- Pass findings between agents as **structured records with metadata in separate fields** (URL, document
  name, page, date), not as prose with citations mixed in. The distractor is "instruct the synthesizer to
  cite sources": the synthesizer can't cite what was never passed to it.
- Attribution is lost **upstream** and noticed downstream. Diagnose by comparing source records → handoff
  Task prompt → output.
- An output contract needs **one owner**. If the coordinator rewrites a subagent's format in each Task
  prompt, the AgentDefinition's contract is overridden (K3).
