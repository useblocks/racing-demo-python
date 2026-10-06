"""Headless physics. A pymunk space is enough to step a real simulation with no
window and no GPU.
"""

import math

import pygame

from racing_demo import CAR_RADIUS, SIM_HZ, director
from racing_demo.appearance import attach_car_art
from racing_demo.commands import PendingCommands
from racing_demo.direction import DirectionMonitor
from racing_demo.director import COUNTDOWN_SECONDS, RaceDirector, RaceState
from racing_demo.events import RaceEvents
from racing_demo.grid import (
    TRACK_WIDTH,
    Car,
    default_control_points,
    handle_restart,
    hold_grid_during_countdown,
    starting_slot,
)
from racing_demo.input import slot_intents
from racing_demo.ledger import LapLedger
from racing_demo.motion import drive_cars
from racing_demo.physics import make_space, spawn_boundaries, spawn_car_body, spawn_gates
from racing_demo.track import TrackGeometry
from racing_demo.tuning import TuningStore
from racing_demo.vec import Vec2

DT = 1.0 / SIM_HZ


def _test_track() -> TrackGeometry:
    return TrackGeometry.build(
        [Vec2(-300.0, -150.0), Vec2(300.0, -150.0), Vec2(300.0, 150.0), Vec2(-300.0, 150.0)],
        160.0,
    )


def _car(space, log, player: int, position: Vec2, heading: float = 0.0) -> Car:
    body, disc = spawn_car_body(space, log, player, position, heading)
    return Car(player, body, disc, attach_car_art((1.0, 0.0, 0.0)))


# @need:A car driven at the wall stays on the track, TEST_WALL_CONFINEMENT, test, [REQ_TRACK_CONFINEMENT]
def test_a_car_driven_at_the_wall_stays_on_the_track():
    track = _test_track()
    space, log = make_space()
    spawn_boundaries(space, track)

    # Start on the centreline and drive hard straight at the outer wall.
    start = track.centreline[0]
    outward = (track.outer[0] - start).normalize_or_zero()
    car = _car(space, log, 0, start)
    car.set_velocity(outward * 900.0)

    worst = 0.0
    for _ in range(180):
        space.step(DT)
        at = car.position()
        worst = max(worst, at.distance(track.centreline[track.nearest_index(at)]))
    assert worst <= track.half_width, (
        f"car escaped: {worst:.1f} from the centreline, half width is {track.half_width:.1f}"
    )


# @need:Two overlapping cars are pushed apart, TEST_CAR_SEPARATION_IMPULSE, test, [REQ_CAR_CONTACT]
def test_two_overlapping_cars_are_pushed_apart():
    space, log = make_space()

    # Deliberately spawned overlapping, well inside each other's radius.
    a = _car(space, log, 0, Vec2(0.0, 0.0))
    b = _car(space, log, 1, Vec2(CAR_RADIUS * 0.5, 0.0))

    for _ in range(120):
        space.step(DT)

    gap = a.position().distance(b.position())
    assert gap > CAR_RADIUS, f"cars still interpenetrating: centres {gap:.2f} apart, radius {CAR_RADIUS}"


# @need:A gate reports an overlap without disturbing the car, TEST_GATE_IS_SENSOR_ONLY, test, [REQ_CHECKPOINT_SEQUENCE]
def test_a_gate_reports_an_overlap_without_disturbing_the_car():
    track = _test_track()
    space, log = make_space()
    spawn_gates(space, log, track)

    # Sit the car exactly on gate zero, coasting along the track.
    gate = track.gates[0]
    car = _car(space, log, 0, gate.centre)
    car.set_velocity(gate.forward * 40.0)

    for _ in range(10):
        space.step(DT)

    # The gate reported the overlap ...
    assert (0, 0) in log.entries, "entering gate zero must be reported"
    # ... and applied no impulse: the car still drifts the way it was going.
    v = car.velocity()
    assert v.dot(gate.forward) > 30.0, f"passing a gate must not slow the car: {v}"


# @need:A steering input actually turns the car, TEST_STEERING_TURNS_CAR, test, [REQ_HANDLING_LIVE]
def test_a_steering_input_actually_turns_the_car():
    """The motion model hands rotation to the physics body as an angular
    velocity and the body integrates it, so the heading is read back from the
    BODY after real physics steps rather than trusted from the model's own
    arithmetic. A model that wrote its rotation somewhere the physics step did
    not read would leave the cars driving straight however hard you steered.
    """
    space, log = make_space()
    store = TuningStore()
    d = RaceDirector()
    # A race that is running and past its countdown, so movement is not held.
    d.start_race(3)
    d.elapsed = 99.0

    car = _car(space, log, 0, Vec2(0.0, 0.0))
    before = car.heading()

    # Hold "steer left" for half a second of simulated time.
    held = {pygame.K_a}
    for _ in range(int(SIM_HZ / 2)):
        intents = slot_intents(lambda key: key in held, [])
        drive_cars([car], intents, store.in_force(), d, DT)
        space.step(DT)

    turned = abs(car.heading() - before)
    assert turned > 0.5, f"half a second of steering turned the car {turned:.4f} rad; it is not turning at all"


def _race_parts():
    """A shipped circuit with one car and every record a restart touches."""
    track = TrackGeometry.build(default_control_points(), TRACK_WIDTH)
    space, log = make_space()
    grid_pos, _ = starting_slot(track, 0)
    return track, space, log, grid_pos


# @need:A new race puts the cars on the grid before the countdown, TEST_GRID_RESET_BEFORE_COUNTDOWN, test, [REQ_RESET_BEFORE_COUNTDOWN, REQ_RESTART_ANY_STATE, REQ_RESTART_CLEARS]
def test_a_new_race_puts_the_cars_on_the_grid_before_the_countdown():
    """Starting a race must put the cars back on the grid BEFORE the countdown
    runs, not at some point during it. Only the restart and the clock are run —
    not the countdown hold — so it is the reset itself that is being checked,
    and it is checked after a real physics step, which is what a reset has to
    survive to mean anything.
    """
    for state in RaceState:
        track, space, log, grid_pos = _race_parts()

        # A car stranded far from the grid, carrying speed and progress.
        car = _car(space, log, 0, grid_pos + Vec2(400.0, 250.0), 2.0)
        car.set_velocity(Vec2(250.0, -120.0))
        car.body.angular_velocity = 1.5
        ledgers, monitors = [LapLedger(credited_laps=2), LapLedger()], [DirectionMonitor(), DirectionMonitor()]
        d = RaceDirector()
        d.start_race(3)
        d.elapsed = 42.0
        d.state = state  # from every state alike

        # Ask for a fresh race.
        pending = PendingCommands(restart=True)
        handle_restart(pending, track, TuningStore(), d, ledgers, monitors, [car])
        director.advance_clock(d, DT, RaceEvents())
        space.step(DT)

        assert d.state is RaceState.RUNNING, f"from {state.name} a fresh race is under way"
        assert d.elapsed < COUNTDOWN_SECONDS, "the countdown is still running"
        assert d.movement_held(), "the cars are held for the countdown"

        at = car.position()
        assert at.distance(grid_pos) < 1.0, (
            f"from {state.name} the car is {at.distance(grid_pos):.1f} from its grid slot while the "
            "countdown is running; it was not reset before the countdown"
        )
        assert car.velocity().length() < 1.0, f"the car still carries speed: {car.velocity()}"
        assert ledgers[0].credited_laps == 0, "laps cleared"
        assert ledgers[0].next_expected == 1, "checkpoint progress cleared"


# @need:Cars stay on the grid for the whole countdown, TEST_COUNTDOWN_HOLD, test, [REQ_EQUAL_START, REQ_RESET_BEFORE_COUNTDOWN]
def test_the_cars_stay_on_the_grid_for_the_whole_countdown_but_not_after():
    """The cars must be on the grid for the WHOLE countdown, not merely placed
    there at the instant it begins — and later the car must be free, which is
    the obvious way to get the first part wrong.
    """
    track, space, log, grid_pos = _race_parts()
    car = _car(space, log, 0, grid_pos + Vec2(500.0, -300.0))
    ledgers, monitors = [LapLedger(), LapLedger()], [DirectionMonitor(), DirectionMonitor()]
    d = RaceDirector()
    store = TuningStore()
    pending = PendingCommands(restart=True)

    def update() -> None:
        handle_restart(pending, track, store, d, ledgers, monitors, [car])
        director.advance_clock(d, DT, RaceEvents())
        hold_grid_during_countdown(d, track, [car])
        space.step(DT)

    # Every step of the countdown, the car is on the grid.
    countdown_steps = int(COUNTDOWN_SECONDS * SIM_HZ)
    for step in range(countdown_steps):
        update()
        # Shove it, as a lingering solver impulse would.
        car.set_velocity(Vec2(600.0, 600.0))
        at = car.position()
        assert at.distance(grid_pos) < 2.0, (
            f"step {step} of the countdown found the car {at.distance(grid_pos):.1f} off the grid"
        )

    # Once released, the car is free and is NOT dragged back.
    for _ in range(40):
        car.set_velocity(Vec2(400.0, 0.0))
        update()
    assert car.position().distance(grid_pos) > 20.0, "the car was still pinned to the grid after the countdown ended"
    assert not math.isnan(car.heading())
