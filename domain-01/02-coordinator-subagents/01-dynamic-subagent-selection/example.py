"""D1 › 1.2 › S1: The coordinator chooses which subagents to invoke for each query.

Skill in: "Designing coordinator agents that analyze query requirements and dynamically select which
subagents to invoke rather than always routing through the full pipeline"

Scenario: the research desk of a healthcare market-intelligence firm (Northwind Insight, fictional).
Analysts send the multi-agent research system two kinds of requests: quick facts ("Who acquired
Lumora Health?") and broad briefs ("How is consolidation reshaping remote patient monitoring?").
The system has four subagents: search, analysis, synthesis and report.

  naive()    the coordinator sends every query through the full pipeline:
             search -> analysis -> synthesis -> report.
  improved() the coordinator first analyses the query (one routing call with a forced tool) and
             invokes only the subagents it needs. The subagents themselves are unchanged.

Run from the repository root:
    .venv/bin/python domain-01/02-coordinator-subagents/01-dynamic-subagent-selection/example.py
"""

import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: a small document corpus standing in for the firm's research index.
# --------------------------------------------------------------------------------------

CORPUS = [
    {"id": "D01", "title": "Castellan Medical completes acquisition of Lumora Health",
     "text": "Castellan Medical closed its USD 1.2B acquisition of Lumora Health on 2026-02-17. Lumora's "
             "cardiac remote monitoring patches will be sold through Castellan's hospital channel."},
    {"id": "D02", "title": "Remote patient monitoring market sizing 2026",
     "text": "The US remote patient monitoring (RPM) market reached an estimated USD 9.8B in 2025, growing "
             "about 18% a year. Cardiac and diabetes monitoring are the largest segments."},
    {"id": "D03", "title": "Vireo Systems buys PulseLink to add diabetes monitoring",
     "text": "Vireo Systems acquired PulseLink for USD 410M in 2026-05. PulseLink's continuous glucose "
             "data platform serves 140 US health systems."},
    {"id": "D04", "title": "Reimbursement changes drive RPM consolidation",
     "text": "New 2026 reimbursement codes pay for RPM only above 16 days of readings a month. Smaller "
             "vendors with low patient adherence lose revenue, pushing them toward acquisition."},
    {"id": "D05", "title": "Antitrust scrutiny of medical device roll-ups",
     "text": "Regulators opened an inquiry in 2026-08 into serial acquisitions in connected cardiac devices, "
             "citing Castellan Medical's three deals in 18 months."},
    {"id": "D06", "title": "Hospital buyers prefer single-vendor monitoring platforms",
     "text": "A 2026 survey of 220 hospital CIOs found 64% plan to consolidate to one RPM vendor by 2028 to "
             "cut integration and security-review costs."},
    {"id": "D07", "title": "Integration risk: data migration after RPM mergers",
     "text": "Post-merger platform migrations caused monitoring gaps at two health systems in 2026, "
             "raising patient-safety and liability concerns for acquirers."},
    {"id": "D08", "title": "Lumora Health founder interview",
     "text": "Lumora Health was founded in 2019 by Dr. Ana Ferreira. It reached 40,000 monitored patients "
             "before its sale."},
]


def search_corpus(query: str) -> dict:
    """Keyword search: rank documents by how many query terms they contain."""
    terms = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2}
    scored = []
    for doc in CORPUS:
        words = set(re.findall(r"[a-z0-9]+", (doc["title"] + " " + doc["text"]).lower()))
        score = len(terms & words)
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda s: -s[0])
    return {"query": query, "results": [d for _, d in scored[:3]]}


# --------------------------------------------------------------------------------------
# Plumbing: one wrapper that counts every Claude call for the comparison.
# --------------------------------------------------------------------------------------

def call(api, stats, label, **kwargs):
    response = api.messages.create(model=MODEL, **kwargs)
    stats["calls"] += 1
    stats["input"] += response.usage.input_tokens
    stats["output"] += response.usage.output_tokens
    print(f"    [{label}] stop_reason={response.stop_reason} "
          f"tokens in/out {response.usage.input_tokens}/{response.usage.output_tokens}")
    return response


# --------------------------------------------------------------------------------------
# The four subagents. Each starts with a fresh context and receives only what it is given.
# --------------------------------------------------------------------------------------

SEARCH_TOOLS = [
    {"name": "search_corpus",
     "description": "Keyword search over the firm's research index. Returns up to 3 documents "
                    "(id, title, text). Use specific terms; run more searches for different angles.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}},
                      "required": ["query"]}},
    {"name": "submit_findings",
     "description": "Finish the search task: list the relevant document ids and a short factual "
                    "summary of what they say, with [Dxx] citations.",
     "input_schema": {"type": "object", "properties": {
         "doc_ids": {"type": "array", "items": {"type": "string"}},
         "summary": {"type": "string"}},
         "required": ["doc_ids", "summary"]}},
]


def search_agent(api, stats, task: str) -> dict:
    """Agentic loop: searches until it calls submit_findings."""
    messages = [{"role": "user", "content": f"Research task: {task}"}]
    system = ("You are the search subagent of a market-intelligence research system. Find the documents "
              "that answer the task using search_corpus, then call submit_findings. Do not answer from "
              "memory.")
    for _ in range(8):  # runaway guard only
        response = call(api, stats, "search", max_tokens=1200, system=system, tools=SEARCH_TOOLS,
                        messages=messages)
        if response.stop_reason != "tool_use":
            return {"doc_ids": [], "summary": text_of(response)}
        results = []
        for block in response.content:
            if block.type == "tool_use" and block.name == "submit_findings":
                return block.input
            if block.type == "tool_use":
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(search_corpus(**block.input))})
        messages += [{"role": "assistant", "content": response.content},
                     {"role": "user", "content": results}]
    return {"doc_ids": [], "summary": "(search guard hit)"}


def docs_text(doc_ids) -> str:
    return "\n".join(f"[{d['id']}] {d['title']}: {d['text']}" for d in CORPUS if d["id"] in doc_ids)


def analysis_agent(api, stats, task, findings) -> str:
    prompt = (f"Task: {task}\n\nSearch summary:\n{findings['summary']}\n\nSource documents:\n"
              f"{docs_text(findings['doc_ids'])}\n\nAnalyse these sources: key facts, figures, "
              "drivers and risks relevant to the task. Cite [Dxx].")
    r = call(api, stats, "analysis", max_tokens=1500,
             system="You are the document analysis subagent of a research system.",
             messages=[{"role": "user", "content": prompt}])
    return text_of(r)


def synthesis_agent(api, stats, task, analysis) -> str:
    prompt = (f"Task: {task}\n\nAnalysis notes:\n{analysis}\n\nSynthesise these notes into a coherent "
              "answer to the task. Keep [Dxx] citations.")
    r = call(api, stats, "synthesis", max_tokens=1500,
             system="You are the synthesis subagent of a research system.",
             messages=[{"role": "user", "content": prompt}])
    return text_of(r)


def report_agent(api, stats, task, synthesis) -> str:
    prompt = (f"Task: {task}\n\nSynthesis:\n{synthesis}\n\nWrite the deliverable for the analyst: a "
              "short, well-structured report with headings where useful. Keep [Dxx] citations.")
    r = call(api, stats, "report", max_tokens=1800,
             system="You are the report-writing subagent of a research system.",
             messages=[{"role": "user", "content": prompt}])
    return text_of(r)


# --------------------------------------------------------------------------------------
# NEGATIVE SIDE: every query runs the full pipeline.
# --------------------------------------------------------------------------------------

def naive(api, query: str) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0, "stages": []}
    start = time.time()
    findings = search_agent(api, stats, query); stats["stages"].append("search")
    analysis = analysis_agent(api, stats, query, findings); stats["stages"].append("analysis")
    synthesis = synthesis_agent(api, stats, query, analysis); stats["stages"].append("synthesis")
    answer = report_agent(api, stats, query, synthesis); stats["stages"].append("report")
    stats["seconds"] = time.time() - start
    return {"answer": answer, "stats": stats}


# --------------------------------------------------------------------------------------
# POSITIVE SIDE: the coordinator analyses the query, then invokes only what it needs.
# --------------------------------------------------------------------------------------

ROUTE_TOOL = {
    "name": "plan_route",
    "description": "Decide which subagents this query needs.",
    "input_schema": {"type": "object", "properties": {
        "complexity": {"type": "string", "enum": ["simple_fact", "focused_question", "broad_brief"]},
        "subagents": {"type": "array", "items": {"type": "string",
                                                 "enum": ["search", "analysis", "synthesis", "report"]},
                      "description": "Subagents to run, in pipeline order. search is always needed."},
        "reason": {"type": "string"}},
        "required": ["complexity", "subagents", "reason"]},
}

COORDINATOR_SYSTEM = """You are the coordinator of a market-intelligence research system with four subagents:
- search: finds source documents and summarises what they say (with citations)
- analysis: extracts facts, figures, drivers and risks across several sources
- synthesis: combines analysis into one coherent argument
- report: formats a structured analyst report
Analyse the query and choose the smallest set of subagents that fully answers it. A single fact
lookup needs only search. Questions that weigh several sources need analysis and synthesis. A
brief that asks for a deliverable needs the full pipeline."""


def improved(api, query: str) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0, "stages": []}
    start = time.time()
    r = call(api, stats, "coordinator route", max_tokens=300, system=COORDINATOR_SYSTEM,
             tools=[ROUTE_TOOL], tool_choice={"type": "tool", "name": "plan_route"},
             messages=[{"role": "user", "content": query}])
    route = next(b.input for b in r.content if b.type == "tool_use")
    print(f"    route: {route['complexity']} -> {route['subagents']} ({route['reason']})")
    selected = route["subagents"]

    findings = search_agent(api, stats, query); stats["stages"].append("search")
    answer = findings["summary"]
    if "analysis" in selected:
        answer = analysis_agent(api, stats, query, findings); stats["stages"].append("analysis")
    if "synthesis" in selected:
        answer = synthesis_agent(api, stats, query, answer); stats["stages"].append("synthesis")
    if "report" in selected:
        answer = report_agent(api, stats, query, answer); stats["stages"].append("report")
    stats["seconds"] = time.time() - start
    stats["route"] = route["complexity"]
    return {"answer": answer, "stats": stats}


# --------------------------------------------------------------------------------------

QUERIES = {
    "quick fact": "Who acquired Lumora Health, and when did the deal close?",
    "broad brief": ("Brief for the investment committee: how is consolidation reshaping the US remote "
                    "patient monitoring market in 2026? Cover the key deals, what is driving them, and "
                    "the main risks for acquirers."),
}


def main():
    api = client()
    print(f"Model: {MODEL}")
    results = {}
    for mode, fn in (("naive", naive), ("improved", improved)):
        banner(f"{'NEGATIVE SIDE: full pipeline for every query' if mode == 'naive' else 'POSITIVE SIDE: coordinator selects subagents per query'}")
        for name, query in QUERIES.items():
            print(f"\n  -- {name}: {query[:70]}...")
            results[(mode, name)] = fn(api, query)
        show(f"{mode} answer to the quick fact", results[(mode, "quick fact")]["answer"])

    banner("COMPARISON (computed from the runs above)", "-")
    print(f"\n{'mode':<10}{'query':<13}{'stages run':<40}{'calls':>6}{'tokens in/out':>16}{'secs':>7}")
    for (mode, name), r in results.items():
        s = r["stats"]
        print(f"{mode:<10}{name:<13}{' > '.join(s['stages']):<40}{s['calls']:>6}"
              f"{s['input']:>9}/{s['output']:<6}{s['seconds']:>7.1f}")
    for mode in ("naive", "improved"):
        a = results[(mode, "quick fact")]["answer"].lower()
        ok = "castellan" in a and ("2026-02-17" in a or "february 17" in a or "17 february" in a)
        print(f"\n{mode}: quick-fact answer names Castellan and the close date: {'yes' if ok else 'NO'}"
              f"  ({len(a)} characters)")


if __name__ == "__main__":
    main()
