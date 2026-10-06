"""Everything drawn on and around the circuit: surface, kerbs, chevrons, start
line and the ground it sits on.

None of this takes part in collision. The kerbs sit INSIDE the drivable ribbon
rather than outside it, so widening or restyling them can never change where a
car may drive. Every shape here is plain geometry in world units; `render.py`
is what paints it.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from racing_demo import art, logo
from racing_demo.art import Rgba
from racing_demo.track import TrackGeometry, offset_closed
from racing_demo.tuning import Rgb
from racing_demo.vec import Vec2

#: Kerb stripe length, in centreline samples. Ten units per sample.
KERB_STRIDE = 3
#: Width of the kerb band, in world units.
#:
#: Load-bearing: the boundary contour is a 4-unit ribbon centred on the outline,
#: so it covers the outer 2 units of this band. REQ_KERBS needs 5 units still
#: visible, so this must stay at or above 7.
KERB_WIDTH = 9.0
#: Width of the darker lip just inboard of each kerb.
LIP_WIDTH = 5.0
#: Width of the contour ribbon drawn on each boundary outline.
CONTOUR_WIDTH = 4.0
#: A direction chevron is painted every this many centreline samples.
CHEVRON_EVERY = 14

#: Every layer of the circuit, back to front.
LAYERS = ("scatter", "logo", "surface", "lip", "chevron", "kerb", "start", "boundary", "gate")

Polygon = list[Vec2]
Colour = Rgb | Rgba


@dataclass
class TrackArt:
    """The circuit's drawn shapes, grouped by layer."""

    layers: dict[str, list[tuple[Colour, Polygon]]] = field(default_factory=lambda: {name: [] for name in LAYERS})

    def add(self, layer: str, colour: Colour, polygon: Polygon) -> None:
        self.layers[layer].append((colour, polygon))


def _strip(lo: Sequence[Vec2], hi: Sequence[Vec2], keep: Sequence[bool] | None = None) -> list[Polygon]:
    """A closed quad strip between two equal-length rings.

    `keep` selects which segments are emitted; None emits all of them.
    """
    n = len(lo)
    quads = []
    for i in range(n):
        if keep is not None and not keep[i]:
            continue
        j = (i + 1) % n
        quads.append([lo[i], lo[j], hi[j], hi[i]])
    return quads


# A closed band between two lateral offsets of the centreline.
#
# Positive offsets lie to the left of the forward direction.
# @need:Build a band between two lateral offsets of the centreline, IMPL_ART_BAND, impl, [REQ_KERBS]
def band(track: TrackGeometry, s_lo: float, s_hi: float) -> list[Polygon]:
    lo = offset_closed(track.centreline, track.forward, s_lo)
    hi = offset_closed(track.centreline, track.forward, s_hi)
    return _strip(lo, hi)


# The same band, but only every other run of `stride` samples.
#
# Returns the two halves separately so each can take its own colour.
# @need:Alternate a band between two colours along its arc, IMPL_ART_DASHED_BAND, impl, [REQ_KERBS]
def dashed_band(track: TrackGeometry, s_lo: float, s_hi: float, stride: int) -> tuple[list[Polygon], list[Polygon]]:
    lo = offset_closed(track.centreline, track.forward, s_lo)
    hi = offset_closed(track.centreline, track.forward, s_hi)
    keep_a = [(i // max(stride, 1)) % 2 == 0 for i in range(len(lo))]
    keep_b = [not k for k in keep_a]
    return _strip(lo, hi, keep_a), _strip(lo, hi, keep_b)


def chevrons(track: TrackGeometry, every: int) -> list[Polygon]:
    """Arrow heads painted along the centreline, showing the race direction."""
    out = []
    for i in range(0, len(track.centreline), every):
        c, f = track.centreline[i], track.forward[i]
        left = f.perp()
        # Two bars meeting at a point ahead, like a >
        for side in (1.0, -1.0):
            tip = c + f * 13.0
            tail = c - f * 7.0 + left * (side * 15.0)
            w = (tip - tail).normalize_or_zero().perp() * 2.6
            out.append([tail + w, tail - w, tip - w, tip + w])
    return out


def lcg(state: list[int]) -> float:
    """A tiny deterministic generator, so the infield scatter is the same each run."""
    state[0] = (state[0] * 1664525 + 1013904223) & 0xFFFFFFFF
    return (state[0] >> 8) / 16_777_216.0


def ribbon(points: Sequence[Vec2], thickness: float) -> list[Polygon]:
    """A closed polyline thickened into a drawable ribbon of the given width."""
    n = len(points)
    half = thickness * 0.5
    left, right = [], []
    for i in range(n):
        tangent = (points[(i + 1) % n] - points[(i - 1) % n]).normalize_or_zero()
        side = tangent.perp() * half
        left.append(points[i] + side)
        right.append(points[i] - side)
    return _strip(left, right)


def rectangle(centre: Vec2, along: Vec2, half_along: float, half_across: float) -> Polygon:
    """A rectangle centred on `centre`, its long side `half_along` along `along`."""
    a = along.normalize_or_zero()
    u, v = a * half_along, a.perp() * half_across
    return [centre - u - v, centre + u - v, centre + u + v, centre - u + v]


def hexagon(centre: Vec2, radius: float) -> Polygon:
    return [centre + Vec2.from_angle(math.pi / 2 + k * math.pi / 3) * radius for k in range(6)]


# The start line: a chequer of the two kerb tones, a pattern no other gate has.
# @need:Draw the start line as a chequer no other gate uses, IMPL_ART_START_LINE, impl, [REQ_START_LINE_DISTINCT]
def start_chequer(track: TrackGeometry) -> list[tuple[Rgb, Polygon]]:
    gate = track.gates[0]
    left = gate.forward.perp()
    cols = 9
    cell_across = (gate.half_span * 2.0) / cols
    cell_along = 9.0
    cells = []
    for row in range(2):
        for col in range(cols):
            along = row * cell_along - cell_along * 0.5
            across = (col - (cols - 1) * 0.5) * cell_across
            colour = art.KERB_CREAM if (row + col) % 2 == 0 else art.KERB_RED
            centre = gate.centre + gate.forward * along + left * across
            cells.append((colour, rectangle(centre, gate.forward, cell_along * 0.5, cell_across * 0.5)))
    return cells


# Scatter over the ground, so the infield is not a flat slab.
# @need:Fill the ground outside the circuit, IMPL_ART_INFIELD, impl, [REQ_SURFACE_CONTRAST]
def infield_scatter(track: TrackGeometry) -> list[Polygon]:
    lo, hi = track.envelope_bounds()
    seed = [0x51ED2701]
    out: list[Polygon] = []
    tries = 0
    while len(out) < 46 and tries < 4000:
        tries += 1
        p = Vec2(lo.x + lcg(seed) * (hi.x - lo.x), lo.y + lcg(seed) * (hi.y - lo.y))
        near = track.centreline[track.nearest_index(p)]
        if near.distance(p) < track.half_width + 60.0:
            continue
        out.append(hexagon(p, 9.0 + lcg(seed) * 13.0))
    return out


# Draw the two boundary outlines so the edge of the track is unmistakable.
#
# Centred on the outline, so this 4-unit ribbon eats the outer 2 units of the
# 9-unit kerb beneath it, leaving 7 visible — still above the 5 REQ_KERBS
# requires. Widening it, or narrowing KERB_WIDTH, breaches that silently.
# @need:Draw the contour that separates road from ground, IMPL_ART_CONTOUR, impl, [REQ_SURFACE_CONTRAST]
def boundary_contours(track: TrackGeometry) -> list[Polygon]:
    return ribbon(track.outer, CONTOUR_WIDTH) + ribbon(track.inner, CONTOUR_WIDTH)


# Draw the road and the kerbs along both its edges.
# @need:Draw the road and the kerbs along both its edges, IMPL_ART_TRACK, impl, [REQ_KERBS, REQ_SURFACE_CONTRAST]
def spawn_track_art(track: TrackGeometry) -> TrackArt:
    out = TrackArt()
    hw = track.half_width

    for hexa in infield_scatter(track):
        out.add("scatter", art.FELT_DEEP, hexa)
    for block in logo.spawn_logo(track):
        out.add("logo", art.BRAND_LIME, block)

    # The road itself.
    for quad in band(track, -hw, hw):
        out.add("surface", art.TARMAC, quad)

    # A slightly lighter lip inboard of each kerb, for a little depth.
    for a, b in (
        (hw - KERB_WIDTH - LIP_WIDTH, hw - KERB_WIDTH),
        (-(hw - KERB_WIDTH), -(hw - KERB_WIDTH - LIP_WIDTH)),
    ):
        for quad in band(track, a, b):
            out.add("lip", art.TARMAC_LIP, quad)

    for chevron in chevrons(track, CHEVRON_EVERY):
        out.add("chevron", art.CHEVRON, chevron)

    # Kerbs, inside the drivable ribbon so they change no collider.
    for a, b in ((hw - KERB_WIDTH, hw), (-hw, -(hw - KERB_WIDTH))):
        reds, creams = dashed_band(track, a, b, KERB_STRIDE)
        for quad in reds:
            out.add("kerb", art.KERB_RED, quad)
        for quad in creams:
            out.add("kerb", art.KERB_CREAM, quad)

    for colour, cell in start_chequer(track):
        out.add("start", colour, cell)

    for quad in boundary_contours(track):
        out.add("boundary", art.EDGE_INK, quad)

    # A faint bar on every checkpoint so the circuit is legible. Gate zero is
    # the start chequer, so it gets no plain bar of its own.
    for gate in track.gates[1:]:
        out.add("gate", art.GATE_BAR, rectangle(gate.centre, gate.forward, 2.0, gate.half_span))

    return out
