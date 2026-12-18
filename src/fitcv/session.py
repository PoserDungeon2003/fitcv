"""Save each workout session as a CSV, one row per rep (handy for later analysis/ML)."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from .counter import Rep


def save_session(reps: list[Rep], exercise_key: str, out_dir: Path | str = "sessions") -> Path | None:
    if not reps:
        return None
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{datetime.now():%Y%m%d_%H%M%S}_{exercise_key}.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rep", "start_s", "duration_s", "min_angle", "good", "issues"])
        for r in reps:
            w.writerow([r.index, round(r.start_t, 2), round(r.duration, 2), r.min_angle, r.good, "; ".join(r.issues)])
    return path
