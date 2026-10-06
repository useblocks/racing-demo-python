"""The useblocks mark drawn on the ground the circuit encloses.

The mark's shape is brand, not taste, so it is asserted rather than eyeballed:
four blocks set like a pinwheel around an empty centre, each touching the next
only at a corner, slanted at the top-left and bottom-right, and unchanged by a
half turn.
"""

from racing_demo.art import BRAND_LIME, FELT, contrast_ratio
from racing_demo.grid import TRACK_WIDTH, default_control_points
from racing_demo.logo import MARK_HEIGHT, MARK_WIDTH, infield_bounds, mark_blocks, mark_placement
from racing_demo.track import TrackGeometry
from racing_demo.vec import Vec2


def _same(a: Vec2, b: Vec2) -> bool:
    return a.distance(b) < 1e-3


# @need:The mark is four blocks set like a pinwheel around an empty centre, TEST_LOGO_GEOMETRY, test, [REQ_BRAND_LOGO]
def test_the_mark_is_four_blocks_set_like_a_pinwheel_around_an_empty_centre():
    blocks = mark_blocks()
    assert len(blocks) == 4, "four blocks"
    for block in blocks:
        assert len(block) == 4, "each block is a quadrilateral"

    centre = Vec2(MARK_WIDTH, MARK_HEIGHT) * 0.5

    # a half turn about the centre carries every block onto another one
    for block in blocks:
        turned = [centre * 2.0 - p for p in block]
        assert any(all(any(_same(p, q) for q in other) for p in turned) for other in blocks), (
            "a half turn leaves the mark unchanged"
        )

    # each block touches exactly two others, at one corner each, and not the
    # block across the centre from it
    for i, block in enumerate(blocks):
        touching = 0
        for j, other in enumerate(blocks):
            if i == j:
                continue
            shared = sum(1 for p in block if any(_same(p, q) for q in other))
            assert shared <= 1, "two blocks meet at a corner, never along a side"
            touching += shared == 1
        assert touching == 2, "every block touches the two beside it"

    # the centre is empty ground
    for block in blocks:
        lo = Vec2(min(p.x for p in block), min(p.y for p in block))
        hi = Vec2(max(p.x for p in block), max(p.y for p in block))
        assert not (lo.x < centre.x < hi.x and lo.y < centre.y < hi.y), "no block covers the centre"

    # every block has exactly one slanted edge, and the slants sit only at the
    # top-left and bottom-right corners of the mark
    for block in blocks:
        slants = []
        for k in range(4):
            a, b = block[k], block[(k + 1) % 4]
            if abs(a.x - b.x) > 1e-3 and abs(a.y - b.y) > 1e-3:
                slants.append((a + b) * 0.5 - centre)
        assert len(slants) == 1, "one slanted edge per block"
        assert slants[0].x * slants[0].y < 0.0, "the slant cuts the top-left or bottom-right corner"


# @need:The mark reads against the ground it is drawn on, TEST_LOGO_CONTRAST, test, [REQ_BRAND_LOGO]
def test_the_mark_reads_against_the_ground_it_is_drawn_on():
    ratio = contrast_ratio(BRAND_LIME, FELT)
    assert ratio >= 3.0, f"the mark stands {ratio:.2f} to 1 against the ground, floor is 3.0"


# @need:The mark fits inside the ground the circuit encloses, TEST_LOGO_FITS, test, [REQ_BRAND_LOGO]
def test_the_mark_fits_inside_the_ground_the_circuit_encloses():
    track = TrackGeometry.build(default_control_points(), TRACK_WIDTH)
    lo, hi = infield_bounds(track)
    scale, origin = mark_placement(lo, hi)

    assert scale > 0.0, "the mark has a positive size"
    for block in mark_blocks():
        for p in block:
            placed = origin + p * scale
            assert lo.x <= placed.x <= hi.x, "every corner stays within the infield horizontally"
            assert lo.y <= placed.y <= hi.y, "every corner stays within the infield vertically"
