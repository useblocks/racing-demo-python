"""Session state machine: menu, running, suspended, finished."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING

from racing_demo.tuning import PLAYER_COUNT
from racing_demo.vec import Vec2

if TYPE_CHECKING:
    from racing_demo.commands import PendingCommands
    from racing_demo.events import RaceEvents
    from racing_demo.grid import Car
    from racing_demo.ledger import LapLedger

#: Seconds held after entering the running state before the cars are released.
COUNTDOWN_SECONDS = 3.0


class RaceState(Enum):
    MENU = auto()
    RUNNING = auto()
    SUSPENDED = auto()
    FINISHED = auto()


def _still() -> list[Vec2]:
    return [Vec2() for _ in range(PLAYER_COUNT)]


@dataclass
class RaceDirector:
    """The session state machine and the values it owns."""

    state: RaceState = RaceState.MENU
    #: Seconds since entering the running state; halted while suspended.
    elapsed: float = 0.0
    #: Required lap count, fixed at the instant this race started.
    laps_required: int = 3
    #: Velocities copied aside on suspension, written back on resume.
    saved_velocities: list[Vec2] = field(default_factory=_still)
    winner: int | None = None
    #: Whole countdown seconds already announced, so each fires once.
    ticks_announced: int = 0

    # Begin a fresh race, fixing the required lap count for its whole duration.
    # @need:Enter the running state and begin the countdown, IMPL_DIRECTOR_START, impl, [REQ_EQUAL_START]
    def start_race(self, laps_required: int) -> None:
        self.state = RaceState.RUNNING
        self.elapsed = 0.0
        self.laps_required = laps_required
        self.saved_velocities = _still()
        self.winner = None
        self.ticks_announced = 0

    def counting_down(self) -> bool:
        """Whether the race is inside its start countdown."""
        return self.state is RaceState.RUNNING and self.elapsed < COUNTDOWN_SECONDS

    # Whether car movement is currently held.
    #
    # True during the countdown phase inside the running state, and in every
    # state other than running.
    # @need:Hold all car movement while the countdown runs, IMPL_DIRECTOR_HOLD, impl, [REQ_EQUAL_START]
    def movement_held(self) -> bool:
        if self.state is RaceState.RUNNING:
            return self.elapsed < COUNTDOWN_SECONDS
        return True

    # Advance the race clock. Returns the countdown tick to sound, if any.
    #
    # The clock advances only while running, so suspension halts it.
    # @need:Advance the countdown and report each whole second, IMPL_DIRECTOR_TICK, impl, [REQ_COUNTDOWN_CUE, REQ_EQUAL_START]
    def tick(self, dt: float) -> int | None:
        if self.state is not RaceState.RUNNING:
            return None
        self.elapsed += dt
        due = min(math.floor(min(self.elapsed, COUNTDOWN_SECONDS)) + 1, int(COUNTDOWN_SECONDS) + 1)
        if due > self.ticks_announced:
            self.ticks_announced = due
            return due - 1
        return None

    # Suspend, preserving the velocities the caller passes in.
    # @need:Save both velocities then hold the race still, IMPL_DIRECTOR_SUSPEND, impl, [REQ_PAUSE_REQUEST]
    def suspend(self, velocities: list[Vec2]) -> bool:
        if self.state is not RaceState.RUNNING:
            return False
        self.saved_velocities = list(velocities)
        self.state = RaceState.SUSPENDED
        return True

    # Resume, handing back the velocities saved at suspension.
    # @need:Restore the velocities held at the moment of suspension, IMPL_DIRECTOR_RESUME, impl, [REQ_RESUME_STATE]
    def resume(self) -> list[Vec2] | None:
        if self.state is not RaceState.SUSPENDED:
            return None
        self.state = RaceState.RUNNING
        return list(self.saved_velocities)

    # Toggle between running and suspended.
    # @need:Suspend or resume on a pause request from either player, IMPL_DIRECTOR_TOGGLE, impl, [REQ_PAUSE_REQUEST, REQ_RESUME_STATE]
    def toggle_pause(self, velocities: list[Vec2]) -> list[Vec2] | None:
        if self.state is RaceState.RUNNING:
            self.suspend(velocities)
            return None
        if self.state is RaceState.SUSPENDED:
            return self.resume()
        return None

    # Record a finish. Returns True when this call ended the race.
    # @need:Leave the running state the moment a player wins, IMPL_DIRECTOR_FINISH, impl, [REQ_WIN_DECLARED]
    def finish_if_won(self, credited: list[int]) -> bool:
        if self.state is not RaceState.RUNNING:
            return False
        for player, laps in enumerate(credited):
            if laps >= self.laps_required:
                self.state = RaceState.FINISHED
                self.winner = player
                return True
        return False


# Advances the race clock and announces each whole countdown second once.
# @need:Halt and resume the race clock with the suspension, IMPL_DIRECTOR_CLOCK, impl, [REQ_PAUSE_REQUEST]
def advance_clock(director: RaceDirector, dt: float, events: RaceEvents) -> None:
    tick = director.tick(dt)
    if tick is not None:
        events.countdown_ticks.append(tick)


# Suspends and resumes, preserving each car's velocity across the hold.
#
# The held velocity is what the car carries when the race resumes; while the
# race is suspended `drive_cars` holds every car at zero.
# @need:Accept a pause request from either player's devices, IMPL_DIRECTOR_PAUSE_INPUT, impl, [REQ_PAUSE_REQUEST, REQ_RESUME_STATE]
def handle_pause(pending: PendingCommands, director: RaceDirector, cars: list[Car]) -> None:
    if not pending.take_pause():
        return
    current = [Vec2() for _ in range(PLAYER_COUNT)]
    for car in cars:
        current[car.player] = car.velocity()
    restored = director.toggle_pause(current)
    if restored is not None:
        for car in cars:
            car.set_velocity(restored[car.player])


# Ends the race the moment a player's credited laps reach the required count.
# @need:Compare credited laps against the count in force, IMPL_DIRECTOR_WIN_CHECK, impl, [REQ_WIN_DECLARED]
def check_for_winner(director: RaceDirector, ledgers: list[LapLedger]) -> None:
    director.finish_if_won([ledger.credited_laps for ledger in ledgers])
