"""The palette, and the colours derived from a player's own car colour.

Every fixed pairing in here is checked against the specification's contrast
floors by `tests/test_palette.py`, using the same WCAG 2.1 ratio the
requirements name. The values are not a matter of taste alone: the three region
colours in particular are forced apart by arithmetic, because three colours
each standing 3.0 to 1 from the other two must span nearly the whole luminance
range.
"""

from __future__ import annotations

from racing_demo.tuning import Rgb

Rgba = tuple[float, float, float, float]

# The ubCode brand ink, and the drivable surface. The darkest of the three
# regions. Fixed by REQ_BRAND_PALETTE: this is the ink of the product mark.
# @need:The ubCode brand ink the drivable surface takes, IMPL_BRAND_INK, impl, [REQ_BRAND_PALETTE]
BRAND_INK: Rgb = (0.110, 0.110, 0.110)
# The ubCode brand lime. Fixed by REQ_BRAND_PALETTE: the lime of the mark.
# @need:The ubCode brand lime the boundary takes, IMPL_BRAND_LIME, impl, [REQ_BRAND_PALETTE]
BRAND_LIME: Rgb = (0.894, 1.000, 0.243)

#: The drivable surface. The darkest of the three regions.
TARMAC: Rgb = BRAND_INK
#: A slightly lighter lip just inboard of each kerb, for depth.
TARMAC_LIP: Rgb = (0.17, 0.17, 0.17)
#: The ground outside the circuit. The middle region.
#:
#: Pinning the road to the brand ink and the contour to the brand lime leaves
#: the ground a window of exactly one luminance band: it must clear 3.0 to 1
#: above the ink AND stay 3.0 to 1 below the lime, which is relative luminance
#: 0.135 to 0.261. This value sits at 0.185, near the middle of that window, at
#: 3.82 to 1 over the road and 3.97 to 1 under the contour.
FELT: Rgb = (0.30, 0.52, 0.23)
#: A darker green used for scatter, so the infield is not a flat slab.
FELT_DEEP: Rgb = (0.23, 0.40, 0.18)
#: The contour drawn between road and ground. The lightest of the three, and
#: the brand lime.
#:
#: The three region colours sit in a chain: road 3.82 to 1 under the ground,
#: ground 3.97 to 1 under the contour, road 15.14 to 1 under the contour. The
#: two ends are brand-fixed, so the ground is the only one with any freedom
#: left, and the headroom above is what it has.
EDGE_INK: Rgb = BRAND_LIME

#: Kerb stripes, and the start line's chequer.
KERB_RED: Rgb = (0.92, 0.32, 0.22)
KERB_CREAM: Rgb = (0.99, 0.96, 0.88)

#: Direction chevrons painted on the road, in the brand lime.
CHEVRON: Rgba = (0.894, 1.000, 0.243, 0.22)
#: The faint bar marking every checkpoint gate other than the start line.
GATE_BAR: Rgba = (1.0, 0.95, 0.84, 0.16)

#: Centre-screen message text, in the brand lime.
#:
#: Light on a dark plate rather than the other way round: the useblocks mark is
#: drawn on the ground at the centre of the circuit, which is exactly where this
#: message lands, and a light plate washed the mark out.
OVERLAY_TEXT: Rgb = BRAND_LIME
#: The plate behind it, which is what keeps the text legible over any part of
#: the circuit.
OVERLAY_PLATE: Rgb = BRAND_INK

#: How opaque that plate is.
#:
#: The floor binds the colour the plate COMPOSITES to, not the colour it is
#: given, so the alpha is part of the guarantee. pygame blends on the stored
#: sRGB values (see `composite_over`), and at this value the worst case over
#: every colour the circuit presents is the cream kerb, at 13.3 to 1 against the
#: text, comfortably above the 7.0 floor. It also darkens the useblocks mark
#: beneath the plate far enough that the message reads as a panel laid across
#: the logo rather than merging into it.
OVERLAY_PLATE_ALPHA = 0.95

#: The two plates a player readout may sit on.
#:
#: Pure white and pure black, because they are the pair that maximises the
#: worst case: the readout takes the player's own colour, which is
#: unconstrained, so the plate must be chosen against it.
PANEL_PLATE_LIGHT: Rgb = (1.0, 1.0, 1.0)
PANEL_PLATE_DARK: Rgb = (0.0, 0.0, 0.0)

#: Readout luminance at which the plate flips from light to dark.
#:
#: The split where the two branches meet, so neither is the weak one: below it
#: the white plate is the tighter constraint, above it the black. It holds the
#: worst case at 4.58 to 1 across the whole colour cube.
PANEL_PLATE_SPLIT = 0.179

#: A car marker colour for a dark body.
MARK_LIGHT: Rgb = (0.99, 0.97, 0.92)
#: A car marker colour for a light body.
MARK_DARK: Rgb = (0.07, 0.07, 0.09)

#: Body luminance at which the marker flips from light to dark.
#:
#: A single fixed tint cannot contrast with every possible body colour: a
#: near-white car defeats a near-white nose. Choosing between two fixed markers
#: on the body's own luminance is what makes the 3.0 to 1 floor hold for EVERY
#: colour a presenter can type, verified exhaustively in `tests/test_palette.py`.
BODY_LUMINANCE_SPLIT = 0.18


def to_rgb255(c: Rgb) -> tuple[int, int, int]:
    """An sRGB triple in ``0.0 ..= 1.0`` as the 8-bit triple pygame draws with."""
    return (round(c[0] * 255), round(c[1] * 255), round(c[2] * 255))


def to_rgba255(c: Rgba) -> tuple[int, int, int, int]:
    return (round(c[0] * 255), round(c[1] * 255), round(c[2] * 255), round(c[3] * 255))


def linearise(c: float) -> float:
    """One channel of the WCAG relative-luminance transfer function."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def delinearise(v: float) -> float:
    """The inverse of `linearise`."""
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1.0 / 2.4) - 0.055


def relative_luminance(c: Rgb) -> float:
    """WCAG 2.1 relative luminance of an sRGB triple."""
    return 0.2126 * linearise(c[0]) + 0.7152 * linearise(c[1]) + 0.0722 * linearise(c[2])


def contrast_ratio(a: Rgb, b: Rgb) -> float:
    """The contrast ratio the requirements name: ``(L1 + 0.05) / (L2 + 0.05)``."""
    la, lb = relative_luminance(a), relative_luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def composite_over(fg: Rgb, alpha: float, bg: Rgb) -> Rgb:
    """Composite `fg` at `alpha` over `bg`, the way the renderer blends.

    pygame mixes the stored sRGB values directly, channel by channel, with no
    conversion to linear light. A contrast figure worked out any other way would
    not be the one that reaches the screen.
    """

    def mix(f: float, b: float) -> float:
        return alpha * f + (1.0 - alpha) * b

    return (mix(fg[0], bg[0]), mix(fg[1], bg[1]), mix(fg[2], bg[2]))


def panel_plate(text: Rgb) -> Rgb:
    """The plate a readout in `text` should sit on."""
    return PANEL_PLATE_DARK if relative_luminance(text) >= PANEL_PLATE_SPLIT else PANEL_PLATE_LIGHT


def nose_colour(body: Rgb) -> Rgb:
    """The forward-marker colour for a given body colour."""
    return MARK_DARK if relative_luminance(body) >= BODY_LUMINANCE_SPLIT else MARK_LIGHT


def tail_colour(body: Rgb) -> Rgb:
    """The rear-band colour: always the opposite of the nose.

    Front and back sit at opposite ends of the luminance range whatever the body
    colour is.
    """
    return MARK_LIGHT if relative_luminance(body) >= BODY_LUMINANCE_SPLIT else MARK_DARK
