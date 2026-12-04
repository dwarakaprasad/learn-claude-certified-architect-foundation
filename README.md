# Claude Certified Architect - Foundations examples

Python examples organized by exam domain and task statement.

## Setup

Requires Python 3.10 or later and a Claude API key. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set `ANTHROPIC_API_KEY` in your environment or in a root `.env` file:

```dotenv
ANTHROPIC_API_KEY=your-api-key
# Optional: override the default model (claude-haiku-5-5).
# ANTHROPIC_MODEL=claude-sonnet-5-5
```

Keep `.env` private; it is ignored by Git. API requests can incur charges.

## Study with the `cca-f-exam-prep` skill

This repository ships a Claude Code skill, [`cca-f-exam-prep`](.claude/skills/cca-f-exam-prep/SKILL.md),
that acts as a study partner for the exam. Open Claude Code in the repository root and type:

```text
/cca-f-exam-prep <what you want>
```

Describe what you want in plain words. The skill works out which of five intents you mean. If your
request is ambiguous (for example just `1.3`), it asks which one.

### Explain

Understand a domain, a section, or a single bullet of the exam guide, without code.

```text
/cca-f-exam-prep explain 1.3
/cca-f-exam-prep what is domain 2 about
/cca-f-exam-prep explain 1.3 K4
```

### Build

Create runnable examples for a section: one folder per Skills-in bullet, each with a README. Every
example shows the naive approach failing and the fix working, with real API calls. The skill offers a
few scenarios to choose from, then designs and runs the example.

```text
/cca-f-exam-prep build the examples for 1.4
/cca-f-exam-prep build an example for 2.2 S3
```

### Walkthrough

Go through an existing example step by step: the library, the configuration, the prompts, the setup,
the flow and the outcomes. Each line that matters is mapped to its exam bullet.

```text
/cca-f-exam-prep walk me through 1.3 S4
/cca-f-exam-prep walk me through domain-01/03-subagent-invocation/04-goal-oriented-delegation, all in one go
```

### Quiz

Practise with scenario-based multiple-choice questions in the exam's style, one at a time, graded with
explanations. The default is 5 questions.

```text
/cca-f-exam-prep quiz me on domain 1
/cca-f-exam-prep give me 10 questions on 1.2 and 1.3
```

### Check

Get the answer to an exam-style question you bring, or have your own answer verified.

```text
/cca-f-exam-prep <paste the question> what's the answer?
/cca-f-exam-prep <paste the question> I think it's B, am I right?
```

### Putting it together

You can move between intents in one conversation. For example, after an explanation of 1.3, say
"now quiz me on that" and the skill switches to a quiz on the same section without asking again.

A typical study loop for one section:

1. **Explain** the section to learn its Knowledge (K) and Skills (S) bullets.
2. **Build** the examples, or use the ones already in this repository.
3. **Walkthrough** each example to connect the code to the bullets.
4. **Quiz** yourself on the section.
5. **Check** any practice question you find elsewhere.

What to expect:

- **Citations.** Every claim is traced to the exam guide in the form **D1 › 1.3 › K2** (domain, task
  statement, Knowledge or Skill bullet). Anything from general Claude knowledge rather than the guide is
  labelled as such.
- **The guide decides.** Answers follow the guide's reasoning, even where common practice differs.
- **Real calls.** Built examples and live runs make real Claude API calls (they need `ANTHROPIC_API_KEY`
  and can incur charges). Claude's responses are never faked. The skill asks before running anything.
- **One step at a time.** Walkthroughs go one stage per message and quizzes one question at a time. Ask
  for "all in one go" if you want the whole thing at once.

## Domain 1

- [Domain 1: Agentic Architecture & Orchestration](domain-01/README.md)
  - [1.1: Agentic loops](domain-01/01-agentic-loops/README.md)
  - [1.2: Coordinator-subagent patterns](domain-01/02-coordinator-subagents/README.md)
  - [1.3: Subagent invocation, context passing, and spawning](domain-01/03-subagent-invocation/README.md)
