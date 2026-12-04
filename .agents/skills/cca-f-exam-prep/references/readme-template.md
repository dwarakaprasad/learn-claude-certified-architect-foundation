# README templates

## Skill folder README (`domain-0N/0M-section/0K-skill/README.md`)

```markdown
# <N.M.K> <Skill in plain words>

> **Exam:** D<N> › N.M › S<k>, Task Statement N.M: <title>
> **Skill in:** "<exact skill bullet text from the guide>"
> **Scenario:** <one line, e.g. "Support resolution agent for an online electronics retailer">

## 1. The knowledge
For each knowledge bullet this skill relies on (usually 1–3): cite it (`D1 › 1.1 › K2`), quote its key
phrase, then explain it in 2–4 sentences in the context of this scenario. Don't paste every bullet in the
section; that's the section README's job.

## 2. The negative side

### What was built
The naive version and why it looked reasonable. Use the real names from the example (tools, agents, fields).

### What goes wrong
Told concretely: the customer message, the wrong refund, the missing citation, the runaway loop.
Link to the naive code: [example.py:30-55](example.py#L30-L55).

### How to identify it
The symptoms you would see (logs, outputs, metrics) and the Knowledge-of concept that explains the
root cause. This is the diagnostic reasoning the exam tests: "you see X → because Y (K#) → so the problem is Z".
Name the tempting-but-wrong fixes (e.g. "just add a line to the system prompt") and why they fall short.

## 3. The positive side
How the skill resolves it, in prose first, then the key code with links:
[example.py:60-85](example.py#L60-L85). Point out the exact diff from the naive version.

## Run it
    .venv/bin/python domain-0N/0M-.../0K-.../example.py

Tool backends: <hard-coded functions in example.py | none>. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides).

## What you'll see
_Real run, <YYYY-MM-DD>, <model>._ A trimmed excerpt of actual output, then 2–3 sentences
interpreting it. If the naive run didn't misbehave this time, say so and explain when it does.

## Exam takeaways
- 2–4 bullets: the rule of thumb, and the distractor answers it rules out.
```

## Section README (`domain-0N/0M-section/README.md`)

```markdown
# N.M <Task statement title>

## Knowledge of
For **every** knowledge bullet in the guide: the bullet (quoted), then a plain-language explanation
(3–6 sentences) and a one-line "you'll see this in:" link to the skill folder(s) that exercise it.

## Skills in → examples
| # | Skill (exam wording, shortened) | Scenario | Folder |
|---|---|---|---|

## How the pieces fit
One short paragraph connecting the skills: how they combine in a real system.
```

## Domain README (`domain-0N/README.md`)

Title with weighting (e.g. "Domain 1: Agentic Architecture & Orchestration (27%)"), one paragraph on
what the domain is about, and a list of section links.
