"""The monitor fixes from CODE_REVIEW.md: strict < and > (S1), != without a crash (S2), and keeps in a
composition's with block (S3).

    python -m pytest tests/test_monitor_fixes.py
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "monitoring", "syma"), os.path.join(ROOT, "monitoring", "syma-arv")]
from monitoring.Monitor import (TolerantBooleanEvaluator, convert_absolute_constraint,  # noqa: E402
                                convert_relative_constraint, covered_locations)
from planning.intermediate_structure.Constraint import (AbsoluteConstraint, Modifier, Relation,  # noqa: E402
                                                        RelativeConstraint)
from planning.intermediate_structure.TranslationGraph import flatten_node  # noqa: E402

E = TolerantBooleanEvaluator()


def holds(node, valuation):
    return not E.visit(node, [valuation])


def test_left_of_needs_another_lane():
    c = RelativeConstraint("ego", "car1", Modifier.LANE, Relation.L)
    n = convert_relative_constraint(c)
    assert not holds(n, {c.exp1: 1, c.exp2: 1})
    assert holds(n, {c.exp1: 0, c.exp2: 1})


def test_faster_than_is_strict():
    c = RelativeConstraint("ego", "car1", Modifier.SPEED, Relation.G)
    n = convert_relative_constraint(c)
    assert not holds(n, {c.exp1: 5.0, c.exp2: 5.0})
    assert holds(n, {c.exp1: 5.01, c.exp2: 5.0})


def test_leq_keeps_its_slack():
    c = AbsoluteConstraint("car1", Modifier.POSITION, Relation.LEQ, 10)
    assert holds(convert_absolute_constraint(c), {c.exp: 10.0005})


@pytest.mark.parametrize("modifier, value, ok, not_ok", [
    (Modifier.LANE, 2, 1, 2),
    (Modifier.SPEED, 6, 7.0, 6.3),       # within the equality tolerance counts as equal
    (Modifier.POSITION, 20, 21.0, 19.8),
])
def test_unequal(modifier, value, ok, not_ok):
    c = AbsoluteConstraint("car1", modifier, Relation.INEQ, value)
    n = convert_absolute_constraint(c)
    assert holds(n, {c.exp: ok})
    assert not holds(n, {c.exp: not_ok})


def test_relative_unequal():
    c = RelativeConstraint("ego", "car1", Modifier.LANE, Relation.INEQ)
    n = convert_relative_constraint(c)
    assert holds(n, {c.exp1: 1, c.exp2: 2})
    assert not holds(n, {c.exp1: 2, c.exp2: 2})


def graph_of(spec):
    """The translation graph of a spec, parsed as the monitor parses it."""
    from antlr4 import CommonTokenStream, FileStream
    from planning.misc.errors import HardSyntaxErrorStrategy
    from planning.parse.generated.openscenario2Lexer import openscenario2Lexer
    from planning.parse.generated.openscenario2Parser import openscenario2Parser
    from planning.parse.TranslationGraphVisitor import TranslationGraphVisitor
    parser = openscenario2Parser(CommonTokenStream(openscenario2Lexer(FileStream(spec))))
    parser._errHandler = HardSyntaxErrorStrategy()
    return TranslationGraphVisitor().visit(parser.osc_file())


def test_composition_keep_covers_its_members_only():
    G = graph_of(os.path.join(ROOT, "tests", "keep_composition_scope.osc"))
    (inv,) = G.invariants
    covered = {label for node in covered_locations(inv, G.graph.nodes) for label in flatten_node(node)}
    assert {"A0.drive", "A1.drive"} <= covered
    assert "B.drive" not in covered


def test_composition_modifier_is_rejected(tmp_path):
    spec = open(os.path.join(ROOT, "tests", "keep_composition_scope.osc")).read()
    spec = spec.replace("            keep(car1.lane == 1)", "            lane(1, at: end)")
    path = tmp_path / "modifier.osc"
    path.write_text(spec)
    with pytest.raises(NotImplementedError):
        graph_of(str(path))
