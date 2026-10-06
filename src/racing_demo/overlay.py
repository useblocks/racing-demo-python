"""Centre-screen message area.

Exactly one message is drawn at a time, chosen by a strict precedence. The text
is carried on a dark plate: the circuit underneath offers both a dark road and a
light kerb, and text on its own would vanish against one of them.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto

from racing_demo import art
from racing_demo.direction import DirectionMonitor
from racing_demo.director import COUNTDOWN_SECONDS, RaceDirector, RaceState
from racing_demo.tuning import Rgb


class AlertKind(Enum):
    """The messages the overlay can show, highest precedence first."""

    WINNER = auto()
    COUNTDOWN = auto()
    PAUSED = auto()
    WRONG_WAY = auto()
    PRESS_TO_START = auto()
    NONE = auto()


@dataclass(frozen=True)
class Alert:
    """Which message the overlay shows.

    `value` is the player for WINNER and WRONG_WAY, and the seconds left for
    COUNTDOWN.
    """

    kind: AlertKind
    value: int | None = None


# Resolve the single message to draw.
#
# When both players are judged wrong way at once the lower-numbered one is
# named, so the choice is deterministic rather than frame-order dependent.
# @need:Choose the one centre message by strict precedence, IMPL_OVERLAY_PRECEDENCE, impl, [REQ_START_PROMPT, REQ_WINNER_ANNOUNCE, REQ_WRONG_WAY_DISPLAY]
def resolve(state: RaceState, winner: int | None, elapsed: float, monitors: Sequence[DirectionMonitor]) -> Alert:
    if state is RaceState.FINISHED:
        return Alert(AlertKind.WINNER, winner) if winner is not None else Alert(AlertKind.PRESS_TO_START)
    if state is RaceState.MENU:
        return Alert(AlertKind.PRESS_TO_START)
    if state is RaceState.SUSPENDED:
        return Alert(AlertKind.PAUSED)
    if elapsed < COUNTDOWN_SECONDS:
        return Alert(AlertKind.COUNTDOWN, max(math.ceil(COUNTDOWN_SECONDS - elapsed), 1))
    for player, monitor in enumerate(monitors):
        if monitor.wrong_way:
            return Alert(AlertKind.WRONG_WAY, player)
    return Alert(AlertKind.NONE)


# The text for one alert.
# @need:Word each centre message including the controls to press, IMPL_OVERLAY_TEXT, impl, [REQ_RESTART_LABELLED, REQ_START_PROMPT, REQ_WINNER_ANNOUNCE, REQ_WRONG_WAY_DISPLAY]
def alert_text(alert: Alert) -> str:
    if alert.kind is AlertKind.WINNER:
        return f"PLAYER {alert.value + 1} WINS\nSPACE or (A) for a new race"
    if alert.kind is AlertKind.COUNTDOWN:
        return str(alert.value)
    if alert.kind is AlertKind.PAUSED:
        return "PAUSED\nESC or START to resume\nR or SELECT for a new race"
    if alert.kind is AlertKind.WRONG_WAY:
        return f"WRONG WAY  (P{alert.value + 1})"
    if alert.kind is AlertKind.PRESS_TO_START:
        return "PRESS SPACE or (A) TO START THE ROUND"
    return ""


def alert_font_size(alert: Alert) -> int:
    """Font size for one alert. The countdown digit is the loud one."""
    if alert.kind is AlertKind.COUNTDOWN:
        return 96
    if alert.kind is AlertKind.WINNER:
        return 44
    return 34


@dataclass
class AlertOverlay:
    """The single centre-screen message and what it currently shows."""

    text: str = ""
    font_size: int = 34
    text_colour: Rgb = art.OVERLAY_TEXT
    #: The plate behind the text, or None when there is nothing to say.
    plate: Rgb | None = None
    plate_alpha: float = art.OVERLAY_PLATE_ALPHA


# Centre text on a darker plate that carries it.
# @need:Draw centre text on a darker plate that carries it, IMPL_OVERLAY_PLATE, impl, [REQ_OVERLAY_BLACK]
def spawn_overlay() -> AlertOverlay:
    return AlertOverlay(text_colour=art.OVERLAY_TEXT, plate=None, plate_alpha=art.OVERLAY_PLATE_ALPHA)


# Shows exactly one centre-screen message, light on a dark plate.
# @need:Show the resolved message and hide it otherwise, IMPL_OVERLAY_REFRESH, impl, [REQ_OVERLAY_BLACK, REQ_WRONG_WAY_DISPLAY]
def refresh_overlay(overlay: AlertOverlay, director: RaceDirector, monitors: Sequence[DirectionMonitor]) -> None:
    alert = resolve(director.state, director.winner, director.elapsed, monitors)
    overlay.text = alert_text(alert)
    overlay.font_size = alert_font_size(alert)
    # No message, no plate: an empty plate would sit on the track as a
    # meaningless dark rectangle.
    overlay.plate = art.OVERLAY_PLATE if overlay.text else None
