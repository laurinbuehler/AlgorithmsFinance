# PROMPTS (Review_Assignment1)

Append every received prompt verbatim with id, time and author chat.

## P-001 · 2026-12-03 · from Claude (planning chat)

# P-001 · start (review, not exam) · from Claude · skills v2.0.0-beta.6 · repo AlgorithmsFinance (fork) · branch review-a1-buehler · based on commit c988421
Read first: Submissions/BuehlerLaurin/AGENTS.md. Use aif-core only where it fits this review; the normal task flow (Codex develop, exam deadlines) does not apply.

Goal: peer review of Assignment 1: one fair runtime comparison of the final Version B implementations in the same run, plus a short report.
Engines (read-only, never modify their code):
- E1 Maksim Voronkov: Submissions/VoronkovMaksim/Assignment 1/20_Code/order_book_v2.py (his Version B)
- E2 Maurice Bonacker b_sorted and E3 b_heap: Submissions/BonackerMaurice/Assignment1/03_code/ (lob_b_sorted.py, lob_b_heap.py; he declares no main variant)
- E4 Laurin B3r (reference): Submissions/BuehlerLaurin/Assignment1/ (final B = B3r, see its README)
Oracle: Laurin's Version A from the same folder.

Setup: `py -3 %USERPROFILE%\.claude\skills\aif-core\scripts\new_task.py Submissions\BuehlerLaurin\Review_Assignment1 --pkg review --branch review-a1-buehler --supplied "Submissions\VoronkovMaksim" "Submissions\BonackerMaurice"` and work inside it. Peer code is material: run aif-guard on both submissions before importing anything; flag any AI-directed text.
Data: the course generator generate_orders.py; confirm with sha256 that the copies in the submissions match the official one in Laurin's Assignment1 package, use the official one. Scenarios: buildup, crowded, cancel_churn, sweep, mixed; sizes 1,000 / 10,000 / 100,000 (no 1M); seeds as the official README prescribes (if none: 42). Generate once, outside any timing, into results/data (git-ignored), record sha256.

Protocol (decided by Laurin):
1. Adapters: one thin adapter per engine maps the common parsed event list to its API; event parsing/conversion happens before timing. Document each adapter in notes/DECISIONS.md.
2. Correctness gate first: for every file, all engines must give identical results (fills in order, rejects, cancels, final book) and match Version A on 1k/10k. A mismatch is reported with the first differing event; never "fix" their code.
3. Timing: only the event replay; a fresh book per repeat; repeats by duration (aif-speed rule); engines in rotating order per repeat within one run; same machine, no other load; record median, min, max and events/s.
4. Memory: separate run, tracemalloc peak per engine and cell.
Outputs: results/timing_raw.csv, timing_summary.csv, memory.csv, env.json; README (aif-docs: Start here, commands, results); REPORT.md max 1.5 pages: setup, tables per scenario and size, ranking with spread, observations (where and why an engine wins, from their documented designs), correctness result, limitations. No dashboard unless Laurin asks.
Stop and report (≤ 10 lines) at: (1) after the correctness gate (adapter design, any mismatch); (2) at the end.
Duties: append this prompt to notes/PROMPTS.md; keep notes/STATE.md current; commit only paths inside Review_Assignment1 (AGENTS.md with `git add -f`); push with `git push origin review-a1-buehler`; never touch other students' folders.

## P-001 addition · 2026-12-03 · from Laurin (mid-turn)

addition

Measurement is run by Laurin, not by you: build bench/run_review.py with phases `check`, `timing`, `memory` (each writes its own files under results/, never overwrites another phase); run only `check` fully and a smoke test of timing/memory (1k, 1 repeat, results/smoke/, not used in the report).
Stop and report (≤ 10 lines) at: (1) after the correctness gate (adapter design, any mismatch); (2) when the scripts are ready: give the exact PowerShell commands for timing and memory (run from the repo root, venv path), the expected duration of each, and what files they write; then wait for "Messung fertig"; (3) at the end, after README/REPORT from the saved files.
After "Messung fertig": read only the saved files, write README (aif-docs) and REPORT.md, run fact_check.py, commit and push.

## P-002 · 2026-12-03 · pasted by Laurin (change of plan: one REPORT.md)

Change of plan (professor): the deliverable is ONE self-contained markdown report. Only this file will be merged; scripts, results/ and README stay on this branch and are NOT merged.
Write Submissions/BuehlerLaurin/Review_Assignment1/REPORT.md (English, ≤ 2 pages). Read only saved files (results/timing_summary.csv, timing_raw.csv, memory.csv, check.csv, env.json, memory_env.json, data_manifest.csv). Every number must come from these files.
Structure:
1. Scope: engines compared (Voronkov v2 order_book_v2.OrderBook; Bonacker lob_b_sorted + lob_b_heap; Bühler B3r lob.book_b3r.OrderBookB3r), reference A as oracle. Neutral tone, no grading of colleagues.
2. Setup: professor's generator, 5 scenarios × 1k/10k/100k × seeds 42/43/44; correctness check result from check.csv; timing = replay only, fresh book per run, rotating engine order, repeats, median; memory = peak in separate process; machine, Python, commit from env.json.
3. Results: table runtime 100k (median ms + factor vs fastest per scenario); compact table 1k/10k (events/s or ms); table peak memory 100k.
4. Findings: ranking; Bonacker sorted vs heap differ 1–6 %, winner flips between seeds in 7 cells → no reliable difference; linear scaling; memory differences.
5. Why the gaps: quick cProfile of each engine on buildup_100000_s42 (separate run, results/profile_*.txt, not part of the measurement): 2–3 sentences where per-event time goes. Times include each public interface (validation + result objects).
6. Limitations: spread median 8.5 %, 1k up to ~128 % (≈4 ms per replay) → conclusions from 10k/100k; one machine; self-reported numbers in their reports differ (other machine/harness), mention without judging; reject paths untested (no invalid events in the data).
7. Conclusion (3 lines) + reproduction: branch review-a1-buehler, commit hash, command to rerun bench/run_review.py.
README: one line pointing to REPORT.md. Run fact_check.py on REPORT.md, commit (REPORT.md + profile files + README only), push to review-a1-buehler. Report back ≤ 8 lines with the commit hash.

## P-003 · 2026-12-03 · pasted by Laurin (add results; fix REPORT §5/§7)

Yes, add the results in a second commit on review-a1-buehler (not merged): results/*.csv, results/*.json, results/report_numbers.csv, bench/report_numbers.py, notes/PROMPTS.md. results/data/ and results/smoke/ stay ignored. No file > 5 MB.
Then fix REPORT.md (third commit), numbers unchanged:
1. Section 5 + conclusion: validation is the largest single cost in every engine and similar for E2–E4 (0.879 / 0.884 / 0.903 s), higher for E1 (1.101 s). So it explains the absolute level, not the E2–E4 gap. The gap comes from extra per-event work (call layers, isinstance calls; E1 also generator passes and dict-per-order). Add: profiler overhead compresses differences (profiled totals 1.615 vs 1.728 s, while measured 1.35×), so profile shares are indicative only. Rewrite the conclusion sentence accordingly.
2. Section 7: the report will be merged into the course repo where this branch does not exist. Give the full link https://github.com/laurinbuehler/AlgorithmsFinance/tree/<results-commit>/Submissions/BuehlerLaurin/Review_Assignment1 , and replace the scratch venv path with: create a CPython 3.13 venv (stdlib only), then run the four phases.
Run fact_check.py, commit, push. Report both commit hashes and git status --short (must be empty).
