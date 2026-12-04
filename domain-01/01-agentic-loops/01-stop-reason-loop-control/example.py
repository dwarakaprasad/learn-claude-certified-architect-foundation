"""D1 › 1.1 › S1: Loop control driven by stop_reason.

Skill in: "Implementing agentic loop control flow that continues when stop_reason is
"tool_use" and terminates when stop_reason is "end_turn""

Scenario: the support agent of an online electronics retailer (Voltline, fictional) handles
"my laptop never arrived". Answering needs a chain of dependent lookups: customer ->
orders -> order details -> shipment tracking -> refund eligibility.

  naive()    a common first implementation: run the requested tools once, ask Claude
             once more, return that reply. It never checks stop_reason a second time.
  improved() the same prompt and tools, but the loop continues while stop_reason is
             "tool_use" and ends only on "end_turn".

Run from the repository root:
    .venv/bin/python domain-01/01-agentic-loops/01-stop-reason-loop-control/example.py
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: hard-coded functions standing in for Voltline's CRM, OMS and carrier API.
# --------------------------------------------------------------------------------------

def find_customer_by_email(email: str) -> dict:
    if email.strip().lower() == "sam.rivera@example.com":
        return {"customer_id": "C-10482", "name": "Sam Rivera", "tier": "standard",
                "member_since": "2023-04-11"}
    return {"error": "no_customer_found", "email": email}


def list_recent_orders(customer_id: str) -> dict:
    if customer_id != "C-10482":
        return {"orders": []}
    return {"orders": [
        {"order_id": "VL-77215", "placed": "2026-11-19", "summary": "Aero 14 laptop (16GB/512GB)",
         "total": "USD 1,249.00", "status": "shipped"},
        {"order_id": "VL-76102", "placed": "2026-10-02", "summary": "USB-C dock, 2x HDMI",
         "total": "USD 89.99", "status": "delivered"},
    ]}


def get_order_details(order_id: str) -> dict:
    orders = {
        "VL-77215": {"order_id": "VL-77215", "items": [{"sku": "AERO14-16-512", "qty": 1}],
                     "shipping_method": "standard (5-7 business days)", "carrier": "SwiftShip",
                     "tracking_number": "SS4471902231", "shipped_on": "2026-11-20"},
        "VL-76102": {"order_id": "VL-76102", "items": [{"sku": "DOCK-UC2H", "qty": 1}],
                     "carrier": "SwiftShip", "tracking_number": "SS4470035518",
                     "shipped_on": "2026-10-03"},
    }
    return orders.get(order_id, {"error": "order_not_found", "order_id": order_id})


def get_shipment_tracking(tracking_number: str) -> dict:
    if tracking_number == "SS4471902231":
        return {"tracking_number": tracking_number, "carrier": "SwiftShip", "events": [
            {"date": "2026-11-20", "event": "Label created"},
            {"date": "2026-11-21", "event": "Picked up, Sacramento CA"},
            {"date": "2026-11-24", "event": "In transit, Reno NV sorting hub"},
            {"date": "2026-11-29", "event": "EXCEPTION: package damaged at sorting hub, returning to sender"},
        ], "current_status": "returning_to_sender"}
    if tracking_number == "SS4470035518":
        return {"tracking_number": tracking_number, "current_status": "delivered",
                "events": [{"date": "2026-10-07", "event": "Delivered, front door"}]}
    return {"error": "unknown_tracking_number"}


def check_refund_eligibility(order_id: str) -> dict:
    if order_id == "VL-77215":
        return {"order_id": order_id, "eligible": True,
                "options": ["full refund to original payment method (3-5 business days)",
                            "free replacement shipped express"],
                "reason": "carrier-confirmed damage in transit"}
    return {"order_id": order_id, "eligible": False, "reason": "order delivered more than 30 days ago"}


BACKEND = {
    "find_customer_by_email": find_customer_by_email,
    "list_recent_orders": list_recent_orders,
    "get_order_details": get_order_details,
    "get_shipment_tracking": get_shipment_tracking,
    "check_refund_eligibility": check_refund_eligibility,
}

TOOLS = [
    {"name": "find_customer_by_email",
     "description": "Look up a customer account by email address. Returns the customer_id needed by "
                    "all order tools. Use this first when the customer gives an email.",
     "input_schema": {"type": "object", "properties": {"email": {"type": "string"}},
                      "required": ["email"]}},
    {"name": "list_recent_orders",
     "description": "List a customer's orders from the last 90 days with order_id, date, summary, "
                    "total and high-level status. Requires customer_id from find_customer_by_email.",
     "input_schema": {"type": "object", "properties": {"customer_id": {"type": "string"}},
                      "required": ["customer_id"]}},
    {"name": "get_order_details",
     "description": "Get line items, shipping method, carrier and tracking_number for one order_id.",
     "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}},
                      "required": ["order_id"]}},
    {"name": "get_shipment_tracking",
     "description": "Get the carrier's tracking events and current status for a tracking_number "
                    "(from get_order_details). Use to find out where a shipment is or what went wrong.",
     "input_schema": {"type": "object", "properties": {"tracking_number": {"type": "string"}},
                      "required": ["tracking_number"]}},
    {"name": "check_refund_eligibility",
     "description": "Check whether an order qualifies for a refund or replacement under Voltline "
                    "policy, and which options can be offered.",
     "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}},
                      "required": ["order_id"]}},
]

SYSTEM_PROMPT = """You are the customer support assistant for Voltline, an online electronics retailer.
Help customers with orders, deliveries, returns and refunds using the tools available.
Look up the facts before answering; never guess order or shipment status.
Be concise and friendly. When something has gone wrong, explain what happened and the options
the customer has. Do not process refunds yourself; tell the customer which options they qualify for."""

CUSTOMER_MESSAGE = ("Hi, I ordered a laptop about two weeks ago and it still hasn't shown up. "
                    "My email is sam.rivera@example.com. Can you tell me what's going on, and if "
                    "it's lost can I get my money back?")


# --------------------------------------------------------------------------------------
# Shared plumbing: run the tool_use blocks of one response, return the tool_result turn.
# --------------------------------------------------------------------------------------

def run_tools(response, trace: list) -> dict:
    results = []
    for block in response.content:
        if block.type != "tool_use":
            continue
        output = BACKEND[block.name](**block.input)
        trace.append(f"{block.name}({json.dumps(block.input)})")
        print(f"    tool  {block.name}({json.dumps(block.input)})")
        results.append({"type": "tool_result", "tool_use_id": block.id,
                        "content": json.dumps(output)})
    return {"role": "user", "content": results}


def call_claude(api, messages, usage: dict):
    response = api.messages.create(model=MODEL, max_tokens=1024, system=SYSTEM_PROMPT,
                                   tools=TOOLS, messages=messages)
    usage["input"] += response.usage.input_tokens
    usage["output"] += response.usage.output_tokens
    usage["calls"] += 1
    print(f"  Claude call #{usage['calls']}: stop_reason={response.stop_reason!r}")
    return response


# --------------------------------------------------------------------------------------
# Negative side: "call, run the tools, call again, done".
# --------------------------------------------------------------------------------------

def naive(api) -> dict:
    messages = [{"role": "user", "content": CUSTOMER_MESSAGE}]
    trace, usage = [], {"input": 0, "output": 0, "calls": 0}

    response = call_claude(api, messages, usage)
    if response.stop_reason == "tool_use":
        messages.append({"role": "assistant", "content": response.content})
        messages.append(run_tools(response, trace))
        response = call_claude(api, messages, usage)
    # BUG: assumes one round of tools is always enough. Whatever came back is sent
    # to the customer, even if stop_reason is "tool_use" again.
    return {"answer": text_of(response), "final_stop_reason": response.stop_reason,
            "pending_tools": [b.name for b in response.content if b.type == "tool_use"],
            "tools": trace, "usage": usage}


# --------------------------------------------------------------------------------------
# Positive side: stop_reason decides whether the loop continues or ends.
# --------------------------------------------------------------------------------------

SAFETY_GUARD = 25  # runaway protection only; hitting it is an incident, not a normal exit


def improved(api) -> dict:
    messages = [{"role": "user", "content": CUSTOMER_MESSAGE}]
    trace, usage = [], {"input": 0, "output": 0, "calls": 0}

    while True:
        response = call_claude(api, messages, usage)
        if response.stop_reason == "end_turn":
            break                                             # Claude says the task is done
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            messages.append(run_tools(response, trace))     # results feed the next iteration
            if usage["calls"] >= SAFETY_GUARD:
                raise RuntimeError("safety guard hit: agent did not finish; investigate")
            continue
        # max_tokens, refusal, etc. are not "done": surface them instead of guessing.
        raise RuntimeError(f"unexpected stop_reason {response.stop_reason!r}")

    return {"answer": text_of(response), "final_stop_reason": response.stop_reason,
            "pending_tools": [], "tools": trace, "usage": usage}


# --------------------------------------------------------------------------------------

def facts_covered(answer: str) -> dict:
    """Rough check of whether the reply contains the facts the customer needs."""
    a = answer.lower()
    return {"mentions damage / return to sender": any(w in a for w in ("damag", "return")),
            "mentions refund or replacement option": any(w in a for w in ("refund", "replacement"))}


def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Customer", CUSTOMER_MESSAGE)

    banner("NEGATIVE SIDE: one round of tools, then return whatever Claude said")
    bad = naive(api)
    show("Reply sent to the customer", bad["answer"] or "(empty: the response had no text)")

    banner("POSITIVE SIDE: loop until stop_reason == 'end_turn'")
    good = improved(api)
    show("Reply sent to the customer", good["answer"])

    banner("COMPARISON (computed from the runs above)", "-")
    for label, r in (("naive", bad), ("improved", good)):
        print(f"\n{label}:")
        print(f"  Claude calls            {r['usage']['calls']}")
        print(f"  tools executed          {len(r['tools'])}: {', '.join(t.split('(')[0] for t in r['tools'])}")
        print(f"  final stop_reason       {r['final_stop_reason']!r}")
        if r["pending_tools"]:
            print(f"  tool calls never run    {', '.join(r['pending_tools'])}")
        for k, v in facts_covered(r["answer"]).items():
            print(f"  {k:<38}{'yes' if v else 'NO'}")
        print(f"  tokens in/out           {r['usage']['input']}/{r['usage']['output']}")


if __name__ == "__main__":
    main()
