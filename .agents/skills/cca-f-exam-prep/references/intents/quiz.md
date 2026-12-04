# Intent: Quiz

The user names one or more domains or sections (or "everything") and wants exam-style practice.

## Set up

- Scope: the sections named. For a whole domain, spread questions across its task statements. For "everything",
  weight by the domain percentages in the exam format.
- Count: use the number they asked for, or default to 5 and say they can ask for more. One question at a time.

## Write questions the way the exam does

Study the official sample questions in `references/exam-extras.md` first. They set the bar. Each question has:

1. **A scenario frame.** Use one of the six exam scenarios (`references/exam-guide.md`) that fits the section,
   named as the exam does ("Scenario: Multi-Agent Research System"), or a closely realistic production
   setting.
2. **A concrete situation**, usually an observed symptom with specifics: a percentage of failures, a log
   pattern, a tool name, a config line. The exam rarely asks "what is X?". It asks "given this production
   behaviour, what is the most effective fix / the root cause / the best first step?".
3. **Four options, A–D, exactly one best answer.** The three distractors must be plausible to someone who
   half-knows the material. Typical distractors: a prompt-only fix where determinism is needed, a solution to
   a different problem than the one described, over-engineering (a classifier, a new agent) when a simpler
   fix addresses the root cause, and an arbitrary limit or cap. Keep the options similar in length and tone, so
   the right one isn't given away by being the longest or most detailed.
4. Vary which letter is correct across the session.

Before showing a question, privately confirm it: the correct answer is backed by a specific bullet
(`D# › N.M › K#/S#`), and each distractor is wrong for a reason you can state from the guide. If a
distractor is arguably also correct, rewrite it. Don't reuse the official sample questions verbatim or
lightly reworded. The learner may have seen them.

## Ask, then grade

Present the scenario, the stem and options A–D, then wait for the answer. Don't reveal anything until they choose.

- **Correct:** confirm it, then explain in two or three sentences *why* it's the best answer, citing the bullet,
  and why the most tempting distractor isn't.
- **Incorrect:** say which answer is correct. Explain why their choice is wrong: what it actually addresses
  and which assumption or knowledge gap leads people to it. Then explain why the correct answer fixes the root
  cause. Cite the bullets for both sides (e.g. "your choice relies on prompt compliance, but
  **D1 › 1.4 › K2** says…"). Finish with a one-line takeaway to remember.

Then go to the next question.

## End of quiz

Give the score, a short table of question → section → right/wrong, and the bullets the learner missed, grouped
by section. Suggest the next step for weak areas: "explain 1.4" or "build an example for 1.4 S1".
