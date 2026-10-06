"""A small immutable 2D vector, so the rules need no graphics library."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Vec2:
    x: float = 0.0
    y: float = 0.0

    def __add__(self, o: Vec2) -> Vec2:
        return Vec2(self.x + o.x, self.y + o.y)

    def __sub__(self, o: Vec2) -> Vec2:
        return Vec2(self.x - o.x, self.y - o.y)

    def __mul__(self, k: float) -> Vec2:
        return Vec2(self.x * k, self.y * k)

    __rmul__ = __mul__

    def __truediv__(self, k: float) -> Vec2:
        return Vec2(self.x / k, self.y / k)

    def __neg__(self) -> Vec2:
        return Vec2(-self.x, -self.y)

    def dot(self, o: Vec2) -> float:
        return self.x * o.x + self.y * o.y

    def cross(self, o: Vec2) -> float:
        """The z component of the 3D cross product; positive when `o` is to the left."""
        return self.x * o.y - self.y * o.x

    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y

    def distance(self, o: Vec2) -> float:
        return math.hypot(self.x - o.x, self.y - o.y)

    def distance_squared(self, o: Vec2) -> float:
        dx, dy = self.x - o.x, self.y - o.y
        return dx * dx + dy * dy

    def normalize_or_zero(self) -> Vec2:
        n = self.length()
        return Vec2(self.x / n, self.y / n) if n > 0.0 else Vec2()

    def lerp(self, o: Vec2, t: float) -> Vec2:
        return Vec2(self.x + (o.x - self.x) * t, self.y + (o.y - self.y) * t)

    def perp(self) -> Vec2:
        """This vector turned a quarter turn counter-clockwise: its left side."""
        return Vec2(-self.y, self.x)

    def to_angle(self) -> float:
        return math.atan2(self.y, self.x)

    def rotate(self, angle: float) -> Vec2:
        c, s = math.cos(angle), math.sin(angle)
        return Vec2(self.x * c - self.y * s, self.x * s + self.y * c)

    def abs(self) -> Vec2:
        return Vec2(abs(self.x), abs(self.y))

    def min(self, o: Vec2) -> Vec2:
        return Vec2(min(self.x, o.x), min(self.y, o.y))

    def max(self, o: Vec2) -> Vec2:
        return Vec2(max(self.x, o.x), max(self.y, o.y))

    def max_element(self) -> float:
        return max(self.x, self.y)

    @staticmethod
    def from_angle(angle: float) -> Vec2:
        return Vec2(math.cos(angle), math.sin(angle))

    def __iter__(self):
        yield self.x
        yield self.y


ZERO = Vec2(0.0, 0.0)
