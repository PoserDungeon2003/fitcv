"""Rep counting state machine.

Input per frame: a dict of landmark name -> (x_px, y_px, visibility), e.g.
{"left_elbow": (320.0, 240.0, 0.98), ...}. This keeps the counter independent
of the pose model, so it is easy to unit test and to swap MediaPipe for
another model (YOLO-pose, MoveNet...) later.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from .exercises import Exercise
from .geometry import EMA, angle_deg

Landmarks = Mapping[str, tuple[float, float, float]]
MIN_VISIBILITY = 0.5


@dataclass
class Rep:
    index: int
    start_t: float
    end_t: float
    min_angle: float
    issues: list[str]

    @property
    def duration(self) -> float:
        return self.end_t - self.start_t

    @property
    def good(self) -> bool:
        return not self.issues


@dataclass
class FrameResult:
    angle: Optional[float]  # smoothed main angle, None if body not visible
    stage: Optional[str]  # None (waiting for start position), "up" or "down"
    reps: int
    good_reps: int
    issues: list[str]  # form problems seen in this frame
    side: Optional[str]
    completed_rep: Optional[Rep] = None


def pick_side(lm: Landmarks, joint_names: set[str]) -> Optional[str]:
    """Use the body side the camera sees best (higher mean visibility)."""
    best, best_vis = None, MIN_VISIBILITY
    for side in ("left", "right"):
        pts = [lm.get(f"{side}_{j}") for j in joint_names]
        if any(p is None for p in pts):
            continue
        vis = sum(p[2] for p in pts) / len(pts)
        if vis >= best_vis:
            best, best_vis = side, vis
    return best


def joint_angle(lm: Landmarks, side: str, joints: tuple[str, str, str]) -> float:
    a, b, c = (lm[f"{side}_{j}"] for j in joints)
    return angle_deg(a, b, c)


@dataclass
class RepCounter:
    exercise: Exercise
    smoothing: float = 0.5
    min_rep_seconds: float = 0.4  # ignore impossibly fast "reps" (detection glitches)

    reps: int = 0
    good_reps: int = 0
    stage: Optional[str] = None
    history: list[Rep] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._ema = EMA(self.smoothing)
        self._rep_start = 0.0
        self._rep_min = 180.0
        self._rep_issues: set[str] = set()
        names = set(self.exercise.joints)
        for fc in self.exercise.form_checks:
            names |= set(fc.joints)
        self._needed = names

    def reset(self) -> None:
        self.reps = self.good_reps = 0
        self.stage = None
        self.history.clear()
        self._ema.reset()

    def update(self, lm: Optional[Landmarks], t: float) -> FrameResult:
        side = pick_side(lm, self._needed) if lm else None
        if side is None:
            return FrameResult(None, self.stage, self.reps, self.good_reps, [], None)

        ex = self.exercise
        angle = self._ema.update(joint_angle(lm, side, ex.joints))

        issues = []
        for fc in ex.form_checks:
            if fc.phase == "down" and self.stage != "down":
                continue
            a = joint_angle(lm, side, fc.joints)
            if not fc.min_angle <= a <= fc.max_angle:
                issues.append(fc.message)

        completed = None
        if self.stage is None:
            if angle > ex.high:  # wait until the user is in the start position
                self.stage = "up"
        elif self.stage == "up":
            if angle < ex.low:
                self.stage = "down"
                self._rep_start, self._rep_min, self._rep_issues = t, angle, set(issues)
        elif self.stage == "down":
            self._rep_min = min(self._rep_min, angle)
            self._rep_issues |= set(issues)
            if angle > ex.high:
                self.stage = "up"
                if t - self._rep_start >= self.min_rep_seconds:
                    self.reps += 1
                    completed = Rep(self.reps, self._rep_start, t, round(self._rep_min, 1), sorted(self._rep_issues))
                    self.good_reps += completed.good
                    self.history.append(completed)

        return FrameResult(angle, self.stage, self.reps, self.good_reps, issues, side, completed)
