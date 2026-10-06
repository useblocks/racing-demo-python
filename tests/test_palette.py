"""The palette must satisfy the contrast floors the requirements state.

These are not taste checks. Three colours each standing 3.0 to 1 from the other
two must span nearly the whole luminance range, so the region palette is forced
by arithmetic, and an innocent-looking recolour can silently break it. An
earlier candidate palette failed three of these checks at once.
"""

import math

import pytest

from racing_demo import CAR_LENGTH
from racing_demo.appearance import (
    OUTLINE_WIDTH,
    attach_car_art,
    car_parts,
    forward_third_start,
    hull_points,
    nose_points,
    outset,
)
from racing_demo.art import (
    BRAND_INK,
    BRAND_LIME,
    EDGE_INK,
    FELT,
    FELT_DEEP,
    KERB_CREAM,
    KERB_RED,
    OVERLAY_PLATE,
    OVERLAY_PLATE_ALPHA,
    OVERLAY_TEXT,
    TARMAC,
    TARMAC_LIP,
    composite_over,
    contrast_ratio,
    nose_colour,
    panel_plate,
    relative_luminance,
    tail_colour,
)
from racing_demo.vec import Vec2


def _colour_cube(n: int):
    """Every colour of an n-by-n-by-n grid spanning the whole sRGB cube."""
    for i in range(n):
        for j in range(n):
            for k in range(n):
                yield (i / (n - 1), j / (n - 1), k / (n - 1))


def _scene_colours():
    """Every colour the circuit can present beneath a plate."""
    return [TARMAC, TARMAC_LIP, FELT, FELT_DEEP, EDGE_INK, KERB_RED, KERB_CREAM]


# @need:Road ground and boundary stand apart, TEST_REGION_CONTRAST, test, [REQ_SURFACE_CONTRAST]
@pytest.mark.parametrize(
    ("name", "a", "b"),
    [
        ("road vs ground", TARMAC, FELT),
        ("road vs boundary", TARMAC, EDGE_INK),
        ("ground vs boundary", FELT, EDGE_INK),
    ],
)
def test_the_three_regions_stand_apart(name, a, b):
    r = contrast_ratio(a, b)
    assert r >= 3.0, f"{name} is only {r:.2f}:1, the floor is 3.0:1"


# @need:Kerb pair reads against itself and the road, TEST_KERB_CONTRAST, test, [REQ_KERBS]
def test_the_kerbs_read_against_each_other_and_the_road():
    assert contrast_ratio(KERB_RED, KERB_CREAM) >= 3.0
    assert contrast_ratio(KERB_RED, TARMAC) >= 3.0
    assert contrast_ratio(KERB_CREAM, TARMAC) >= 3.0


# @need:Both start-line tones stand off the road, TEST_START_LINE_CONTRAST, test, [REQ_START_LINE_DISTINCT]
def test_both_start_line_tones_stand_off_the_road():
    # The start chequer uses the two kerb tones.
    assert contrast_ratio(KERB_CREAM, TARMAC) >= 3.0
    assert contrast_ratio(KERB_RED, TARMAC) >= 3.0


# @need:Car outline stands off the road, TEST_CAR_OUTLINE_CONTRAST, test, [REQ_CAR_SEPARATION]
def test_the_car_outline_stands_off_the_road():
    assert contrast_ratio(EDGE_INK, TARMAC) >= 2.0


# @need:Forward marker contrasts with every body colour, TEST_MARKER_CONTRAST, test, [REQ_CAR_NOSE]
def test_the_forward_marker_contrasts_with_every_possible_body_colour():
    """The load-bearing one. A single fixed marker tint cannot contrast with
    every body colour — a near-white car defeats a near-white nose, which is
    exactly how an earlier candidate scheme failed at 1.00:1. Sweeping the whole
    cube is what proves the adaptive choice holds.
    """
    worst, worst_at, worst_gap = math.inf, None, math.inf
    for body in _colour_cube(26):
        r = contrast_ratio(nose_colour(body), body)
        if r < worst:
            worst, worst_at = r, body
        worst_gap = min(worst_gap, contrast_ratio(nose_colour(body), tail_colour(body)))
    assert worst >= 3.0, f"marker vs body falls to {worst:.2f}:1 at body {worst_at}; the floor is 3.0:1"
    assert worst_gap >= 3.0, f"nose vs tail falls to {worst_gap:.2f}:1; front and back must stay tellable apart"


# @need:Forward marker spans exactly the forward third, TEST_MARKER_SPAN, test, [REQ_CAR_NOSE, REQ_NOSE_LEGIBLE]
def test_the_forward_marker_fills_the_forward_third_and_no_more():
    nose = nose_points()
    front = max(p.x for p in nose)
    back = min(p.x for p in nose)
    span = front - back

    # At least a third of the body length along the long axis.
    assert span >= CAR_LENGTH / 3.0 - 1e-3, f"marker spans {span:.2f}, needs at least {CAR_LENGTH / 3.0:.2f}"
    # And nothing of it on the rear two thirds.
    assert back >= forward_third_start() - 1e-3, (
        f"marker reaches back to {back:.2f}, past the forward third at {forward_third_start():.2f}"
    )
    # Nor beyond the hull.
    assert front <= max(p.x for p in hull_points()) + 1e-3, "marker overhangs the hull"

    # The outline stands proud far enough to read as a border.
    hull = hull_points()
    for h, o in zip(hull, outset(hull, OUTLINE_WIDTH), strict=True):
        assert o.length() - h.length() >= 1.5 - 1e-3, f"outline is only {o.length() - h.length():.2f} wide"


# @need:The drawn marker sits in the body's own forward third at any heading, TEST_MARKER_MESH_BOUNDS, test, [REQ_NOSE_ALIGNED, REQ_NOSE_LEGIBLE]
def test_the_drawn_marker_covers_only_the_forward_third_at_any_heading():
    """What is checked is the marker AS PAINTED: placed in the world by the car
    body's own pose, then measured back along that body's long axis. A marker
    that followed the direction of travel instead of the body, or that was
    placed from the wrong origin, would reach back past the forward third.
    """
    car_art = attach_car_art((0.9, 0.2, 0.2))
    position = Vec2(120.0, -45.0)
    for step in range(16):
        heading = step * math.tau / 16
        parts = car_parts(car_art, position, heading)
        nose = next(polygon for colour, polygon in parts if colour == car_art.nose)
        axis = Vec2.from_angle(heading)
        along = [(p - position).dot(axis) for p in nose]
        assert min(along) >= forward_third_start() - 1e-3, (
            f"at heading {heading:.2f} the marker reaches back to {min(along):.2f}, "
            f"past the forward third at {forward_third_start():.2f}"
        )
        assert max(along) - min(along) >= CAR_LENGTH / 3.0 - 1e-3, "the marker keeps its length at every heading"


# @need:Translucent overlay plate still carries its own text, TEST_OVERLAY_PLATE_CONTRAST, test, [REQ_OVERLAY_BLACK]
def test_the_translucent_overlay_plate_still_carries_its_own_text():
    """The overlay plate is partly transparent, so the floor binds the colour it
    COMPOSITES to, not the colour it is given. A plate that cleared 7:1 on its
    own values could still fail once a light kerb showed through it.
    """
    worst, worst_over = math.inf, None
    for bg in _scene_colours():
        r = contrast_ratio(composite_over(OVERLAY_PLATE, OVERLAY_PLATE_ALPHA, bg), OVERLAY_TEXT)
        if r < worst:
            worst, worst_over = r, bg
    assert worst >= 7.0, f"over {worst_over} the plate composites to only {worst:.2f}:1 against its text; floor is 7.0"

    # and the plate is the DARKER of the two, which is what keeps the useblocks
    # mark on the ground beneath it from being washed out by the message
    assert relative_luminance(OVERLAY_PLATE) < relative_luminance(OVERLAY_TEXT), (
        "the plate must be darker than its own text"
    )


# @need:Readout plate contrasts with any player colour, TEST_PANEL_PLATE_CONTRAST, test, [REQ_PANEL_PLATE]
def test_a_readout_plate_contrasts_with_any_player_colour():
    """The readout takes the player's own colour, which is unconstrained, so no
    single fixed plate can carry it: a near-white readout defeats a near-white
    plate. Sweeping the cube is what proves the adaptive choice holds.
    """
    worst, worst_at = math.inf, None
    for text in _colour_cube(26):
        r = contrast_ratio(panel_plate(text), text)
        if r < worst:
            worst, worst_at = r, text
    assert worst >= 4.5, f"the readout plate falls to {worst:.2f}:1 at {worst_at}; floor is 4.5"


# @need:A translucent readout plate could not hold that floor, TEST_PANEL_PLATE_OPAQUE, test, [REQ_PANEL_PLATE]
def test_a_translucent_readout_plate_could_not_hold_that_floor():
    """Why the readout plate is opaque, recorded as a test rather than a
    comment: at even nine tenths opacity the guarantee is gone.
    """
    worst = math.inf
    for text in _colour_cube(14):
        for bg in _scene_colours():
            faded = composite_over(panel_plate(text), 0.90, bg)
            worst = min(worst, contrast_ratio(faded, text))
    assert worst < 4.5, f"a 0.90-opacity plate reached {worst:.2f}:1, so the opacity requirement could be relaxed"


# @need:The circuit carries the two published brand colours, TEST_BRAND_COLOURS, test, [REQ_BRAND_PALETTE]
def test_the_circuit_carries_the_two_published_brand_colours():
    # The ink and the lime of the published ubCode product mark. These are not
    # taste values — REQ_BRAND_PALETTE fixes them, so a recolour that drifts
    # away from the mark fails here rather than shipping quietly.
    assert BRAND_INK == (0.110, 0.110, 0.110), "brand ink"
    assert BRAND_LIME == (0.894, 1.000, 0.243), "brand lime"

    # and they are what the surface and the boundary actually take
    assert TARMAC == BRAND_INK, "the drivable surface takes the brand ink"
    assert EDGE_INK == BRAND_LIME, "the boundary takes the brand lime"
