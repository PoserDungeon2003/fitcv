# FitCV: AI rep counter for daily workouts

Count **push-ups, squats, bicep curls and sit-ups** from a webcam or a video, and get live form feedback, using pose estimation (MediaPipe Pose Landmarker) and joint-angle rules.

The project has two parts:

| Part | What it is | Where |
|---|---|---|
| **Web app** | Runs entirely in the browser and is ready for GitHub Pages | `docs/index.html` |
| **Python package** | CLI for webcam/video, session logs, a base for training your own models | `src/fitcv/` |

## How it works

```
camera frame → pose model (33 body keypoints) → joint angle (e.g. elbow) → state machine → rep count + form checks
```

1. **Pose estimation.** MediaPipe finds body keypoints (shoulder, elbow, hip…) in every frame.
2. **Joint angle.** For a push-up it measures the elbow angle (shoulder–elbow–wrist).
3. **State machine with two thresholds.** Think of a door that only counts as "closed" when it's fully shut and "open" when it's fully open. The angle must drop below `low` (down) and then rise back above `high` (up) to count one rep. Half reps and jitter don't count.
4. **Form checks.** These are extra angle rules, e.g. shoulder–hip–ankle must stay above 150° in a push-up (no sagging hips).
5. **Side selection.** It automatically uses the body side the camera sees best.

## 1. Publish the web app on GitHub Pages

```bash
git init && git add . && git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<your-username>/fitcv.git
git push -u origin main
```

Then on GitHub go to **Settings → Pages → Build and deployment → Source: GitHub Actions**.
After that, every push to `main` runs `.github/workflows/release.yml`. It tests the code, bumps the version (`0.1.0a1` → `0.1.0a2` …), tags it and deploys `docs/`. The app is live at `https://<your-username>.github.io/fitcv/`, and its footer shows the current version.

To move to beta, release candidate or a final release, open **Actions → release → Run workflow** and pick `beta`, `rc` or `release`.

Notes:
- The camera only works over HTTPS (GitHub Pages provides it) or on `localhost`.
- To test locally, run `python -m http.server -d docs 8000`, then open <http://localhost:8000>.
- All processing happens on your device. No video is uploaded anywhere.

## 2. Python app (webcam / video files)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/download_model.py                    # get pose_landmarker_lite.task into models/

fitcv --exercise pushup                             # webcam
fitcv --exercise squat --source workout.mp4         # video file
fitcv -e pushup -s clip.mp4 --no-display --save-video annotated.mp4
pytest                                              # unit tests (no camera needed)
```

Keys: `q` quits, `r` resets. Each session is saved to `sessions/*.csv` (one row per rep: duration, depth, form issues).

## Project structure

```
fitcv/
├── docs/index.html          # GitHub Pages web app (MediaPipe JS, same logic as Python)
├── src/fitcv/
│   ├── exercises.py         # exercise definitions and thresholds (add new ones here)
│   ├── counter.py           # rep-counting state machine + form checks
│   ├── geometry.py          # angle + smoothing helpers
│   ├── pose.py              # MediaPipe wrapper → {name: (x, y, visibility)}
│   ├── overlay.py           # skeleton/HUD drawing
│   ├── session.py           # CSV logging
│   └── cli.py               # `fitcv` command
├── tests/                   # tests with synthetic skeletons
├── scripts/download_model.py
├── scripts/bump_version.py  # version bumps (run by the release workflow)
├── data/                    # put your own recorded clips here (git-ignored)
└── .github/workflows/       # ci.yml: tests on every push; release.yml: version bump + Pages deploy
```

## Adding an exercise

Add an entry in `src/fitcv/exercises.py` **and** in the `EXERCISES` object in `docs/index.html`:

```python
"lunge": Exercise(name="Lunge", joints=("hip", "knee", "ankle"), low=100, high=160),
```

Tune `low`/`high` by watching the angle shown on screen while you do slow reps.

## Roadmap (ML ideas)

- [ ] **Auto-detect the exercise.** Train a small classifier (e.g. 1D-CNN/LSTM or gradient boosting) on sequences of keypoint angles instead of choosing the exercise by hand.
- [ ] **Learned form scoring.** Record good and bad reps in `data/`, label them, and train a model on per-rep angle curves.
- [ ] **Timed holds.** Plank or wall sit with a timer and body-line check.
- [ ] **Front-view support.** Use both sides plus knee valgus checks for squats.
- [ ] **Progress dashboard.** Turn `sessions/*.csv` into weekly charts.
- [ ] **Model comparison.** MediaPipe vs YOLO-pose vs MoveNet on accuracy and FPS (`pose.py` is the only file to swap).

## Disclaimer

This is a learning project, not medical or physiotherapy advice.
