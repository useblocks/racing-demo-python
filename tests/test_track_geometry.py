"""The confinement envelope must be a simple corridor: a boundary may never
stand inside the drivable surface.

Regression. Offsetting a polyline sideways by half the track width folds back
on itself wherever the centreline turns through a radius smaller than that
offset. The folded ring became the static collider, so each fold stood as a
solid wall inside the road: 7 self-crossings, one per corner, the worst eating
69.9 of the 85-unit half-width.
"""

import math

from racing_demo.grid import TRACK_WIDTH, default_control_points
from racing_demo.track import TrackGeometry, signed_area2
from racing_demo.vec import Vec2


def _segments_cross(p: Vec2, p2: Vec2, q: Vec2, q2: Vec2) -> bool:
    """A proper crossing: the open segments meet at a point interior to both."""
    r, s = p2 - p, q2 - q
    denom = r.cross(s)
    if abs(denom) < 1e-12:
        return False
    qp = q - p
    t = qp.cross(s) / denom
    u = qp.cross(r) / denom
    e = 1e-9
    return e < t < 1.0 - e and e < u < 1.0 - e


def _self_crossings(ring: list[Vec2]) -> int:
    n = len(ring)
    hits = 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue  # adjacent across the wrap
            if _segments_cross(ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n]):
                hits += 1
    return hits


def _distance_to_segment(p: Vec2, a: Vec2, b: Vec2) -> float:
    ab = b - a
    l2 = ab.length_squared()
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2)) if l2 > 0.0 else 0.0
    return p.distance(a + ab * t)


def _distance_to_ring(p: Vec2, ring: list[Vec2]) -> float:
    n = len(ring)
    return min(_distance_to_segment(p, ring[i], ring[(i + 1) % n]) for i in range(n))


def _shipped_track() -> TrackGeometry:
    return TrackGeometry.build(default_control_points(), TRACK_WIDTH)


# @need:Neither boundary ring crosses itself, TEST_RINGS_SIMPLE, test, [REQ_TRACK_CONFINEMENT]
def test_neither_boundary_ring_crosses_itself():
    t = _shipped_track()
    assert _self_crossings(t.outer) == 0, "the outer ring folds back on itself"
    assert _self_crossings(t.inner) == 0, "the inner ring folds back on itself"


# @need:No boundary stands inside the drivable surface, TEST_NO_WALL_IN_ROAD, test, [REQ_TRACK_CONFINEMENT]
def test_no_boundary_stands_inside_the_drivable_surface():
    t = _shipped_track()
    # Every point of the centreline must be a full half-width clear of BOTH
    # rings. A fold shows up here as a wall far closer than it should be.
    worst = math.inf
    for c in t.centreline:
        worst = min(worst, _distance_to_ring(c, t.outer), _distance_to_ring(c, t.inner))
    assert worst >= t.half_width * 0.97, (
        f"a boundary comes within {worst:.2f} of the centreline; half width is {t.half_width:.2f}"
    )


# @need:Every corner turns wider than the offset, TEST_CORNER_RADIUS, test, [REQ_TRACK_CONFINEMENT]
def test_every_corner_turns_wider_than_the_offset():
    t = _shipped_track()
    n = len(t.centreline)
    tightest = math.inf
    for i in range(n):
        a, b, c = t.centreline[i - 1], t.centreline[i], t.centreline[(i + 1) % n]
        ab, bc, ca = a.distance(b), b.distance(c), c.distance(a)
        area2 = abs((b - a).cross(c - a))
        if area2 > 1e-6:
            tightest = min(tightest, ab * bc * ca / (2.0 * area2))
    assert tightest > t.half_width, (
        f"tightest turn radius {tightest:.2f} must exceed the offset {t.half_width:.2f}, or the rings fold"
    )


# @need:The outer ring really is the outer one, TEST_OUTER_RING_WINDING, test, [REQ_TRACK_CONFINEMENT]
def test_the_outer_ring_really_is_the_outer_one():
    t = _shipped_track()
    assert abs(signed_area2(t.outer)) > abs(signed_area2(t.inner)), (
        "the rings are named the wrong way round for this winding"
    )
