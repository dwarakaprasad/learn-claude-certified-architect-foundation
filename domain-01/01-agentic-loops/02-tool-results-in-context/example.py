"""D1 › 1.1 › S2: Tool results added to the conversation context between iterations.

Skill in: "Adding tool results to conversation context between iterations so the model can
incorporate new information into its reasoning"

Scenario: the billing support agent of a video streaming service (StreamBox, fictional) gets
"I was charged twice this month". Explaining it means combining facts from several lookups:
the charges, the invoice behind each charge, and the subscriptions behind each invoice.

  naive()    loop control is correct (continues on "tool_use", ends on "end_turn"), but to
             keep prompts small it sends only the customer's message plus the most recent
             tool exchange. Earlier tool results are dropped from the context.
  improved() the same loop, but every assistant turn and every tool_result is appended to
             the history, so each iteration builds on everything found so far.

Run from the repository root:
    .venv/bin/python domain-01/01-agentic-loops/02-tool-results-in-context/example.py
"""

import json
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: hard-coded functions standing in for StreamBox's account and billing systems.
# --------------------------------------------------------------------------------------

def get_customer(email: str) -> dict:
    if email.strip().lower() == "jordan.lee@example.com":
        return {"customer_id": "CU-58210", "name": "Jordan Lee", "country": "US",
                "payment_method": "Visa ending 4417"}
    return {"error": "no_customer_found"}


def list_charges(customer_id: str, month: str) -> dict:
    if customer_id == "CU-58210" and month == "2026-11":
        return {"customer_id": customer_id, "month": month, "charges": [
            {"charge_id": "CH-90311", "date": "2026-11-02", "amount": "USD 17.99",
             "card": "Visa 4417", "invoice_id": "INV-30417"},
            {"charge_id": "CH-90388", "date": "2026-11-03", "amount": "USD 17.99",
             "card": "Visa 4417", "invoice_id": "INV-30452"},
        ]}
    return {"customer_id": customer_id, "month": month, "charges": []}


def get_invoice(invoice_id: str) -> dict:
    invoices = {
        "INV-30417": {"invoice_id": "INV-30417", "subscription_id": "SUB-71002",
                      "plan": "Premium (monthly)", "period": "2026-11-02 to 2026-12-01",
                      "amount": "USD 17.99", "status": "paid"},
        "INV-30452": {"invoice_id": "INV-30452", "subscription_id": "SUB-74519",
                      "plan": "Premium (monthly)", "period": "2026-11-03 to 2026-12-02",
                      "amount": "USD 17.99", "status": "paid"},
    }
    return invoices.get(invoice_id, {"error": "invoice_not_found"})


def get_subscription(subscription_id: str) -> dict:
    subs = {
        "SUB-71002": {"subscription_id": "SUB-71002", "plan": "Premium (monthly)",
                      "status": "active", "created": "2024-06-02", "created_via": "web",
                      "profiles_in_use": 3},
        "SUB-74519": {"subscription_id": "SUB-74519", "plan": "Premium (monthly)",
                      "status": "active", "created": "2026-11-03", "created_via": "living-room TV app",
                      "profiles_in_use": 0,
                      "note": "created while an active Premium subscription already existed on the account"},
    }
    return subs.get(subscription_id, {"error": "subscription_not_found"})


BACKEND = {"get_customer": get_customer, "list_charges": list_charges,
           "get_invoice": get_invoice, "get_subscription": get_subscription}

TOOLS = [
    {"name": "get_customer",
     "description": "Look up a StreamBox account by email. Returns customer_id and payment method.",
     "input_schema": {"type": "object", "properties": {"email": {"type": "string"}},
                      "required": ["email"]}},
    {"name": "list_charges",
     "description": "List card charges for a customer in a calendar month (YYYY-MM). Each charge has "
                    "charge_id, date, amount and the invoice_id it paid.",
     "input_schema": {"type": "object", "properties": {
         "customer_id": {"type": "string"}, "month": {"type": "string", "description": "YYYY-MM"}},
         "required": ["customer_id", "month"]}},
    {"name": "get_invoice",
     "description": "Get one invoice: which subscription_id it bills, the plan, the service period and status.",
     "input_schema": {"type": "object", "properties": {"invoice_id": {"type": "string"}},
                      "required": ["invoice_id"]}},
    {"name": "get_subscription",
     "description": "Get one subscription: plan, status, when and where (web, mobile, TV app) it was "
                    "created, and how many profiles use it.",
     "input_schema": {"type": "object", "properties": {"subscription_id": {"type": "string"}},
                      "required": ["subscription_id"]}},
]

SYSTEM_PROMPT = """You are the billing support assistant for StreamBox, a video streaming service.
Today is 2026-12-03. Investigate billing questions with the tools before answering; never guess.
Explain clearly what each charge was for. If a charge looks like a mistake, say what caused it and
tell the customer that a billing specialist will refund it and cancel anything unwanted (you cannot
issue refunds yourself). Be concise and friendly."""

CUSTOMER_MESSAGE = ("Hey, I just checked my card statement and StreamBox charged me twice in November, "
                    "$17.99 on the 2nd and again on the 3rd. I only have one account "
                    "(jordan.lee@example.com). What happened?")

SAFETY_GUARD = 12  # runaway protection only; hitting it means the agent failed


# --------------------------------------------------------------------------------------
# Shared plumbing
# --------------------------------------------------------------------------------------

def run_tools(response, trace: list) -> dict:
    results = []
    for block in response.content:
        if block.type == "tool_use":
            output = BACKEND[block.name](**block.input)
            call = f"{block.name}({json.dumps(block.input, sort_keys=True)})"
            trace.append(call)
            print(f"    tool  {call}")
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": json.dumps(output)})
    return {"role": "user", "content": results}


def call_claude(api, messages, usage):
    response = api.messages.create(model=MODEL, max_tokens=1024, system=SYSTEM_PROMPT,
                                   tools=TOOLS, messages=messages)
    usage["input"] += response.usage.input_tokens
    usage["output"] += response.usage.output_tokens
    usage["calls"] += 1
    print(f"  Claude call #{usage['calls']}: stop_reason={response.stop_reason!r} "
          f"(sent {len(messages)} messages, {response.usage.input_tokens} input tokens)")
    return response


def agent(api, keep_full_history: bool) -> dict:
    question = {"role": "user", "content": CUSTOMER_MESSAGE}
    messages = [question]
    trace, usage = [], {"input": 0, "output": 0, "calls": 0}

    while True:
        response = call_claude(api, messages, usage)
        if response.stop_reason == "end_turn":
            return {"answer": text_of(response), "tools": trace, "usage": usage, "finished": True}
        if response.stop_reason != "tool_use":
            raise RuntimeError(f"unexpected stop_reason {response.stop_reason!r}")
        if usage["calls"] >= SAFETY_GUARD:
            return {"answer": "", "tools": trace, "usage": usage, "finished": False}

        assistant_turn = {"role": "assistant", "content": response.content}
        results_turn = run_tools(response, trace)

        if keep_full_history:
            # POSITIVE: append this round's assistant turn and tool results to everything before.
            messages += [assistant_turn, results_turn]
        else:
            # NEGATIVE: "keep prompts small": only the question plus the latest tool exchange.
            messages = [question, assistant_turn, results_turn]


def naive(api) -> dict:
    return agent(api, keep_full_history=False)


def improved(api) -> dict:
    return agent(api, keep_full_history=True)


# --------------------------------------------------------------------------------------

def facts_covered(answer: str) -> dict:
    """Rough check of whether the reply carries the facts that explain the double charge."""
    a = answer.lower()
    return {
        "names the second subscription (SUB-74519 / TV app)": "sub-74519" in a or "tv" in a,
        "ties both $17.99 charges to two subscriptions": "17.99" in a and ("two" in a or "second" in a
                                                                          or "duplicate" in a),
        "says a refund will follow": "refund" in a,
    }


def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Customer", CUSTOMER_MESSAGE)

    banner("NEGATIVE SIDE: correct loop, but only the latest tool exchange is kept")
    bad = naive(api)
    show("Reply sent to the customer",
         bad["answer"] if bad["finished"] else f"(none: safety guard hit after {bad['usage']['calls']} calls)")

    banner("POSITIVE SIDE: every tool result is appended to the conversation")
    good = improved(api)
    show("Reply sent to the customer", good["answer"])

    banner("COMPARISON (computed from the runs above)", "-")
    for label, r in (("naive", bad), ("improved", good)):
        repeats = {c: n for c, n in Counter(r["tools"]).items() if n > 1}
        print(f"\n{label}:")
        print(f"  finished with end_turn  {'yes' if r['finished'] else 'NO (safety guard)'}")
        print(f"  Claude calls            {r['usage']['calls']}")
        print(f"  tool calls              {len(r['tools'])} ({len(set(r['tools']))} distinct)")
        for call, n in repeats.items():
            print(f"  repeated lookup         {n}x {call}")
        for k, v in facts_covered(r["answer"]).items():
            print(f"  {k:<52}{'yes' if v else 'NO'}")
        print(f"  tokens in/out           {r['usage']['input']}/{r['usage']['output']}")


if __name__ == "__main__":
    main()
