import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bench"))
import run_review as rr  # noqa: E402

SUPPLIED = rr.A1 / "06_data" / "supplied"


def worked():
    return rr.read_events(SUPPLIED / "worked_example.jsonl")


def test_worked_example_every_engine():
    expected = json.loads((SUPPLIED / "worked_expected.json").read_text())
    for eng in rr.load_engines(with_oracle=True):
        book = eng.new()
        step = eng.step(book)
        results = [step(e) for e in worked()]
        assert rr.normalize(results[-1]) == expected["market_sell_result"], eng.name
        assert eng.snapshot(book) == expected["remaining_orders"], eng.name


def test_all_engines_agree_on_worked_example():
    row = rr.compare_file(worked(), rr.load_engines(with_oracle=True))
    assert row["status"] == "match", row


class _Broken:
    """Wraps the reference engine and alters one fill quantity at a given seq."""

    def __init__(self, base, bad_seq):
        self.name, self.base, self.bad_seq = "broken", base, bad_seq

    def new(self):
        return self.base.new()

    def step(self, book):
        inner = self.base.step(book)

        def f(event):
            res = inner(event)
            if event["seq"] == self.bad_seq and res.get("fills"):
                res = copy.deepcopy(res)
                res["fills"][0]["qty_units"] += 1
            return res
        return f

    def snapshot(self, book):
        return self.base.snapshot(book)


def test_mismatch_reports_first_differing_event():
    engines = rr.load_engines(with_oracle=True)
    ref = next(e for e in engines if e.name == "A")
    row = rr.compare_file(worked(), [ref, _Broken(ref, 6)])
    assert row["status"] == "mismatch"
    assert row["first_diff_seq"] == 6 and row["first_diff_engine"] == "broken"


def test_events_not_mutated_by_engines():
    events = worked()
    before = copy.deepcopy(events)
    rr.compare_file(events, rr.load_engines(with_oracle=True))
    assert events == before
