# Local language-model contract evaluation

This adapter sends fixed, non-personal English tasks to two existing local Ollama models. It executes no generated code and contacts only the loopback endpoint with proxies and redirects disabled. The report contains model digests, case-file SHA-256, settings, raw answers, timings and strict exact-answer scores. Duplicate JSON keys, non-finite constants and incorrect types cannot pass. No external judge model or API key is used.

## Reproduce

Start a local Ollama server with the exact model versions identified in local_model_eval.py. A different digest is rejected. Then:

    python -m unittest -v
    python local_model_eval.py --output local-rerun.json

The committed evidence is not overwritten by this command. The visual report can be reproduced from the committed evidence using Pillow and FFmpeg:

    python tools/render_local_models.py

Settings: temperature 0, seed 123, context 2048, generation limit 128, JSON mode. The recorded runtime is Ollama 0.33.3. Temperature and seed do not guarantee identical results across runtimes, hardware or model versions.

## Observed results

| Metric | Qwen2.5-Coder 7B | Qwen3-VL 4B Instruct |
| --- | ---: | ---: |
| Valid JSON | 12/12 | 12/12 |
| Exact typed answer | 8/12 | 9/12 |
| Arithmetic | 1/4 | 2/4 |
| Data transformation | 4/4 | 4/4 |
| Logic | 3/4 | 3/4 |
| Median wall time (seconds) | 0.376 | 0.211 |
| Median generation tokens/second (server-reported) | 54.97 | 93.19 |

The models were already installed on the local Windows computer. The RTX 5060 Laptop GPU is present; execution placement was not measured per request. Timing includes variable server overhead and warm/cold state; model order was fixed. These are not controlled hardware performance rankings.

Both models produced syntactically valid JSON for every case, but neither answered all tasks correctly. The logic-03 wording can also be interpreted as asking for X's truth value rather than whether X must be false; that case remains visible under the prewritten exact-answer rubric. This small, hand-authored, public suite is a smoke test, not a representative intelligence benchmark, a statistically significant comparison, a safety evaluation or evidence of general model superiority. No sequential release gate is applied to these curated tasks.

![Actual model response scorecard](local-models.png)

[Raw responses and timing evidence](local-model-results.json) | [Case definitions](../examples/local-models/cases.json) | [GIF](local-models.gif) | [MP4](local-models.mp4)
