"""Thin entry point: open the window, then read, step, paint, repeat."""

from __future__ import annotations

import pygame

from racing_demo import appearance, cues, grid, input, overlay, panel, reload, render, view
from racing_demo.clock import FixedClock
from racing_demo.session import Session
from racing_demo.track_art import spawn_track_art

TITLE = "TopDown Racing Showcase"

#: Frames drawn per second at most. The simulation runs at its own fixed rate
#: whatever this is set to; it only saves power.
FRAME_CAP = 144


def main() -> None:
    pygame.init()
    window = pygame.display.set_mode((int(view.NOMINAL_VIEWPORT.x), int(view.NOMINAL_VIEWPORT.y)))
    pygame.display.set_caption(TITLE)

    session = Session.build()
    watch = reload.SettingsWatch()
    reload.poll_settings(watch, session.tuning, 0.0)
    appearance.refresh_car_colours(session.cars, session.tuning.in_force())

    camera = view.spawn_camera(session.track)
    background = render.paint_background(spawn_track_art(session.track), camera)
    panels = panel.spawn_panels()
    message = overlay.spawn_overlay()
    tones = cues.PygameTonePlayer()

    joysticks: dict[int, pygame.joystick.JoystickType] = {}
    frame_clock = pygame.time.Clock()
    fixed = FixedClock()
    last_error = None

    running = True
    while running:
        frame_seconds = frame_clock.tick(FRAME_CAP) / 1000.0

        # Everything seen on the frame: device changes and one-shot presses.
        keys_down, buttons_down = [], []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                keys_down.append(event.key)
            elif event.type == pygame.JOYBUTTONDOWN:
                buttons_down.append(event.button)
            elif event.type == pygame.JOYDEVICEADDED:
                js = pygame.joystick.Joystick(event.device_index)
                joysticks[js.get_instance_id()] = js
            elif event.type == pygame.JOYDEVICEREMOVED:
                joysticks.pop(event.instance_id, None)
        grid.latch_commands(session.pending, keys_down, buttons_down)

        reload.poll_settings(watch, session.tuning, frame_seconds)
        if watch.last_error != last_error:
            last_error = watch.last_error
            if last_error:
                print(f"[settings] {last_error} — keeping the last good settings")

        # Everything that moves a car runs on the fixed step.
        is_held = pygame.key.get_pressed().__getitem__
        pads = input.read_pads(list(joysticks.values()))
        for _ in range(fixed.advance(frame_seconds)):
            intents = input.slot_intents(is_held, pads)
            session.fixed_step(intents, fixed.step_seconds)

        # Everything that only sounds or draws runs once per frame.
        cues.play_cues(session.events.drain(), tones)
        tuning = session.tuning.in_force()
        appearance.refresh_car_colours(session.cars, tuning)
        panel.refresh_panels(panels, tuning, session.ledgers, session.director)
        overlay.refresh_overlay(message, session.director, session.monitors)

        render.paint_frame(window, background, camera, session.cars, panels, message)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
