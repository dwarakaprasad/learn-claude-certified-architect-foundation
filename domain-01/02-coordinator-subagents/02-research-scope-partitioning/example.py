"""D1 › 1.2 › S2: The coordinator partitions research scope so parallel subagents don't duplicate work.

Skill in: "Partitioning research scope across subagents to minimize duplication (e.g., assigning distinct
subtopics or source types to each agent)"

Scenario: a strategy team asks the multi-agent research system to map the EV battery supply chain,
from mine to recycling. The coordinator fans the brief out to three search subagents that run in
parallel over the same research index (24 documents, each tagged with one of six subtopics).

  naive()    the coordinator writes three search assignments in its own words and the searchers
             run them over the whole index.
  improved() the coordinator partitions the index's six subtopics across the three searchers:
             every subtopic goes to exactly one searcher, the partition is checked in code, each
             searcher is told what is out of scope, and its search tool only covers its own subtopics.
             The searchers and the brief are unchanged.

Run from the repository root:
    .venv/bin/python domain-01/02-coordinator-subagents/02-research-scope-partitioning/example.py
"""

import json
import pathlib
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "shared"))
from cca_common import MODEL, banner, client, show  # noqa: E402

# --------------------------------------------------------------------------------------
# Backend: a research index of 24 short documents (fictional companies), 4 per subtopic.
# Many documents share vocabulary ("lithium", "battery", "supply chain", "China"), as real ones do.
# --------------------------------------------------------------------------------------

SUBTOPICS = ["raw_materials", "refining", "cell_manufacturing", "demand_oems", "policy_trade", "recycling"]

CORPUS = [
    # raw_materials
    ("R01", "raw_materials", "Lithium mining output and supply chain bottlenecks",
     "Hard-rock lithium mines in Australia and brine operations in Chile and Argentina supply most battery "
     "lithium. New mines take 7-10 years to permit and build, the main supply chain bottleneck."),
    ("R02", "raw_materials", "Cobalt supply concentration in the DRC",
     "About 70% of mined cobalt for EV batteries comes from the Democratic Republic of Congo, raising "
     "supply chain and artisanal-mining labour risks."),
    ("R03", "raw_materials", "Nickel from Indonesia reshapes battery supply",
     "Indonesian nickel output has tripled since 2020, largely financed by Chinese companies, shifting "
     "the battery supply chain for high-nickel cathodes."),
    ("R04", "raw_materials", "Natural graphite mining for battery anodes",
     "Graphite mines in Mozambique and Madagascar supply anode material, but most is shipped to China "
     "for processing into battery-grade graphite."),
    # refining
    ("P01", "refining", "China dominates lithium refining",
     "China refines roughly 65% of the world's lithium into battery-grade carbonate and hydroxide. "
     "Refining, not mining, is the tightest supply chain chokepoint."),
    ("P02", "refining", "Western lithium hydroxide refineries struggle to ramp",
     "New lithium hydroxide refineries in the US and Germany have faced delays and cost overruns, "
     "keeping battery makers dependent on Chinese refining."),
    ("P03", "refining", "Graphite processing and export controls",
     "China processes over 90% of battery anode graphite. Its 2023 graphite export licensing showed how "
     "processing concentration creates supply chain risk."),
    ("P04", "refining", "Cathode precursor production",
     "Precursor cathode active material (pCAM) plants convert refined nickel, cobalt and manganese "
     "sulphates; over 80% of capacity is in China and South Korea."),
    # cell_manufacturing
    ("C01", "cell_manufacturing", "Gigafactory capacity outlook",
     "Global battery cell capacity is projected to exceed 6 TWh by 2030, with China holding about 75% of "
     "current gigafactory capacity."),
    ("C02", "cell_manufacturing", "LFP versus NMC cell chemistry shift",
     "Lithium iron phosphate (LFP) cells, which avoid nickel and cobalt, rose to over 40% of EV battery "
     "demand, changing which raw materials the supply chain needs."),
    ("C03", "cell_manufacturing", "European gigafactory delays",
     "Several European gigafactory projects were delayed or cancelled in 2024-2025 because of high "
     "energy costs and competition from Chinese cell makers."),
    ("C04", "cell_manufacturing", "Cell manufacturing yield and scrap rates",
     "New gigafactories run 10-30% scrap rates in their first years, a hidden cost that slows "
     "localisation of battery cell production."),
    # demand_oems
    ("O01", "demand_oems", "Automaker battery sourcing strategies",
     "Automakers increasingly sign direct offtake deals with lithium and nickel miners to secure "
     "battery supply rather than relying only on cell makers."),
    ("O02", "demand_oems", "EV demand forecasts and battery shortages",
     "Slower-than-expected EV sales in 2024 eased battery shortages, but forecasts still show demand "
     "outrunning supply of battery materials after 2028."),
    ("O03", "demand_oems", "Automaker joint ventures with cell makers",
     "Joint ventures between automakers and cell makers, such as US gigafactory partnerships, give "
     "OEMs control over battery supply and pricing."),
    ("O04", "demand_oems", "Battery cost share of EV price",
     "The battery pack is 30-40% of an EV's cost, so automakers' margins depend directly on lithium and "
     "cell prices across the supply chain."),
    # policy_trade
    ("G01", "policy_trade", "US Inflation Reduction Act battery sourcing rules",
     "The IRA EV tax credit requires battery components and critical minerals to be sourced from the US "
     "or free-trade partners and excludes 'foreign entities of concern', reshaping supply chains."),
    ("G02", "policy_trade", "EU Critical Raw Materials Act",
     "The EU Critical Raw Materials Act sets targets for 10% domestic extraction, 40% processing and 25% "
     "recycling of strategic minerals such as lithium by 2030."),
    ("G03", "policy_trade", "Tariffs on Chinese EVs and batteries",
     "US and EU tariffs on Chinese EVs and lithium-ion batteries aim to protect local battery "
     "manufacturing but raise costs for automakers."),
    ("G04", "policy_trade", "Resource nationalism in lithium-producing countries",
     "Chile and Mexico have moved toward state control of lithium, and Indonesia banned nickel ore "
     "exports, using policy to capture more of the battery value chain."),
    # recycling
    ("Y01", "recycling", "Battery recycling capacity and feedstock",
     "Battery recycling plants today mostly process manufacturing scrap; end-of-life EV batteries will "
     "become the main feedstock only after 2030."),
    ("Y02", "recycling", "Hydrometallurgical recovery rates",
     "Hydrometallurgical recycling recovers over 95% of cobalt and nickel and around 90% of lithium from "
     "spent battery cells."),
    ("Y03", "recycling", "EU battery passport and recycled content rules",
     "The EU Battery Regulation requires a digital battery passport and minimum recycled content for "
     "cobalt, lithium and nickel in new batteries from 2031."),
    ("Y04", "recycling", "Second-life batteries for grid storage",
     "Used EV batteries with 70-80% capacity are repurposed for stationary grid storage before "
     "recycling, delaying when material returns to the supply chain."),
]
DOCS = {d[0]: {"id": d[0], "subtopic": d[1], "title": d[2], "text": d[3]} for d in CORPUS}


def search_index(query: str, allowed_subtopics=None) -> list:
    """Keyword search: top 4 documents matching at least 2 query terms, optionally limited to subtopics."""
    terms = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2}
    scored = []
    for doc in DOCS.values():
        if allowed_subtopics and doc["subtopic"] not in allowed_subtopics:
            continue
        words = set(re.findall(r"[a-z0-9]+", (doc["title"] + " " + doc["text"]).lower()))
        score = len(terms & words)
        if score >= 2:
            scored.append((score, doc))
    scored.sort(key=lambda s: -s[0])
    return [d for _, d in scored[:4]]


# --------------------------------------------------------------------------------------
# The search subagent (identical in both versions). Fresh context; sees only its assignment.
# --------------------------------------------------------------------------------------

SEARCHER_SYSTEM = ("You are a search subagent in a research system. Use search_index to find the documents "
                   "relevant to your assignment (you have a budget of 4 searches), then call submit_findings "
                   "with the relevant document ids and a short summary citing [ids]. Do not answer from memory.")


def searcher_tools():
    return [
        {"name": "search_index",
         "description": "Keyword search over the research index. Returns up to 4 documents.",
         "input_schema": {"type": "object", "properties": {"query": {"type": "string"}},
                          "required": ["query"]}},
        {"name": "submit_findings",
         "description": "Finish: list relevant document ids and a short summary with [id] citations.",
         "input_schema": {"type": "object", "properties": {
             "doc_ids": {"type": "array", "items": {"type": "string"}},
             "summary": {"type": "string"}},
             "required": ["doc_ids", "summary"]}},
    ]


SEARCH_BUDGET = 4


def searcher(api, name: str, assignment: str, allowed_subtopics=None) -> dict:
    messages = [{"role": "user", "content": assignment}]
    fetched, searches, usage = [], 0, {"calls": 0, "input": 0, "output": 0}
    for _ in range(8):  # runaway guard only
        # Once the search budget is spent, require the searcher to submit what it found.
        choice = {"type": "tool", "name": "submit_findings"} if searches >= SEARCH_BUDGET else {"type": "auto"}
        r = api.messages.create(model=MODEL, max_tokens=2000, system=SEARCHER_SYSTEM,
                                tools=searcher_tools(), tool_choice=choice, messages=messages)
        usage["calls"] += 1
        usage["input"] += r.usage.input_tokens
        usage["output"] += r.usage.output_tokens
        results = []
        for block in r.content:
            if block.type != "tool_use":
                continue
            if block.name == "submit_findings":
                return {"agent": name, "fetched": fetched, "cited": block.input.get("doc_ids", []),
                        "summary": block.input.get("summary", ""), "usage": usage}
            searches += 1
            hits = search_index(block.input["query"], allowed_subtopics)
            fetched += [d["id"] for d in hits]
            print(f"    {name[:12]:<12} search {block.input['query'][:55]!r:<58} -> {[d['id'] for d in hits]}")
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(hits)})
        if r.stop_reason != "tool_use":
            break
        messages += [{"role": "assistant", "content": r.content}, {"role": "user", "content": results}]
    return {"agent": name, "fetched": fetched, "cited": [], "summary": "(no findings submitted)",
            "usage": usage}


def run_parallel(api, jobs) -> list:
    """Run the searchers concurrently, as the coordinator would spawn them."""
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        return list(pool.map(lambda j: searcher(api, *j), jobs))


BRIEF = ("Research brief for the strategy team: map the EV battery supply chain from mine to recycling. "
         "Where are the bottlenecks and concentration risks, and how are policy and automakers "
         "reshaping it?")


# --------------------------------------------------------------------------------------
# NEGATIVE SIDE: the coordinator writes three assignments in its own words.
# --------------------------------------------------------------------------------------

ASSIGN_TOOL = {
    "name": "assign_searchers",
    "description": "Give each of the three parallel search subagents its assignment.",
    "input_schema": {"type": "object", "properties": {
        "assignments": {"type": "array", "minItems": 3, "maxItems": 3, "items": {
            "type": "object", "properties": {"agent": {"type": "string"}, "task": {"type": "string"}},
            "required": ["agent", "task"]}}},
        "required": ["assignments"]},
}


def forced_tool_input(api, **kwargs) -> tuple:
    """Call with a forced tool; retry once if the tool input lacks 'assignments' (rare, but seen)."""
    for _ in range(2):
        r = api.messages.create(model=MODEL, **kwargs)
        block = next(b for b in r.content if b.type == "tool_use")
        if isinstance(block.input.get("assignments"), list):
            return r, block
        print(f"  (malformed tool input, retrying: {str(block.input)[:120]})")
    raise RuntimeError("coordinator returned malformed tool input twice")


def naive(api) -> dict:
    _, block = forced_tool_input(
        api, max_tokens=1200,
        system="You are the coordinator of a research system. Split the brief into assignments for three "
               "search subagents that will run in parallel.",
        tools=[ASSIGN_TOOL], tool_choice={"type": "tool", "name": "assign_searchers"},
        messages=[{"role": "user", "content": BRIEF}])
    plan = block.input["assignments"]
    for a in plan:
        print(f"  assignment {a['agent']}: {a['task']}")
    jobs = [(a["agent"], f"Assignment: {a['task']}\n\n(Overall brief: {BRIEF})") for a in plan]
    return {"plan": plan, "results": run_parallel(api, jobs)}


# --------------------------------------------------------------------------------------
# POSITIVE SIDE: the coordinator partitions the index's subtopics across the searchers.
# --------------------------------------------------------------------------------------

PARTITION_TOOL = {
    "name": "partition_scope",
    "description": "Partition the research index's subtopics across the three parallel search subagents. "
                   "Every subtopic must be assigned to exactly one agent: no subtopic left out, none shared.",
    "input_schema": {"type": "object", "properties": {
        "assignments": {"type": "array", "minItems": 3, "maxItems": 3, "items": {
            "type": "object", "properties": {
                "agent": {"type": "string"},
                "subtopics": {"type": "array", "items": {"type": "string", "enum": SUBTOPICS}},
                "focus": {"type": "string", "description": "What this agent must find within its subtopics."}},
            "required": ["agent", "subtopics", "focus"]}}},
        "required": ["assignments"]},
}


def check_partition(plan) -> list:
    """Deterministic check: every subtopic owned by exactly one agent."""
    owners = Counter(s for a in plan for s in a["subtopics"])
    problems = [f"{s} assigned {owners[s]} times" for s in SUBTOPICS if owners[s] > 1]
    problems += [f"{s} not assigned" for s in SUBTOPICS if owners[s] == 0]
    return problems


def improved(api) -> dict:
    messages = [{"role": "user", "content": f"{BRIEF}\n\nThe research index is tagged with these "
                                            f"subtopics: {', '.join(SUBTOPICS)}."}]
    system = ("You are the coordinator of a research system. Partition the research scope across three "
              "search subagents that will run in parallel, so that they do not duplicate each other's work "
              "and together cover the whole brief.")
    for attempt in range(2):
        r, block = forced_tool_input(api, max_tokens=1200, system=system, tools=[PARTITION_TOOL],
                                     tool_choice={"type": "tool", "name": "partition_scope"},
                                     messages=messages)
        plan = block.input["assignments"]
        problems = check_partition(plan)
        if not problems:
            break
        print(f"  partition rejected: {problems}; asking the coordinator to fix it")
        messages += [{"role": "assistant", "content": r.content},
                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id,
                                                   "is_error": True,
                                                   "content": "Invalid partition: " + "; ".join(problems)}]}]
    jobs = []
    for a in plan:
        others = sorted(set(SUBTOPICS) - set(a["subtopics"]))
        print(f"  assignment {a['agent']}: {a['subtopics']} | {a['focus']}")
        jobs.append((a["agent"],
                     f"Assignment: {a['focus']}\nYour scope: {', '.join(a['subtopics'])}.\n"
                     f"Out of scope (other agents cover these): {', '.join(others)}.\n\n"
                     f"(Overall brief: {BRIEF})",
                     set(a["subtopics"])))
    return {"plan": plan, "results": run_parallel(api, jobs)}


# --------------------------------------------------------------------------------------

def measure(run) -> dict:
    results = run["results"]
    fetched_by = Counter()
    for r in results:
        for doc_id in set(r["fetched"]):
            fetched_by[doc_id] += 1
    cited = Counter(d for r in results for d in set(r["cited"]) if d in DOCS)
    total_fetches = sum(len(r["fetched"]) for r in results)
    return {
        "doc fetches (all searchers)": total_fetches,
        "distinct docs fetched": len(fetched_by),
        "docs fetched by 2+ searchers": sum(1 for n in fetched_by.values() if n > 1),
        "docs cited by 2+ searchers": sum(1 for n in cited.values() if n > 1),
        "distinct docs cited": len(cited),
        "subtopics covered (of 6)": len({DOCS[d]["subtopic"] for d in cited}),
        "Claude calls (searchers)": sum(r["usage"]["calls"] for r in results),
        "searcher tokens in/out": f"{sum(r['usage']['input'] for r in results)}/"
                                  f"{sum(r['usage']['output'] for r in results)}",
    }


def main():
    api = client()
    print(f"Model: {MODEL}")
    show("Brief", BRIEF)

    banner("NEGATIVE SIDE: coordinator writes three assignments in its own words")
    t = time.time(); bad = naive(api); bad["secs"] = time.time() - t

    banner("POSITIVE SIDE: coordinator partitions the subtopics, one owner each")
    t = time.time(); good = improved(api); good["secs"] = time.time() - t

    banner("COMPARISON (computed from the runs above)", "-")
    mb, mg = measure(bad), measure(good)
    print(f"\n{'metric':<32}{'naive':>12}{'improved':>12}")
    for k in mb:
        print(f"{k:<32}{str(mb[k]):>12}{str(mg[k]):>12}")
    print(f"{'wall time (s)':<32}{bad['secs']:>12.1f}{good['secs']:>12.1f}")
    for label, run in (("naive", bad), ("improved", good)):
        per = {r["agent"]: sorted(set(r["cited"])) for r in run["results"]}
        print(f"\n{label} citations per searcher: {per}")


if __name__ == "__main__":
    main()
