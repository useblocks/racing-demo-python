"""Derived shape of the circuit: outlines, forward directions, checkpoint gates."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from racing_demo.vec import Vec2

#: Spacing at which the closed centreline is resampled, in world units.
RESAMPLE_SPACING = 10.0

#: Number of checkpoint gates laid at equal intervals of arc length.
GATE_COUNT = 12

#: Every corner is rounded to at least this multiple of half the track width.
#:
#: Offsetting a polyline sideways by `d` folds back on itself wherever the
#: centreline turns through a radius smaller than `d`: consecutive offset
#: points move backwards faster than the centreline advances, and the ring
#: crosses itself. Because that same ring becomes the static collider, the fold
#: stands inside the drivable surface as a solid wall. Keeping every corner
#: radius comfortably above `d` is what makes the corridor simple.
MIN_CORNER_RADIUS_FACTOR = 1.3

#: Spacing at which a corner arc is sampled. Must be below `RESAMPLE_SPACING`.
FILLET_ARC_STEP = 2.0


@dataclass(frozen=True)
class Gate:
    """One checkpoint gate, laid perpendicular across the centreline."""

    index: int
    centre: Vec2
    #: Unit forward direction of the track at this gate.
    forward: Vec2
    #: Half the gate's span, equal to half the track width.
    half_span: float


# Resample a closed polyline at a fixed arc-length spacing.
# @need:Resample the centreline to a fixed spacing, IMPL_TRACK_RESAMPLE, impl, [REQ_TRACK_CONFINEMENT]
def resample_closed(control: Sequence[Vec2], spacing: float) -> list[Vec2]:
    assert len(control) >= 3, "a closed centreline needs at least 3 control points"
    assert spacing > 0.0, "spacing must be positive"

    n = len(control)
    total = sum(control[i].distance(control[(i + 1) % n]) for i in range(n))
    count = int(max(round(total / spacing), 3))
    step = total / count

    out = []
    seg = 0
    seg_start = 0.0
    for k in range(count):
        target = k * step
        while True:
            a = control[seg % n]
            b = control[(seg + 1) % n]
            length = a.distance(b)
            if target <= seg_start + length or seg + 1 >= n * 2:
                t = (target - seg_start) / length if length > 0.0 else 0.0
                out.append(a.lerp(b, max(0.0, min(1.0, t))))
                break
            seg_start += length
            seg += 1
    return out


def _signum(v: float) -> float:
    return math.copysign(1.0, v) if v != 0.0 else 0.0


# Round every corner of a closed control polygon with a circular arc.
#
# Returns a denser polygon whose minimum turn radius is `radius`, except where a
# leg is too short to carry two full tangents, in which case the two corners
# sharing that leg are shrunk together until they fit.
# @need:Round every corner so the offset cannot fold inward, IMPL_TRACK_FILLET, impl, [REQ_TRACK_CONFINEMENT]
def fillet_closed(control: Sequence[Vec2], radius: float, arc_step: float) -> list[Vec2]:
    assert len(control) >= 3, "a closed centreline needs at least 3 control points"
    assert radius > 0.0 and arc_step > 0.0
    m = len(control)

    # Signed turn at each vertex: positive turns left.
    turn = []
    for i in range(m):
        u = (control[i] - control[(i - 1) % m]).normalize_or_zero()
        w = (control[(i + 1) % m] - control[i]).normalize_or_zero()
        turn.append(math.atan2(u.cross(w), u.dot(w)))

    # Shrink radii until each leg carries both of its tangents.
    def tangent(r: float, t: float) -> float:
        return r * math.tan(abs(t) * 0.5)

    r = [radius] * m
    for _ in range(64):
        changed = False
        for i in range(m):
            j = (i + 1) % m
            leg = control[i].distance(control[j])
            need = tangent(r[i], turn[i]) + tangent(r[j], turn[j])
            if need > leg * 0.98:
                k = (leg * 0.98) / need
                r[i] *= k
                r[j] *= k
                changed = True
        if not changed:
            break

    out = []
    for i in range(m):
        if abs(turn[i]) < 1e-4:
            out.append(control[i])
            continue
        u = (control[i] - control[(i - 1) % m]).normalize_or_zero()
        t = tangent(r[i], turn[i])
        a = control[i] - u * t
        centre = a + u.perp() * (_signum(turn[i]) * r[i])
        phi0 = (a - centre).to_angle()
        steps = max(math.ceil(r[i] * abs(turn[i]) / arc_step), 2)
        for k in range(steps + 1):
            phi = phi0 + turn[i] * (k / steps)
            out.append(centre + Vec2.from_angle(phi) * r[i])
    return out


def signed_area2(points: Sequence[Vec2]) -> float:
    """Twice the signed area of a closed polygon; positive means counter-clockwise."""
    n = len(points)
    return sum(points[i].cross(points[(i + 1) % n]) for i in range(n))


def forward_directions(points: Sequence[Vec2]) -> list[Vec2]:
    """Unit forward direction at each point of a closed polyline."""
    n = len(points)
    return [(points[(i + 1) % n] - points[(i - 1) % n]).normalize_or_zero() for i in range(n)]


# Offset a closed polyline sideways by `amount` (positive = left of forward).
# @need:Offset the centreline to the confinement envelope, IMPL_TRACK_OFFSET, impl, [REQ_TRACK_CONFINEMENT]
def offset_closed(points: Sequence[Vec2], forward: Sequence[Vec2], amount: float) -> list[Vec2]:
    return [p + f.perp() * amount for p, f in zip(points, forward, strict=True)]


@dataclass(frozen=True)
class TrackGeometry:
    """The circuit: the confinement envelope and everything derived from it."""

    centreline: list[Vec2]
    forward: list[Vec2]
    inner: list[Vec2]
    outer: list[Vec2]
    gates: list[Gate]
    half_width: float

    # Derive the whole circuit from control points and a track width.
    # @need:Derive the envelope and the ordered checkpoint gates, IMPL_TRACK_BUILD, impl, [REQ_CHECKPOINT_SEQUENCE, REQ_TRACK_CONFINEMENT]
    @staticmethod
    def build(control: Sequence[Vec2], width: float) -> TrackGeometry:
        assert width > 0.0, "track width must be positive"
        half_width = width * 0.5

        # Round the corners BEFORE resampling. A bare control polygon has
        # zero-radius corners, and offsetting those by half the track width
        # folds the ring back across the road.
        rounded = fillet_closed(control, half_width * MIN_CORNER_RADIUS_FACTOR, FILLET_ARC_STEP)
        centreline = resample_closed(rounded, RESAMPLE_SPACING)
        forward = forward_directions(centreline)

        # Which side of the forward direction lies outside depends on the
        # winding of the control polygon, so decide it from the geometry rather
        # than assuming, and keep the field names honest.
        left = offset_closed(centreline, forward, half_width)
        right = offset_closed(centreline, forward, -half_width)
        if abs(signed_area2(left)) >= abs(signed_area2(right)):
            outer, inner = left, right
        else:
            outer, inner = right, left

        n = len(centreline)
        gates = []
        for g in range(GATE_COUNT):
            idx = (g * n) // GATE_COUNT
            gates.append(Gate(g, centreline[idx], forward[idx], half_width))

        return TrackGeometry(centreline, forward, inner, outer, gates, half_width)

    def nearest_index(self, p: Vec2) -> int:
        """Index of the resampled centreline point nearest to `p`."""
        best, best_d = 0, math.inf
        px, py = p.x, p.y
        for i, c in enumerate(self.centreline):
            dx, dy = c.x - px, c.y - py
            d = dx * dx + dy * dy
            if d < best_d:
                best, best_d = i, d
        return best

    def forward_at(self, p: Vec2) -> Vec2:
        """Unit forward direction of the track nearest to `p`."""
        return self.forward[self.nearest_index(p)]

    # Axis-aligned bounds of the whole confinement envelope, as `(min, max)`.
    #
    # Both offset rings are included. Which of the two lies outside depends on
    # the winding direction of the centreline, so taking only one of them
    # under-reports the extent and can leave part of the track off screen.
    # @need:Report the outer bounds the camera frames, IMPL_TRACK_BOUNDS, impl, [REQ_BOTH_VISIBLE]
    def envelope_bounds(self) -> tuple[Vec2, Vec2]:
        points = self.outer + self.inner
        lo = Vec2(min(p.x for p in points), min(p.y for p in points))
        hi = Vec2(max(p.x for p in points), max(p.y for p in points))
        return lo, hi
