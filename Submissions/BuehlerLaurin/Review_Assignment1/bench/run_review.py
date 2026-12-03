"""Peer review of Assignment 1: correctness gate and fair runtime/memory comparison of Version B engines.

Phases (each writes only its own files and refuses to overwrite them without --force):
  data    generate the official workloads with the official generator -> <data>/, <out>/data_manifest.csv, generator_check.csv
  check   correctness gate: every engine vs every other, and vs Laurin's Version A on sizes <= 10,000 -> check.csv, check_env.json
  timing  event replay only, fresh book per replay, rotating engine order -> timing_raw.csv, timing_summary.csv, env.json
  memory  tracemalloc peak of one replay per engine and cell -> memory.csv, memory_env.json
Engines are imported read-only from the students' folders; no bytecode is written there.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import csv
import gc
import gzip
import hashlib
import importlib
import json
import math
import os
import platform
import statistics
import subprocess
import time
import tracemalloc
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REVIEW = Path(__file__).resolve().parents[1]
SUBS = REVIEW.parents[1]
REPO = SUBS.parent
A1 = SUBS / "BuehlerLaurin" / "Assignment1"
VORONKOV = SUBS / "VoronkovMaksim" / "Assignment 1" / "20_Code"
BONACKER = SUBS / "BonackerMaurice" / "Assignment1" / "03_code"
GENERATOR = A1 / "06_data" / "supplied" / "generate_orders.py"
OFFICIAL_GENERATOR_SHA = "ef7f31545addf576e6071cc20a5930f3e2ed93bfef96d4968150fad763d7fe7d"
GENERATOR_COPIES = [GENERATOR, SUBS / "VoronkovMaksim" / "Assignment 1" / "20_Code" / "generate_orders.py",
                    SUBS / "BonackerMaurice" / "Assignment1" / "00_instructions" / "generate_orders.py"]
OFFICIAL_SAMPLES = A1 / "06_data" / "supplied"

SCENARIOS = ("buildup", "crowded", "cancel_churn", "sweep", "mixed")
SIZES = (1000, 10000, 100000)
SEEDS = (42, 43, 44)
LEVELS = 1000
ORACLE_MAX_SIZE = 10000
MIN_BLOCK_S = 0.2

# name, module, source dir, class, dispatcher, inspection, source files that define the engine
ENGINE_SPECS = [
    ("E1_voronkov_v2", "order_book_v2", VORONKOV, "OrderBook", "process_event", "inspect_book",
     [VORONKOV / "order_book_v2.py"]),
    ("E2_bonacker_sorted", "lob_b_sorted", BONACKER, "OrderBook", "process_event", "inspect_book",
     [BONACKER / f for f in ("lob_b_sorted.py", "lob_b_common.py", "validation.py")]),
    ("E3_bonacker_heap", "lob_b_heap", BONACKER, "OrderBook", "process_event", "inspect_book",
     [BONACKER / f for f in ("lob_b_heap.py", "lob_b_common.py", "validation.py")]),
    ("E4_buehler_b3r", "lob.book_b3r", A1 / "01_code", "OrderBookB3r", "process", "snapshot",
     [A1 / "01_code" / "lob" / f for f in ("book_b3r.py", "book_b3.py", "book_b.py", "validation.py")]),
]
ORACLE_SPEC = ("A", "lob.book_a", A1 / "01_code", "OrderBookA", "process", "snapshot",
               [A1 / "01_code" / "lob" / f for f in ("book_a.py", "validation.py")])


@dataclass
class Engine:
    name: str
    cls: type
    dispatcher: str
    inspection: str
    sources: list

    def new(self):
        return self.cls()

    def step(self, book):
        return getattr(book, self.dispatcher)

    def snapshot(self, book):
        return getattr(book, self.inspection)()


def _load(spec):
    name, module, folder, cls, dispatcher, inspection, sources = spec
    if str(folder) not in sys.path:
        sys.path.append(str(folder))
    mod = importlib.import_module(module)
    return Engine(name, getattr(mod, cls), dispatcher, inspection, sources)


def load_engines(with_oracle=False):
    engines = [_load(s) for s in ENGINE_SPECS]
    val = sys.modules.get("validation")
    assert val is not None and Path(val.__file__).resolve().parent == BONACKER.resolve(), "module name clash"
    return engines + ([_load(ORACLE_SPEC)] if with_oracle else [])


def read_events(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def normalize(res):
    if res.get("status") == "rejected":
        return {"status": "rejected", "event_id": res.get("event_id")}
    return res


def _short(obj, n=300):
    s = json.dumps(obj, default=str)
    return s if len(s) <= n else s[:n] + "..."


def compare_file(events, engines, snapshots=10):
    """Run all engines in lockstep; the reference is Version A if present, else the first engine."""
    ref = next((i for i, e in enumerate(engines) if e.name == "A"), 0)
    books = [e.new() for e in engines]
    steps = [e.step(b) for e, b in zip(engines, books)]
    active = [i for i in range(len(engines)) if i != ref]
    diffs = []
    stats = dict(accepted=0, rejected=0, cancelled=0, not_found=0, fills=0)
    every = max(1, len(events) // snapshots)

    def book_check(seq, kind):
        want = engines[ref].snapshot(books[ref])
        for j in list(active):
            got = engines[j].snapshot(books[j])
            if got != want:
                k = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
                diffs.append((seq, engines[j].name, kind,
                              f"book rows {len(want)} vs {len(got)}; first diff at row {k}: "
                              f"{_short(want[k:k+1])} vs {_short(got[k:k+1])}"))
                active.remove(j)

    for n, ev in enumerate(events, 1):
        want = normalize(steps[ref](ev))
        st = want.get("status")
        if st == "rejected":
            stats["rejected"] += 1
        else:
            stats["accepted"] += 1
            stats["fills"] += len(want.get("fills", ()))
            if st in ("cancelled", "not_found"):
                stats[st] += 1
        for j in list(active):
            got = normalize(steps[j](ev))
            if got != want:
                diffs.append((ev.get("seq"), engines[j].name, "result", f"{_short(want)} vs {_short(got)}"))
                active.remove(j)
        if n % every == 0 and n != len(events):
            book_check(ev.get("seq"), "book@%d" % n)
    book_check(events[-1].get("seq") if events else None, "final_book")
    final = engines[ref].snapshot(books[ref])
    first = diffs[0] if diffs else (None, "", "", "")
    return dict(status="mismatch" if diffs else "match", reference=engines[ref].name,
                engines=" ".join(e.name for e in engines), events=len(events), **stats,
                final_book_orders=len(final),
                final_bids=sum(1 for r in final if r["side"] == "BUY"),
                first_diff_seq=first[0], first_diff_engine=first[1], first_diff_kind=first[2],
                detail=first[3], all_diffs="; ".join(f"{d[1]}@{d[0]}:{d[2]}" for d in diffs))


# ---------------------------------------------------------------- helpers

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def content_sha(path):
    with gzip.open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def data_path(data_dir, scenario, size, seed):
    return Path(data_dir) / f"{scenario}_{size}_s{seed}.jsonl.gz"


def cells(a):
    return [(sc, n, s) for n in a.sizes for sc in a.scenarios for s in a.seeds]


def guard_outputs(out, names, force):
    out.mkdir(parents=True, exist_ok=True)
    clash = [n for n in names if (out / n).exists()]
    if clash and not force:
        sys.exit(f"refusing to overwrite {', '.join(str(out / n) for n in clash)} (use --force)")
    return [out / n for n in names]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def environment(phase, a, engines):
    srcs = {str(p.relative_to(SUBS)).replace("\\", "/"): sha256(p) for e in engines for p in e.sources}
    return dict(phase=phase, utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                python=platform.python_version(), implementation=platform.python_implementation(),
                executable=sys.executable, platform=platform.platform(), machine=platform.machine(),
                processor=platform.processor(), cpu_count=os.cpu_count(),
                git_head=git("rev-parse", "HEAD"), git_branch=git("rev-parse", "--abbrev-ref", "HEAD"),
                engine_sources_dirty=git("status", "--porcelain", "--", *srcs) or "",
                engine_source_sha256=srcs, generator_sha256=sha256(GENERATOR), gc_enabled=gc.isenabled(),
                min_block_s=MIN_BLOCK_S, argv=sys.argv[1:],
                scenarios=a.scenarios, sizes=a.sizes, seeds=a.seeds, levels=LEVELS)


def verified_events(a, sc, n, s, manifest):
    p = data_path(a.data, sc, n, s)
    want = manifest.get(p.name)
    if want is None or sha256(p) != want:
        sys.exit(f"{p} missing or sha256 differs from data_manifest.csv; run the data phase")
    return read_events(p)


def load_manifest(a):
    path = REVIEW / "results" / "data_manifest.csv"
    if not path.exists():
        sys.exit("results/data_manifest.csv missing; run the data phase first")
    with open(path, encoding="utf-8") as f:
        return {r["file"]: r["sha256"] for r in csv.DictReader(f)}


def replay(step, events):
    for ev in events:
        step(ev)


# ---------------------------------------------------------------- phases

def phase_data(a):
    out = REVIEW / "results"
    manifest_path, gen_path = guard_outputs(out, ["data_manifest.csv", "generator_check.csv"], a.force)
    gen_rows = []
    for p in GENERATOR_COPIES:
        raw = p.read_bytes()
        lf = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
        gen_rows.append(dict(path=str(p.relative_to(SUBS)).replace("\\", "/"), sha256=hashlib.sha256(raw).hexdigest(),
                             sha256_lf=lf, identical_bytes=hashlib.sha256(raw).hexdigest() == OFFICIAL_GENERATOR_SHA,
                             identical_after_crlf_to_lf=lf == OFFICIAL_GENERATOR_SHA))
    write_csv(gen_path, gen_rows)
    if sha256(GENERATOR) != OFFICIAL_GENERATOR_SHA:
        sys.exit("official generator sha256 changed")
    rows = []
    for sc, n, s in cells(a):
        p = data_path(a.data, sc, n, s)
        p.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", str(GENERATOR), "--scenario", sc, "--events", str(n), "--levels",
                        str(LEVELS), "--seed", str(s), "--out", str(p)], check=True, stdout=subprocess.DEVNULL)
        sample = OFFICIAL_SAMPLES / f"{sc}_{n}.jsonl.gz"
        same = content_sha(sample) == content_sha(p) if (s == 42 and sample.exists()) else ""
        rows.append(dict(file=p.name, scenario=sc, size=n, seed=s, levels=LEVELS, events=len(read_events(p)),
                         sha256=sha256(p), content_sha256=content_sha(p), matches_official_sample=same,
                         command=f"python generate_orders.py --scenario {sc} --events {n} --levels {LEVELS} "
                                 f"--seed {s} --out {p.name}"))
        print(f"data {p.name}", flush=True)
    write_csv(manifest_path, rows)


def phase_check(a):
    check_path, env_path = guard_outputs(a.out, ["check.csv", "check_env.json"], a.force)
    manifest = load_manifest(a)
    engines = load_engines(with_oracle=True)
    oracle, peers = engines[-1], engines[:-1]
    rows = []
    jobs = [("worked_example", 6, "-", OFFICIAL_SAMPLES / "worked_example.jsonl")] + \
           [(sc, n, s, None) for sc, n, s in cells(a)]
    for sc, n, s, path in jobs:
        events = read_events(path) if path else verified_events(a, sc, n, s, manifest)
        with_a = n <= ORACLE_MAX_SIZE
        t0 = time.perf_counter()
        row = compare_file(events, peers + ([oracle] if with_a else []))
        fresh = read_events(path) if path else verified_events(a, sc, n, s, manifest)
        rows.append(dict(scenario=sc, size=n, seed=s, oracle_A=with_a, events_unchanged=events == fresh,
                         **row, check_s=round(time.perf_counter() - t0, 3)))
        print(f"check {sc} {n} s{s}: {row['status']} {row['all_diffs']}", flush=True)
    write_csv(check_path, rows)
    env_path.write_text(json.dumps(environment("check", a, engines), indent=2) + "\n")
    bad = [r for r in rows if r["status"] != "match" or not r["events_unchanged"]]
    print(f"check: {len(rows) - len(bad)}/{len(rows)} files match")


def phase_timing(a):
    raw_path, sum_path, env_path = guard_outputs(a.out, ["timing_raw.csv", "timing_summary.csv", "env.json"], a.force)
    manifest = load_manifest(a)
    engines = load_engines()
    env_path.write_text(json.dumps(environment("timing", a, engines), indent=2) + "\n")
    raw, t_start = [], time.perf_counter()
    for ci, (sc, n, s) in enumerate(cells(a)):
        events = verified_events(a, sc, n, s, manifest)
        block, warm = {}, {}
        for e in engines:
            book = e.new()
            gc.collect()
            t0 = time.perf_counter()
            replay(e.step(book), events)
            warm[e.name] = time.perf_counter() - t0
            block[e.name] = max(1, math.ceil(MIN_BLOCK_S / max(warm[e.name], 1e-9)))
            del book
        slowest = max(warm.values())
        reps = a.repeats or (5 if slowest < 1 else 3 if slowest < 60 else 1)
        for r in range(reps):
            k0 = (r + ci) % len(engines)
            for pos, e in enumerate(engines[k0:] + engines[:k0]):
                books = [e.new() for _ in range(block[e.name])]
                gc.collect()
                t0 = time.perf_counter()
                for b in books:
                    replay(e.step(b), events)
                t = time.perf_counter() - t0
                del books
                raw.append(dict(scenario=sc, size=n, seed=s, events=len(events), engine=e.name, repeat=r + 1,
                                position=pos + 1, replays_in_block=block[e.name], block_s=t,
                                replay_s=t / block[e.name], events_per_s=len(events) * block[e.name] / t,
                                warmup_s=warm[e.name]))
        print(f"timing {sc} {n} s{s}: reps={reps} " +
              " ".join(f"{k}={v:.4f}s" for k, v in warm.items()) + f" [{time.perf_counter() - t_start:.0f}s]",
              flush=True)
    write_csv(raw_path, raw)
    summary = []
    for sc, n, s in cells(a):
        group = []
        for e in engines:
            xs = [r["replay_s"] for r in raw if (r["scenario"], r["size"], r["seed"], r["engine"]) == (sc, n, s, e.name)]
            med = statistics.median(xs)
            group.append(dict(scenario=sc, size=n, seed=s, engine=e.name, repeats=len(xs),
                              replays_per_repeat=next(r["replays_in_block"] for r in raw if r["engine"] == e.name
                                                      and (r["scenario"], r["size"], r["seed"]) == (sc, n, s)),
                              median_s=med, min_s=min(xs), max_s=max(xs), spread_pct=100 * (max(xs) - min(xs)) / med,
                              events_per_s_median=n / med))
        best = min(g["median_s"] for g in group)
        for rank, g in enumerate(sorted(group, key=lambda g: g["median_s"]), 1):
            g.update(rank=rank, vs_best=g["median_s"] / best)
        summary += group
    write_csv(sum_path, summary)
    print(f"timing done in {time.perf_counter() - t_start:.0f}s")


def phase_memory(a):
    mem_path, env_path = guard_outputs(a.out, ["memory.csv", "memory_env.json"], a.force)
    manifest = load_manifest(a)
    engines = load_engines()
    env_path.write_text(json.dumps(environment("memory", a, engines), indent=2) + "\n")
    rows, t_start = [], time.perf_counter()
    for ci, (sc, n, s) in enumerate(cells(a)):
        events = verified_events(a, sc, n, s, manifest)
        k0 = ci % len(engines)
        for e in engines[k0:] + engines[:k0]:
            gc.collect()
            tracemalloc.start()
            book = e.new()
            replay(e.step(book), events)
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            rows.append(dict(scenario=sc, size=n, seed=s, events=len(events), engine=e.name,
                             peak_bytes=peak, retained_bytes=current, final_active_orders=len(e.snapshot(book))))
            del book
        print(f"memory {sc} {n} s{s} [{time.perf_counter() - t_start:.0f}s]", flush=True)
    write_csv(mem_path, rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("phase", choices=("data", "check", "timing", "memory"))
    p.add_argument("--out", type=Path, default=REVIEW / "results")
    p.add_argument("--data", type=Path, default=REVIEW / "results" / "data")
    p.add_argument("--scenarios", nargs="+", default=list(SCENARIOS), choices=SCENARIOS)
    p.add_argument("--sizes", nargs="+", type=int, default=list(SIZES))
    p.add_argument("--seeds", nargs="+", type=int, default=list(SEEDS))
    p.add_argument("--repeats", type=int, default=0, help="override the duration rule (smoke test only)")
    p.add_argument("--force", action="store_true", help="overwrite this phase's own files")
    a = p.parse_args(argv)
    a.out = a.out.resolve()
    {"data": phase_data, "check": phase_check, "timing": phase_timing, "memory": phase_memory}[a.phase](a)


if __name__ == "__main__":
    main()
