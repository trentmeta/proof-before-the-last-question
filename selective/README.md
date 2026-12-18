# Selective scoring: an exact certificate beyond the two panels

**For any fixed binary benchmark, the smallest zero-error certificate under unit-cost individual score reveals is an integer covering problem.** Its inputs are the models' total successes per category and the allowed weights. Item-by-item pairing isn't needed for this *hindsight minimum*. That does not mean a live method knows how to find the certificate cheaply.

## General statement and proof

Let category h contain N_h > 0 questions for each of M ≥ 2 models. Each model's overall accuracy is the common, nonnegative weighted sum of its category accuracies. The allowable weights form a nonempty polytope P in the simplex, chosen before looking at the scores. A certificate for model i must force its score to be strictly greater than every rival's for **every** allowed weighting and **every** completion of the unobserved cells. The only constraints on missing cells are that they are binary. No prior, model coupling, answer leakage, or statistical error budget is allowed.

For any observation set, let x_h be the number of revealed 1s of candidate i in h, and y_jh the number of revealed 0s of rival j in h. Set every unseen candidate cell to 0 and every unseen rival cell to 1. This is a legal completion, and simultaneously makes the candidate's margin versus each rival as small as possible at every weight w in P because all weights are nonnegative. The gap against j at w becomes:

```text
sum_h w_h (x_h + y_jh - N_h) / N_h
```

The gap is linear in w, so it suffices to require it to be strictly positive at every vertex of P, for each j separately. A revealed candidate 0 or rival 1 does not contribute to any constraint and can be removed from a minimum certificate. If S_jh is the number of true successes of model j in category h, the exact minimum score count for certifying i is therefore:

```text
minimize    sum_h x_h + sum_{j != i,h} y_jh
subject to 0 <= x_h <= S_ih, 0 <= y_jh <= N_h - S_jh; integer counts
           sum_h w_h (x_h + y_jh - N_h) / N_h > 0
                for every vertex w of P and every j != i
```

Every actual certificate satisfies these constraints (necessity), and each feasible count can be realized by choosing that many actual favorable cells from the fully known table (sufficiency). Thus the optimization is exact, or infeasible if the full table has no robust strict winner. This argument also shows why only per-category success counts matter for this oracle. It does not imply pairing is irrelevant to statistical or online policies. With rational vertices, multiply each inequality by a common denominator and replace strict positivity by integer ≥ 1.

An exchange rule: if category h has an unused true candidate 1 and any rival-0 reveal, swap the reveal for that candidate 1. The targeted rival's category gap stays unchanged and every other gap weakly grows, at the same cost. Some optimum therefore exhausts candidate 1s in every category where it reveals any rival 0. For one category and a strict winner with W successes, the exact minimum is **W + (M−1)(N+1−W)**: each rival needs N+1−x zeros, so taking all W winner successes minimizes cost (ties possible at M=2), and each rival owns sufficiently many zeros.

## Why grouping scores can cost much more

Take N questions, one model correct on all of them, every rival wrong on all of them. Selective scoring needs exactly N+M−1 scores by the single-category formula. Scoring all M models on every selected question needs exactly M(floor(N/2)+1) scores: after seeing k questions the worst margin is (2k−N)/N, which must be positive. The ratio of paired to selective minimum approaches M/2 as N grows with M fixed, and is unbounded across model counts (e.g. N=M²). These are exact hindsight scores under two different action rules, not a guarantee about a policy on general data.

## Checks and two examples

From the repository root, no dependencies:

```sh
python3 selective/oracle.py
python3 selective/exhaustive.py
```

| Panel | Paired oracle minimum | Selective oracle minimum | Reduction in exact minimum |
|---|---:|---:|---:|
| AIME 2025 | 54 | 35 | 35.2% |
| MMLU-Pro Biology/Business | 273 | 185 | 32.2% |

The evaluator checks the full set of 512 three-model/three-question binary panels through 19,683 possible partial transcripts and 262,144 completion checks. An independent AI reviewer also enumerated reveal subsets for every candidate, and a second reviewer attacked the completion assumption. The solver in this directory targets the two-category 25–75% weight range; the theorem is not limited to that range or number of categories. The two empirical results are derived from the same prior panels, not fresh validation. The actual blind sampler did **not** achieve these reductions.

Related literature: this is an application of [certificate complexity](https://drops.dagstuhl.de/storage/00lipics/lipics-vol345-mfcs2025/html/LIPIcs.MFCS.2025.17/LIPIcs.MFCS.2025.17.html) to robust benchmark winners, not a claim to have invented the broader concept. [Active model selection](https://openaccess.thecvf.com/content/ICCV2025/papers/Kay_Consensus-Driven_Active_Model_Selection_ICCV_2025_paper.pdf) addresses how to choose informative evaluations, a different question from the exact hindsight cost. No novelty or practical speedup claim is made. See the main README for provenance, project credit, and AI-assistance disclosure.
