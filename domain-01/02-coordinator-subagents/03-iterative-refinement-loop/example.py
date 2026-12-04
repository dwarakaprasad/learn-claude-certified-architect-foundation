"""D1 › 1.2 › S3: The coordinator checks the synthesis for gaps and re-delegates until coverage is sufficient.

Skill in: "Implementing iterative refinement loops where the coordinator evaluates synthesis output for
gaps, re-delegates to search and analysis subagents with targeted queries, and re-invokes synthesis
until coverage is sufficient"

Scenario: a city-resilience consultancy asks the research system "How are coastal cities adapting
to sea-level rise?". The research index (18 documents) covers six aspects: engineered defences,
nature-based defences, finance and insurance, managed retreat, equity and governance, and early
warning and data. Documents on each aspect use their own vocabulary ("municipal bonds", "buyouts",
"mangroves"), so a search for the question's own words mostly returns the engineering documents.

  naive()    one pass: the search subagent researches the question, the synthesis subagent writes
             the report, and the coordinator returns it.
  improved() the same first pass, then a loop: the coordinator assesses the synthesis for gaps
             (forced tool call), sends search subagents a targeted query for each gap, re-invokes
             synthesis with everything found, and repeats until it judges coverage sufficient.

Run from the repository root:
    .venv/bin/python domain-01/02-coordinator-subagents/03-iterative-refinement-loop/example.py
"""

import json
import math
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show, text_of  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: research index, 3 documents per aspect (fictional cities' programmes are illustrative).
# --------------------------------------------------------------------------------------

ASPECTS = {
    "E": "engineered defences", "N": "nature-based defences", "F": "finance and insurance",
    "M": "managed retreat", "Q": "equity and governance", "W": "early warning and data",
}

CORPUS = [
    ("E01", "Sea walls and storm surge barriers protect coastal cities",
     "Coastal cities facing sea-level rise are building sea walls, levees and movable storm surge barriers; "
     "large barrier systems cost several billion dollars and need decades to build."),
    ("E02", "Raising streets and pumping stations against sea-level rise",
     "Low-lying coastal cities adapt by raising roads, installing tidal check valves and expanding pumping "
     "stations to drain sunny-day flooding caused by sea-level rise."),
    ("E03", "Designing flood defences for sea-level rise uncertainty",
     "Engineers now design coastal flood defences with adaptive pathways so sea walls can be raised later "
     "as sea-level rise projections change."),
    ("N01", "Restoring mangroves and salt marshes",
     "Mangrove and salt marsh restoration reduces wave energy by up to 60% and can keep pace with moderate "
     "rates of rising water while providing habitat."),
    ("N02", "Living shorelines versus bulkheads",
     "Living shorelines built from oyster reefs and native vegetation cost less to maintain than bulkheads "
     "and recover after storms."),
    ("N03", "Wetland buffers and sponge parks",
     "Sponge parks and restored wetlands absorb storm water and tidal flooding, combining green space with "
     "flood storage in dense neighbourhoods."),
    ("F01", "Municipal resilience bonds fund flood projects",
     "Municipalities issue green and resilience bonds to finance drainage and shoreline projects; rating "
     "agencies now weigh climate exposure in municipal credit ratings."),
    ("F02", "Insurance premiums and the protection gap",
     "Rising flood insurance premiums and insurer withdrawals leave many homeowners uninsured, widening the "
     "protection gap and threatening mortgage markets in exposed neighbourhoods."),
    ("F03", "Parametric insurance for city governments",
     "Some municipalities buy parametric insurance that pays out automatically when a storm surge passes "
     "a set height, giving fast cash for recovery."),
    ("M01", "Voluntary home buyout programmes",
     "Voluntary buyout programmes purchase repeatedly flooded homes, demolish them and return the land to "
     "open space; uptake depends on fair offers and community ties."),
    ("M02", "Planned relocation of neighbourhoods",
     "Planned relocation moves whole neighbourhoods inland; early projects show residents need housing, "
     "jobs and services at the destination, not just compensation."),
    ("M03", "Rolling easements and land-use limits",
     "Rolling easements and zoning limits stop new building in areas expected to flood, letting shorelines "
     "migrate inland over time."),
    ("Q01", "Who benefits from adaptation spending",
     "Benefit-cost rules favour protecting high-value property, so low-income neighbourhoods can receive "
     "less investment; several agencies now add equity weighting."),
    ("Q02", "Regional governance across municipal borders",
     "Water does not stop at municipal borders; regional authorities that pool funding and plan across "
     "jurisdictions deliver projects faster than single towns."),
    ("Q03", "Community participation in adaptation planning",
     "Adaptation plans co-designed with residents gain more trust and uptake, especially in communities "
     "displaced before."),
    ("W01", "Tide gauges and flood early warning systems",
     "Networks of tide gauges and street sensors feed early warning systems that text residents hours "
     "before high-tide flooding."),
    ("W02", "Digital twins for flood planning",
     "Digital twins simulate storm surge and rainfall scenarios at street level, letting planners test "
     "defences before building them."),
    ("W03", "Updating flood maps with new projections",
     "Many official flood maps still use historical data; updating them with current projections changes "
     "which properties need insurance and where building is allowed."),
]
DOCS = {d[0]: {"id": d[0], "title": d[1], "text": d[2]} for d in CORPUS}


def _words(text: str) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2}


DOC_WORDS = {d: _words(DOCS[d]["title"] + " " + DOCS[d]["text"]) for d in DOCS}
IDF = {w: math.log(len(DOCS) / sum(w in ws for ws in DOC_WORDS.values()))
       for w in set().union(*DOC_WORDS.values())}


def search_index(query: str) -> list:
    """Keyword search ranked by IDF (rare words count more): top 3 documents matching 2+ query terms."""
    terms = _words(query)
    scored = []
    for doc_id, words in DOC_WORDS.items():
        matched = terms & words
        if len(matched) >= 2:
            scored.append((sum(IDF[w] for w in matched), DOCS[doc_id]))
    scored.sort(key=lambda s: -s[0])
    return [d for _, d in scored[:3]]


# --------------------------------------------------------------------------------------
# Plumbing
# --------------------------------------------------------------------------------------

def call(api, stats, label, **kwargs):
    r = api.messages.create(model=MODEL, **kwargs)
    stats["calls"] += 1
    stats["input"] += r.usage.input_tokens
    stats["output"] += r.usage.output_tokens
    if r.stop_reason == "max_tokens":
        print(f"    [{label}] WARNING: stop_reason=max_tokens")
    return r


# --------------------------------------------------------------------------------------
# Subagents (identical in both versions)
# --------------------------------------------------------------------------------------

SEARCH_BUDGET = 3
SEARCHER_SYSTEM = ("You are the search subagent of a research system. Use search_index to find documents for "
                   f"your task (budget: {SEARCH_BUDGET} searches), then call submit_findings with the relevant "
                   "document ids. Do not answer from memory.")
SEARCH_TOOLS = [
    {"name": "search_index",
     "description": "Keyword search over the research index; returns up to 3 documents. Every document is "
                    "about coastal sea-level rise, so words like 'coastal', 'sea-level', 'rise', 'cities' "
                    "and 'adaptation' match almost everything: search with the specific terms of what you "
                    "need.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "submit_findings", "description": "Finish: list the relevant document ids.",
     "input_schema": {"type": "object", "properties": {
         "doc_ids": {"type": "array", "items": {"type": "string"}}}, "required": ["doc_ids"]}},
]


def search_agent(api, stats, task: str) -> list:
    messages = [{"role": "user", "content": task}]
    searches = 0
    for _ in range(6):  # runaway guard only
        choice = {"type": "tool", "name": "submit_findings"} if searches >= SEARCH_BUDGET else {"type": "auto"}
        r = call(api, stats, "search", max_tokens=1000, system=SEARCHER_SYSTEM, tools=SEARCH_TOOLS,
                 tool_choice=choice, messages=messages)
        results = []
        for block in r.content:
            if block.type != "tool_use":
                continue
            if block.name == "submit_findings":
                return [d for d in block.input.get("doc_ids", []) if d in DOCS]
            searches += 1
            hits = search_index(block.input["query"])
            print(f"      search {block.input['query'][:60]!r:<63} -> {[d['id'] for d in hits]}")
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(hits)})
        if r.stop_reason != "tool_use":
            break
        messages += [{"role": "assistant", "content": r.content}, {"role": "user", "content": results}]
    return []


def synthesis_agent(api, stats, question: str, doc_ids) -> str:
    sources = "\n".join(f"[{d}] {DOCS[d]['title']}: {DOCS[d]['text']}" for d in sorted(doc_ids))
    r = call(api, stats, "synthesis", max_tokens=3500,
             system="You are the synthesis subagent of a research system. Write a well-organised research "
                    "summary that answers the question from the sources given. Cite every claim with [id].",
             messages=[{"role": "user", "content": f"Question: {question}\n\nSources:\n{sources}"}])
    return text_of(r)


QUESTION = "How are coastal cities adapting to sea-level rise? Prepare a research summary for a city client."


# --------------------------------------------------------------------------------------
# NEGATIVE SIDE: one pass, then return whatever synthesis produced.
# --------------------------------------------------------------------------------------

def naive(api) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0, "rounds": 1}
    print("  round 1: search")
    found = set(search_agent(api, stats, f"Research task: {QUESTION}"))
    report = synthesis_agent(api, stats, QUESTION, found)
    return {"report": report, "found": found, "stats": stats}


# --------------------------------------------------------------------------------------
# POSITIVE SIDE: evaluate the synthesis for gaps, re-delegate targeted searches, re-synthesise.
# --------------------------------------------------------------------------------------

ASSESS_TOOL = {
    "name": "assess_coverage",
    "description": "Assess whether the research summary covers what a complete answer to the question needs.",
    "input_schema": {"type": "object", "properties": {
        "covered": {"type": "array", "items": {"type": "string"},
                    "description": "Aspects of the question the summary already covers well."},
        "gaps": {"type": "array", "maxItems": 3, "items": {"type": "object", "properties": {
            "aspect": {"type": "string"},
            "targeted_query": {"type": "string",
                               "description": "A search task, in the vocabulary that sources on this "
                                              "aspect would use."}},
            "required": ["aspect", "targeted_query"]}},
        "sufficient": {"type": "boolean"}},
        "required": ["covered", "gaps", "sufficient"]},
}

COORDINATOR_SYSTEM = ("You are the coordinator of a research system. Judge a research summary against what a "
                      "city client needs to know to answer the question fully: the range of adaptation "
                      "options and how they are paid for, governed and decided. Name the missing or thin "
                      "aspects and a targeted search for each. Mark sufficient only when no important aspect "
                      "is missing.")
MAX_ROUNDS = 4  # guard only: stopping is decided by the coordinator's judgement or a round adding nothing


def improved(api) -> dict:
    stats = {"calls": 0, "input": 0, "output": 0, "rounds": 1}
    print("  round 1: search")
    found = set(search_agent(api, stats, f"Research task: {QUESTION}"))
    report = synthesis_agent(api, stats, QUESTION, found)

    while stats["rounds"] < MAX_ROUNDS:
        r = call(api, stats, "assess", max_tokens=1000, system=COORDINATOR_SYSTEM, tools=[ASSESS_TOOL],
                 tool_choice={"type": "tool", "name": "assess_coverage"},
                 messages=[{"role": "user", "content": f"Question: {QUESTION}\n\nSummary:\n{report}"}])
        verdict = next(b.input for b in r.content if b.type == "tool_use")
        gaps = verdict.get("gaps", [])[:3]
        print(f"  coordinator: sufficient={verdict.get('sufficient')} gaps={[g['aspect'] for g in gaps]}")
        if verdict.get("sufficient") or not gaps:
            stats["stop"] = "coordinator judged coverage sufficient"
            break
        stats["rounds"] += 1
        print(f"  round {stats['rounds']}: targeted searches")
        with ThreadPoolExecutor(max_workers=len(gaps)) as pool:
            batches = pool.map(lambda g: search_agent(
                api, stats, f"Research task: {g['targeted_query']}\n(Part of the question: {QUESTION})"), gaps)
        new = set().union(*batches) - found
        print(f"  new sources this round: {sorted(new) or 'none'}")
        if not new:
            # The index has nothing more on the remaining gaps: stop instead of looping to the guard.
            stats["stop"] = "no new sources"
            break
        found |= new
        report = synthesis_agent(api, stats, QUESTION, found)
    return {"report": report, "found": found, "stats": stats}


# --------------------------------------------------------------------------------------

def coverage(report: str) -> dict:
    cited = set(re.findall(r"\b([ENFMQW]0[1-3])\b", report))
    return {name: sorted(d for d in cited if d[0] == prefix) for prefix, name in ASPECTS.items()}


def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Question", QUESTION)

    banner("NEGATIVE SIDE: one pass (search -> synthesis)")
    t = time.time(); bad = naive(api); bad["secs"] = time.time() - t
    show("Naive report (first 900 chars)", bad["report"][:900])

    banner("POSITIVE SIDE: coordinator evaluates gaps and re-delegates")
    t = time.time(); good = improved(api); good["secs"] = time.time() - t
    show("Improved report (first 900 chars)", good["report"][:900])

    banner("COMPARISON (computed from the runs above)", "-")
    cb, cg = coverage(bad["report"]), coverage(good["report"])
    print(f"\n{'aspect (docs cited in final report)':<38}{'naive':<20}{'improved':<20}")
    for name in ASPECTS.values():
        print(f"{name:<38}{', '.join(cb[name]) or '-- MISSING':<20}{', '.join(cg[name]) or '-- MISSING':<20}")
    for label, r, c in (("naive", bad, cb), ("improved", good, cg)):
        s = r["stats"]
        print(f"\n{label}: aspects covered {sum(1 for v in c.values() if v)}/6, rounds {s['rounds']}, "
              f"stop: {s.get('stop', 'single pass' if label == 'naive' else 'round guard')}, "
              f"Claude calls {s['calls']}, tokens in/out {s['input']}/{s['output']}, {r['secs']:.1f}s")


if __name__ == "__main__":
    main()
