# 1.3.4 Delegate with goals and quality criteria, not step-by-step procedures

> **Exam:** D1 › 1.3 › S4, Task Statement 1.3: Configure subagent invocation, context passing, and spawning
> **Skill in:** "Designing coordinator prompts that specify research goals and quality criteria rather than
> step-by-step procedural instructions, to enable subagent adaptability"
> **Scenario:** A coordinator asks a risk analyst whether fictional Asterion Grid is ready to scale. The
> evidence is a small folder of four files, and the decisive one is a file nobody named in advance.

## 1. The knowledge

**D1 › 1.3 › K2**: "subagent context must be explicitly provided in the prompt—subagents do not
automatically inherit parent context". The analyst knows only its own definition and the Task prompt.
If that prompt is a list of steps, the analyst learns *what to do* but not *why*: it doesn't know the
decision the work supports, so it can't tell when an unlisted file matters. A goal and quality criteria
are context too, and they are the part that lets a subagent adapt.

**D1 › 1.3 › K3**: "The AgentDefinition configuration including descriptions, system prompts, and tool
restrictions". The analyst is defined once with a role prompt and **only `Read` and `Grep`**
([example.py:49-56](example.py#L49-L56)). The tool restriction is what keeps it safe and bounded. You don't
need a step list to stop it wandering: it can't write or run anything, so letting it choose *which* files
to read costs nothing in safety.

The split to remember: the **AgentDefinition** holds who the agent is and what it may use, and stays the
same across calls. The **Task prompt** holds this assignment: the goal, the bar for a good answer, and any
evidence. S4 is about what goes in the Task prompt.

## 2. The negative side

### What was built

The coordinator's assignment is a procedure ([example.py:107-112](example.py#L107-L112)): "first read
pilot.md and report availability; next read safety.md and report the test result; then stop and write a
positive readiness summary. Do not inspect other files." It looks controlled, predictable and cheap: two
known files and one known output. Teams write this when they have run the analysis by hand before and
want the agent to repeat it.

The project folder ([example.py:30-47](example.py#L30-L47)) holds four files. Two of them are
`procurement.md` (68% of volume from one supplier, no alternate qualified) and `supplier-declaration.md`
(an 11-day production outage, no second-source plan). Those were added after the procedure was written,
which is how evidence folders really change.

### What goes wrong

In all four recorded runs, the analyst did what it was told. It read exactly `pilot.md` and `safety.md`
and stopped. The script records every `Read`/`Grep` call the analyst makes
([example.py:76-80](example.py#L76-L80)), so this comes from the tool calls, not from the report's own
claims. The report therefore says nothing about the 68% supplier concentration, the 11-day outage or the
missing contingency plan. Those are the biggest scaling risks in the folder.

The run also shows that the agent was smarter than the procedure. It refused to write an unqualified
"positive" summary because both files disclaim their own results, and the coordinator added: "The
subagent did not open procurement.md or supplier-declaration.md, so this conclusion does not account for
them". The agent noticed the gap but wasn't allowed to close it. Procedure-following is reliable here, and
that is the problem.

### How to identify it

- **Symptom:** the report answers the steps and not the question. Whole risk categories (supply,
  contingency) are missing even though the evidence for them was available to the agent. The tool-call log
  shows reads of only the named files.
- **Diagnosis (K2 + K3):** the subagent didn't fail. It was assigned a path, not a goal. This is the same
  reasoning as sample question 7: when a subagent "executed [its] assigned tasks correctly", look at
  *what it was assigned*. The fix belongs in the coordinator's prompt.
- **Fixes that fall short:**
  - *"Add a step: also read procurement.md and supplier-declaration.md."* It works today and fails the next
    time a file is added. You are hard-coding the evidence layout into the coordinator.
  - *"Give the analyst more tools."* More capability doesn't help when the instruction says "do not inspect
    other files".
  - *"Make the synthesis step smarter."* Nothing downstream can recover evidence that was never read.

## 3. The positive side

The improved assignment ([example.py:100-106](example.py#L100-L106)) gives:

- **the goal:** "Assess whether Asterion Grid is ready to scale. Choose whichever files are relevant."
- **the quality criteria:** cite file names for each material fact; separate pilot/lab evidence from
  commercial-scale evidence; identify concentration, qualification and contingency risks; state what
  remains unknown.
- **permission to adapt:** "Adapt your investigation to the evidence you find."

The agent definition, tools and folder are unchanged. In all four runs the analyst read all four files and
reported the supplier concentration, the qualification gap and the missing contingency plan, rated high,
with the unknowns listed separately.

The criteria do two jobs. They tell the agent what "done" means, so it searches until it has met them,
and they give the coordinator something to check the result against (see 1.2 S3, the iterative refinement
loop). "Identify concentration risks" is a criterion, not a step. It says what the answer must cover and
leaves the agent to find out where that evidence is.

### Not covered by this example

The naive prompt has two flaws: the fixed procedure, and a conclusion decided in advance ("write a
positive readiness summary"). The measured effect, which files were read, comes from the procedure. The
predetermined conclusion is a separate anti-pattern. Here the analyst pushed back on it.

## How the code observes it

| What we want to know | Where it comes from in the Agent SDK |
| --- | --- |
| Which files did the subagent really inspect? | `ToolUseBlock`s named `Read`/`Grep` in the stream, with `block.input["file_path"]` or `["path"]` ([example.py:76-80](example.py#L76-L80)) |
| Is the analyst restricted? | `AgentDefinition(tools=["Read", "Grep"])` ([example.py:54](example.py#L54)) |
| Can the coordinator delegate? | `allowed_tools=["Task"]` on the coordinator ([example.py:66](example.py#L66)) |
| Isolation from your repo | `cwd=` a `TemporaryDirectory` holding only the four evidence files ([example.py:122-125](example.py#L122-L125)) |

## Run it

    .venv/bin/python domain-01/03-subagent-invocation/04-goal-oriented-delegation/example.py

Tool backends: `example.py` writes four fictional evidence files into a temporary directory at runtime. The
analyst can only `Read` and `Grep` them. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL`
overrides). About 30 s for both runs.

## What you'll see

*Real run, 2026-12-03, claude-haiku-5-5. Trimmed.*

```text
NEGATIVE SIDE: prescribe a brittle file-reading sequence
The subagent did not open `procurement.md` or `supplier-declaration.md`, so this conclusion does not
account for them.
Files actually read by the analyst: ['pilot.md', 'safety.md']

POSITIVE SIDE: state the goal and evidence-quality criteria
Its conclusion is that **Asterion Grid is not ready to scale** ...
1. **Concentration (high):** 68% of volume depends on one supplier ...
3. **Contingency (high):** No second-source plan is documented ...
Files actually read by the analyst: ['pilot.md', 'procurement.md', 'safety.md', 'supplier-declaration.md']

COMPARISON (measured from real Agent SDK results)
naive: required evidence files read 2/4; files: ['pilot.md', 'safety.md']; total elapsed 11.7s
improved: required evidence files read 4/4; files: [...all four...]; total elapsed 17.1s
```

The read lists were the same in all four runs (2/4 and 4/4). The wording and the headline verdict
varied. The naive run's verdict ranged from "promising pilot" to "not fully ready", but never mentioned
supply risk. The goal-driven run took a few seconds longer because it read twice as many files. That's
the cost of the extra evidence.

## Exam takeaways

- Tell subagents **what to achieve and what a good answer must contain**, not which steps to take. The
  distractor is a numbered procedure, or "add another step" as the fix for a gap.
- Bound the subagent with **tool restrictions in its AgentDefinition**, not with a script of steps.
  Restriction gives safety, and goals let it adapt.
- When a subagent did exactly what it was told and the result is still incomplete, the root cause is the
  coordinator's assignment (sample Q7's reasoning).
