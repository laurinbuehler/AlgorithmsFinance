# INTERFACE (Review_Assignment1)

`bench/run_review.py <phase> [--out DIR] [--data DIR] [--scenarios ...] [--sizes ...] [--seeds ...] [--repeats N] [--force]`

| Phase | Writes (default `results/`) |
|---|---|
| data | `data/*.jsonl.gz` (git-ignored), `data_manifest.csv`, `generator_check.csv` |
| check | `check.csv`, `check_env.json` |
| timing | `timing_raw.csv`, `timing_summary.csv`, `env.json` |
| memory | `memory.csv`, `memory_env.json` |

Helpers used by the tests: `load_engines(with_oracle)`, `read_events(path)`, `normalize(result)`, `compare_file(events, engines)`.
