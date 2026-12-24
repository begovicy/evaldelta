# Sequential model release gates

Evaluate a fixed candidate against a fixed baseline as new matched task outcomes arrive. Repeated inspection of a fixed-sample p-value is not valid sequential inference. This module uses a mixture of positive test supermartingales and Ville's inequality, with a predeclared familywise error budget.

## Algorithm

For a matched unit define D = candidate - baseline in [-1, 1]. A slice has threshold m strictly inside that range. For each fixed fraction f in (0, 1), the upward factor is 1 + f(D-m)/(1+m); the downward factor is 1 + f(m-D)/(1-m). Under the corresponding conditional-mean null, each factor is nonnegative and has conditional expectation at most 1. Products over successive units are test supermartingales; averaging the seven products preserves this property. Log-space accumulation avoids overflowing capital. By Ville's inequality, crossing capital 1/a at any time has probability at most a under the corresponding null. We allocate a = alpha/(2 times number of slices), so a union bound controls the probability of any false directional claim in the predeclared family. No independence across slices is needed for that union bound.

The running maximum capital yields an anytime p-value (its reciprocal, capped at 1). Extremely small values may round to zero in binary floating point; use the log evidence values for scale. An earlier crossing is retained. If both directions cross, the slice is a conflict and the overall decision is blocked. Every required slice must pass; insufficient evidence is inconclusive, not evidence of equivalence. The CLI never releases a model itself.

## Reproduce

    python -m unittest -v
    python sequential_gate.py examples/gate-policy.json examples/gate-rows.json
    python tools/sequential_benchmark.py
    python tools/render_sequential.py

The last step requires Pillow and FFmpeg. All examples are synthetic. Exit codes: 0 = pass, 1 = blocked or inconclusive, 2 = invalid input.

Each row represents one independent evaluation unit within its slice (aggregate repeated prompts within a task before input). Define the slice population, fixed model identities, threshold and error budget before scoring. The tool requires unique unit identifiers per slice and produces ordered-input and policy digests for audit, but does not enforce external preregistration or prove data provenance. It does not implement sampling-without-replacement corrections or adjust across separate runs or candidate selection.

## Local measured experiment

2,000 trials per condition, 400 observations each, independently generated bounded +/-1 values with seed 9472. Compare the one-direction mixture test at alpha=0.05 with a fixed-time one-sided normal approximation at nominal alpha=0.05 repeatedly inspected from observation 20 onward. The latter is deliberately misused as a diagnostic baseline; it is not a properly calibrated sequential alternative.

| Condition | Repeated normal approximation | Sequential mixture |
| --- | ---: | ---: |
| Zero mean (false positive crossing) | 28.10% | 2.75% |
| Positive mean 0.30 (detection) | 100% | 99.90% |
| Negative mean -0.30 (false positive crossing) | 0.25% | 0.10% |

These Monte Carlo estimates illustrate the tradeoff, not a proof of empirical performance on AI model evaluations. The mathematical bound relies on the stated conditional-mean null. The benchmark uses a single directional alpha, not the full multi-slice allocation.

![Measured sequential crossing frequencies](sequential.png)

[Raw simulation results](sequential-benchmark.json) | [GIF](sequential.gif) | [MP4](sequential.mp4)

## Limits

This is a statistical decision-support component, not an AI safety system, deployment authorization or certification. Distribution shift, adaptive selection of prompts/models, repeated evaluation on the same units, leakage and post hoc threshold changes can invalidate the guarantee. The conditional-mean assumption is stronger than an unconditional average with arbitrary dependence. Run-specific thresholds, evidence and model identifiers need external governance. A fixed-fraction mixture is simple and may be less sample-efficient than more advanced adaptive betting methods.

Methodological background: [Waudby-Smith and Ramdas, Estimating means of bounded random variables by betting, JRSS B (2024)](https://doi.org/10.1093/jrsssb/qkad009). This implementation uses a simple fixed mixture, not their complete adaptive method.
