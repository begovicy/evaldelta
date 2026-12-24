# evaldelta

**Compare two AI models or system versions on matched evaluation cases.**

A dependency-free Python CLI for paired score analysis: baseline and candidate means, mean difference, wins/ties/losses, and a seeded percentile bootstrap interval. Supports any precomputed numerical score in [0, 1]. No API keys or model calls required.

```sh
python evaldelta.py examples/scores.json --samples 10000 --seed 42
python -m unittest -v
```

Input is an array of paired cases, each with a unique string ID and two scores:

```json
[{"id":"case-1","baseline":0,"candidate":1},{"id":"case-2","baseline":1,"candidate":1}]
```

The interval resamples paired case differences with replacement. Defaults to 95% confidence and 10,000 samples. Output is JSON; exit code 0 indicates valid analysis and 2 indicates input errors. A computational guard caps total bootstrap draws at 20 million.

## Interpretation

Positive mean delta favors the candidate if higher scores are better. The percentile interval assumes the cases are representative and approximately independent. It can be misleading for small samples, clustered or duplicated cases, or metrics with rare outcomes. It is not a hypothesis test, a guarantee of superiority, or a substitute for domain-specific evaluation. Scores must be produced and validated separately. The example data are synthetic.

MIT licensed. Contributions welcome.
