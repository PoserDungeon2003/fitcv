"""Exercise definitions.

Every exercise is described the same way: one *main joint angle* that goes
from HIGH (start position) to LOW (bottom of the rep) and back to HIGH.
One full HIGH -> LOW -> HIGH cycle is one rep.

Think of it like a light switch with two thresholds: the switch only flips
to "down" once the angle drops below `low`, and only flips back to "up" (and
counts a rep) once it rises above `high`. The gap between the two
(hysteresis) stops jitter from counting fake reps.

Add a new exercise by adding one entry to EXERCISES.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FormCheck:
    """A rule on one joint angle; violated if the angle leaves [min_angle, max_angle]."""

    joints: tuple[str, str, str]  # e.g. ("shoulder", "hip", "ankle"), side prefix added at runtime
    message: str
    min_angle: float = 0.0
    max_angle: float = 180.0
    phase: str = "any"  # "any" or "down" (only checked during the bottom half of the rep)


@dataclass(frozen=True)
class Exercise:
    name: str
    joints: tuple[str, str, str]  # main angle, vertex in the middle
    low: float  # angle must go below this to reach the "down" phase
    high: float  # angle must return above this to complete the rep
    form_checks: tuple[FormCheck, ...] = field(default_factory=tuple)
    tip: str = ""


EXERCISES: dict[str, Exercise] = {
    "pushup": Exercise(
        name="Push-up",
        joints=("shoulder", "elbow", "wrist"),
        low=90,
        high=155,
        form_checks=(
            FormCheck(("shoulder", "hip", "ankle"), "Keep your body straight (hips sagging or piking)", min_angle=150),
        ),
        tip="Film from the side, whole body in frame.",
    ),
    "squat": Exercise(
        name="Squat",
        joints=("hip", "knee", "ankle"),
        low=100,
        high=160,
        form_checks=(
            FormCheck(("shoulder", "hip", "knee"), "Chest up - leaning too far forward", min_angle=45, phase="down"),
        ),
        tip="Film from the side, whole body in frame.",
    ),
    "curl": Exercise(
        name="Bicep curl",
        joints=("shoulder", "elbow", "wrist"),
        low=50,
        high=150,
        form_checks=(
            FormCheck(("hip", "shoulder", "elbow"), "Keep your elbow by your side", max_angle=35),
        ),
        tip="Film from the side, upper body in frame.",
    ),
    "situp": Exercise(
        name="Sit-up",
        joints=("shoulder", "hip", "knee"),
        low=70,
        high=115,
        tip="Film from the side while lying down.",
    ),
}
