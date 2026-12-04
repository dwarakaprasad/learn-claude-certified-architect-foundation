# 1.1.3 Avoiding loop-termination anti-patterns

> **Exam:** D1 › 1.1 › S3, Task Statement 1.1: Design and implement agentic loops for autonomous task execution
> **Skill in:** "Avoiding anti-patterns such as parsing natural language signals to determine loop termination, setting arbitrary iteration caps as the primary stopping mechanism, or checking for assistant text content as a completion indicator"
> **Scenario:** On-call SRE triage agent investigating a P1 checkout error spike

## 1. The knowledge

**D1 › 1.1 › K1: the loop lifecycle** is built on "inspecting **stop_reason** ("tool_use" vs "end_turn")".
`stop_reason` is a structured field set by the API. It is the *only* reliable statement of whether Claude wants
more tools or is finished.

**D1 › 1.1 › K3: model-driven decision-making.** Claude "reasons about which tool to call next based on context",
so the number of steps varies from incident to incident. The developer can't know in advance how many rounds an
investigation needs, and Claude's wording isn't a contract either.

Everything in S3 follows from those two points. Any stop condition *other than* `stop_reason` is a guess about
the model's state.

## 2. The negative side

### What was built
A triage agent that receives a PagerDuty-style alert, investigates with six tools (error rates, logs, deploys,
deploy diffs, feature flags, service health), and writes an incident report. As real incident bots do, it posts a
one-line status update to the incident channel before each lookup, so humans can follow along. The investigation is
genuinely multi-hop:
**checkout-api** errors → timeouts from **tax-gateway** → which times out on **tax-service-v2**, saturated since 14:05.
There's a red herring too: a checkout deploy 13 minutes before the spike, which only changed text and translations.

The team tried three common ways to decide "the agent is done". All use the same prompt, tools and data:

| Variant | Stop rule | Code |
|---|---|---|
| Negative 1 | Text contains "root cause", "investigation complete" or "conclusion" | [example.py:194-206](example.py#L194-L206) |
| Negative 2 | A fixed 3 rounds, then whatever Claude says next is the report | [example.py:209-218](example.py#L209-L218) |
| Negative 3 | The first response that contains any text is the answer | [example.py:221-229](example.py#L221-L229) |

### What goes wrong
- **Negative 3 (text means done)** stopped at call #1 in every run. Claude's status line ("Starting with a broad
  look at checkout-api…") came *in the same response* as five tool requests. The engineer received that sentence as the
  incident report, and none of the five tools ran.
- **Negative 2 (iteration cap)** ran out of rounds in every run, with Claude mid-investigation. The "report" handed to
  the engineer was: *"The data points at tax-service-v2. I haven't checked whether it had its own deploy around 14:05…
  so I'm checking that now."* There was no mitigation, no owner, and a lookup that never ran. In another run, Claude
  needed just one round fewer, and the same cap would have been fine. That's what "arbitrary" means: the cap is right
  or wrong by luck.
- **Negative 1 (phrase matching)** did no harm in these runs. Claude happened not to use "root cause" or "conclusion"
  in its status lines, so the match fired on the final report. That's luck, not design. A status line like *"Checking
  tax-gateway logs to find the root cause"* would end the investigation right there. And in an earlier run with a
  smaller `max_tokens`, this variant handed over a report that was **cut off mid-sentence**: the text contained "root
  cause", so it counted as done, even though `stop_reason` was `"max_tokens"`.

### How to identify it
- **Symptoms:** "reports" that read like progress updates ("now I'm checking…"); answers that stop mid-sentence;
  agents that are fine on simple alerts but unreliable on complex ones; changing the prompt's wording changes whether
  the agent finishes.
- **Diagnosis:** log `stop_reason` for the response you treat as final. If it isn't `"end_turn"`, the loop stopped on
  a guess. Look for stop conditions based on string matching, round counters, or "has text" checks (**K1**).
- **Tempting fixes that fall short:**
  - *"Tell Claude to write DONE when finished and match on that."* This is still natural-language parsing, now with a
    prompt dependency. Claude might write "DONE checking logs".
  - *"Raise the cap from 3 to 10."* That postpones the cliff, and the cap still decides when the task is "complete".
  - *"Only post status updates without text"* removes a real product feature to work around a broken loop.

## 3. The positive side

[example.py:235-250](example.py#L235-L250): continue on `"tool_use"`, stop on `"end_turn"`:

```python
while True:
    r = run.call()
    if r.stop_reason == "end_turn":
        return run.result(r, "end_turn")
    if r.stop_reason != "tool_use":
        raise RuntimeError(f"unexpected stop_reason {r.stop_reason!r}")   # e.g. max_tokens
    if run.calls >= SAFETY_GUARD:                                          # 25, not 3
        raise RuntimeError("safety guard hit: investigation did not converge; page a human")
    run.run_tools(r)
```

- **Status lines and tool calls coexist safely.** Text in a `"tool_use"` response is narration, not an answer.
- **The safety guard is high and raises.** It protects against runaway cost, but hitting it means "escalate", never
  "here's your report". The exam's anti-pattern is a cap as the *primary* stopping mechanism; a backstop is fine.
- **Unexpected stop reasons are errors.** The earlier `max_tokens` run proved the point: this version refused to treat
  a truncated report as finished, while Negative 1 shipped it.

*A note on investigation quality, beyond S3:* in every run the positive agent pinned the cause on the saturated
`tax-service-v2` behind the gateway's 50/50 split and recommended routing back to v1. It didn't go one step further to
find the `tax_v2_rollout` flag on tax-gateway that created the split. A correct loop guarantees the agent *finishes its
own investigation*. How deep that investigation goes is a matter of tool design and prompting (**D2 › 2.1**) and the model.

## Run it

```bash
.venv/bin/python domain-01/01-agentic-loops/03-loop-termination-anti-patterns/example.py
```

Tool backends: hard-coded functions in `example.py`. Model: `claude-haiku-5-5` by default (`ANTHROPIC_MODEL` overrides).
About 14 real API calls and 37k input tokens per run (four variants).

## What you'll see

_Real run, 2026-12-03, claude-haiku-5-5. Status lines trimmed._

```text
NEGATIVE 2: fixed 3-round cap is the stop condition
  call #1: stop_reason='tool_use'  text: "Checking checkout-api's 5xx trend, health, recent deploys, flag changes, and error logs…"
  call #2: stop_reason='tool_use'  text: 'The logs point at tax-gateway: 1,847 timeouts starting at 14:05:12…'
  call #3: stop_reason='tool_use'  text: "The checkout deploy is frontend and copy only, so it's unlikely to be the cause…"
  call #4: stop_reason='tool_use'  text: "The data points at tax-service-v2. I haven't checked whether it had its own deploy…"
[Report handed to the on-call engineer]
  The data points at tax-service-v2. I haven't checked whether it had its own deploy around 14:05,
  which would explain the start time, so I'm checking that now.

NEGATIVE 3: any text in the response means done
  call #1: stop_reason='tool_use'  text: 'Starting with a broad look at checkout-api: current health, the 5xx trend…'
[Report handed to the on-call engineer]
  Starting with a broad look at checkout-api: current health, the 5xx trend since 14:00, and recent
  deploys and flag changes, since any of these could line up with the 14:05 onset.

POSITIVE: continue on tool_use, stop on end_turn
  call #1 … #3: stop_reason='tool_use'  (checkout-api → tax-gateway → tax-service / tax-service-v2)
  call #4: stop_reason='end_turn'
[Report handed to the on-call engineer]
  ## Incident report: checkout-api 5xx spike (P1)
  ### Root cause
  `tax-service-v2` is saturated. Its CPU is throttled at the limit, autoscaling is maxed at 3/3 replicas … `tax-gateway`
  sends 50% of quote requests to v2 (route split v1=50% / v2=50%). Those requests exceed the gateway's 2500ms
  upstream timeout …
  ### Evidence …   ### Recommended mitigation …   ### Owner to page …

COMPARISON (computed from the runs above)
variant     stopped by                        final stop_reason  rounds  tools  unrun tool calls  finished report
NEGATIVE 1  phrase match in assistant text    'end_turn'         5       13     0                 yes
NEGATIVE 2  iteration cap (3 rounds)          'tool_use'         4       12     1                 NO
NEGATIVE 3  response contained text           'tool_use'         1       0      5                 NO
POSITIVE    end_turn                          'end_turn'         4       11     0                 yes
```

Across three recorded runs, Negatives 2 and 3 failed every time and Negative 1 never fired early. Its risk is real but
depends on wording, which is exactly why it's an anti-pattern: whether it works comes down to phrasing you don't control.

## Exam takeaways
- The only completion signal is `stop_reason == "end_turn"`. Not phrases, not round counts, not "the response has text".
- Claude often writes text **and** requests tools in the same response. Text in a `tool_use` response is narration.
- Iteration caps are acceptable as high safety guards that **escalate**, never as the designed exit. Distractor answers
  that "add a max-iterations limit" to fix an incomplete-answer problem are wrong.
- Treat `max_tokens` and other unexpected stop reasons as errors to handle, not as completion.
