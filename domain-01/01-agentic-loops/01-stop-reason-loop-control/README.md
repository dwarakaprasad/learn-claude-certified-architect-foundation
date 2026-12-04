# 1.1.1 Loop control driven by `stop_reason`

> **Exam:** D1 › 1.1 › S1, Task Statement 1.1: Design and implement agentic loops for autonomous task execution
> **Skill in:** "Implementing agentic loop control flow that continues when stop_reason is "tool_use" and terminates when stop_reason is "end_turn""
> **Scenario:** Support agent for Voltline (a fictional online electronics retailer): a customer's laptop order never arrived

## 1. The knowledge

**D1 › 1.1 › K1: the agentic loop lifecycle.** The guide describes the loop as "sending requests to Claude,
inspecting **stop_reason** ("tool_use" vs "end_turn"), executing requested tools, and returning results for
the next iteration". Every response says *why* Claude stopped. `"tool_use"` means "I need these tools run
before I can go on", and `"end_turn"` means "I'm finished". Only Claude knows how many steps a task needs, and
`stop_reason` is how it tells your code.

**D1 › 1.1 › K3: model-driven decision-making.** Claude "reasons about which tool to call next based on
context". Here it can't know the order number until it has the customer ID, or the tracking number until it
has the order. The number of rounds is decided by what each tool returns, not by the developer. So the
loop's exit has to be decided by Claude too.

## 2. The negative side

### What was built
Voltline's first support agent has five read-only tools (customer lookup, order list, order details,
shipment tracking, refund eligibility) and a sensible system prompt. The orchestration code
([example.py:160-174](example.py#L160-L174)) follows a pattern found in many first prototypes and
quick-start snippets:

```python
response = call_claude(...)
if response.stop_reason == "tool_use":
    ...run the tools, append the results...
    response = call_claude(...)
return text_of(response)          # assumes one round of tools is enough
```

It works in early testing, where questions like "what's the status of order VL-76102?" need one tool call.

### What goes wrong
Sam writes in: the laptop ordered two weeks ago hasn't arrived, and Sam asks whether a refund is possible. Answering
means walking a chain: **email → customer_id → order list → tracking number → tracking events → refund
eligibility**. Each step needs an ID that only the previous step returns.

On the second call Claude has only the customer ID, so it asks for `list_recent_orders` (`stop_reason='tool_use'`).
The naive code ignores that and sends the response's text to the customer. In both real runs that text was
**empty**: Claude had nothing to say yet; it was mid-task. The customer gets a blank reply, or in other runs
something like "Let me look up your orders…", followed by silence.

### How to identify it
- **Symptoms:** replies that are empty or end in "let me check…"; complaints that the bot "stops halfway";
  good answers to simple one-lookup questions but bad answers to anything that needs a chain.
- **Diagnosis:** log `stop_reason` for the response you return to the user. If it's `"tool_use"`, you
  delivered an unfinished turn. By **K1** that response *asked for more tools*. It isn't an answer.
- **Tempting fixes that fall short:**
  - *"Tell Claude in the system prompt to answer in one step"* can't work: it can't know the order number
    without looking it up (**K3**). You'd get guesses instead of facts.
  - *"Allow two or three rounds instead of one"* just moves the cliff. The next customer with two orders, or
    a split shipment, needs more steps. A fixed count as the stop condition is the anti-pattern in **D1 › 1.1 › S3**.
  - *"Stop when the response contains text"* breaks as soon as Claude says "Let me check your orders" *and*
    requests a tool in the same response.

## 3. The positive side

The fix changes only the control flow ([example.py:183-201](example.py#L183-L201)). The prompt, tools and data are
identical:

```python
while True:
    response = call_claude(...)
    if response.stop_reason == "end_turn":
        break                                   # Claude says it's done
    if response.stop_reason == "tool_use":
        messages.append({"role": "assistant", "content": response.content})
        messages.append(run_tools(response, trace))
        if usage["calls"] >= SAFETY_GUARD:      # runaway protection, not the exit
            raise RuntimeError(...)
        continue
    raise RuntimeError(f"unexpected stop_reason {response.stop_reason!r}")
```

Three details are worth noticing:
- **`end_turn` is the only normal exit.** The loop runs as many rounds as the task needs: six calls here, one
  for "what's my order status".
- **The safety guard is 25, not 3**, and hitting it raises an error instead of returning a reply. It protects
  against a runaway loop but never decides when a task is complete.
- **Other stop reasons are surfaced, not treated as "done".** *General API knowledge, beyond the guide:*
  `max_tokens`, `refusal` and others exist. Treating them as completion would send another truncated or empty reply.

## Run it

```bash
.venv/bin/python domain-01/01-agentic-loops/01-stop-reason-loop-control/example.py
```

Tool backends: hard-coded functions in `example.py`. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL`
overrides). About 8 real API calls and 11k input tokens per run.

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5._

```text
NEGATIVE SIDE: one round of tools, then return whatever Claude said
  Claude call #1: stop_reason='tool_use'
    tool  find_customer_by_email({"email": "sam.rivera@example.com"})
  Claude call #2: stop_reason='tool_use'

[Reply sent to the customer]
  (empty: the response had no text)

POSITIVE SIDE: loop until stop_reason == 'end_turn'
  Claude call #1: stop_reason='tool_use'
    tool  find_customer_by_email({"email": "sam.rivera@example.com"})
  Claude call #2: stop_reason='tool_use'
    tool  list_recent_orders({"customer_id": "C-10482"})
  Claude call #3: stop_reason='tool_use'
    tool  get_order_details({"order_id": "VL-77215"})
  Claude call #4: stop_reason='tool_use'
    tool  get_shipment_tracking({"tracking_number": "SS4471902231"})
  Claude call #5: stop_reason='tool_use'
    tool  check_refund_eligibility({"order_id": "VL-77215"})
  Claude call #6: stop_reason='end_turn'

[Reply sent to the customer]
  Hi Sam, I found your order and checked the shipment.
  **What happened:** Your Aero 14 laptop (… order VL-77215, $1,249.00) … On November 29 it was damaged
  at the Reno, NV sorting hub, and the carrier is now returning it to the sender. …
  **Your options:** … 1. **Full refund** of $1,249.00 … 2. **Free replacement**, shipped express. …

COMPARISON (computed from the runs above)
naive:     Claude calls 2 · tools executed 1 · final stop_reason 'tool_use' · tool calls never run: list_recent_orders
           mentions damage: NO · mentions refund/replacement: NO
improved:  Claude calls 6 · tools executed 5 · final stop_reason 'end_turn'
           mentions damage: yes · mentions refund/replacement: yes
```

The naive version delivered a turn whose `stop_reason` was still `'tool_use'`: Claude was asking for
`list_recent_orders`, and the code shipped its empty text to the customer. A second run gave the same result.
That's expected, because the tools depend on each other, so no model can answer this question in two rounds. On
other runs Claude may write a sentence like "Let me look up your orders" before the tool call. The reply is then
not empty, but just as unfinished.

## Exam takeaways
- The loop continues on `"tool_use"` and ends on `"end_turn"`. `stop_reason` is the source of truth, not the
  number of rounds, and not whether there is text.
- An iteration cap is acceptable only as a high **safety guard** that signals an error. It is never the designed exit (**D1 › 1.1 › S3**).
- When an agent "stops halfway" on multi-step requests but handles simple ones, suspect loop control before
  suspecting the prompt or the model.
