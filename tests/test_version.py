"""Version bumping rules, and that every file carries the same version."""
import importlib.util
from pathlib import Path

import pytest

import fitcv

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("bump_version", ROOT / "scripts" / "bump_version.py")
bv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bv)


def test_versions_in_sync():
    assert set(bv.read_versions(ROOT).values()) == {fitcv.__version__}


@pytest.mark.parametrize(
    "old, kind, new",
    [
        ("0.1.0a1", "pre", "0.1.0a2"),
        ("0.1.0a9", "pre", "0.1.0a10"),
        ("0.1.0b2", "pre", "0.1.0b3"),
        ("0.1.0", "pre", "0.1.1a1"),
        ("0.1.0a3", "beta", "0.1.0b1"),
        ("0.1.0b1", "beta", "0.1.0b2"),
        ("0.1.0b2", "rc", "0.1.0rc1"),
        ("0.1.0rc1", "release", "0.1.0"),
        ("0.1.0a2", "patch", "0.1.1a1"),
        ("0.1.3", "minor", "0.2.0a1"),
        ("0.4.1rc2", "major", "1.0.0a1"),
    ],
)
def test_bump(old, kind, new):
    assert bv.bump(old, kind) == new


@pytest.mark.parametrize("old, kind", [("0.1.0", "release"), ("0.1.0rc1", "beta"), ("0.1.0", "beta"), ("1.0", "pre")])
def test_bump_rejects(old, kind):
    with pytest.raises(ValueError):
        bv.bump(old, kind)


def test_write_version(tmp_path):
    for rel in bv.LOCATIONS:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((ROOT / rel).read_text())
    bv.write_version("9.9.9a1", tmp_path)
    assert set(bv.read_versions(tmp_path).values()) == {"9.9.9a1"}
