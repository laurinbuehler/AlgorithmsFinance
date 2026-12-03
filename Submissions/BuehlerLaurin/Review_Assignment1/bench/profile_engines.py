"""cProfile of one replay per engine (not part of the measurement) -> results/profile_<engine>.txt."""
import sys

sys.dont_write_bytecode = True

import cProfile
import io
import pstats
from pathlib import Path

import run_review as rr

CELL = ("buildup", 100000, 42)
TOP = 15


def main():
    out = rr.REVIEW / "results"
    events = rr.read_events(rr.data_path(rr.REVIEW / "results" / "data", *CELL))
    for e in rr.load_engines():
        book = e.new()
        step = e.step(book)
        prof = cProfile.Profile()
        prof.enable()
        rr.replay(step, events)
        prof.disable()
        buf = io.StringIO()
        st = pstats.Stats(prof, stream=buf)
        st.strip_dirs().sort_stats("tottime").print_stats(TOP)
        Path(out / f"profile_{e.name}.txt").write_text(
            f"cProfile, {e.name}, {CELL[0]}_{CELL[1]}_s{CELL[2]}, one replay, sorted by tottime (profiler overhead "
            f"inflates call-heavy code; use for shares, not for runtime)\n" + buf.getvalue(), encoding="utf-8")
        print(e.name, f"{st.total_tt:.3f}s profiled")


if __name__ == "__main__":
    main()
