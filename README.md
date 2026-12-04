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

## Domain 1

- [Domain 1: Agentic Architecture & Orchestration](domain-01/README.md)
  - [1.1: Agentic loops](domain-01/01-agentic-loops/README.md)
  - [1.2: Coordinator-subagent patterns](domain-01/02-coordinator-subagents/README.md)
  - [1.3: Subagent invocation, context passing, and spawning](domain-01/03-subagent-invocation/README.md)
