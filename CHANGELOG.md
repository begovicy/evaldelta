# Changelog

## 0.2.0

- Whole-cluster resampling with separate pooled-case and equal-cluster estimands.
- Stable input ordering and normalized-input SHA-256.
- Resampling-unit diagnostics and explicit small-sample warnings.
- Optional lower-bound gate for evaluation pipelines.
- Eight new tests for weighting, validation, deterministic ordering and CLI behavior.
- Clustered synthetic example and methodological notes.

Seeded interval endpoints can differ from 0.1.0 because case ordering is now canonical and summation has changed. The original case-level default is retained.

## 0.1.0

Initial paired case bootstrap and CLI.
