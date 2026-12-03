"""Derive the report's numbers from saved result files only -> results/report_numbers.csv (one row per figure)."""
import csv
import statistics as st
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
ENG = ["E1_voronkov_v2", "E2_bonacker_sorted", "E3_bonacker_heap", "E4_buehler_b3r"]
SC = ["buildup", "crowded", "cancel_churn", "sweep", "mixed"]
SIZES = ["1000", "10000", "100000"]


def rows(name):
    with open(R / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


S, M, C = rows("timing_summary.csv"), rows("memory.csv"), rows("check.csv")
out = []


def put(figure, scenario, size, engine, value):
    out.append(dict(figure=figure, scenario=scenario, size=size, engine=engine, value=value))


med = {}
for sc in SC:
    for n in SIZES:
        for e in ENG:
            xs = [float(r["median_s"]) for r in S if (r["scenario"], r["size"], r["engine"]) == (sc, n, e)]
            med[sc, n, e] = st.median(xs)
            put("median_ms_over_seeds", sc, n, e, round(1000 * med[sc, n, e], 2))
            put("events_per_s_k", sc, n, e, round(int(n) / med[sc, n, e] / 1000))
        best = min(med[sc, n, e] for e in ENG)
        for e in ENG:
            put("factor_vs_fastest", sc, n, e, round(med[sc, n, e] / best, 2))
        put("heap_vs_sorted_pct", sc, n, "E3/E2", round(100 * (med[sc, n, ENG[2]] / med[sc, n, ENG[1]] - 1), 1))
        per_seed = [100 * (float(h["median_s"]) / float(s_["median_s"]) - 1)
                    for s_ in S for h in S
                    if s_["engine"] == ENG[1] and h["engine"] == ENG[2]
                    and (s_["scenario"], s_["size"], s_["seed"]) == (h["scenario"], h["size"], h["seed"]) == (sc, n, s_["seed"])]
        put("heap_vs_sorted_seed_min_pct", sc, n, "E3/E2", round(min(per_seed), 1))
        put("heap_vs_sorted_seed_max_pct", sc, n, "E3/E2", round(max(per_seed), 1))
        put("heap_sorted_winner_flips", sc, n, "E3/E2", int(min(per_seed) < 0 < max(per_seed)))
for e in ENG:
    for sc in SC:
        put("scaling_100k_over_10k", sc, "", e, round(med[sc, "100000", e] / med[sc, "10000", e], 1))
    for n in ("10000", "100000"):
        geo = st.geometric_mean([med[sc, n, e] / min(med[sc, n, x] for x in ENG) for sc in SC])
        put("geomean_factor_vs_fastest", "all", n, e, round(geo, 2))
        put("rank1_count", "all", n, e, sum(1 for sc in SC if med[sc, n, e] == min(med[sc, n, x] for x in ENG)))
sp = [float(r["spread_pct"]) for r in S]
put("spread_pct_median", "all", "all", "all", round(st.median(sp), 1))
for n in SIZES:
    xs = [float(r["spread_pct"]) for r in S if r["size"] == n]
    put("spread_pct_median", "all", n, "all", round(st.median(xs), 1))
    put("spread_pct_max", "all", n, "all", round(max(xs), 1))
worst = max(S, key=lambda r: float(r["spread_pct"]))
for k in ("median_s", "min_s", "max_s"):
    put(f"worst_spread_cell_{k[:-2]}_ms".replace("media_", "median_"), f'{worst["scenario"]} s{worst["seed"]}', worst["size"], worst["engine"],
        round(1000 * float(worst[k]), 1))
put("flip_cells_total", "all", "all", "E3/E2", sum(r["value"] for r in out if r["figure"] == "heap_sorted_winner_flips"))
put("timing_cells", "all", "all", "all", len(S))
put("scenario_size_cells", "all", "all", "all", len(SC) * len(SIZES))
put("data_files", "all", "all", "all", len(rows("data_manifest.csv")))
put("timing_raw_rows", "all", "all", "all", len(rows("timing_raw.csv")))
for sc in SC:
    for e in ENG:
        xs = [int(r["peak_bytes"]) for r in M if (r["scenario"], r["size"], r["engine"]) == (sc, "100000", e)]
        put("peak_mib_100k_median", sc, "100000", e, round(st.median(xs) / 2**20, 1))
        put("peak_kib_100k_median", sc, "100000", e, round(st.median(xs) / 2**10, 1))
        ys = [int(r["retained_bytes"]) for r in M if (r["scenario"], r["size"], r["engine"]) == (sc, "100000", e)]
        put("retained_mib_100k_median", sc, "100000", e, round(st.median(ys) / 2**20, 1))
put("check_files", "all", "all", "all", len(C))
put("check_match", "all", "all", "all", sum(r["status"] == "match" for r in C))
put("check_with_oracle_A", "all", "all", "all", sum(r["oracle_A"] == "True" for r in C))
put("check_rejected_total", "all", "all", "all", sum(int(r["rejected"]) for r in C))

with open(R / "report_numbers.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print(len(out), "figures")
