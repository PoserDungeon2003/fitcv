# CLAUDE.md

FitCV counts workout reps (push-up, squat, bicep curl, sit-up) and flags form problems from a webcam or video. It runs MediaPipe Pose Landmarker to get body keypoints, computes joint angles, and feeds them to a state machine with two thresholds.

There are **two independent implementations of the same logic**:

| Part | Location | Runtime |
|---|---|---|
| Web app | `docs/index.html` (single file: HTML + CSS + JS module) | Browser; MediaPipe `tasks-vision@0.10.14` from jsDelivr CDN; served by GitHub Pages from `/docs` |
| Python package | `src/fitcv/` | CLI `fitcv` (OpenCV window or headless), writes `sessions/*.csv` |

## Commands

```bash
pip install -e ".[dev]"                 # install package + pytest
python scripts/download_model.py        # models/pose_landmarker_lite.task (--variant full|heavy)
pytest                                  # all tests; no camera/model/cv2 needed
pytest tests/test_counter.py::test_counts_pushups   # single test
fitcv -e squat -s clip.mp4 --no-display --save-video out.mp4
python -m http.server -d docs 8000      # serve the web app locally (camera needs localhost/HTTPS)
```

There is no linter or formatter configured. CI (`.github/workflows/ci.yml`) runs `pytest -q` on Python 3.12 with **only `numpy` and `pytest` installed**.

## Architecture (Python)

Data flows one way: `pose.py` → `counter.py` → `overlay.py` / `session.py`, wired together in `cli.py`.

- **`pose.py`**: `PoseEstimator` wraps MediaPipe in VIDEO mode and returns `{name: (x_px, y_px, visibility)}` for the 13 landmarks in `LANDMARK_NAMES`, or `None`. It is the only file that touches MediaPipe types; swapping the pose model means replacing this file. It also enforces strictly increasing timestamps, which MediaPipe requires.
- **`counter.py`**: `RepCounter.update(landmarks, t) -> FrameResult`. Picks the better-visible body side (`pick_side`, visibility ≥ 0.5), smooths the main angle with an EMA, then runs the state machine `None → "up" → "down" → "up"` (counts a rep). It waits for the start position (`angle > high`) before counting, and drops reps shorter than `min_rep_seconds` (0.4 s). Form-check issues seen at any point while "down" are attached to that `Rep`.
- **`exercises.py`**: `EXERCISES` dict of frozen `Exercise` dataclasses: `joints` (main angle, vertex in the middle), `low`/`high` thresholds, `FormCheck`s (allowed angle range, `phase="any"|"down"`). Joint names have no side prefix; `left_`/`right_` is added at runtime.
- **`geometry.py`**: `angle_deg` (expects pixel coordinates, not normalised ones, so aspect ratio doesn't distort angles) and `EMA`.
- **`overlay.py`**: OpenCV skeleton + HUD drawing. **`session.py`**: one CSV row per rep (`rep,start_s,duration_s,min_angle,good,issues`).

## Rules to keep

- **Keep `counter.py`, `exercises.py`, `geometry.py` and `fitcv/__init__.py` free of `cv2`/`mediapipe` imports.** CI doesn't install them and the tests import `fitcv`. `pose.py` imports mediapipe lazily inside `__init__` for the same reason.
- **Exercise definitions and counter logic are duplicated in JS.** Any change to `src/fitcv/exercises.py` or `counter.py` (thresholds, form checks, state machine, side picking, smoothing 0.5, min rep 0.4 s, visibility 0.5) must also be made to `EXERCISES` / `RepCounter` in `docs/index.html`, and the other way round. The keys and thresholds match today, but some text differs a little: form-check messages and tips are worded differently, JS rounds `minAngle` to an integer while Python rounds to 1 decimal, and JS doesn't sort issues.
- Tests build synthetic skeletons (`pushup_pose` in `tests/test_counter.py`). Add tests for counter behaviour this way, not with real video.
- `data/*`, `sessions/`, `models/*.task`, `*.mp4` and `*.mov` are git-ignored. Don't commit models or clips.

## Versioning

The project is in alpha and uses PEP 440 versions: `0.1.0a1`, `0.1.0a2`, … then `0.1.0b1`, `0.1.0rc1`, `0.1.0`. Git tags are `v` + the version (e.g. `v0.1.0a1`).

**Don't bump versions by hand or in feature commits.** `.github/workflows/release.yml` does it on every push to `main`: it runs the tests, runs `scripts/bump_version.py` (default `pre`: `a1` → `a2`), commits `Release vX [skip ci]` as github-actions[bot], tags it, and deploys `docs/` to GitHub Pages. Running that workflow by hand lets you pick `beta` / `rc` / `release` / `patch` / `minor` / `major`. Because the bot commits to `main`, pull before pushing.

The version is stored in four places, which `bump_version.py` keeps in sync: `pyproject.toml`, `src/fitcv/__init__.py`, the `fitcv` entry in `uv.lock`, and `<span id="version">` in the `docs/index.html` footer. `tests/test_version.py` fails if they differ. Pages is set to **Source: GitHub Actions**, not "deploy from branch".

## Adding an exercise

1. Add an entry to `EXERCISES` in `src/fitcv/exercises.py`.
2. Add the matching entry to `EXERCISES` in `docs/index.html`, using JS field names `checks` / `min` / `max` / `msg` instead of `form_checks` / `min_angle` / `max_angle` / `message`.
3. If it needs landmarks other than shoulder/elbow/wrist/hip/knee/ankle, add them to `LANDMARK_NAMES` in `pose.py` **and** `IDX` in the web app.
4. Tune `low`/`high` by watching the live angle in the HUD during slow reps.
