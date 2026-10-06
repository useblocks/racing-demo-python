"""One-shot commands seen on the frame loop, consumed on the fixed step.

A key or button press arrives as ONE event on ONE frame. The rules that act on
it run on the FIXED step, and at a high frame rate most frames run no fixed
step at all, so acting on the event only when a step happens to run in the
same frame would silently drop most presses. Latching it here and clearing it
on consumption makes a press survive to the next step whatever the frame rate,
and be acted on exactly once.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PendingCommands:
    start: bool = False
    restart: bool = False
    pause: bool = False

    # Take one latched command, leaving its slot empty.
    # @need:Hand latched commands to the fixed schedule exactly once, IMPL_CLOCK_COMMAND_LATCH, impl, [REQ_FIXED_TIMESTEP]
    def take(self, name: str) -> bool:
        was = getattr(self, name)
        setattr(self, name, False)
        return was

    def take_start(self) -> bool:
        return self.take("start")

    def take_restart(self) -> bool:
        return self.take("restart")

    def take_pause(self) -> bool:
        return self.take("pause")
