"""D1 › 1.1 › S3: Avoiding loop-termination anti-patterns.

Skill in: "Avoiding anti-patterns such as parsing natural language signals to determine loop
termination, setting arbitrary iteration caps as the primary stopping mechanism, or checking
for assistant text content as a completion indicator"

Scenario: an on-call triage agent investigates a P1 alert, a checkout error spike. The obvious
suspect (a deploy 13 minutes earlier) is a red herring; the real cause is a feature-flag
rollout two services downstream (checkout-api -> tax-gateway -> tax-service-v2). As in most
real platforms, logs, flags and deploys are looked up per service, so the agent has to follow
the dependency chain step by step. Like real incident bots, the agent
posts short status updates for the incident channel as it works.

  naive_phrase_match()  stops when the assistant text contains "root cause" / "complete"
  naive_round_cap()     stops after a fixed 3 rounds and reports whatever it has
  naive_text_is_done()  stops on the first response that contains any text
  improved()            continues on "tool_use", stops on "end_turn"; a high safety guard
                        raises an error instead of returning a report

Run from the repository root:
    .venv/bin/python domain-01/01-agentic-loops/03-loop-termination-anti-patterns/example.py
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: hard-coded functions standing in for metrics, logs, deploy and flag systems.
# --------------------------------------------------------------------------------------

def get_error_rate(service: str, since: str = "13:30") -> dict:
    if service == "checkout-api":
        return {"service": service, "metric": "5xx rate, 5-min buckets (UTC)", "series": [
            {"t": "13:45", "rate": "0.3%"}, {"t": "13:50", "rate": "0.3%"}, {"t": "13:55", "rate": "0.4%"},
            {"t": "14:00", "rate": "0.3%"}, {"t": "14:05", "rate": "4.8%"}, {"t": "14:10", "rate": "9.1%"},
            {"t": "14:15", "rate": "9.4%"}, {"t": "14:20", "rate": "9.6%"}]}
    return {"service": service, "series": [], "note": "no 5xx data for this service"}


def search_logs(service: str, query: str = "", since: str = "14:00") -> dict:
    groups = {
        "checkout-api": [
            {"error": "TaxQuoteTimeout: tax-gateway did not respond within 3000ms", "count": 1847,
             "first_seen": "14:05:12", "sample": "POST /checkout/confirm -> 504 (dependency=tax-gateway)"},
            {"error": "PaymentAuthDeclined: card declined by issuer", "count": 41, "first_seen": "13:02:44",
             "sample": "normal background rate"}],
        "tax-gateway": [
            {"error": "UpstreamTimeout: tax-service-v2 exceeded 2500ms", "count": 1792,
             "first_seen": "14:05:09", "sample": "quote req routed to upstream=tax-service-v2 (route split v1=50% v2=50%)"}],
    }.get(service, [])
    if query and groups:
        words = query.lower().split()
        hits = [g for g in groups if any(w in (g["error"] + g["sample"]).lower() for w in words)]
        groups = hits or groups
    return {"service": service, "since": since, "top_error_groups": groups}


def list_recent_deploys(service: str, since: str = "00:00") -> dict:
    deploys = {"checkout-api": [{"deploy_id": "dep-8841", "version": "v2.31.0", "at": "13:52",
                                 "by": "ci-pipeline", "commit_msg": "Holiday banner copy + i18n string bump"}],
               "tax-service-v2": [{"deploy_id": "dep-8790", "version": "v0.9.4", "at": "09:41",
                                   "by": "ci-pipeline", "commit_msg": "Add VAT rules for NO, CH"}]}
    return {"service": service, "deploys": deploys.get(service, [])}


def get_deploy_diff(deploy_id: str) -> dict:
    diffs = {
        "dep-8841": {"files_changed": ["web/src/components/HolidayBanner.tsx", "locales/en.json",
                                       "locales/de.json", "locales/fr.json"],
                     "backend_changes": False, "summary": "copy and translation strings only"},
        "dep-8790": {"files_changed": ["rules/vat/no.yaml", "rules/vat/ch.yaml"],
                     "backend_changes": False, "summary": "tax rule data only"},
    }
    return {"deploy_id": deploy_id, **diffs.get(deploy_id, {"error": "unknown_deploy"})}


def list_feature_flag_changes(service: str, since: str = "00:00") -> dict:
    changes = {
        "tax-gateway": [{"flag": "tax_v2_rollout", "change": "0% -> 50% of quote traffic", "at": "14:05",
                         "by": "pricing-team", "description": "route tax quotes to tax-service-v2"}],
        "checkout-api": [{"flag": "express_checkout_button", "change": "on for 5% of users", "at": "10:15",
                          "by": "checkout-team"}],
    }
    return {"service": service, "changes": changes.get(service, [])}


def get_service_health(service: str) -> dict:
    health = {
        "checkout-api": {"p99_latency_ms": 3400, "error_rate": "9.4%", "cpu": "normal",
                         "dependencies": ["tax-gateway", "payments-gateway", "inventory-api"]},
        "tax-gateway": {"p99_latency_ms": 2900, "error_rate": "11%", "cpu": "normal",
                        "upstreams": ["tax-service", "tax-service-v2"]},
        "tax-service-v2": {"p99_latency_ms": 7800, "error_rate": "22%", "cpu": "throttled at limit",
                           "replicas": "3/3 (autoscaling max reached)", "degraded_since": "14:05"},
        "tax-service": {"p99_latency_ms": 180, "error_rate": "0.1%", "cpu": "normal"},
        "payments-gateway": {"p99_latency_ms": 310, "error_rate": "0.2%", "cpu": "normal"},
        "inventory-api": {"p99_latency_ms": 95, "error_rate": "0.1%", "cpu": "normal"},
    }
    return {"service": service, **health.get(service, {"error": "unknown service"})}


BACKEND = {"get_error_rate": get_error_rate, "search_logs": search_logs,
           "list_recent_deploys": list_recent_deploys, "get_deploy_diff": get_deploy_diff,
           "list_feature_flag_changes": list_feature_flag_changes,
           "get_service_health": get_service_health}


def _tool(name, description, props, required):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": props, "required": required}}


TOOLS = [
    _tool("get_error_rate", "5xx error rate time series (5-min buckets, UTC) for a service.",
          {"service": {"type": "string"}, "since": {"type": "string", "description": "HH:MM UTC"}}, ["service"]),
    _tool("search_logs", "Search a service's error logs; returns the top error groups with counts, first "
          "occurrence and a sample line.",
          {"service": {"type": "string"}, "query": {"type": "string"}, "since": {"type": "string"}}, ["service"]),
    _tool("list_recent_deploys", "Deploys of a service today: deploy_id, version, time, commit message.",
          {"service": {"type": "string"}, "since": {"type": "string"}}, ["service"]),
    _tool("get_deploy_diff", "Files changed in a deploy and whether it touched backend code.",
          {"deploy_id": {"type": "string"}}, ["deploy_id"]),
    _tool("list_feature_flag_changes", "Feature flag changes for one service today, with time and owner.",
          {"service": {"type": "string"}, "since": {"type": "string"}}, ["service"]),
    _tool("get_service_health", "Current latency, error rate and saturation of a service, plus the "
          "services it depends on.",
          {"service": {"type": "string"}}, ["service"]),
]

SYSTEM_PROMPT = """You are the on-call triage assistant for an e-commerce platform's SRE team.
When an alert fires, investigate with the available tools until you can name the most likely root
cause with evidence, then write a final incident report with: root cause, evidence, recommended
mitigation, and owner team to page.
The incident channel follows your work, so before each tool call write one short status line
saying what you are checking and why."""

ALERT = ("[P1] checkout-api 5xx rate 9.4% (threshold 2%) since ~14:05 UTC, 2026-12-03. "
         "Customers report failed checkouts. Investigate and recommend mitigation.")



def is_finished_report(text: str) -> bool:
    """True if the text has the sections the system prompt asks the final report to contain."""
    t = text.lower()
    return all(k in t for k in ("root cause", "evidence", "mitigation")) and len(t) > 400


# --------------------------------------------------------------------------------------
# Shared plumbing
# --------------------------------------------------------------------------------------

class Run:
    def __init__(self, api):
        self.api = api
        self.messages = [{"role": "user", "content": ALERT}]
        self.tools_run, self.calls, self.tokens = [], 0, [0, 0]

    def call(self):
        r = self.api.messages.create(model=MODEL, max_tokens=4096, system=SYSTEM_PROMPT,
                                     tools=TOOLS, messages=self.messages)
        self.calls += 1
        self.tokens[0] += r.usage.input_tokens
        self.tokens[1] += r.usage.output_tokens
        said = text_of(r).strip().replace("\n", " ")
        print(f"  call #{self.calls}: stop_reason={r.stop_reason!r}"
              + (f"  text: {said[:110]!r}{'…' if len(said) > 110 else ''}" if said else "  (no text)"))
        return r

    def run_tools(self, r):
        self.messages.append({"role": "assistant", "content": r.content})
        results = []
        for b in r.content:
            if b.type == "tool_use":
                out = BACKEND[b.name](**b.input)
                self.tools_run.append(b.name)
                print(f"      tool {b.name}({json.dumps(b.input)})")
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(out)})
        self.messages.append({"role": "user", "content": results})

    def result(self, r, stopped_by):
        return {"report": text_of(r), "stopped_by": stopped_by, "final_stop_reason": r.stop_reason,
                "unrun_tools": [b.name for b in r.content if b.type == "tool_use"],
                "tools": self.tools_run, "calls": self.calls, "tokens": self.tokens}


# --------------------------------------------------------------------------------------
# Negative side: three ways teams decide "the agent is done" that aren't stop_reason.
# --------------------------------------------------------------------------------------

DONE_PHRASES = ("root cause", "investigation complete", "conclusion")


def naive_phrase_match(api) -> dict:
    """Stop when the model's wording sounds finished."""
    run = Run(api)
    while True:
        r = run.call()
        if any(p in text_of(r).lower() for p in DONE_PHRASES):
            return run.result(r, "phrase match in assistant text")
        if r.stop_reason == "end_turn":   # also needed: nothing left to run
            return run.result(r, "end_turn")
        run.run_tools(r)


def naive_round_cap(api, rounds: int = 3) -> dict:
    """The cap *is* the stopping mechanism: N rounds, then report what we have."""
    run = Run(api)
    for _ in range(rounds):
        r = run.call()
        if r.stop_reason != "tool_use":
            return run.result(r, "end_turn")
        run.run_tools(r)
    r = run.call()   # final call; whatever it says is "the report"
    return run.result(r, f"iteration cap ({rounds} rounds)")


def naive_text_is_done(api) -> dict:
    """Stop as soon as the assistant says anything: text means it's answering."""
    run = Run(api)
    while True:
        r = run.call()
        if text_of(r).strip():
            return run.result(r, "response contained text")
        run.run_tools(r)


# --------------------------------------------------------------------------------------
# Positive side: stop_reason is the only completion signal.
# --------------------------------------------------------------------------------------

SAFETY_GUARD = 25


def improved(api) -> dict:
    run = Run(api)
    while True:
        r = run.call()
        if r.stop_reason == "end_turn":
            return run.result(r, "end_turn")
        if r.stop_reason != "tool_use":
            raise RuntimeError(f"unexpected stop_reason {r.stop_reason!r}")
        if run.calls >= SAFETY_GUARD:
            raise RuntimeError("safety guard hit: investigation did not converge; page a human")
        run.run_tools(r)


# --------------------------------------------------------------------------------------

def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Alert", ALERT)

    variants = [
        ("NEGATIVE 1: stop when the text says 'root cause' / 'complete'", naive_phrase_match),
        ("NEGATIVE 2: fixed 3-round cap is the stop condition", naive_round_cap),
        ("NEGATIVE 3: any text in the response means done", naive_text_is_done),
        ("POSITIVE: continue on tool_use, stop on end_turn", improved),
    ]
    results = []
    for title, fn in variants:
        banner(title)
        res = fn(api)
        show("Report handed to the on-call engineer", res["report"] or "(empty)")
        results.append((title.split(":")[0], res))

    banner("COMPARISON (computed from the runs above)", "-")
    print("\nA finished report has the sections the system prompt asks for (root cause, evidence,")
    print("mitigation, owner). 'unrun tool calls' are lookups Claude asked for that never happened.\n")
    print(f"{'variant':<12}{'stopped by':<34}{'final stop_reason':<19}{'rounds':<8}{'tools':<7}"
          f"{'unrun tool calls':<18}{'finished report':<17}tokens in/out")
    for name, r in results:
        print(f"{name:<12}{r['stopped_by']:<34}{r['final_stop_reason']!r:<19}{r['calls']:<8}{len(r['tools']):<7}"
              f"{len(r['unrun_tools']):<18}{'yes' if is_finished_report(r['report']) else 'NO':<17}"
              f"{r['tokens'][0]}/{r['tokens'][1]}")

if __name__ == "__main__":
    main()
