"""The single physics space: car bodies, boundary walls, gate sensors."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pymunk

from racing_demo import CAR_RADIUS
from racing_demo.ledger import GateOutcome
from racing_demo.track import GATE_COUNT, TrackGeometry
from racing_demo.vec import Vec2

if TYPE_CHECKING:
    from racing_demo.direction import DirectionMonitor
    from racing_demo.director import RaceDirector
    from racing_demo.events import RaceEvents
    from racing_demo.ledger import LapLedger

#: Solver iterations run per simulation step.
SOLVER_ITERATIONS = 10

#: Collision categories, so the space knows which pairs to report.
CAR = 1
GATE = 2
WALL = 3

#: Surface response shared by cars and walls.
FRICTION = 0.6
ELASTICITY = 0.2

#: Half the thickness of a boundary wall segment, in world units.
WALL_RADIUS = 1.0

#: Half the depth of a gate sensor along the track, in world units.
GATE_HALF_DEPTH = 4.0


@dataclass
class GateLog:
    """Which shape is which, and the gate entries the last steps reported."""

    gate_of: dict[pymunk.Shape, int] = field(default_factory=dict)
    player_of: dict[pymunk.Shape, int] = field(default_factory=dict)
    #: (player, gate index) for every gate a car began to overlap.
    entries: list[tuple[int, int]] = field(default_factory=list)


def make_space() -> tuple[pymunk.Space, GateLog]:
    """An empty space with no gravity — this is a top-down game."""
    space = pymunk.Space()
    space.gravity = (0.0, 0.0)
    space.iterations = SOLVER_ITERATIONS
    log = GateLog()

    def on_gate(arbiter: pymunk.Arbiter, _space: pymunk.Space, _data: object) -> None:
        car_shape, gate_shape = arbiter.shapes
        player = log.player_of.get(car_shape)
        gate = log.gate_of.get(gate_shape)
        if player is not None and gate is not None:
            log.entries.append((player, gate))

    space.on_collision(CAR, GATE, begin=on_gate)
    return space, log


def loop_indices(n: int) -> list[tuple[int, int]]:
    """Index pairs closing a polyline into a loop."""
    return [(i, (i + 1) % n) for i in range(n)]


# Static boundary walls along the two outlines, which hold every car inside.
# @need:Stand a static wall on each boundary outline, IMPL_PHYSICS_BOUNDARIES, impl, [REQ_TRACK_CONFINEMENT]
def spawn_boundaries(space: pymunk.Space, track: TrackGeometry) -> None:
    for outline in (track.outer, track.inner):
        for i, j in loop_indices(len(outline)):
            a, b = outline[i], outline[j]
            wall = pymunk.Segment(space.static_body, (a.x, a.y), (b.x, b.y), WALL_RADIUS)
            wall.friction = FRICTION
            wall.elasticity = ELASTICITY
            wall.collision_type = WALL
            space.add(wall)


# Intersection-only gate volumes that report overlap and apply no impulse.
# @need:Place checkpoint gates as intersection-only sensors, IMPL_PHYSICS_GATES, impl, [REQ_CHECKPOINT_SEQUENCE]
def spawn_gates(space: pymunk.Space, log: GateLog, track: TrackGeometry) -> None:
    for gate in track.gates:
        along = gate.forward * GATE_HALF_DEPTH
        across = gate.forward.perp() * gate.half_span
        c = gate.centre
        corners = [c - along - across, c + along - across, c + along + across, c - along + across]
        sensor = pymunk.Poly(space.static_body, [(p.x, p.y) for p in corners])
        sensor.sensor = True
        sensor.collision_type = GATE
        log.gate_of[sensor] = gate.index
        space.add(sensor)


def spawn_car_body(
    space: pymunk.Space, log: GateLog, player: int, position: Vec2, heading: float
) -> tuple[pymunk.Body, pymunk.Circle]:
    """One dynamic car body with its collision disc.

    The motion model sets both velocities outright every step, so the space
    applies no damping that would only shave the tuned values.
    """
    body = pymunk.Body()
    body.position = (position.x, position.y)
    body.angle = heading
    disc = pymunk.Circle(body, CAR_RADIUS)
    disc.density = 1.0
    disc.friction = FRICTION
    disc.elasticity = ELASTICITY
    disc.collision_type = CAR
    log.player_of[disc] = player
    space.add(body, disc)
    return body, disc


# Applies each gate entry to that player's ledger.
# @need:Feed gate overlaps to each player's ledger, IMPL_PHYSICS_GATE_EVENTS, impl, [REQ_BACKWARD_CROSSING, REQ_CHECKPOINT_SEQUENCE, REQ_LAP_CREDIT]
def read_gate_events(
    log: GateLog,
    director: RaceDirector,
    ledgers: Sequence[LapLedger],
    monitors: Sequence[DirectionMonitor],
    events: RaceEvents,
) -> None:
    entries, log.entries = log.entries, []
    # While the cars are held — menu, countdown, pause, finish — a gate overlap
    # is not a crossing and must not advance anyone's progress.
    if director.movement_held():
        return
    for player, gate in entries:
        outcome = ledgers[player].on_gate_entry(gate, GATE_COUNT)
        monitors[player].on_gate_outcome(outcome)
        if outcome is GateOutcome.LAP_CREDITED:
            events.laps_credited.append(player)
