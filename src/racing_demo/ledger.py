"""Per-player race progress: checkpoint sequencing and lap crediting."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class GateOutcome(Enum):
    """What entering a gate did to the ledger."""

    #: The expected gate was cleared; progress advanced.
    ADVANCED = auto()
    #: The final gate of the sequence was cleared; a lap was credited.
    LAP_CREDITED = auto()
    #: An already-cleared gate was crossed against the track direction.
    PROGRESS_RESET = auto()
    #: Any other gate: nothing changed.
    IGNORED = auto()


@dataclass
class LapLedger:
    """One player's progress record.

    Gate zero is the START LINE, and it is the gate that COMPLETES a lap rather
    than one that begins it. A fresh lap expects gate one, runs up through the
    highest-numbered gate, then expects gate zero again; crossing the line with
    every other gate cleared is what credits the lap.

    A race begins on the grid behind the line, so the first gate a player is
    expected to reach is gate one, not the line itself.
    """

    #: Index of the next checkpoint expected. Zero means "the line next".
    next_expected: int = 1
    #: Checkpoints cleared on the current lap; shown by the status panel.
    cleared_this_lap: int = 0
    #: Laps credited so far.
    credited_laps: int = 0

    # Clear all progress. Used when a fresh race begins.
    # @need:Clear a player's lap and checkpoint progress, IMPL_LEDGER_RESET, impl, [REQ_RESTART_CLEARS]
    def reset(self) -> None:
        self.next_expected = 1
        self.cleared_this_lap = 0
        self.credited_laps = 0

    # Whether this player has already cleared `gate` on the current lap.
    # @need:Tell whether a gate was already cleared this lap, IMPL_LEDGER_HAS_CLEARED, impl, [REQ_BACKWARD_CROSSING]
    def has_cleared(self, gate: int) -> bool:
        return gate >= 1 and (self.next_expected == 0 or gate < self.next_expected)

    # Apply one gate entry.
    #
    # Needs no heading or velocity: the checkpoint order alone decides every
    # outcome, including whether the player has gone backwards.
    # @need:Decide what a gate entry does to a player's progress, IMPL_LEDGER_GATE_ENTRY, impl, [REQ_BACKWARD_CROSSING, REQ_CHECKPOINT_SEQUENCE, REQ_LAP_CREDIT]
    def on_gate_entry(self, gate_index: int, gate_count: int) -> GateOutcome:
        assert gate_count > 1

        if gate_index == self.next_expected:
            if gate_index == 0:
                # The line, with every other gate already cleared: a lap.
                self.credited_laps += 1
                self.next_expected = 1
                self.cleared_this_lap = 0
                return GateOutcome.LAP_CREDITED
            self.cleared_this_lap += 1
            self.next_expected = 0 if gate_index + 1 >= gate_count else gate_index + 1
            return GateOutcome.ADVANCED

        if self.has_cleared(gate_index):
            self.next_expected = 1
            self.cleared_this_lap = 0
            return GateOutcome.PROGRESS_RESET

        return GateOutcome.IGNORED

    # Whether this player has won, given the required lap count.
    # @need:Tell whether a player has reached the required laps, IMPL_LEDGER_HAS_WON, impl, [REQ_WIN_DECLARED]
    def has_won(self, laps_to_win: int) -> bool:
        return self.credited_laps >= laps_to_win
