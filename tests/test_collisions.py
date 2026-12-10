"""The collision check (monitoring/collisions.py) and its place in the summary.

    python -m pytest tests/test_collisions.py
"""
import json
import math
import os
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]
from monitoring.collisions import CAR_LENGTH, CAR_WIDTH, collisions, corners, overlap, sizes_from_executed, trace_from_executed  # noqa: E402

SAVED_RUN = os.path.join(ROOT, "paper_journal", "benchmark", "out", "exp_005_b", "sim_default")


def car(x, y, h=0.0):
    return corners(x, y, h)


def test_overlap_same_lane_bumper_to_bumper():
    assert overlap(car(0, 0), car(CAR_LENGTH - 0.1, 0))
    assert not overlap(car(0, 0), car(CAR_LENGTH + 0.1, 0))


def test_size_per_car():
    """A gap of 0.3 m between CommonRoad cars (4.508 m long) is a collision only for the default size."""
    trace = {"a": [(0, 0.0, 0.0, 0.0, 0.0)], "b": [(0, 4.808, 0.0, 0.0, 0.0)]}
    assert collisions(trace) == {"a/b": 0.0}
    assert collisions(trace, {"a": (4.508, 1.61), "b": (4.508, 1.61)}) == {}


def test_overlap_side_by_side():
    assert overlap(car(0, 0), car(1, CAR_WIDTH - 0.1))
    assert not overlap(car(0, 0), car(0, CAR_WIDTH + 0.1))


def test_overlap_turned_car():
    # a car turned by 90 degrees reaches CAR_LENGTH / 2 sideways
    assert overlap(car(0, 0), car(0, CAR_WIDTH / 2 + CAR_LENGTH / 2 - 0.1, math.pi / 2))
    assert not overlap(car(0, 0), car(0, CAR_WIDTH / 2 + CAR_LENGTH / 2 + 0.1, math.pi / 2))


def test_collisions_first_time_per_pair():
    # b drives into a from behind, they touch from step 3 on. c stays a lane away
    trace = {"a": [(t, 10.0, 0.0, 0.0, 0.0) for t in range(6)],
             "b": [(t, 2.0 * t, 0.0, 0.0, 20.0) for t in range(6)],
             "c": [(t, 10.0, 3.5, 0.0, 0.0) for t in range(6)]}
    assert collisions(trace) == {"a/b": 0.3}


def test_collisions_only_same_time_step():
    # the same place at different times is no collision
    trace = {"a": [(0, 0.0, 0.0, 0.0, 0.0)], "b": [(1, 0.0, 0.0, 0.0, 0.0)]}
    assert collisions(trace) == {}


@pytest.mark.skipif(not os.path.isdir(SAVED_RUN), reason="needs the saved benchmark run")
def test_saved_frenetix_run_matches_summary():
    """exp_005_b: the summary lists the collision the check finds in the executed scenario, with the car size
    stored in the scenario."""
    summary = json.load(open(os.path.join(SAVED_RUN, "summary_log.json")))
    name, found = next(iter(summary["collisions"].items()))
    xml = os.path.join(SAVED_RUN, name, "simulation_00001", "executed_scenario.xml")
    assert collisions(trace_from_executed(xml), sizes_from_executed(xml)) == found


@pytest.mark.skipif(not os.path.isdir(SAVED_RUN), reason="needs the saved benchmark run")
def test_aggregate_adds_collision_fields(tmp_path):
    """The summary of a copied run keeps the verdicts and adds the collision fields."""
    from click.testing import CliRunner
    from monitoring.aggregate_monitoring_results import aggregate_monitoring_results
    before = json.load(open(os.path.join(SAVED_RUN, "summary_log.json")))
    name = before["positive collided traces"][0]
    shutil.copytree(os.path.join(SAVED_RUN, name), tmp_path / name)
    result = CliRunner().invoke(aggregate_monitoring_results, [str(tmp_path)])
    assert result.exit_code == 0, result.output
    after = json.load(open(tmp_path / "summary_log.json"))
    assert after["collisions"] == {name: before["collisions"][name]}
    assert after["num_positive_collided"] == after["num_positive_traces"]
    assert "WARNING" in result.output
