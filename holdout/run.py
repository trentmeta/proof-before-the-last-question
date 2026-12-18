#!/usr/bin/env python3
"""Prespecified second replay: retain frozen policies; add a score-blind comparator."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay as core


class State(core.State):
    def choose(self, policy, pairs):
        if policy != "weight_blind":
            return super().choose(policy, pairs)
        available = [h for h, (n, N) in enumerate(zip(self.n, self.sizes)) if n < N]
        return max(available, key=lambda h: (self.hi[h] / self.sizes[h], -h))


def run(data):
    # No scores used for the extra comparator's allocation. Baseline paths otherwise
    # use the original entry point unchanged, with a subclass for allocation only.
    core.State = State
    lo, hi = [F(1,4)]*2, [F(3,4)]*2
    if len(data["strata"]) != 2:
        raise ValueError("expected two frozen strata")
    policies = ("uniform", "proportional", "weight_blind", "adaptive")
    risks = (F(0), F(1,20))
    runs = [core.replay(data, seed, policy, lo, hi, r)
            for r in risks for seed in range(24) for policy in policies]
    truth, gaps = core.full_truth(data, lo, hi)
    census = len(data["models"])*sum(len(g["rows"]) for g in data["strata"])
    summary = {}
    for r in map(str, risks):
        t = {}
        for p in policies:
            block = [x for x in runs if x["risk"] == r and x["policy"] == p]
            correct = [bool(x["certificate"] and x["certificate"] in truth) for x in block]
            costs = [x["scores_revealed"] if ok else census for x,ok in zip(block,correct)]
            t[p] = {"effective_cost_median": str(median(list(map(F,costs)))),
                    "min": min(costs), "max": max(costs), "mean": str(F(sum(costs),len(costs))),
                    "correct": sum(correct), "abstained": sum(x["certificate"] is None for x in block),
                    "wrong": sum(bool(x["certificate"]) and not ok for x,ok in zip(block,correct))}
        best = min(policies[:-1], key=lambda p: F(t[p]["effective_cost_median"]))
        a,b = (F(t[p]["effective_cost_median"]) for p in ("adaptive",best))
        t["comparison"] = {"strongest_baseline": best, "fraction_saved": str((b-a)/b),
                           "meets_25_percent_bar": bool(truth and (b-a)/b >= F(1,4)
                               and t["adaptive"]["correct"] >= t[best]["correct"]
                               and not any(t[p]["wrong"] for p in policies))}
        summary[r] = t
    return {"source": data["source"], "models": data["models"], "census": census,
            "full_truth": truth, "full_truth_lower_gaps": gaps, "summary": summary, "runs": runs}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel", type=Path)
    a = p.parse_args()
    print(json.dumps(run(json.loads(a.panel.read_text())), indent=2))
