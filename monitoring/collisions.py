"""Collisions in a simulated trace: the first time two cars' outlines overlap.

The monitor checks the specification, not safety, so a run in which cars overlap can be positive. This check
makes such runs visible, the same way for every simulator: a car is a CAR_LENGTH x CAR_WIDTH rectangle around
its centre, turned by its heading, and two cars collide when their rectangles intersect at a sampled step.
The rectangle is the simulated car's real size: the shape stored in the scenario for CommonRoad runs
(4.508 x 1.61 m for Frenetix), CAR_LENGTH x CAR_WIDTH for BeamNG and CARLA.

A trace is {car: [(time step, x, y, heading, speed), ...]} with steps of 0.1 s, as the BeamNG and CARLA backends
write it. trace_from_executed() reads the same from a CommonRoad executed_scenario.xml (Frenetix runs).
"""
import math

import numpy as np

CAR_LENGTH, CAR_WIDTH = 4.9, 1.9             # the simulated cars (BeamNG etk800, CARLA lincoln mkz) are about
                                              # this big. In BeamNG the CommonRoad shape 4.508 x 1.61 missed a car pushing another
STEP = 0.1                                    # seconds per trace step


def corners(x, y, h, length=None, width=None):
    """The four corners of a car's outline, CAR_LENGTH x CAR_WIDTH unless a size is given."""
    length, width = length or CAR_LENGTH, width or CAR_WIDTH
    c, s = math.cos(h), math.sin(h)
    return np.array([[x + c * dx - s * dy, y + s * dx + c * dy]
                     for dx, dy in ((length / 2, width / 2), (length / 2, -width / 2),
                                    (-length / 2, -width / 2), (-length / 2, width / 2))])


def overlap(a, b):
    """Two convex polygons intersect (separating axis test)."""
    for poly in (a, b):
        for i in range(len(poly)):
            edge = poly[(i + 1) % len(poly)] - poly[i]
            axis = np.array([-edge[1], edge[0]])
            pa, pb = a @ axis, b @ axis
            if pa.max() < pb.min() or pb.max() < pa.min():
                return False
    return True


def collisions(trace, sizes=None):
    """The first time [s] each pair of cars overlaps, as {"car_a/car_b": t}. Only pairs that touch at some
    point. Rows of two cars are compared by time step. sizes: {car: (length, width)}, CAR_LENGTH x CAR_WIDTH
    for cars not in it."""
    sizes = sizes or {}
    names, out = list(trace), {}
    for i, a in enumerate(names):
        rows_b = {b: {r[0]: r for r in trace[b]} for b in names[i + 1:]}
        for b in names[i + 1:]:
            for ra in trace[a]:
                rb = rows_b[b].get(ra[0])
                if rb is not None and abs(ra[1] - rb[1]) < CAR_LENGTH + 1 and overlap(corners(*ra[1:4], *sizes.get(a, ())),
                                                                                 corners(*rb[1:4], *sizes.get(b, ()))):
                    out[f"{a}/{b}"] = round(ra[0] * STEP, 1)
                    break
    return out


def trace_from_executed(xml_file):
    """{car id: [(time step, x, y, heading, speed), ...]} of every dynamic obstacle in a CommonRoad scenario."""
    from commonroad.common.file_reader import CommonRoadFileReader
    scenario, _ = CommonRoadFileReader(xml_file).open()
    trace = {}
    for ob in scenario.dynamic_obstacles:
        states = [ob.initial_state] + (list(ob.prediction.trajectory.state_list) if ob.prediction else [])
        trace[str(ob.obstacle_id)] = [(s.time_step, float(s.position[0]), float(s.position[1]),
                                       float(getattr(s, "orientation", 0.0)), float(getattr(s, "velocity", 0.0)))
                                      for s in states]
    return trace


def sizes_from_executed(xml_file):
    """{car id: (length, width)} of every dynamic obstacle in a CommonRoad scenario, its stored shape."""
    from commonroad.common.file_reader import CommonRoadFileReader
    scenario, _ = CommonRoadFileReader(xml_file).open()
    return {str(ob.obstacle_id): (ob.obstacle_shape.length, ob.obstacle_shape.width)
            for ob in scenario.dynamic_obstacles if hasattr(ob.obstacle_shape, "length")}
