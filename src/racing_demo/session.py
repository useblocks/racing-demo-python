"""One race session: the world, and the fixed step that advances it.

This is the only place that decides the ORDER in which the rules run. Nothing
here touches a window, a device or the audio output, so a whole race can be
stepped from a test exactly as the game steps it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import pymunk

from racing_demo import SIM_HZ, director, grid, motion, physics
from racing_demo.commands import PendingCommands
from racing_demo.direction import DirectionMonitor
from racing_demo.director import RaceDirector
from racing_demo.events import RaceEvents
from racing_demo.grid import Car
from racing_demo.input import Intent
from racing_demo.ledger import LapLedger
from racing_demo.physics import GateLog
from racing_demo.track import TrackGeometry
from racing_demo.tuning import PLAYER_COUNT, TuningStore


def _per_player(kind):
    return field(default_factory=lambda: [kind() for _ in range(PLAYER_COUNT)])


@dataclass
class Session:
    track: TrackGeometry
    space: pymunk.Space
    gates: GateLog
    cars: list[Car]
    tuning: TuningStore
    director: RaceDirector = field(default_factory=RaceDirector)
    ledgers: list[LapLedger] = _per_player(LapLedger)
    monitors: list[DirectionMonitor] = _per_player(DirectionMonitor)
    pending: PendingCommands = field(default_factory=PendingCommands)
    events: RaceEvents = field(default_factory=RaceEvents)

    @staticmethod
    def build(tuning: TuningStore | None = None) -> Session:
        """Build the circuit, its walls, its gates and the two cars."""
        store = tuning if tuning is not None else TuningStore()
        track = TrackGeometry.build(grid.default_control_points(), grid.TRACK_WIDTH)
        space, gates = physics.make_space()
        physics.spawn_boundaries(space, track)
        physics.spawn_gates(space, gates, track)
        cars = grid.spawn_cars(space, gates, track, store.in_force().player_colours)
        return Session(track, space, gates, cars, store)

    # Run every car-moving rule on one fixed step, in one fixed order.
    #
    # The order is load-bearing, not incidental. Anything that WRITES a car's
    # pose or velocity runs before the physics step, or the write lands a step
    # late. Anything that READS a physics result — a gate overlap, a lap that
    # just completed — runs after it, or it reads the previous step's world.
    # @need:Run every car-moving system on one fixed step, IMPL_CLOCK_SCHEDULE, impl, [REQ_FIXED_TIMESTEP]
    def fixed_step(self, intents: Sequence[Intent], dt: float = 1.0 / SIM_HZ) -> None:
        grid.handle_restart(
            self.pending, self.track, self.tuning, self.director, self.ledgers, self.monitors, self.cars
        )
        director.handle_pause(self.pending, self.director, self.cars)
        director.advance_clock(self.director, dt, self.events)
        motion.drive_cars(self.cars, intents, self.tuning.in_force(), self.director, dt)
        grid.hold_grid_during_countdown(self.director, self.track, self.cars)

        self.space.step(dt)

        physics.read_gate_events(self.gates, self.director, self.ledgers, self.monitors, self.events)
        director.check_for_winner(self.director, self.ledgers)
