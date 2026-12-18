# Does selective scoring help without seeing the answers?

**On two previously unreplayed panels, the same simple selector used 25% fewer scores on GSM8K and showed no savings on ARC.** The test missed its predeclared target of at least 5% savings on both.

| Frozen panel | Score every model together | Score one model at a time (greedy) | Median reduction |
|---|---:|---:|---:|
| GSM8K | 279 | 209.5 | 24.91% |
| ARC | 348 | 349 | −0.29% |

Medians are over the same 24 replay orders per panel. Both methods certified the correct strict winner in all 24 orders on each panel, without abstentions or errors. The certificate remains valid for all completions of unseen binary scores and every allowed 25–75% category weight. GSM8K had a larger full-panel lead than ARC; that is a hypothesis about when selective scoring helps, not a conclusion.

The [locked protocol](PROTOCOL.md) fixes the policies, panel eligibility, seeds, and comparison before opening outcomes. See the [full aggregate summary](summary.txt), including the three other prespecified methods. Results concern just these fixed 120-question, three-model composites, not the entire benchmarks or a general speedup. The score unit is one model–question pair, not runtime or money. All work used archived public predictions; no new model calls.

## Reproduce

From the repository root, with Python 3 and network access to the pinned public data:

```sh
cd replication
sha256sum -c LOCK.sha256
python3 prepare.py panels
mkdir -p results
python3 blind.py panels/arc.json > results/arc.json
python3 blind.py panels/gsm8k.json > results/gsm8k.json
python3 checks.py panels/arc.json results/arc.json panels/gsm8k.json results/gsm8k.json
python3 report.py | diff - summary.txt
```

The checker validates replay-order scores and recomputes the endpoint certificate independently; tiny cases are checked against all unseen completions. Raw scores and traces are not mirrored here. Source: [anchor-dif v1.0.0](https://github.com/DoriaXiao/anchor-dif/releases/tag/v1.0.0), derived from [ConStat](https://github.com/eth-sri/ConStat). Project direction: Trent ([@trentmeta](https://github.com/trentmeta)); implementation and checking were AI-assisted.
