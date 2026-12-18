# Proof Before the Last Question

**On two fixed AI benchmark panels, a 25% reduction in scoring was impossible for any successful zero-error certificate under our rules.** Our adaptive sampler tied the strongest simple baseline at the median. This repository shows exactly how much improvement was possible, even for a sampler allowed to peek at every answer.

Verify both proofs locally, without downloading model outputs or installing dependencies:

```sh
python3 verify.py
```

| Panel | Full scores | Best simple median | Adaptive median | Exact minimum, with advance knowledge | Maximum saving vs. simple median |
|---|---:|---:|---:|---:|---:|
| AIME 2025, 30 questions | 90 | 66 | 66 | 54 | 18.18% |
| MMLU-Pro Biology/Business, 120 questions | 360 | 312 | 312 | 273 | 12.50% |

## Extension: reveal only the scores you need

Allowing one model at a time changes the exact minimum: 54 → 35 on AIME and 273 → 185 on MMLU-Pro. [Read the general proof and exhaustive checks](selective/README.md). These are hindsight minima, not measured online savings.

**Blind replication:** the unchanged greedy selector used 25% fewer scores on GSM8K and showed no savings on ARC. [Both results, the locked protocol, and reproduction commands](replication/README.md).

## What the verifier checks

Three models are scored together on each revealed question. A certificate must show that one model strictly beats both rivals for every mix assigning each of the two categories 25–75% weight. Unseen scores may take any binary values. Early abstention can be cheap but does not count as a certificate.

For a focal model versus one rival in a category of size N, let W and L be the total number of pairwise wins and losses. With n questions revealed, the largest possible seen contrast is `min(n,W) - max(0,n-N+L)`: pick wins before ties before losses. Subtract `N-n` for the least favorable completion, then divide by N. Any certificate needs positive lower gaps for both rivals at both extreme weight mixtures. The verifier enumerates all possible category allocations. Then it checks that one shared, feasible selection attains that lower bound for both rivals at once. The input is anonymous eight-pattern counts per category, not per-item scores or answer text.

For the MMLU-Pro panel, the exact witness reveals 29 Biology and 62 Business questions. Its worst-case margins are 13/320 against Llama 2 and 1/320 against Mistral. This is a witness with advance knowledge, not a policy a blind evaluator can use.

## Replay and provenance

- The AIME case was exploratory: a fixed attempt from three historical configurations in the [MathArena archive](https://huggingface.co/datasets/MathArena/aime_2025_outputs/blob/272ac8ddc22691ce0b7834d5c58882370b29876f/data/train-00000-of-00001.parquet). The public verifier starts at aggregate counts; this release does not reproduce that original item-order replay.
- The second case used pinned five-shot [MMLU-Pro cached predictions](https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/main/eval_results). The cohort, scores, two category caps, and 24 seeds are documented in [the locked protocol](holdout/PROTOCOL.md). Allocation rules were locked before inspecting correctness for that case. Invalid cached predictions count as wrong; this is not a reconstruction of official headline scores. The source archives are not mirrored here.
- Every zero-error run certified the correct winner on each panel. On MMLU-Pro, versus the proportional baseline, adaptive used fewer scores in 11 seeds, tied in 5, and used more in 8. With a separate simultaneous 95% rule, the best simple median used 283.5 scores versus 285 for adaptive. The deterministic lower bound does not apply to risk-tolerant methods.

To rerun MMLU-Pro from source (Git and Python 3; no paid inference):

```sh
git clone --filter=blob:none --no-checkout https://github.com/TIGER-AI-Lab/MMLU-Pro.git /tmp/MMLU-Pro-source
python3 holdout/extract_mmlu.py /tmp/MMLU-Pro-source /tmp/mmlu-panel.json
python3 holdout/run.py /tmp/mmlu-panel.json > /tmp/mmlu-results.json
python3 holdout/verify.py /tmp/mmlu-panel.json /tmp/mmlu-results.json
python3 holdout/deterministic_floor.py /tmp/mmlu-panel.json
```

## Limits and credit

The floor was derived after the replay and independently checked. It is exact for these panels and rules, not a claim about all benchmarks. It does not cover selective per-model scoring, external information about unseen items, or methods that tolerate error. Repeated seeds measure reveal-order sensitivity on fixed data, not generalization. Score counts do not measure real runtime or cost.

Project direction: Trent ([@trentmeta](https://github.com/trentmeta)). Implementation and independent checks were AI-assisted; this is not external peer review. Data credit to MathArena and Wang et al., [MMLU-Pro (NeurIPS 2024)](https://papers.nips.cc/paper_files/paper/2024/file/ad236edc564f3e3156e1b2feafb99a24-Paper-Datasets_and_Benchmarks_Track.pdf). Relevant prior work includes [confidence sequences for sampling without replacement](https://arxiv.org/abs/2006.04347), [stratified risk-limiting audits](https://arxiv.org/abs/1809.04235), and [evaluation with fewer benchmark items](https://proceedings.mlr.press/v235/maia-polo24a.html). No novelty claim is made.
