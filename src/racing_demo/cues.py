"""Tone frequencies for the race cues, and the player that sounds them."""

from __future__ import annotations

import math
from array import array
from typing import Protocol

from racing_demo.events import RaceEvents

#: Duration of every cue tone, comfortably above the 80 ms minimum.
CUE_MILLIS = 120

#: The three counting ticks of the start countdown.
COUNTDOWN_TICK_HZ = 440.0

#: The release tick that ends the countdown; still a countdown tone.
COUNTDOWN_RELEASE_HZ = 660.0

#: The lap-completed tone, above every countdown tone by at least 220 Hz.
LAP_HZ = 880.0

#: The highest frequency any start-countdown tone uses.
HIGHEST_COUNTDOWN_HZ = COUNTDOWN_RELEASE_HZ

#: Loudness of a cue, as a fraction of full scale.
CUE_VOLUME = 0.35


# Frequency of the countdown tone for a given remaining-second index.
# @need:Pitch every countdown tick below the lap tone, IMPL_CUES_COUNTDOWN_PITCH, impl, [REQ_COUNTDOWN_CUE, REQ_LAP_CUE]
def countdown_hz(tick: int) -> float:
    return COUNTDOWN_RELEASE_HZ if tick >= 3 else COUNTDOWN_TICK_HZ


class TonePlayer(Protocol):
    def play(self, hz: float, millis: int) -> None: ...


# One sine tone as signed 16-bit samples, faded in and out over 5 ms so it
# starts and stops without a click.
# @need:Synthesise a sine tone of the cue's pitch and length, IMPL_CUES_TONE, impl, [REQ_COUNTDOWN_CUE, REQ_LAP_CUE]
def tone_samples(hz: float, millis: int, rate: int, channels: int = 1) -> array:
    count = rate * millis // 1000
    fade = max(1, rate * 5 // 1000)
    out = array("h")
    for i in range(count):
        envelope = min(1.0, i / fade, (count - 1 - i) / fade)
        value = int(32767 * CUE_VOLUME * envelope * math.sin(2.0 * math.pi * hz * i / rate))
        out.extend([value] * channels)
    return out


class PygameTonePlayer:
    """Sounds cues through pygame's mixer, or stays silent with no audio device."""

    def __init__(self) -> None:
        import pygame

        self._pygame = pygame
        self._cache: dict[tuple[float, int], object] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=1)
            self._format = pygame.mixer.get_init()
        except pygame.error:
            self._format = None

    def play(self, hz: float, millis: int) -> None:
        if not self._format:
            return
        rate, _size, channels = self._format
        key = (hz, millis)
        if key not in self._cache:
            samples = tone_samples(hz, millis, rate, channels)
            self._cache[key] = self._pygame.mixer.Sound(buffer=samples.tobytes())
        self._cache[key].play()


# Plays one tone per race event, in the same frame the event is reported.
# @need:Sound a tone on each countdown second and lap credit, IMPL_CUES_PLAY, impl, [REQ_COUNTDOWN_CUE, REQ_LAP_CUE]
def play_cues(events: RaceEvents, player: TonePlayer) -> None:
    for tick in events.countdown_ticks:
        player.play(countdown_hz(tick), CUE_MILLIS)
    for _ in events.laps_credited:
        player.play(LAP_HZ, CUE_MILLIS)
