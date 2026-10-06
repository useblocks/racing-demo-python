"""Translation from raw device state to one intent per player slot."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import pygame

from racing_demo.tuning import PLAYER_COUNT


@dataclass(frozen=True)
class Intent:
    """One player's steering and throttle demand, each in ``-1.0 ..= 1.0``."""

    #: Positive steers left (counter-clockwise).
    steer: float = 0.0
    #: Positive drives forward.
    throttle: float = 0.0


@dataclass(frozen=True)
class PadState:
    """One gamepad's left stick, y up, each axis in ``-1.0 ..= 1.0``."""

    stick_x: float = 0.0
    stick_y: float = 0.0


#: Below this magnitude a gamepad axis reads as zero.
GAMEPAD_DEAD_ZONE = 0.15


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


# Apply the dead zone to one raw gamepad axis reading.
# @need:Apply the gamepad dead zone, IMPL_INPUT_DEAD_ZONE, impl, [REQ_INPUT_DEVICES]
def apply_dead_zone(raw: float) -> float:
    if abs(raw) < GAMEPAD_DEAD_ZONE:
        return 0.0
    return _clamp(raw, -1.0, 1.0)


# Merge one axis from the two bound sources.
#
# The source of larger magnitude wins. When the two are equal in magnitude and
# opposite in sign the result is zero, so they cancel rather than one silently
# winning.
# @need:Merge keyboard and gamepad on one axis, IMPL_INPUT_MERGE_AXIS, impl, [REQ_INPUT_DEVICES]
def merge_axis(keyboard: float, gamepad: float) -> float:
    k, g = _clamp(keyboard, -1.0, 1.0), _clamp(gamepad, -1.0, 1.0)
    if abs(k) > abs(g):
        return k
    if abs(g) > abs(k):
        return g
    if k == g:
        return k
    return 0.0  # equal magnitude, opposite sign


# Build one slot's intent from that slot's own two bound devices alone.
# @need:Merge both bound devices into one intent, IMPL_INPUT_MERGE_INTENT, impl, [REQ_INPUT_DEVICES]
def merge_intent(keyboard: Intent, gamepad: Intent) -> Intent:
    return Intent(
        steer=merge_axis(keyboard.steer, apply_dead_zone(gamepad.steer)),
        throttle=merge_axis(keyboard.throttle, apply_dead_zone(gamepad.throttle)),
    )


# Collapse a pair of opposed digital keys into one axis value.
# @need:Collapse a bound key pair to one axis value, IMPL_INPUT_AXIS_FROM_KEYS, impl, [REQ_INPUT_DEVICES]
def axis_from_keys(negative: bool, positive: bool) -> float:
    return float(positive) - float(negative)


#: Keyboard bindings for one slot: (steer-, steer+, throttle-, throttle+).
SLOT_KEYS: tuple[tuple[int, int, int, int], ...] = (
    (pygame.K_d, pygame.K_a, pygame.K_s, pygame.K_w),
    (pygame.K_RIGHT, pygame.K_LEFT, pygame.K_DOWN, pygame.K_UP),
)


# One intent per slot, each from that slot's own two bound devices alone.
#
# `pressed` answers whether one key is held. `pads` are the connected gamepads
# in a stable order: the first belongs to player one, the second to player two.
# @need:Derive each slot's intent from its own devices alone, IMPL_INPUT_SLOT_INTENTS, impl, [REQ_INPUT_DEVICES, REQ_INPUT_ISOLATION]
def slot_intents(pressed: Callable[[int], bool], pads: Sequence[PadState]) -> list[Intent]:
    out = []
    for slot in range(PLAYER_COUNT):
        k = SLOT_KEYS[slot]
        keyboard = Intent(
            steer=axis_from_keys(pressed(k[0]), pressed(k[1])),
            throttle=axis_from_keys(pressed(k[2]), pressed(k[3])),
        )
        if slot < len(pads):
            pad = pads[slot]
            gamepad = Intent(steer=-pad.stick_x, throttle=pad.stick_y)
        else:
            gamepad = Intent()
        out.append(merge_intent(keyboard, gamepad))
    return out


def read_pads(joysticks: Sequence[pygame.joystick.JoystickType]) -> list[PadState]:
    """Connected gamepads in a stable order, so slot bindings do not shuffle.

    SDL reports the stick's y axis growing DOWNWARDS; it is flipped here so
    pushing the stick forward reads as a positive throttle.
    """
    out = []
    for js in sorted(joysticks, key=lambda j: j.get_instance_id()):
        if js.get_numaxes() >= 2:
            out.append(PadState(stick_x=js.get_axis(0), stick_y=-js.get_axis(1)))
        else:
            out.append(PadState())
    return out
