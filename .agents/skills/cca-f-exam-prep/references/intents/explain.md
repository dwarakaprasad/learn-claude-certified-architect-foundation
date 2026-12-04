# Intent: Explain

The user gives a domain, a section, or a single bullet and wants to understand it.

## Scope

- **Domain** (e.g. "domain 2"): give an overview. State the weighting, what the domain is about, and one or two
  sentences per task statement on what it covers. Then offer to go deep on any section.
- **Section** (e.g. "1.3"): the full treatment below.
- **Single bullet** (e.g. "1.3 K4", "the fork bullet in 1.3"): only that bullet, in more depth, with links to
  the related bullets in the same section.

## Section treatment

Read the task statement in `references/exam-guide.md` and skim `references/exam-extras.md` for sample
questions that touch it.

1. **The big picture.** Two or three sentences on what problem this section addresses in real systems
   and where it sits relative to neighbouring sections.
2. **Knowledge of.** For each K bullet: cite it (`D1 › 1.3 › K2`), quote its key phrase, explain it plainly,
   and give a short concrete illustration (a log line, a code fragment, a two-turn exchange). Keep each one
   to a short paragraph plus the illustration.
3. **Skills in.** For each S bullet: what the skill is, which K bullets it relies on, the typical mistake it
   prevents, and what it looks like done right.
4. **How the exam probes it.** The tempting wrong answers for this section (prompt-only fixes, arbitrary
   limits, over-engineering) and why the guide rejects them. If an official sample question fits, mention it
   by number and the principle it tests. Don't reprint it.
5. **Check-in.** Ask whether anything needs more depth. Then offer the next steps: build an example, take a
   short quiz on this section, or move to the next section.

Write it like a good study guide: headings per part, short paragraphs, and code blocks where they help.
Stay in the conversation. Don't write files for this intent unless asked.
