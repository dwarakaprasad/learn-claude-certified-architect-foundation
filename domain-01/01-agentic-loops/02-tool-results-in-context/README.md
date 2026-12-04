# 1.1.2 Tool results go back into the conversation context

> **Exam:** D1 › 1.1 › S2, Task Statement 1.1: Design and implement agentic loops for autonomous task execution
> **Skill in:** "Adding tool results to conversation context between iterations so the model can incorporate new information into its reasoning"
> **Scenario:** Billing support agent for StreamBox (a fictional streaming service): "you charged me twice this month"

## 1. The knowledge

**D1 › 1.1 › K2: tool results are appended to conversation history.** The guide stresses "how tool results are
**appended to conversation history** so the model can reason about the next action". Claude keeps no state between
API calls. Whatever isn't in `messages` on the next call, Claude doesn't know. Each iteration therefore appends
two turns: Claude's assistant turn as returned (with its `tool_use` blocks), then a user turn with one `tool_result`
per call, matched by `tool_use_id`.

**D1 › 1.1 › K1: the loop lifecycle** ("returning results for the next iteration"). Results are the input to the
*next* iteration, and the one after that. A fact found in round 2 may only matter in round 4.

## 2. The negative side

### What was built
StreamBox's billing agent has four lookups: `get_customer`, `list_charges`, `get_invoice` and `get_subscription`.
Its loop control is already correct (see [01-stop-reason-loop-control](../01-stop-reason-loop-control/README.md)).
To keep prompts small and cheap, though, the team trims the history before every call. It sends the customer's
message plus only the **most recent** tool exchange ([example.py:161-163](example.py#L161-L163)):

```python
messages = [question, assistant_turn, results_turn]   # "we only need the latest result"
```

The reasoning sounds plausible: "the latest result is what Claude needs to decide the next step." It even works for
single-lookup questions.

### What goes wrong
Jordan was charged $17.99 on Nov 2 and again on Nov 3. The explanation only appears when you **combine** facts
from three rounds:
the two charges (round 2) → the invoice behind each (round 3) → the two subscriptions behind those invoices (round 4),
one of them created by accident on the TV app the day after.

With trimming, by round 3 Claude no longer has the customer lookup, and by round 4 it no longer has the charge list.
It does what a careful agent should when it lacks facts: it looks them up again. Then that result pushes out the
previous one. In the real runs below, the naive agent cycled through the same lookups until the safety guard
stopped it after 12 calls. Jordan got **no answer at all**.

### How to identify it
- **Symptoms:** the same tool called repeatedly with identical arguments; agents that never reach `end_turn` on
  multi-step questions; answers that contradict data the agent fetched earlier; token use that goes *up* after a
  "token-saving" change.
- **Diagnosis:** print the `messages` you send each iteration. If an earlier `tool_result` isn't there, Claude can't
  use it (**K2**). Repeated identical tool calls are the classic signature: the model is re-deriving facts it
  was never shown again.
- **Tempting fixes that fall short:**
  - *"Tell Claude in the prompt not to repeat lookups"* hides the symptom. Without the earlier facts it would
    answer from partial data instead, which is worse.
  - *"Raise the safety guard"* just burns more calls going round the same circle.
  - *"Keep the last two exchanges"* moves the cliff. A four-step chain breaks a three-step window.

## 3. The positive side

The fix is one branch ([example.py:158-160](example.py#L158-L160)). Every round's assistant turn and tool results
are **appended** to the full history:

```python
messages += [assistant_turn, results_turn]
```

The prompt, tools, data and loop are otherwise identical. Claude ran four rounds, calling the invoice and
subscription lookups in parallel where it could, and answered from all of it: which charge was expected, which came
from the duplicate TV-app subscription, and that a specialist will refund it.

If context size does become a real problem in long sessions, the guide's answer is deliberate context management
(persistent "case facts", summaries that keep critical values). That is covered in **D5 › 5.1**, not dropping tool results
mid-task.

## Run it

```bash
.venv/bin/python domain-01/01-agentic-loops/02-tool-results-in-context/example.py
```

Tool backends: hard-coded functions in `example.py`. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides).
About 17 real API calls per run, most of them the naive agent going round in circles.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
NEGATIVE SIDE: correct loop, but only the latest tool exchange is kept
  Claude call #1: stop_reason='tool_use' (sent 1 messages, 938 input tokens)
    tool  get_customer({"email": "jordan.lee@example.com"})
  Claude call #2: stop_reason='tool_use' (sent 3 messages, 1081 input tokens)
    tool  list_charges({"customer_id": "CU-58210", "month": "2026-11"})
  Claude call #3: stop_reason='tool_use' (sent 3 messages, 1179 input tokens)
    tool  get_customer({"email": "jordan.lee@example.com"})
  Claude call #4: stop_reason='tool_use' (sent 3 messages, 1172 input tokens)
    tool  list_charges({"customer_id": "CU-58210", "month": "2026-11"})
  Claude call #5: stop_reason='tool_use' (sent 3 messages, 1265 input tokens)
    tool  get_invoice({"invoice_id": "INV-30417"})
    tool  get_invoice({"invoice_id": "INV-30452"})
  Claude call #6: stop_reason='tool_use' (sent 3 messages, 1313 input tokens)
    tool  get_customer({"email": "jordan.lee@example.com"})
  …  (same cycle until call #12)
[Reply sent to the customer]
  (none: safety guard hit after 12 calls)

POSITIVE SIDE: every tool result is appended to the conversation
  Claude call #1: stop_reason='tool_use' (sent 1 messages, 938 input tokens)
  Claude call #2: stop_reason='tool_use' (sent 3 messages, 1049 input tokens)
  Claude call #3: stop_reason='tool_use' (sent 5 messages, 1290 input tokens)
    tool  get_invoice(INV-30417) · get_invoice(INV-30452)
  Claude call #4: stop_reason='tool_use' (sent 7 messages, 1629 input tokens)
    tool  get_subscription(SUB-71002) · get_subscription(SUB-74519)
  Claude call #5: stop_reason='end_turn' (sent 9 messages, 1979 input tokens)
[Reply sent to the customer]
  Yes, you were charged twice, and the second charge came from a duplicate subscription.
  - Nov 2 – $17.99 (INV-30417): your original Premium subscription … This is the charge you expected.
  - Nov 3 – $17.99 (INV-30452): a second Premium subscription (SUB-74519), created on Nov 3 through the
    living-room TV app … no profiles are using it … looks like an unintended duplicate.
  I've noted this for a billing specialist, who will refund the $17.99 from Nov 3 and cancel the duplicate …

COMPARISON (computed from the runs above)
naive:     finished: NO (safety guard) · 12 Claude calls · 12 tool calls (4 distinct)
           repeated: 5x get_customer, 5x list_charges · tokens in/out 14234/1821
improved:  finished: yes · 5 Claude calls · 6 tool calls (6 distinct) · tokens in/out 6885/869
```

A second run behaved the same way. The naive agent got further each cycle, reaching the subscriptions, but by then
it had lost the charges and started over (23 tool calls, 6 distinct, safety guard hit, 16k input tokens). Note the
token totals: the "token-saving" trimming used **about twice as many tokens** as the full history, because the
agent kept re-fetching what it had dropped.

## Exam takeaways
- Every iteration appends the assistant turn *and* its `tool_result`s. The history is the model's only memory of
  what it has learned.
- An agent repeating identical tool calls, or ignoring data it just fetched, points to context handling (K2) before
  prompt quality.
- Trimming tool results mid-task is false economy. Manage long-context size deliberately (D5 › 5.1), not by
  dropping what the current task depends on.
