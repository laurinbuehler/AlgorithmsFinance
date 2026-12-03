# Review_Assignment1: peer runtime comparison of Assignment 1 Version B engines

Work in progress: results and the report follow after the measurement run. Method decisions: notes/DECISIONS.md (D1–D8).

## Commands (PowerShell, from the repository root)
```powershell
py -3.13 -m venv Submissions\BuehlerLaurin\Review_Assignment1\scratch\.venv   # once; stdlib only
$py = "Submissions\BuehlerLaurin\Review_Assignment1\scratch\.venv\Scripts\python.exe"
& $py -B Submissions\BuehlerLaurin\Review_Assignment1\bench\run_review.py data     # 45 input files + manifest
& $py -B Submissions\BuehlerLaurin\Review_Assignment1\bench\run_review.py check    # correctness gate
& $py -B Submissions\BuehlerLaurin\Review_Assignment1\bench\run_review.py timing
& $py -B Submissions\BuehlerLaurin\Review_Assignment1\bench\run_review.py memory
```
