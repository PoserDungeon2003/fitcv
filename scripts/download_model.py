"""Download a MediaPipe pose landmarker model into ./models.

    python scripts/download_model.py            # lite (fast, default)
    python scripts/download_model.py --variant full
"""
import argparse
import urllib.request
from pathlib import Path

URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_{v}/float16/1/pose_landmarker_{v}.task"

p = argparse.ArgumentParser()
p.add_argument("--variant", choices=["lite", "full", "heavy"], default="lite")
v = p.parse_args().variant

out = Path(__file__).resolve().parents[1] / "models" / f"pose_landmarker_{v}.task"
out.parent.mkdir(exist_ok=True)
print(f"Downloading {v} model -> {out}")
urllib.request.urlretrieve(URL.format(v=v), out)
print(f"Done ({out.stat().st_size / 1e6:.1f} MB)")
