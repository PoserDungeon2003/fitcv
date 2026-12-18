"""Tests use synthetic skeletons, so no camera or model is needed."""
import math

import pytest

from fitcv import EXERCISES, RepCounter
from fitcv.geometry import angle_deg


def test_angle_basic():
    assert angle_deg((1, 0), (0, 0), (0, 1)) == pytest.approx(90)
    assert angle_deg((1, 0), (0, 0), (-1, 0)) == pytest.approx(180)


def pushup_pose(elbow_angle: float, body_angle: float = 180, side="left", vis=0.9):
    """Side-view push-up skeleton with a given elbow angle and shoulder-hip-ankle angle."""
    s = (300.0, 200.0)
    e = (300.0, 280.0)  # upper arm straight down
    rad = math.radians(elbow_angle)
    w = (e[0] + 80 * math.sin(rad), e[1] - 80 * math.cos(rad))
    h = (450.0, 200.0)
    b = math.radians(180 - body_angle)
    a = (h[0] + 150 * math.cos(b), h[1] + 150 * math.sin(b))
    pts = {"shoulder": s, "elbow": e, "wrist": w, "hip": h, "ankle": a}
    return {f"{side}_{k}": (x, y, vis) for k, (x, y) in pts.items()}


def run(counter, angles, fps=30, **kw):
    for i, ang in enumerate(angles):
        r = counter.update(pushup_pose(ang, **kw), i / fps)
    return r


def reps_sequence(n, frames_per_half=15):
    down = [170 - (170 - 70) * i / frames_per_half for i in range(frames_per_half)]
    return (down + down[::-1]) * n + [170] * 5


def test_counts_pushups():
    r = run(RepCounter(EXERCISES["pushup"]), reps_sequence(5))
    assert r.reps == 5 and r.good_reps == 5


def test_half_reps_not_counted():
    half = [170 - 50 * i / 15 for i in range(15)]  # only down to 120 deg
    r = run(RepCounter(EXERCISES["pushup"]), (half + half[::-1]) * 4)
    assert r.reps == 0


def test_bad_form_flagged():
    r = run(RepCounter(EXERCISES["pushup"]), reps_sequence(3), body_angle=130)
    assert r.reps == 3 and r.good_reps == 0
    assert r.issues


def test_waits_for_start_position():
    c = RepCounter(EXERCISES["pushup"])
    r = run(c, [70] * 10)  # starts at the bottom
    assert r.stage is None and r.reps == 0


def test_low_visibility_ignored():
    c = RepCounter(EXERCISES["pushup"])
    r = c.update(pushup_pose(90, vis=0.1), 0)
    assert r.angle is None


def test_uses_right_side():
    r = run(RepCounter(EXERCISES["pushup"]), reps_sequence(2), side="right")
    assert r.reps == 2 and r.side == "right"


def test_too_fast_rep_ignored():
    r = run(RepCounter(EXERCISES["pushup"]), reps_sequence(3, frames_per_half=3))
    assert r.reps == 0
