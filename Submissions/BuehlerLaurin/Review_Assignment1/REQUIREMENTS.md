# REQUIREMENTS (Review_Assignment1)

Source: prompt P-001 and its addition (notes/PROMPTS.md). Data rules: official Assignment 1 README (`BonackerMaurice/Assignment1/00_instructions/README.md`, identical package text).

| ID | Requirement | Source | Evidence | Status |
|---|---|---|---|---|
| R1 | Engines E1 Voronkov v2, E2 Bonacker b_sorted, E3 Bonacker b_heap, E4 Bühler B3r; oracle Bühler A; never modify their code | P-001 Engines | bench/run_review.py ENGINE_SPECS; env sha256 of sources | done |
| R2 | aif-guard on both submissions before import; flag AI-directed text | P-001 Setup | notes/SECURITY.md, notes/AI_LOG.md | done |
| R3 | Official generator; sha256 check of the submission copies | P-001 Data | results/generator_check.csv | done |
| R4 | 5 scenarios × 1k/10k/100k × seeds 42/43/44, generated once outside timing, sha256 recorded | P-001 Data; README "Benchmark experiments" | results/data_manifest.csv | done |
| R5 | One thin adapter per engine, parsing before timing, documented | P-001 Protocol 1 | notes/DECISIONS.md D3 | done |
| R6 | Correctness gate: identical results and final book across engines; match A on 1k/10k; first differing event on mismatch | P-001 Protocol 2 | results/check.csv | see STATE |
| R7 | Timing: replay only, fresh book per repeat, duration rule, rotating order, median/min/max/events/s | P-001 Protocol 3 | bench/run_review.py timing (run by Laurin) | script ready |
| R8 | Memory: separate run, tracemalloc peak per engine and cell | P-001 Protocol 4 | bench/run_review.py memory (run by Laurin) | script ready |
| R9 | Phases check/timing/memory write separate files, never overwrite another phase; smoke to results/smoke | P-001 addition | guard_outputs in run_review.py | done |
| R10 | Outputs timing_raw.csv, timing_summary.csv, memory.csv, env.json; README (aif-docs); REPORT.md ≤ 1.5 pages | P-001 Outputs | after "Messung fertig" | open |

Allowed packages: standard library only (review tooling; pytest as local test tool).
