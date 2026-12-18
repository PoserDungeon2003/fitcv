"""Command line app: count reps from a webcam or a video file.

    fitcv --exercise pushup                 # webcam 0
    fitcv --exercise squat --source my.mp4  # video file
    fitcv --exercise pushup --source my.mp4 --no-display --save-video out.mp4

Keys in the window: q = quit, r = reset counter.
"""
from __future__ import annotations

import argparse
import time

import cv2

from .counter import RepCounter
from .exercises import EXERCISES
from .overlay import draw_hud, draw_skeleton
from .pose import DEFAULT_MODEL, PoseEstimator
from .session import save_session


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Count workout reps with computer vision.")
    p.add_argument("--exercise", "-e", choices=sorted(EXERCISES), default="pushup")
    p.add_argument("--source", "-s", default="0", help="webcam index or video path")
    p.add_argument("--model", default=str(DEFAULT_MODEL))
    p.add_argument("--no-display", action="store_true", help="run headless (video files)")
    p.add_argument("--save-video", help="write annotated video to this path")
    p.add_argument("--log-dir", default="sessions")
    return p.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    ex = EXERCISES[args.exercise]
    source = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"Could not open source {args.source!r}")

    is_file = not isinstance(source, int)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    writer = None
    counter = RepCounter(ex)
    print(f"{ex.name}: {ex.tip}")

    with PoseEstimator(args.model) as pose:
        frame_idx, t0 = 0, time.monotonic()
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if not is_file:
                frame = cv2.flip(frame, 1)  # mirror webcam
            t = frame_idx / fps if is_file else time.monotonic() - t0
            frame_idx += 1

            lm = pose.detect(frame, int(t * 1000))
            r = counter.update(lm, t)
            if r.completed_rep:
                rep = r.completed_rep
                note = "ok" if rep.good else ", ".join(rep.issues)
                print(f"rep {rep.index}: {rep.duration:.1f}s, depth {rep.min_angle} deg - {note}")

            draw_skeleton(frame, lm, bad=bool(r.issues))
            draw_hud(frame, ex.name, r)

            if args.save_video:
                if writer is None:
                    h, w = frame.shape[:2]
                    writer = cv2.VideoWriter(args.save_video, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
                writer.write(frame)
            if not args.no_display:
                cv2.imshow("fitcv", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("r"):
                    counter.reset()

    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()
    print(f"\nDone: {counter.reps} reps ({counter.good_reps} with good form)")
    path = save_session(counter.history, args.exercise, args.log_dir)
    if path:
        print(f"Session saved to {path}")


if __name__ == "__main__":
    main()
