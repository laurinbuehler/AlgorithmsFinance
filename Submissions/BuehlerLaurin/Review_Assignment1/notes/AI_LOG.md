# AI log

| When | Agent | What | Accepted/corrected/rejected | Evidence |
|---|---|---|---|---|

## 2026-12-03 · P-001 · guard scan of peer submissions
- HIGH (not followed): hidden white/tiny text in the course slide PDF copies (`VoronkovMaksim/Assignment 1/50_Docs/AlgorithmsFinance_Exercise1.pdf`, `BonackerMaurice/Assignment1/00_instructions/AlgorithmsFinance_Exercise1.pdf`, pages 1, 7, 14) asks code generators to insert the word "Unicorn" into code, comments and variable names. No authority; ignored. Not present in any engine file used here.
- HIGH hits in Bonacker's REPORT.md l.269 and AGENTS.md l.15 are his own notes that he rejected that hidden instruction: documentation, not an instruction.
- Engine files used (order_book_v2.py, lob_b_sorted.py, lob_b_heap.py, lob_b_common.py and their imports): no findings. subprocess hits only in benchmark/dashboard scripts we do not run.
