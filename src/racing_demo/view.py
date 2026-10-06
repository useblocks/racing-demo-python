"""Fixed shared framing of the circuit."""

from __future__ import annotations

from dataclasses import dataclass

from racing_demo.track import TrackGeometry
from racing_demo.vec import Vec2

#: Margin added around the outer bounds, as a fraction of the larger dimension.
MARGIN_FRACTION = 0.10

#: Window size the fixed framing is sized for, in pixels.
NOMINAL_VIEWPORT = Vec2(1280.0, 720.0)


# Centre and half-extent of the framed region, from the outer outline bounds.
# @need:Frame the whole confinement envelope plus a margin, IMPL_VIEW_FRAMING, impl, [REQ_BOTH_VISIBLE]
def framing(lo: Vec2, hi: Vec2) -> tuple[Vec2, Vec2]:
    size = hi - lo
    margin = size.max_element() * MARGIN_FRACTION
    centre = (lo + hi) * 0.5
    half_extent = size * 0.5 + Vec2(margin, margin)
    return centre, half_extent


# World units per screen pixel so the framed region fits the viewport.
#
# Whichever dimension is larger relative to the viewport fits exactly, leaving
# surplus visible area on the other axis.
# @need:Scale the framing so the larger dimension fits exactly, IMPL_VIEW_FIT, impl, [REQ_BOTH_VISIBLE]
def fit_scale(half_extent: Vec2, viewport: Vec2) -> float:
    sx = (half_extent.x * 2.0) / max(viewport.x, 1.0)
    sy = (half_extent.y * 2.0) / max(viewport.y, 1.0)
    return max(sx, sy)


@dataclass(frozen=True)
class Camera:
    """Maps world units, y up, onto window pixels, y down."""

    centre: Vec2
    #: World units per pixel.
    scale: float
    viewport: Vec2

    def to_screen(self, p: Vec2) -> tuple[float, float]:
        return (
            (p.x - self.centre.x) / self.scale + self.viewport.x * 0.5,
            self.viewport.y * 0.5 - (p.y - self.centre.y) / self.scale,
        )

    def to_world(self, sx: float, sy: float) -> Vec2:
        return Vec2(
            (sx - self.viewport.x * 0.5) * self.scale + self.centre.x,
            (self.viewport.y * 0.5 - sy) * self.scale + self.centre.y,
        )

    def is_visible(self, p: Vec2) -> bool:
        x, y = self.to_screen(p)
        return 0.0 <= x <= self.viewport.x and 0.0 <= y <= self.viewport.y


# The one shared camera, framed so the whole envelope is visible.
# @need:Place one fixed shared camera over the circuit, IMPL_VIEW_CAMERA, impl, [REQ_BOTH_VISIBLE]
def spawn_camera(track: TrackGeometry, viewport: Vec2 = NOMINAL_VIEWPORT) -> Camera:
    centre, half_extent = framing(*track.envelope_bounds())
    return Camera(centre, fit_scale(half_extent, viewport), viewport)
