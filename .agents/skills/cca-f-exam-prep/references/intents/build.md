# Intent: Build an example

The user gives a domain and section (optionally specific Skill bullets) and wants runnable examples.
Each Skills-in bullet gets its own example, and the section as a whole gets a README. Every example
tells one story: **the knowledge**, then **the negative side** (the naive approach failing for real),
then **the positive side** (the skill applied, for real).

Two rules shape everything here:

- **Real.** Every Claude interaction is a real API or Agent SDK call. Prompts, system prompts and user
  messages are what a production team would actually ship. Prompts are never bent to force a failure.
- **Honest.** LLM output varies. If the naive run behaves fine, say so and explain when it breaks.
  Never claim a failure that didn't happen, and never re-run until it "fails nicely" and then report only
  that run.

Also read `references/implementation-notes.md` (which SDK to use, making Claude Code features real,
traps) and `references/readme-template.md` before writing files.

## 1. Ground the knowledge

If this section hasn't been explained earlier in the conversation, briefly cover the K bullets that the
chosen S bullets rely on and what each S bullet means, citing `D# › N.M › K#/S#`. Keep it short, because
the README will carry the full version. If it was already explained, skip this step.

## 2. Let the user pick the scenario at a high level, then design the rest yourself

The user chooses *what world* the example lives in. Designing the negative and positive sides is your
job, because that's where the exam knowledge goes. Don't make the learner design the lesson, and
don't ask them to approve the negative and positive flows.

1. **Offer high-level scenarios, one skill at a time.** Make them up on the spot from the conversation so
   far (the user's work, fields they've mentioned, the exam scenarios they find hard). Don't use a fixed
   list. Give 2–4 options, each one line: a setting plus the situation, e.g. "Support agent at an
   electronics retailer: customer's laptop order never arrived". Mark the one that best exposes this skill,
   with a short reason. The user picks one, edits one, or names their own. If they say "same setting for
   all", reuse it across the section's skills with a different situation in each.
2. **Extrapolate the sub-scenarios yourself.** From the chosen setting, work out:
   - the realistic input (customer message, document, diff) and the backend data behind the tools
   - **the negative side:** the naive implementation a reasonable team would ship first, and exactly how the
     problem surfaces in this setting
   - **the positive side:** the same system with only the skill's technique applied
   - whether the failure reproduces on every run or only sometimes, and why
3. **Build straight away.** State the design in two or three lines so the user knows what's coming, then go
   to step 3 without waiting. The README and the real run are where the user judges it. If they want
   changes afterwards, revise.

Design the failure so it comes from the situation itself (the data, dependencies between tools, the length
of a conversation), not from a weakened prompt. The naive version is never a strawman. If a setting can't
show the problem honestly, say so and suggest a nearby setting that can, instead of forcing it.

## 3. Build

Folder layout, relative to the repository root:

```text
shared/cca_common.py                  # copy from this skill's assets/ if missing
domain-0N/
  README.md                           # domain overview, links to sections
  0M-<section-slug>/                  # one per task statement, e.g. domain-01/01-agentic-loops (1.1)
    README.md                         # every "Knowledge of" bullet explained + index of skill folders
    0K-<skill-slug>/                  # one per "Skills in" bullet, numbered in guide order (S1 → 01)
      README.md                       # the story
      example.py                      # runnable: negative run, then positive run
```

Use two-digit numbers. A slug is 2–5 lowercase hyphenated words naming the skill, not the scenario.
There is one folder per S bullet and never a combined example. If folders exist already, read them and
extend them without renumbering. Ignore folders the user has marked deprecated.

**`example.py`:**

- Self-contained. Tool backends are plain hard-coded Python functions in the same file (e.g. `get_customer()`
  returning a dict), with no separate data folder. Documents, diffs and chat histories are string constants.
  When a section needs files on disk (Claude Code config, a codebase), the script writes them into a
  temporary directory at runtime.
- `naive()` (the negative side) and `improved()` (the positive side) each run the scenario end to end with
  real calls. `main()` runs both, then prints a comparison **computed from the actual results** (tool-call
  sequence, missing fields, validation errors, stop reasons, token usage), so the README's claims can be checked.
- `improved()` differs from `naive()` only in the technique being taught. Write that technique inline and
  readable. `cca_common` is plumbing only.
- Use `MODEL` from `cca_common` (default `claude-haiku-5-5`, overridable with `ANTHROPIC_MODEL`). Keep
  `max_tokens` proportionate, and aim for about a minute per run.
- The docstring gives the citation (`D1 › 1.1 › S1`), the quoted skill bullet, the scenario, and the run command.

## 4. Run and record

The API key comes from the repo's `.env`. Before the first example, make one tiny real call. If it fails
(auth, credit, network), stop and tell the user. Don't simulate around it. Run each example from the repo
root with the project's Python environment (e.g. `.venv/bin/python domain-0N/.../example.py`) and fix errors.
Paste a trimmed excerpt of the real output into the README under "What you'll see", with the date and model.

## 5. Write the READMEs

Follow `references/readme-template.md`. The skill README is a story in three acts: **the knowledge**
(the K bullets involved, cited), **the negative side** (what was built, what went wrong, how you'd identify it
from the symptoms using that knowledge, and which tempting fixes fall short), and **the positive side** (how
the skill resolves it, with links to the exact lines). The section README holds the full explanation of
every K bullet. Update the domain README, the top-level `README.md` index, and `requirements.txt` if needed.

## 6. Wrap up

Tell the user what was created, whether each negative run actually showed the problem, and the approximate
time per run. Then offer a quiz on the section or the next section.
