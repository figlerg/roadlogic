"""Smoke tests of the journal's benchmark and table scripts, on saved results only.

    python -m pytest tests/test_paper_scripts.py
"""
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "paper_journal", "benchmark")
sys.path[:0] = [ROOT, BENCH, os.path.join(ROOT, "paper_journal", "plots")]


def test_spec_fixes_point_at_the_fixed_specs():
    from run_benchmark import SPEC_FIXES
    spec = open(SPEC_FIXES["exp_001_b"]).read()
    assert "duration: [2s..5s]" in spec


@pytest.mark.parametrize("name", ["speed_reach_target", "speed_rampup_then_hold", "speed_rampup_then_hold_timed"])
def test_speed_examples_start_from_rest(name):
    spec = open(os.path.join(BENCH, "specs", "archive", f"{name}.osc")).read()
    assert re.search(r"speed\(0mps,\s*at:\s*start\)", spec)


@pytest.mark.skipif(not os.path.isdir(os.path.join(BENCH, "out")), reason="needs the saved benchmark run")
def test_paper_tables_rows():
    import paper_tables as T
    head, rows = T.benchmark_rows(T.beamng("2026-12-07_plain"), T.beamng("2026-12-07_variability_all"))
    assert len(rows) == 14 and all(len(r) == len(head) for r in rows)
    assert "Frenetix collisions" in head
    head, rows = T.inconsistent_rows()
    assert rows and all(r[2] != "-" for r in rows)
