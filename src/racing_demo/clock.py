"""The fixed-step accumulator that decouples simulation from frame rate."""

from __future__ import annotations

from racing_demo import SIM_HZ

#: The longest frame the clock will account for, in seconds.
#:
#: A window dragged across the screen, or a breakpoint, can stall a frame for
#: seconds. Catching up all of that at once would run hundreds of steps in one
#: frame and freeze the game further; it is dropped instead.
MAX_FRAME_SECONDS = 0.25

_NANOS = 1_000_000_000


class FixedClock:
    """Counts out whole fixed steps from frames of any length.

    Time is kept in whole nanoseconds, not in floating-point seconds, so adding
    up thousands of short frames never drifts away from the same span of time
    delivered in a few long ones.
    """

    def __init__(self, hz: float = SIM_HZ) -> None:
        # Truncated, never rounded up: a step a fraction of a nanosecond SHORT
        # means a whole number of seconds always holds its full count of steps,
        # where one a fraction too long would lose the last step of every span.
        self.step_nanos = int(_NANOS // hz)
        self.step_seconds = self.step_nanos / _NANOS
        self._accumulated = 0

    # How many fixed steps a frame of `frame_seconds` lets the simulation take.
    #
    # Whatever is left over, always less than one step, carries into the next
    # frame, so no time is lost and none is counted twice.
    # @need:Count out whole fixed steps from frames of any length, IMPL_CLOCK_ACCUMULATOR, impl, [REQ_FIXED_TIMESTEP]
    def advance(self, frame_seconds: float) -> int:
        self._accumulated += round(min(frame_seconds, MAX_FRAME_SECONDS) * _NANOS)
        steps, self._accumulated = divmod(self._accumulated, self.step_nanos)
        return steps
