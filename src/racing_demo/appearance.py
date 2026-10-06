"""The drawn body of a car: hull, forward marker, rear band and outline.

Front and back are carried by two independent cues. The silhouette is a wedge —
pointed at the front, square at the back — which needs no colour at all. On top
of that the forward third takes a marker chosen from the body's own luminance,
and the rear takes the opposite one, so nose and tail sit at opposite ends of
the luminance range for EVERY body colour a presenter can type, not merely for
the shipped defaults.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from racing_demo import CAR_LENGTH, CAR_WIDTH, art
from racing_demo.tuning import Rgb, Tuning
from racing_demo.vec import Vec2

if TYPE_CHECKING:
    from racing_demo.grid import Car

#: How far the outline stands proud of the hull, in world units.
OUTLINE_WIDTH = 2.2

#: Size of the rear band, in world units.
TAIL_DEPTH = 5.5


def hull_points() -> list[Vec2]:
    """The hull outline, in car-local space with +X forward."""
    hl, hw = CAR_LENGTH * 0.5, CAR_WIDTH * 0.5
    return [
        Vec2(hl, 0.0),
        Vec2(hl * 0.65, hw * 0.86),
        Vec2(-hl * 0.18, hw),
        Vec2(-hl, hw * 0.90),
        Vec2(-hl, -hw * 0.90),
        Vec2(-hl * 0.18, -hw),
        Vec2(hl * 0.65, -hw * 0.86),
    ]


# Where the forward third begins, measured along the car's long axis.
# @need:Where the forward third of the body begins, IMPL_CAR_FORWARD_THIRD, impl, [REQ_NOSE_LEGIBLE]
def forward_third_start() -> float:
    return CAR_LENGTH * 0.5 - CAR_LENGTH / 3.0


# The forward marker, spanning exactly the forward third of the hull.
# @need:Build the forward marker over the front third, IMPL_CAR_NOSE_SHAPE, impl, [REQ_CAR_NOSE, REQ_NOSE_LEGIBLE]
def nose_points() -> list[Vec2]:
    hl, hw = CAR_LENGTH * 0.5, CAR_WIDTH * 0.5
    x0 = forward_third_start()
    return [
        Vec2(hl, 0.0),
        Vec2(hl * 0.65, hw * 0.84),
        Vec2(x0, hw * 0.70),
        Vec2(x0, -hw * 0.70),
        Vec2(hl * 0.65, -hw * 0.84),
    ]


def tail_points() -> list[Vec2]:
    """The rear band, a bar across the back of the hull."""
    hl = CAR_LENGTH * 0.5
    centre = -(hl - CAR_LENGTH / 3.0 * 0.62 + 0.5)
    half_depth, half_span = TAIL_DEPTH * 0.5, CAR_WIDTH * 0.86 * 0.5
    return [
        Vec2(centre + half_depth, half_span),
        Vec2(centre - half_depth, half_span),
        Vec2(centre - half_depth, -half_span),
        Vec2(centre + half_depth, -half_span),
    ]


# Push every vertex away from the origin by `amount`, giving an outline.
# @need:Push the hull outward to form the car outline, IMPL_CAR_OUTLINE_SHAPE, impl, [REQ_CAR_SEPARATION]
def outset(points: Iterable[Vec2], amount: float) -> list[Vec2]:
    out = []
    for p in points:
        d = p.length()
        out.append(p * ((d + amount) / d) if d > 1e-9 else p)
    return out


@dataclass
class CarArt:
    """The colours one car's drawn parts currently carry."""

    hull: Rgb
    nose: Rgb
    tail: Rgb
    #: The same for every car, so it is not a matter for the tuning record.
    outline: Rgb = art.EDGE_INK


# Build the drawn parts of one car from its body colour.
#
# The art belongs to the car record itself, so it can never be drawn for one
# car and placed on another.
# @need:Attach the drawn parts to their own car, IMPL_CAR_ART_ATTACH, impl, [REQ_CAR_NOSE, REQ_CAR_SEPARATION, REQ_NOSE_ALIGNED]
def attach_car_art(body: Rgb) -> CarArt:
    return CarArt(hull=body, nose=art.nose_colour(body), tail=art.tail_colour(body))


def place(points: Iterable[Vec2], position: Vec2, heading: float) -> list[Vec2]:
    """Car-local points carried into the world by a body's pose."""
    return [position + p.rotate(heading) for p in points]


# Every drawn part of a car, back to front, placed by the body's own pose.
#
# Every part is rotated by the PHYSICS BODY's angle, never by the direction of
# travel, so the marker always lies over the front of the hull, even while the
# car slides sideways or reverses.
# @need:Place every drawn part by the physics body's own pose, IMPL_CAR_ART_PLACE, impl, [REQ_CAR_NOSE, REQ_CAR_SEPARATION, REQ_NOSE_ALIGNED]
def car_parts(car_art: CarArt, position: Vec2, heading: float) -> list[tuple[Rgb, list[Vec2]]]:
    return [
        (car_art.outline, place(outset(hull_points(), OUTLINE_WIDTH), position, heading)),
        (car_art.hull, place(hull_points(), position, heading)),
        (car_art.tail, place(tail_points(), position, heading)),
        (car_art.nose, place(nose_points(), position, heading)),
    ]


# Whether a drawn colour differs from the one in force.
# @need:Detect a drawn part that is off the colour in force, IMPL_CAR_NEEDS_RETINT, impl, [REQ_COLOUR_LIVE]
def needs_retint(current: Rgb, wanted: Rgb) -> bool:
    return any(abs(c - w) > 1e-4 for c, w in zip(current, wanted, strict=True))


# Re-tints hull, marker and rear band in place when the colour in force changes.
# @need:Re-tint car art in place each frame, IMPL_CAR_RETINT, impl, [REQ_COLOUR_LIVE]
def refresh_car_colours(cars: Sequence[Car], tuning: Tuning) -> None:
    for car in cars:
        want = tuning.player_colours[car.player]
        if needs_retint(car.art.hull, want):
            car.art.hull = want
        if needs_retint(car.art.nose, art.nose_colour(want)):
            car.art.nose = art.nose_colour(want)
        if needs_retint(car.art.tail, art.tail_colour(want)):
            car.art.tail = art.tail_colour(want)
