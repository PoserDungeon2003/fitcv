"""Small geometry helpers used by the rep counters."""
from __future__ import annotations

import math
from typing import Sequence

Point = Sequence[float]  # (x, y) in pixels


def angle_deg(a: Point, b: Point, c: Point) -> float:
    """Angle ABC in degrees (0-180), with B as the vertex.

    Example: angle_deg(shoulder, elbow, wrist) is the elbow angle.
    Use pixel coordinates (not normalised 0-1 values) so the angle is not
    distorted by the frame's aspect ratio.
    """
    bax, bay = a[0] - b[0], a[1] - b[1]
    bcx, bcy = c[0] - b[0], c[1] - b[1]
    norm = math.hypot(bax, bay) * math.hypot(bcx, bcy)
    if norm == 0:
        return 0.0
    cos = max(-1.0, min(1.0, (bax * bcx + bay * bcy) / norm))
    return math.degrees(math.acos(cos))


class EMA:
    """Exponential moving average to smooth jittery angles."""

    def __init__(self, alpha: float = 0.4):
        if not 0 < alpha <= 1:
            raise ValueError("alpha must be in (0, 1]")
        self.alpha = alpha
        self.value: float | None = None

    def update(self, x: float) -> float:
        self.value = x if self.value is None else self.alpha * x + (1 - self.alpha) * self.value
        return self.value

    def reset(self) -> None:
        self.value = None
