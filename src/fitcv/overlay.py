"""Draw the skeleton and a small HUD on frames with OpenCV."""
from __future__ import annotations

import cv2
import numpy as np

from .counter import FrameResult
from .pose import SKELETON

GREEN, RED, WHITE, DARK = (80, 200, 120), (60, 60, 230), (255, 255, 255), (30, 30, 30)


def draw_skeleton(frame: np.ndarray, lm: dict | None, bad: bool = False) -> None:
    if not lm:
        return
    color = RED if bad else GREEN
    for a, b in SKELETON:
        pa, pb = lm.get(a), lm.get(b)
        if pa and pb and pa[2] > 0.5 and pb[2] > 0.5:
            cv2.line(frame, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), color, 3, cv2.LINE_AA)
    for x, y, v in lm.values():
        if v > 0.5:
            cv2.circle(frame, (int(x), int(y)), 5, WHITE, -1, cv2.LINE_AA)


def draw_hud(frame: np.ndarray, exercise_name: str, r: FrameResult) -> None:
    cv2.rectangle(frame, (0, 0), (300, 120), DARK, -1)
    cv2.putText(frame, exercise_name, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2, cv2.LINE_AA)
    cv2.putText(frame, f"Reps {r.reps}  (good {r.good_reps})", (12, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.75, GREEN, 2, cv2.LINE_AA)
    stage = r.stage or "get into start position"
    angle = f"{r.angle:.0f} deg" if r.angle is not None else "no body detected"
    cv2.putText(frame, f"{stage} | {angle}", (12, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1, cv2.LINE_AA)
    for i, msg in enumerate(r.issues[:2]):
        y = frame.shape[0] - 20 - 30 * i
        cv2.putText(frame, msg, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, RED, 2, cv2.LINE_AA)
