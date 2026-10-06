"""Persistent corner readout, one per player."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from racing_demo import art
from racing_demo.director import RaceDirector
from racing_demo.ledger import LapLedger
from racing_demo.track import GATE_COUNT
from racing_demo.tuning import PLAYER_COUNT, Rgb, Tuning

#: Readout text size, in pixels.
PANEL_FONT_SIZE = 22


@dataclass
class StatusPanel:
    """One corner readout and what it currently shows."""

    #: Player one takes the top-left corner, player two the top-right.
    player: int
    text: str
    text_colour: Rgb
    plate: Rgb
    border: Rgb


# The text a panel shows.
# @need:Format a player's lap and checkpoint readout, IMPL_PANEL_TEXT, impl, [REQ_COLOUR_HUD]
def panel_text(player: int, credited: int, required: int, cleared: int, gates: int) -> str:
    return f"P{player + 1}  Lap {credited}/{required}\nCP {cleared}/{gates}"


# One opaque readout plate per player corner.
# @need:Place one opaque readout plate per player corner, IMPL_PANEL_SPAWN, impl, [REQ_PANEL_PLATE]
def spawn_panels() -> list[StatusPanel]:
    white = (1.0, 1.0, 1.0)
    return [
        StatusPanel(player, panel_text(player, 0, 3, 0, GATE_COUNT), white, art.PANEL_PLATE_DARK, white)
        for player in range(PLAYER_COUNT)
    ]


# Redraws each panel, taking its colour from the same value the car body uses.
# @need:Draw each readout in its own player's colour, IMPL_PANEL_REFRESH, impl, [REQ_COLOUR_HUD, REQ_PANEL_PLATE]
def refresh_panels(
    panels: Sequence[StatusPanel],
    tuning: Tuning,
    ledgers: Sequence[LapLedger],
    director: RaceDirector,
) -> None:
    for panel in panels:
        ledger = ledgers[panel.player]
        panel.text = panel_text(
            panel.player,
            ledger.credited_laps,
            max(director.laps_required, tuning.laps_to_win),
            ledger.cleared_this_lap,
            GATE_COUNT,
        )
        colour = tuning.player_colours[panel.player]
        panel.text_colour = colour
        # The plate is chosen against the readout's own colour, because that
        # colour is whatever the presenter typed. The border takes the player's
        # own colour so the badge reads as theirs at a glance.
        panel.plate = art.panel_plate(colour)
        panel.border = colour
