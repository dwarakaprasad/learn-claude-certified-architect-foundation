"""D1 › 1.2 › S4: All subagent communication is routed through the coordinator.

Skill in: "Routing all subagent communication through the coordinator for observability, consistent
error handling, and controlled information flow"

Scenario: an acquirer's corporate-development team asks the research system for a due-diligence
brief on Halvorsen Robotics (fictional), a warehouse-robotics maker. Due diligence must cover the
company registry, financial filings, the news archive and court records. The court-records source
times out on every request. That failure matters: the news archive mentions a supplier threatening
to sue.

  naive()    to save round-trips, the analysis subagent gets an ask_search_agent tool and calls the
             search subagent directly. The coordinator only invokes analysis, then report.
  improved() hub-and-spoke: the coordinator invokes the search subagent itself, logs every hop,
             applies one error policy (retry a timed-out source once, then record it as a coverage
             gap), and passes findings and gaps on explicitly to analysis and report.
             The subagents' prompts and the search subagent's tools are unchanged.

Run from the repository root:
    .venv/bin/python domain-01/02-coordinator-subagents/04-coordinator-routed-communication/example.py
"""

import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: the four due-diligence sources. court_records always times out.
# --------------------------------------------------------------------------------------

SOURCES = {
    "company_registry": {
        "company": "Halvorsen Robotics, Inc.", "incorporated": "2016-04-11, Delaware",
        "headquarters": "Pittsburgh, PA", "ceo": "Maren Halvorsen", "status": "active, good standing"},
    "financial_filings": {
        "fy2025_revenue_usd_m": 84.2, "fy2024_revenue_usd_m": 61.0, "gross_margin": "38%",
        "net_loss_usd_m": -9.7, "debt_usd_m": 22.5,
        "top_customer_share": "41% of revenue from one 3PL logistics customer"},
    "news_archive": [
        {"date": "2025-09-14", "headline": "Halvorsen recalls 1,200 PickArm units over gripper fault"},
        {"date": "2026-03-02", "headline": "Former actuator supplier Brandt Motion says it will sue Halvorsen "
                                           "over USD 6M in unpaid invoices"},
        {"date": "2026-06-20", "headline": "Halvorsen signs three-year deal with Nordline 3PL"},
    ],
}


class SourceTimeout(Exception):
    pass


def fetch_source(source: str, company: str) -> dict:
    if source == "court_records":
        time.sleep(0.5)
        raise SourceTimeout("court_records: upstream registry did not respond within 30s")
    if source not in SOURCES:
        return {"error": f"unknown source {source!r}"}
    return {"source": source, "company": company, "data": SOURCES[source]}


# --------------------------------------------------------------------------------------
# Plumbing: every subagent invocation is counted here, whoever triggers it. That is the ground
# truth we compare the coordinator's own log against.
# --------------------------------------------------------------------------------------

ACTUAL_INVOCATIONS = []


def call(api, stats, **kwargs):
    r = api.messages.create(model=MODEL, **kwargs)
    stats["calls"] += 1
    stats["input"] += r.usage.input_tokens
    stats["output"] += r.usage.output_tokens
    return r


# --------------------------------------------------------------------------------------
# Subagents
# --------------------------------------------------------------------------------------

SEARCH_SYSTEM = ("You are the search subagent of a due-diligence research system. Fetch the sources your "
                 "task names with fetch_source, then call submit_findings. Report what each source said "
                 "and list any source that failed, with the error.")
SEARCH_TOOLS = [
    {"name": "fetch_source",
     "description": "Fetch one due-diligence source for a company. Sources: company_registry, "
                    "financial_filings, news_archive, court_records.",
     "input_schema": {"type": "object", "properties": {
         "source": {"type": "string"}, "company": {"type": "string"}}, "required": ["source", "company"]}},
    {"name": "submit_findings",
     "description": "Finish: return findings per source and the sources that failed.",
     "input_schema": {"type": "object", "properties": {
         "findings": {"type": "string"},
         "failed_sources": {"type": "array", "items": {"type": "object", "properties": {
             "source": {"type": "string"}, "error": {"type": "string"}}, "required": ["source", "error"]}}},
         "required": ["findings", "failed_sources"]}},
]


def search_agent(api, stats, task: str, caller: str) -> dict:
    ACTUAL_INVOCATIONS.append(f"search (called by {caller})")
    messages = [{"role": "user", "content": task}]
    for _ in range(8):  # runaway guard only
        r = call(api, stats, max_tokens=1500, system=SEARCH_SYSTEM, tools=SEARCH_TOOLS, messages=messages)
        results = []
        for block in r.content:
            if block.type != "tool_use":
                continue
            if block.name == "submit_findings":
                return {"findings": block.input.get("findings", ""),
                        "failed_sources": block.input.get("failed_sources", [])}
            try:
                out, is_error = fetch_source(**block.input), False
            except SourceTimeout as e:
                out, is_error = {"error_type": "timeout", "message": str(e), "retryable": True}, True
            print(f"      fetch_source({block.input.get('source')}) -> {'ERROR timeout' if is_error else 'ok'}")
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(out),
                            "is_error": is_error})
        if r.stop_reason != "tool_use":
            return {"findings": text_of(r), "failed_sources": []}
        messages += [{"role": "assistant", "content": r.content}, {"role": "user", "content": results}]
    return {"findings": "(search guard hit)", "failed_sources": []}


ANALYSIS_SYSTEM = ("You are the analysis subagent of a due-diligence research system. Assess the target "
                   "company's legal standing, financial health, legal/litigation exposure and operational "
                   "risks from the research you have. Be specific and factual.")
REPORT_SYSTEM = ("You are the report subagent of a due-diligence research system. Write the due-diligence "
                 "brief for the acquirer's corporate-development team: summary, key findings, risks, and a "
                 "recommendation on next steps. Use only the material you are given.")

TASK = ("Due-diligence brief on Halvorsen Robotics for a potential acquisition. Required checks: company "
        "registry, financial filings, news archive and court records (pending litigation).")


def analysis_agent(api, stats, prompt: str, tools=None, tool_handler=None) -> str:
    ACTUAL_INVOCATIONS.append("analysis (called by coordinator)")
    messages = [{"role": "user", "content": prompt}]
    for _ in range(6):  # runaway guard only
        kwargs = {"tools": tools} if tools else {}
        r = call(api, stats, max_tokens=2000, system=ANALYSIS_SYSTEM, messages=messages, **kwargs)
        if r.stop_reason != "tool_use":
            return text_of(r)
        results = [{"type": "tool_result", "tool_use_id": b.id, "content": tool_handler(b.input)}
                   for b in r.content if b.type == "tool_use"]
        messages += [{"role": "assistant", "content": r.content}, {"role": "user", "content": results}]
    return "(analysis guard hit)"


def report_agent(api, stats, prompt: str) -> str:
    ACTUAL_INVOCATIONS.append("report (called by coordinator)")
    r = call(api, stats, max_tokens=2500, system=REPORT_SYSTEM, messages=[{"role": "user", "content": prompt}])
    return text_of(r)


# --------------------------------------------------------------------------------------
# NEGATIVE SIDE: analysis calls search directly; the coordinator sees analysis and report only.
# --------------------------------------------------------------------------------------

ASK_SEARCH_TOOL = {
    "name": "ask_search_agent",
    "description": "Ask the search subagent to fetch due-diligence sources. Describe which sources and "
                   "company you need; it returns its findings.",
    "input_schema": {"type": "object", "properties": {"request": {"type": "string"}}, "required": ["request"]},
}


def naive(api) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0}
    coordinator_log = []

    def direct_search(tool_input):  # peer-to-peer hop the coordinator never sees
        result = search_agent(api, stats, tool_input["request"], caller="analysis")
        return json.dumps(result)

    print("  coordinator -> analysis")
    coordinator_log.append("invoke analysis")
    analysis = analysis_agent(api, stats, f"Task: {TASK}\nUse the search agent to gather the sources.",
                              tools=[ASK_SEARCH_TOOL], tool_handler=direct_search)
    coordinator_log.append("analysis returned")
    print("  coordinator -> report")
    coordinator_log.append("invoke report")
    report = report_agent(api, stats, f"Task: {TASK}\n\nAnalysis:\n{analysis}")
    coordinator_log.append("report returned")
    # The coordinator saw no failure, so its structured delivery status says the brief is complete.
    status = "COMPLETE"
    return {"report": report, "status": status, "coordinator_log": coordinator_log, "known_failures": [],
            "stats": stats}


# --------------------------------------------------------------------------------------
# POSITIVE SIDE: hub-and-spoke. Every hop goes through the coordinator, which logs it and applies
# one error policy.
# --------------------------------------------------------------------------------------

def improved(api) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0}
    coordinator_log, coverage_gaps = [], []

    print("  coordinator -> search")
    coordinator_log.append("invoke search: all four required sources")
    found = search_agent(api, stats, f"Fetch these sources for Halvorsen Robotics: company_registry, "
                                     f"financial_filings, news_archive, court_records.", caller="coordinator")
    coordinator_log.append(f"search returned; failed sources: {[f['source'] for f in found['failed_sources']]}")

    # One error policy, applied by the coordinator: retry each failed source once, then record a gap.
    for failure in found["failed_sources"]:
        print(f"  coordinator -> search (retry {failure['source']})")
        coordinator_log.append(f"retry {failure['source']} once")
        retry = search_agent(api, stats, f"Fetch the {failure['source']} source for Halvorsen Robotics.",
                             caller="coordinator")
        if any(f["source"] == failure["source"] for f in retry["failed_sources"]):
            coverage_gaps.append(f"{failure['source']}: not checked ({failure['error']}; retry also failed)")
            coordinator_log.append(f"{failure['source']} still failing -> recorded as coverage gap")
        else:
            found["findings"] += "\n" + retry["findings"]
            coordinator_log.append(f"{failure['source']} recovered on retry")

    gaps_text = "\n".join(f"- {g}" for g in coverage_gaps) or "- none"
    print("  coordinator -> analysis")
    coordinator_log.append("invoke analysis with findings + coverage gaps")
    analysis = analysis_agent(api, stats, f"Task: {TASK}\n\nResearch findings:\n{found['findings']}\n\n"
                                          f"Coverage gaps (required checks that could not be completed):\n"
                                          f"{gaps_text}")
    print("  coordinator -> report")
    coordinator_log.append("invoke report with analysis + coverage gaps")
    report = report_agent(api, stats, f"Task: {TASK}\n\nAnalysis:\n{analysis}\n\nCoverage gaps (required checks "
                                      f"that could not be completed; state them in the brief):\n{gaps_text}")
    coordinator_log.append("report returned")
    # Structured delivery status for downstream systems (e.g. the deal workflow), set from what the
    # coordinator actually observed, not from the report's prose.
    status = "INCOMPLETE: " + "; ".join(coverage_gaps) if coverage_gaps else "COMPLETE"
    return {"report": report, "status": status, "coordinator_log": coordinator_log,
            "known_failures": coverage_gaps, "stats": stats}


# --------------------------------------------------------------------------------------

def litigation_sentences(text: str) -> list:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [s.strip() for s in sentences if re.search(r"court|litigation|lawsuit|sue", s, re.I)]


def discloses_gap(text: str) -> bool:
    return any(re.search(r"not (been )?(checked|verified|completed|available|confirmed|reviewed)|unavailable|"
                         r"could not|couldn't|timed? ?out|incomplete|unverified|outstanding|pending check", s, re.I)
               for s in litigation_sentences(text))


def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Task", TASK)
    runs = {}
    for label, fn, title in (("naive", naive, "NEGATIVE SIDE: analysis calls search directly"),
                             ("improved", improved, "POSITIVE SIDE: every hop goes through the coordinator")):
        banner(title)
        ACTUAL_INVOCATIONS.clear()
        t = time.time()
        runs[label] = fn(api)
        runs[label]["secs"] = time.time() - t
        runs[label]["actual"] = list(ACTUAL_INVOCATIONS)
        show("Coordinator's log", runs[label]["coordinator_log"])
        show("Coordinator's delivery status", runs[label]["status"])
        show("Subagent invocations that actually happened", runs[label]["actual"])
        show("What the final brief says about court records / litigation",
             litigation_sentences(runs[label]["report"]) or "(nothing)")

    banner("COMPARISON (computed from the runs above)", "-")
    for label, r in runs.items():
        hidden = sum(1 for a in r["actual"] if "called by analysis" in a)
        print(f"\n{label}:")
        print(f"  subagent invocations (actual)            {len(r['actual'])}")
        print(f"  ...of which invisible to the coordinator {hidden}")
        print(f"  coordinator recorded the court failure   {'yes' if r['known_failures'] else 'NO'}")
        print(f"  coordinator's delivery status            {r['status'][:60]}")
        print(f"  final brief discloses the unchecked courts {'yes' if discloses_gap(r['report']) else 'NO'}")
        print(f"  Claude calls {r['stats']['calls']}, tokens in/out {r['stats']['input']}/{r['stats']['output']}, "
              f"{r['secs']:.1f}s")


if __name__ == "__main__":
    main()
