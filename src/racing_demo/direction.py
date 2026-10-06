"""Per-player wrong-way flag.

Travelling the wrong way is an event of the CHECKPOINT ORDER, not a
measurement of where a car is pointed. An earlier design projected the car's
velocity on the track's forward direction and timed how long it stayed
negative, which flagged a car reversing out of a wall or sliding through a
bend even though it had lost no ground.
"""

from __future__ import annotations

from dataclasses import dataclass

from racing_demo.ledger import GateOutcome


@dataclass
class DirectionMonitor:
    """One player's wrong-way judgement."""

    #: Raised on re-crossing a cleared gate, lowered on clearing the expected one.
    wrong_way: bool = False

    # Fold in what the ledger made of a gate entry.
    # @need:Raise and lower the wrong-way flag from gate order alone, IMPL_DIRECTION_FLAG, impl, [REQ_WRONG_WAY_DETECT]
    def on_gate_outcome(self, outcome: GateOutcome) -> None:
        if outcome is GateOutcome.PROGRESS_RESET:
            self.wrong_way = True
        elif outcome in (GateOutcome.ADVANCED, GateOutcome.LAP_CREDITED):
            self.wrong_way = False

    def reset(self) -> None:
        self.wrong_way = False
