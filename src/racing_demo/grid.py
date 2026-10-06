"""Starting arrangement of a race: exactly two cars, and the reset that clears one."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import pygame
import pymunk

from racing_demo.appearance import CarArt, attach_car_art
from racing_demo.commands import PendingCommands
from racing_demo.direction import DirectionMonitor
from racing_demo.director import RaceDirector, RaceState
from racing_demo.ledger import LapLedger
from racing_demo.physics import GateLog, spawn_car_body
from racing_demo.track import RESAMPLE_SPACING, TrackGeometry
from racing_demo.tuning import PLAYER_COUNT, Rgb, TuningStore
from racing_demo.vec import Vec2

#: Lateral offset of a starting slot, as a fraction of the full track width.
GRID_OFFSET_FRACTION = 0.25

#: Width of the drivable surface, in world units.
TRACK_WIDTH = 170.0

#: How far behind gate zero the starting grid sits, in world units.
#:
#: The cars must start BEHIND the start line, not on it. Spawned on the line
#: they overlap gate zero immediately, which credits it as cleared before the
#: race has begun and leaves the first lap one checkpoint short.
GRID_SETBACK = 60.0

#: Gamepad buttons, numbered as SDL reports an Xbox-layout controller.
BUTTON_SOUTH = 0
BUTTON_SELECT = 6
BUTTON_START = 7


def default_control_points() -> list[Vec2]:
    """The control points of the one circuit the game ships."""
    return [
        Vec2(-520.0, -260.0),
        Vec2(140.0, -300.0),
        Vec2(520.0, -140.0),
        Vec2(520.0, 120.0),
        Vec2(200.0, 300.0),
        Vec2(-180.0, 250.0),
        Vec2(-520.0, 60.0),
    ]


@dataclass
class Car:
    """One player's car: its physics body and the art drawn over it."""

    player: int
    body: pymunk.Body
    disc: pymunk.Circle
    art: CarArt

    def position(self) -> Vec2:
        return Vec2(self.body.position.x, self.body.position.y)

    def heading(self) -> float:
        return self.body.angle

    def velocity(self) -> Vec2:
        return Vec2(self.body.velocity.x, self.body.velocity.y)

    def set_velocity(self, v: Vec2) -> None:
        self.body.velocity = (v.x, v.y)

    def place(self, position: Vec2, heading: float) -> None:
        """Put the car at a pose, standing still."""
        self.body.position = (position.x, position.y)
        self.body.angle = heading
        self.body.velocity = (0.0, 0.0)
        self.body.angular_velocity = 0.0
        if self.body.space is not None:
            self.body.space.reindex_shapes_for_body(self.body)


# Where one player's car starts, as position and heading.
#
# Both cars sit behind gate zero, player one to the left of the forward
# direction and player two to its right, so the start line is the first gate
# either of them crosses.
# @need:Place a player on its side of the starting grid, IMPL_GRID_SLOT, impl, [REQ_TWO_CARS]
def starting_slot(track: TrackGeometry, player: int) -> tuple[Vec2, float]:
    n = len(track.centreline)
    back = round(GRID_SETBACK / RESAMPLE_SPACING)
    idx = (n - min(back, n - 1)) % n
    centre = track.centreline[idx]
    forward = track.forward[idx]
    side = 1.0 if player == 0 else -1.0
    offset = TRACK_WIDTH * GRID_OFFSET_FRACTION * side
    return centre + forward.perp() * offset, math.atan2(forward.y, forward.x)


# Creates exactly two cars and never a third for the race's duration.
# @need:Create exactly two cars with their body colliders, IMPL_GRID_SPAWN_CARS, impl, [REQ_CAR_CONTACT, REQ_TWO_CARS]
def spawn_cars(space: pymunk.Space, log: GateLog, track: TrackGeometry, colours: Sequence[Rgb]) -> list[Car]:
    cars = []
    for player in range(PLAYER_COUNT):
        pos, heading = starting_slot(track, player)
        body, disc = spawn_car_body(space, log, player, pos, heading)
        cars.append(Car(player, body, disc, attach_car_art(colours[player])))
    return cars


# Returns every car to its starting slot and clears all race progress.
# @need:Return both cars to the grid and clear all progress, IMPL_GRID_RESET, impl, [REQ_RESET_BEFORE_COUNTDOWN, REQ_RESTART_CLEARS]
def reset_race(
    track: TrackGeometry,
    cars: Iterable[Car],
    ledgers: Iterable[LapLedger],
    monitors: Iterable[DirectionMonitor],
) -> None:
    for car in cars:
        car.place(*starting_slot(track, car.player))
    for ledger in ledgers:
        ledger.reset()
    for monitor in monitors:
        monitor.reset()


# Hold both cars on the grid for the whole start countdown.
#
# The reset that begins a race already places them there, but holding the
# position for the duration makes the guarantee independent of anything that
# might nudge a body in between — a solver still separating an overlap from the
# previous race, or a rule ordered later than expected. It runs only during the
# countdown, never while suspended, so pausing never teleports a car back to
# the grid.
# @need:Hold both cars still for the whole countdown, IMPL_GRID_COUNTDOWN_HOLD, impl, [REQ_EQUAL_START, REQ_RESET_BEFORE_COUNTDOWN]
def hold_grid_during_countdown(director: RaceDirector, track: TrackGeometry, cars: Iterable[Car]) -> None:
    if not director.counting_down():
        return
    for car in cars:
        car.place(*starting_slot(track, car.player))


# Latch the one-shot controls seen this frame for the fixed step to consume.
#
# Runs once per FRAME, where a press is one event, and records what was pressed
# for the fixed step to consume.
# @need:Latch one-frame presses for the fixed schedule, IMPL_GRID_LATCH, impl, [REQ_FIXED_TIMESTEP]
def latch_commands(pending: PendingCommands, keys: Iterable[int], buttons: Iterable[int]) -> None:
    keys, buttons = set(keys), set(buttons)
    if pygame.K_r in keys or BUTTON_SELECT in buttons:
        pending.restart = True
    if pygame.K_SPACE in keys or BUTTON_SOUTH in buttons:
        pending.start = True
    if pygame.K_ESCAPE in keys or BUTTON_START in buttons:
        pending.pause = True


# Begins a fresh race from any state on a restart or start request.
# @need:Begin a fresh race from any state, IMPL_GRID_RESTART, impl, [REQ_LAPS_DEFERRED, REQ_RESTART_ANY_STATE, REQ_RESTART_CLEARS]
def handle_restart(
    pending: PendingCommands,
    track: TrackGeometry,
    store: TuningStore,
    director: RaceDirector,
    ledgers: Sequence[LapLedger],
    monitors: Sequence[DirectionMonitor],
    cars: Sequence[Car],
) -> None:
    # `start` begins a race only from a screen that is waiting for one;
    # `restart` does so from anywhere. Both are consumed either way, so a press
    # can never be acted on twice.
    restart = pending.take_restart()
    start = pending.take_start()
    if not (restart or (start and director.state is not RaceState.RUNNING)):
        return

    reset_race(track, cars, ledgers, monitors)
    store.promote_pending_laps()
    director.start_race(store.in_force().laps_to_win)
