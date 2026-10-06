"""The simulation clock, and the cues it drives."""

from racing_demo import SIM_HZ
from racing_demo.clock import FixedClock
from racing_demo.commands import PendingCommands
from racing_demo.cues import CUE_MILLIS, LAP_HZ, countdown_hz, play_cues
from racing_demo.events import RaceEvents
from racing_demo.input import Intent
from racing_demo.motion import CarMotion, step, velocity_vector
from racing_demo.tuning import Tuning

#: What the fixed-step accumulator may legitimately hold back at the end of a
#: run: strictly less than one step. Nothing else may vary with the rate.
ACCUMULATOR_SLACK = 1


def _steps_over(seconds: int, fps: int) -> int:
    """Run `seconds` of play, delivered in frames of ``1/fps``."""
    clock = FixedClock(SIM_HZ)
    return sum(clock.advance(1.0 / fps) for _ in range(seconds * fps))


# @need:The same span of play is the same number of steps at any frame rate, TEST_STEP_COUNT_STABLE, test, [REQ_FIXED_TIMESTEP]
def test_the_same_span_of_play_is_the_same_number_of_steps_at_any_frame_rate():
    """The same second of play must advance the simulation by the same amount on
    a fast machine and a slow one.
    """
    seconds = 5
    expected = int(seconds * SIM_HZ)
    counts = {fps: _steps_over(seconds, fps) for fps in (20, 60, 144, 240)}

    for fps, got in counts.items():
        assert abs(got - expected) <= ACCUMULATOR_SLACK, (
            f"at {fps} fps, {seconds}s of play advanced the simulation {got} steps, "
            f"expected about {expected}: speed would depend on the machine"
        )
    # And the rates agree with each other, which is the property that matters.
    assert abs(counts[20] - counts[240]) <= ACCUMULATOR_SLACK


# @need:A car covers the same ground whatever the frame rate, TEST_DISTANCE_STABLE, test, [REQ_FIXED_TIMESTEP]
def test_a_car_covers_the_same_ground_whatever_the_frame_rate():
    """The same distance covered, not merely the same number of ticks."""
    tuning = Tuning()
    dt = 1.0 / SIM_HZ

    def drive(ticks: int) -> float:
        m = CarMotion()
        travelled = 0.0
        for _ in range(ticks):
            m = step(m, Intent(steer=0.0, throttle=1.0), tuning, dt)
            travelled += velocity_vector(m).length() * dt
        return travelled

    # Two seconds of play is two seconds of play, however it was rendered. The
    # fixed-step accumulator may hold back less than one step at the end of a
    # run, so the two can differ by at most the ground one step covers.
    one_step = tuning.max_speed * dt
    two_seconds = drive(_steps_over(2, 20))
    also_two = drive(_steps_over(2, 240))
    assert abs(two_seconds - also_two) < one_step, (
        f"distance differed between frame rates by more than one step: "
        f"{two_seconds} vs {also_two} (one step covers {one_step})"
    )
    assert two_seconds > 0.0


class _RecordingPlayer:
    def __init__(self) -> None:
        self.played: list[tuple[float, int]] = []

    def play(self, hz: float, millis: int) -> None:
        self.played.append((hz, millis))


# @need:Every race event asks for a tone, TEST_CUES_REQUESTED, test, [REQ_COUNTDOWN_CUE, REQ_LAP_CUE]
def test_every_race_event_asks_for_a_tone():
    """Whether a tone is audible depends on the machine's audio stack, but
    whether the game ASKS for one is ours. This pins the asking.
    """
    player = _RecordingPlayer()
    play_cues(RaceEvents(), player)
    assert player.played == [], "silence until something happens"

    play_cues(RaceEvents(countdown_ticks=[0, 3], laps_credited=[0]), player)
    assert len(player.played) == 3, f"one tone per event, got {len(player.played)}"
    assert player.played == [
        (countdown_hz(0), CUE_MILLIS),
        (countdown_hz(3), CUE_MILLIS),
        (LAP_HZ, CUE_MILLIS),
    ]


# @need:A single press survives to the fixed step exactly once, TEST_PRESS_LATCH, test, [REQ_FIXED_TIMESTEP]
def test_a_single_press_survives_to_the_fixed_step_exactly_once():
    """Regression. A press arrives as one event on one FRAME, but the rules that
    act on it run on the FIXED step. At 240 fps against a 60 Hz step, three
    frames in four run no fixed step at all, so acting on the press only when a
    step ran in the same frame would drop it most of the time. Latching it must
    make the press survive — and be acted on exactly once, not once per step.
    """
    for fps in (30, 60, 144, 240):
        clock = FixedClock(SIM_HZ)
        pending = PendingCommands()
        seen = 0

        # One press, on one frame, as a real button would give.
        pending.start = True

        # Run a whole second: plenty of fixed steps follow the press.
        for _ in range(fps):
            for _ in range(clock.advance(1.0 / fps)):
                if pending.take_start():
                    seen += 1

        assert seen == 1, f"at {fps} fps a single press was acted on {seen} times, expected exactly once"
