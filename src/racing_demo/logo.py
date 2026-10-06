"""The useblocks mark, drawn on the ground the circuit encloses.

Four blocks set around an empty centre like the blades of a pinwheel: one
upright block on each side and one level block above and below, each touching
the next only at a corner, with the mark's top-left and bottom-right corners
cut away on a slant. A half turn leaves it unchanged. The corners are the
published mark's own, in its 45 by 40 drawing units.

Built from polygons in code rather than loaded from an image, like every other
piece of art in this project, so the mark carries no asset to go missing.
"""

from __future__ import annotations

from racing_demo.track import TrackGeometry
from racing_demo.vec import Vec2

#: Width of the mark, in the published mark's drawing units.
MARK_WIDTH = 45.0
#: Height of the mark, in the same units.
MARK_HEIGHT = 40.0
#: How much of the infield's tighter dimension the mark spans.
INFIELD_FRACTION = 0.55

#: The four blocks, counter-clockwise, y up, origin at the foot-left of the
#: mark: left, top, right, bottom. Copied from the published mark with its y
#: axis flipped, so it can be checked against the source corner for corner.
BLOCKS = (
    ((0.0, 8.0), (9.0, 8.0), (9.0, 32.0), (0.0, 24.6154)),
    ((9.0, 32.0), (36.0, 32.0), (36.0, 40.0), (17.3077, 40.0)),
    ((36.0, 8.0), (45.0, 15.3846), (45.0, 32.0), (36.0, 32.0)),
    ((9.0, 0.0), (27.6923, 0.0), (36.0, 8.0), (9.0, 8.0)),
)


# The four blocks, in mark units, y up, origin at the foot-left of the mark.
# @need:Build the four blocks of the useblocks mark, IMPL_LOGO_MARK_SHAPE, impl, [REQ_BRAND_LOGO]
def mark_blocks() -> list[list[Vec2]]:
    return [[Vec2(x, y) for x, y in block] for block in BLOCKS]


# Axis-aligned bounds of the inner boundary ring, which is the ground the
# circuit encloses.
# @need:Bound the ground the circuit encloses, IMPL_LOGO_INFIELD_BOUNDS, impl, [REQ_BRAND_LOGO]
def infield_bounds(track: TrackGeometry) -> tuple[Vec2, Vec2]:
    xs = [p.x for p in track.inner]
    ys = [p.y for p in track.inner]
    return Vec2(min(xs), min(ys)), Vec2(max(xs), max(ys))


# Scale and foot-left origin that centre the mark inside the given bounds.
#
# Fits on whichever dimension is tighter, so the mark never spills across the
# road however the control points are redrawn. The centre-screen message is
# drawn straight over this spot, which is why its plate is the darker of the
# two — see `art.OVERLAY_PLATE`.
# @need:Centre and size the mark inside the infield, IMPL_LOGO_PLACEMENT, impl, [REQ_BRAND_LOGO]
def mark_placement(lo: Vec2, hi: Vec2) -> tuple[float, Vec2]:
    span = hi - lo
    scale = min(span.x / MARK_WIDTH, span.y / MARK_HEIGHT) * INFIELD_FRACTION
    centre = (lo + hi) * 0.5
    return scale, centre - Vec2(MARK_WIDTH, MARK_HEIGHT) * (0.5 * scale)


# The mark's four blocks placed on the infield, in world units.
#
# They become decoration only: no physics shape is made from them, so no car
# can be obstructed by the mark.
# @need:Draw the useblocks mark in the brand lime on the infield, IMPL_LOGO_SPAWN, impl, [REQ_BRAND_LOGO]
def spawn_logo(track: TrackGeometry) -> list[list[Vec2]]:
    scale, origin = mark_placement(*infield_bounds(track))
    return [[origin + p * scale for p in block] for block in mark_blocks()]
