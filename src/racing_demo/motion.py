"""Arcade driving behaviour, instantiated once per car."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from racing_demo.input import Intent
from racing_demo.tuning import Tuning
from racing_demo.vec import Vec2

if TYPE_CHECKING:
    from racing_demo.director import RaceDirector
    from racing_demo.grid import Car

#: Reverse is capped at this fraction of the forward top speed.
REVERSE_FRACTION = 0.35


@dataclass(frozen=True)
class CarMotion:
    """One car's motion state."""

    #: Radians, counter-clockwise, 0 = +X.
    heading: float = 0.0
    #: World units per second along `heading`.
    speed: float = 0.0


# Advance a car's speed along its own heading by `dt`.
# @need:Advance speed at the acceleration rate in force, IMPL_MOTION_SPEED, impl, [REQ_HANDLING_LIVE]
def advance_speed(speed: float, intent: Intent, tuning: Tuning, dt: float) -> float:
    s = speed + intent.throttle * tuning.acceleration * dt
    return max(-tuning.max_speed * REVERSE_FRACTION, min(tuning.max_speed, s))


# The angular velocity a steering intent asks for, in radians per second.
#
# Rotation is handed to the physics body as an angular velocity rather than
# written onto the body's angle. The physics step owns the body's pose: it
# integrates the angular velocity alongside the linear one, so a turn and a
# collision resolve together instead of one overwriting the other.
# @need:Turn at the turn rate in force, IMPL_MOTION_TURN, impl, [REQ_HANDLING_LIVE]
def angular_velocity(intent: Intent, tuning: Tuning) -> float:
    return intent.steer * tuning.turn_rate


# Advance one car's motion by `dt`, reading the rates in force afresh.
# @need:Advance one car's motion by one fixed step, IMPL_MOTION_STEP, impl, [REQ_HANDLING_LIVE]
def step(motion: CarMotion, intent: Intent, tuning: Tuning, dt: float) -> CarMotion:
    return CarMotion(
        heading=motion.heading + angular_velocity(intent, tuning) * dt,
        speed=advance_speed(motion.speed, intent, tuning, dt),
    )


def velocity_vector(motion: CarMotion) -> Vec2:
    """The velocity a motion state implies."""
    return Vec2(math.cos(motion.heading), math.sin(motion.heading)) * motion.speed


# Turns each slot's intent into that car's velocity, every fixed step.
#
# Reads the three rate values from the tuning in force afresh each step, so an
# edit governs motion on the very next step.
# @need:Read the rates afresh each step and drive both cars, IMPL_MOTION_DRIVE, impl, [REQ_HANDLING_LIVE]
def drive_cars(
    cars: Sequence[Car],
    intents: Sequence[Intent],
    tuning: Tuning,
    director: RaceDirector,
    dt: float,
) -> None:
    held = director.movement_held()
    for car in cars:
        if held:
            car.set_velocity(Vec2())
            car.body.angular_velocity = 0.0
            continue
        intent = intents[car.player]
        forward = Vec2.from_angle(car.heading())

        # Speed is taken along the car's own heading, so a sideways shove from
        # a collision is not mistaken for forward progress.
        speed = advance_speed(car.velocity().dot(forward), intent, tuning, dt)

        car.set_velocity(forward * speed)
        car.body.angular_velocity = angular_velocity(intent, tuning)
