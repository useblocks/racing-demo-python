"""Race events raised on the fixed step and heard on the frame loop."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class RaceEvents:
    #: Whole countdown seconds that elapsed: 0, 1, 2 are the counting ticks,
    #: 3 is the release.
    countdown_ticks: list[int] = field(default_factory=list)
    #: The player of each lap credited.
    laps_credited: list[int] = field(default_factory=list)

    def drain(self) -> RaceEvents:
        """Hand over everything raised so far, leaving the record empty."""
        taken = RaceEvents(self.countdown_ticks, self.laps_credited)
        self.countdown_ticks = []
        self.laps_credited = []
        return taken
