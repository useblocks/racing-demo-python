"""Tuning record: every presenter-editable value, and its validation."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field, replace

#: A single RGB colour, each component in ``0.0 ..= 1.0``.
Rgb = tuple[float, float, float]

#: The game supports exactly two players.
PLAYER_COUNT = 2


class TuningError(Exception):
    """Why a candidate tuning document was rejected."""


class ParseError(TuningError):
    """The document is not well formed, or does not have the expected shape."""


class OutOfRange(TuningError):
    """A value is present but outside its permitted range."""

    def __init__(self, field_name: str) -> None:
        super().__init__(f"{field_name} is out of range")
        self.field = field_name


def _bootstrap_colours() -> tuple[Rgb, Rgb]:
    return ((0.90, 0.22, 0.21), (0.20, 0.51, 0.90))


@dataclass(frozen=True)
class Tuning:
    """The complete set of presenter-editable values.

    Exactly two player colours, because the game supports exactly two players.
    The defaults are bootstrap values for the window before any document has
    been accepted, and are never a source for a value an accepted document
    supplies.
    """

    max_speed: float = 420.0
    acceleration: float = 260.0
    turn_rate: float = 3.2
    laps_to_win: int = 3
    player_colours: tuple[Rgb, Rgb] = field(default_factory=_bootstrap_colours)

    # The permitted ranges are declared here and nowhere else.
    # @need:Validate every tunable against its declared range, IMPL_TUNING_VALIDATE, impl, [REQ_COLOUR_SOURCE, REQ_LAPS_SOURCE, REQ_SETTINGS_INVALID]
    def validate(self) -> None:
        for name in ("max_speed", "acceleration", "turn_rate"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value > 0.0):
                raise OutOfRange(name)
        if self.laps_to_win < 1:
            raise OutOfRange("laps_to_win")
        for colour in self.player_colours:
            for channel in colour:
                if not (math.isfinite(channel) and 0.0 <= channel <= 1.0):
                    raise OutOfRange("player_colours")

    # Parse and validate in one step; the parse failure is detected here.
    # @need:Parse the settings document, IMPL_TUNING_PARSE, impl, [REQ_COLOUR_SOURCE, REQ_HANDLING_SOURCE, REQ_LAPS_SOURCE]
    @staticmethod
    def parse(text: str) -> Tuning:
        try:
            doc = tomllib.loads(text)
        except tomllib.TOMLDecodeError as e:
            raise ParseError(str(e)) from e

        expected = {"max_speed", "acceleration", "turn_rate", "laps_to_win", "player_colours"}
        missing = expected - doc.keys()
        unknown = doc.keys() - expected
        if missing:
            raise ParseError(f"missing: {', '.join(sorted(missing))}")
        if unknown:
            raise ParseError(f"unknown: {', '.join(sorted(unknown))}")

        candidate = Tuning(
            max_speed=_number(doc, "max_speed"),
            acceleration=_number(doc, "acceleration"),
            turn_rate=_number(doc, "turn_rate"),
            laps_to_win=_whole(doc, "laps_to_win"),
            player_colours=_colours(doc["player_colours"]),
        )
        candidate.validate()
        return candidate


def _number(doc: dict, name: str) -> float:
    value = doc[name]
    # `bool` is a subclass of `int` in Python, so it has to be refused by name.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ParseError(f"{name} must be a number")
    return float(value)


def _whole(doc: dict, name: str) -> int:
    value = doc[name]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError(f"{name} must be a whole number")
    return value


def _colours(value: object) -> tuple[Rgb, Rgb]:
    """Exactly two colours of exactly three numbers each, or the document is malformed."""
    if not isinstance(value, list) or len(value) != PLAYER_COUNT:
        raise ParseError(f"player_colours must hold exactly {PLAYER_COUNT} colours")
    out = []
    for colour in value:
        if not isinstance(colour, list) or len(colour) != 3:
            raise ParseError("each colour must hold exactly three components")
        for channel in colour:
            if isinstance(channel, bool) or not isinstance(channel, (int, float)):
                raise ParseError("each colour component must be a number")
        out.append((float(colour[0]), float(colour[1]), float(colour[2])))
    return (out[0], out[1])


class TuningStore:
    """Holds the tuning in force, plus the deferred required-lap count.

    Record-level replacement: a rejected document leaves the held record wholly
    untouched, so no partial update is ever observable. The pending lap slot
    lives here rather than in the in-force record, so every consumer that reads
    ``in_force().laps_to_win`` sees the count that is actually in force.
    """

    def __init__(self, initial: Tuning | None = None) -> None:
        self._in_force = initial if initial is not None else Tuning()
        self._pending_laps: int | None = None

    def in_force(self) -> Tuning:
        return self._in_force

    def pending_laps(self) -> int | None:
        return self._pending_laps

    # Offer a freshly written document.
    #
    # On acceptance the handling rates and both colours are written straight
    # through; the required lap count is diverted into the pending slot. On
    # rejection nothing at all changes, and the error is raised to the caller.
    # @need:Accept a settings document whole or not at all, IMPL_TUNING_OFFER, impl, [REQ_LAPS_DEFERRED, REQ_SETTINGS_INVALID]
    def offer(self, text: str) -> None:
        candidate = Tuning.parse(text)
        deferred = candidate.laps_to_win
        self._in_force = replace(candidate, laps_to_win=self._in_force.laps_to_win)
        self._pending_laps = None if deferred == self._in_force.laps_to_win else deferred

    # Promote the pending required-lap count. Called only as a race starts.
    # @need:Promote the pending lap count at race start, IMPL_TUNING_PROMOTE_LAPS, impl, [REQ_LAPS_DEFERRED]
    def promote_pending_laps(self) -> None:
        if self._pending_laps is not None:
            self._in_force = replace(self._in_force, laps_to_win=self._pending_laps)
            self._pending_laps = None
