"""Score frozen, independently adjudicated held-out calls, including negative controls."""
from collections import defaultdict
from random import Random
from statistics import quantiles
from pathlib import Path
import json

def ratio(x,y):
    return x/y if y else None

def score(rows):
    pos=sum(x["present"] for x in rows)
    tp=sum(x["present"] and x["detected"] for x in rows)
    flags=sum(x["detected"] for x in rows)
    answers=[x for x in rows if x["answer"] is not None]
    correct=sum(x["present"] and x["answer"]==x["gold"] for x in answers)
    advice=[x for x in rows if x["advised"]]
    covered=sum(x["present"] for x in answers)
    return dict(cases=len(rows),positives=pos,tp=tp,fp=flags-tp,fn=pos-tp,answers=len(answers),correct=correct,
                precision=ratio(tp,flags),recall=ratio(tp,pos),role_precision=ratio(correct,len(answers)),
                coverage=ratio(covered,pos),end_to_end=ratio(correct,pos),recommendations=len(advice),
                abstention=ratio(len(rows)-len(advice),len(rows)),parser_failure=ratio(sum(x["failed"] for x in rows),len(rows)),
                false_advice=ratio(sum(not x["valid_advice"] for x in advice),len(advice)))

def evaluate(rows,exposed,expected_ids):
    groups=defaultdict(list)
    seen=set()
    locations=set()
    for x in rows:
        identity=tuple(x[k] for k in ("repository","commit","path","line","column"))
        if (identity in locations or x["id"] in seen or not x["family"] or not x["repository"] or
            {x["family"],x["repository"],x["source_sha256"]}&exposed or x["split"]!="unseen" or
            x["independent_blinded_humans"] is not True or len(x["reviewers"])!=2 or
            len(set(x["reviewers"]+[x["adjudicator"]]))!=3 or not all(x["reviewers"]+[x["adjudicator"]]) or
            not x["audit_ref"] or any(type(x[k])!=bool for k in ["present","detected","advised","failed"]) or
            x["failed"] and x["detected"] or x["answer"] is not None and (not x["answer"] or not x["detected"] or x["answer"]=="unknown") or
            x["advised"] and (x["answer"] is None or type(x["valid_advice"])!=bool) or
            not x["present"] and x["gold"] is not None):
            raise ValueError("Invalid or contaminated evaluation")
        seen.add(x["id"])
        locations.add(identity)
        groups[x["family"]].append(x)
    if not seen or seen!=set(expected_ids) or len(seen)!=len(expected_ids):raise ValueError("Incomplete denominator")
    stats=score(rows)
    intervals={}
    if len(groups)>=2:
        rng=Random(80)
        samples=defaultdict(list)
        for _ in range(1000):
            batch=[x for group in rng.choices(list(groups.values()),k=len(groups)) for x in group]
            for key,value in score(batch).items():
                if type(value)==float:samples[key].append(value)
        for k,values in samples.items():
            if len(values)>=950:
                q=quantiles(values,n=40,method="inclusive")
                intervals[k]=[q[0],q[-1]]
    return dict(overall=stats,families=len(groups),ci95_family_bootstrap=intervals,
                categories={k:score([x for x in rows if x["category"]==k]) for k in sorted(set(x["category"] for x in rows))})

def research_gate(report,original):
    s=report["overall"] if report else {}
    checks={name:s.get(name) is not None and s[name]>=minimum for name,minimum in
            [("cases",300),("role_precision",.95),("recall",.85)]}
    checks.update(original_coverage=original>=.7,independent_families=bool(report and report["families"]>=75),
                  false_advice=s.get("false_advice") is not None and s["false_advice"]<.02)
    return dict(passed=all(checks.values()),checks=checks,results=report)
