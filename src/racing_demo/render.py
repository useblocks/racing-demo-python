"""Paints the session into a pygame window.

Decides nothing: every colour, shape and string it paints was already settled
by the rules. The circuit never changes during a race, so it is painted once
into a background image and only the cars, the readouts and the message are
painted on top of it every frame.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from racing_demo import art
from racing_demo.appearance import car_parts
from racing_demo.grid import Car
from racing_demo.overlay import AlertOverlay
from racing_demo.panel import PANEL_FONT_SIZE, StatusPanel
from racing_demo.track_art import LAYERS, TrackArt
from racing_demo.vec import Vec2
from racing_demo.view import Camera

#: Every layer of the picture, back to front. The circuit's own layers come
#: first, then the cars, then the readouts and the message on top.
PAINT_ORDER = (*LAYERS, "car", "panel", "overlay")

#: The background is painted this many times larger and smoothed down, which
#: gives the circuit soft edges without an anti-aliasing polygon routine.
SUPERSAMPLE = 2


def _points(camera: Camera, polygon: Sequence[Vec2], k: float = 1.0) -> list[tuple[float, float]]:
    return [(x * k, y * k) for x, y in (camera.to_screen(p) for p in polygon)]


def _font(size: int) -> pygame.font.Font:
    return pygame.font.Font(None, round(size * 1.35))


# Paint every layer of the circuit, back to front, into one background image.
#
# A translucent layer is painted onto a layer of its own first and then laid
# over the picture, so its alpha blends with what is beneath it rather than
# replacing it.
# @need:Paint every layer back to front with the cars above the road, IMPL_RENDER_LAYERS, impl, [REQ_BOTH_VISIBLE]
def paint_background(track_art: TrackArt, camera: Camera) -> pygame.Surface:
    w, h = int(camera.viewport.x), int(camera.viewport.y)
    big = pygame.Surface((w * SUPERSAMPLE, h * SUPERSAMPLE))
    big.fill(art.to_rgb255(art.FELT))
    for layer in PAINT_ORDER:
        shapes = track_art.layers.get(layer, [])
        translucent = any(len(colour) == 4 for colour, _ in shapes)
        target = pygame.Surface(big.get_size(), pygame.SRCALPHA) if translucent else big
        for colour, polygon in shapes:
            rgba = art.to_rgba255(colour) if len(colour) == 4 else art.to_rgb255(colour)
            pygame.draw.polygon(target, rgba, _points(camera, polygon, SUPERSAMPLE))
        if translucent:
            big.blit(target, (0, 0))
    return pygame.transform.smoothscale(big, (w, h))


def paint_cars(surface: pygame.Surface, camera: Camera, cars: Sequence[Car]) -> None:
    for car in cars:
        for colour, polygon in car_parts(car.art, car.position(), car.heading()):
            points = _points(camera, polygon)
            rgb = art.to_rgb255(colour)
            pygame.draw.polygon(surface, rgb, points)
            pygame.draw.aalines(surface, rgb, True, points)


# Paint each readout on its opaque plate, in its own player's colour.
# @need:Paint each readout on an opaque plate in the player's colour, IMPL_RENDER_PANEL, impl, [REQ_COLOUR_HUD, REQ_PANEL_PLATE]
def paint_panels(surface: pygame.Surface, panels: Sequence[StatusPanel]) -> None:
    font = _font(PANEL_FONT_SIZE)
    for panel in panels:
        lines = [font.render(line, True, art.to_rgb255(panel.text_colour)) for line in panel.text.split("\n")]
        width = max(line.get_width() for line in lines) + 28
        height = sum(line.get_height() for line in lines) + 18
        x = 16 if panel.player == 0 else surface.get_width() - 16 - width
        plate = pygame.Rect(x, 14, width, height)
        # Opaque: a see-through plate would take on the colour of the circuit
        # beneath it, and no such plate can hold a floor against a text colour
        # that is itself unconstrained.
        pygame.draw.rect(surface, art.to_rgb255(panel.plate), plate, border_radius=10)
        pygame.draw.rect(surface, art.to_rgb255(panel.border), plate, width=2, border_radius=10)
        y = plate.top + 9
        for line in lines:
            surface.blit(line, (plate.left + 14, y))
            y += line.get_height()


# Paint the one centre message on the darker plate that carries it.
# @need:Paint the centre message on its darker plate, IMPL_RENDER_OVERLAY, impl, [REQ_OVERLAY_BLACK]
def paint_overlay(surface: pygame.Surface, overlay: AlertOverlay) -> None:
    if not overlay.text or overlay.plate is None:
        return
    font = _font(overlay.font_size)
    lines = [font.render(line, True, art.to_rgb255(overlay.text_colour)) for line in overlay.text.split("\n")]
    width = max(line.get_width() for line in lines) + 60
    height = sum(line.get_height() for line in lines) + 36
    plate = pygame.Rect(0, 0, width, height)
    plate.center = surface.get_rect().center
    layer = pygame.Surface(plate.size, pygame.SRCALPHA)
    rgba = (*art.to_rgb255(overlay.plate), round(overlay.plate_alpha * 255))
    pygame.draw.rect(layer, rgba, layer.get_rect(), border_radius=16)
    surface.blit(layer, plate.topleft)
    y = plate.top + 18
    for line in lines:
        surface.blit(line, (plate.centerx - line.get_width() // 2, y))
        y += line.get_height()


def paint_frame(
    surface: pygame.Surface,
    background: pygame.Surface,
    camera: Camera,
    cars: Sequence[Car],
    panels: Sequence[StatusPanel],
    overlay: AlertOverlay,
) -> None:
    surface.blit(background, (0, 0))
    paint_cars(surface, camera, cars)
    paint_panels(surface, panels)
    paint_overlay(surface, overlay)
