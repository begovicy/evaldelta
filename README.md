<p align="center">
  <img src="assets/cover.png" width="100%" alt="evaldelta research project cover" />
</p>

# evaldelta

A dependency-free Python library and CLI for comparing model or system versions using matched evaluation scores. Supports independent cases and nested evaluation designs (for example, several prompts per task or several questions per document).

## Usage

Python 3.10+.

```sh
python evaldelta.py examples/scores.json --samples 10000 --seed 42
python evaldelta.py examples/clustered-scores.json --clustered --weighting case
python evaldelta.py examples/clustered-scores.json --clustered --weighting cluster
python -m unittest -v
```

Each input row requires a unique string id and two finite scores between 0 and 1. Cluster mode also requires a nonempty string cluster identifier.

```json
[
  {"id":"prompt-1","baseline":0.2,"candidate":0.6,"cluster":"task-1"},
  {"id":"prompt-2","baseline":0.8,"candidate":0.6,"cluster":"task-2"}
]
```

## Statistical design

The effect is the candidate score minus its matched baseline score. Default mode resamples cases. Cluster mode samples entire clusters with replacement, preserving within-cluster dependence and matched pairs. Select the weighting explicitly for your scientific question:

| Weighting | Target statistic |
| --- | --- |
| case (default) | Pooled mean difference across individual cases; larger clusters receive more weight. |
| cluster | Mean of cluster-level mean differences; every cluster has equal weight. |

The selected statistic is recomputed for each bootstrap draw. With unequal cluster sizes, these estimands can differ. The output includes descriptive row-level win/tie/loss counts, a percentile interval, number and sizes of sampling units, seed, and a SHA-256 digest of normalized sorted input. The digest is not a signature. Results are deterministic for a fixed Python implementation, input and seed. An optional gate returns exit code 1 when the lower interval bound is below a predeclared threshold.

```sh
python evaldelta.py examples/scores.json --fail-below -0.02
```

Exit codes: 0 valid report (and gate passed, if enabled), 1 gate failed, 2 invalid input. The CLI prints JSON even when the gate fails.

## Limits

Resampling units must be approximately independent and representative of the target population. Very few clusters, dependence across clusters, skewness, informative cluster sizes and selection bias can make intervals unreliable. The fewer-than-30-unit warning is a heuristic, not a statistical guarantee. This is not a formal superiority test, multiple-comparison correction, or safety certification. Choose the metric, grouping and gate before inspecting results. Example data are synthetic. Tests validate implementation behavior, not inferential coverage in every setting.

Methodological reference: [Using Cluster Bootstrapping to Analyze Nested Data With a Few Clusters](https://pmc.ncbi.nlm.nih.gov/articles/PMC5965657/). This project implements a simple paired percentile bootstrap; it does not reproduce all methods in that article.

MIT license.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.

## Actual command-line output

![Captured output from a real execution of the CLI](assets/cli-preview.png)

This image renders an excerpt of actual output, not a separate graphical interface. [Full captured output](assets/cli-output.txt) · [Reproduction script and example fixtures](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py). The capture uses public or fabricated example inputs; temporary directory paths are redacted.
