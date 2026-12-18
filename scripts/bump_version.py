"""Bump the project version in every file that holds it.

    python scripts/bump_version.py            # pre:     0.1.0a1 -> 0.1.0a2
    python scripts/bump_version.py beta       # beta:    0.1.0a2 -> 0.1.0b1
    python scripts/bump_version.py rc         # rc:      0.1.0b1 -> 0.1.0rc1
    python scripts/bump_version.py release    # release: 0.1.0rc1 -> 0.1.0
    python scripts/bump_version.py patch      # patch:   0.1.0 -> 0.1.1a1  (minor/major alike)
    python scripts/bump_version.py --show     # print the current version

Versions follow PEP 440 (X.Y.Z, optionally followed by aN, bN or rcN).
The GitHub Actions workflow .github/workflows/release.yml runs this on every push to main.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?$")
STAGES = ("a", "b", "rc")
KINDS = ("pre", "beta", "rc", "release", "patch", "minor", "major")

# file -> regex whose group 2 is the version (each must match exactly once)
LOCATIONS = {
    "pyproject.toml": r'(?m)^(version = ")([^"]+)(")',
    "src/fitcv/__init__.py": r'(?m)^(__version__ = ")([^"]+)(")',
    "uv.lock": r'(name = "fitcv"\nversion = ")([^"]+)(")',
    "docs/index.html": r'(<span id="version">v)([^<]+)(</span>)',
}


def bump(version: str, kind: str) -> str:
    m = VERSION_RE.match(version)
    if not m:
        raise ValueError(f"Unsupported version {version!r}; expected e.g. 0.1.0 or 0.1.0a1")
    major, minor, patch = (int(x) for x in m.group(1, 2, 3))
    stage, num = m.group(4), int(m.group(5) or 0)
    base = f"{major}.{minor}.{patch}"

    if kind == "pre":
        return f"{base}{stage}{num + 1}" if stage else f"{major}.{minor}.{patch + 1}a1"
    if kind in ("beta", "rc"):
        target = "b" if kind == "beta" else "rc"
        if stage is None:
            raise ValueError(f"{version} is a final release; bump patch/minor/major first")
        if STAGES.index(stage) > STAGES.index(target):
            raise ValueError(f"Cannot go back from {version} to {kind}")
        return f"{base}{target}{num + 1}" if stage == target else f"{base}{target}1"
    if kind == "release":
        if stage is None:
            raise ValueError(f"{version} is already a final release")
        return base
    if kind == "patch":
        return f"{major}.{minor}.{patch + 1}a1"
    if kind == "minor":
        return f"{major}.{minor + 1}.0a1"
    if kind == "major":
        return f"{major + 1}.0.0a1"
    raise ValueError(f"Unknown bump kind {kind!r}; choose from {', '.join(KINDS)}")


def read_versions(root: Path = ROOT) -> dict[str, str]:
    """Version found in each file (raises if a file doesn't contain it exactly once)."""
    found = {}
    for rel, pattern in LOCATIONS.items():
        matches = re.findall(pattern, (root / rel).read_text())
        if len(matches) != 1:
            raise ValueError(f"{rel}: expected one version match, found {len(matches)}")
        found[rel] = matches[0][1]
    return found


def current_version(root: Path = ROOT) -> str:
    versions = set(read_versions(root).values())
    if len(versions) != 1:
        raise ValueError(f"Versions out of sync: {read_versions(root)}")
    return versions.pop()


def write_version(new: str, root: Path = ROOT) -> None:
    if not VERSION_RE.match(new):
        raise ValueError(f"Unsupported version {new!r}")
    read_versions(root)  # validate every file before changing any
    for rel, pattern in LOCATIONS.items():
        path = root / rel
        path.write_text(re.sub(pattern, lambda m: m.group(1) + new + m.group(3), path.read_text()))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", nargs="?", default="pre", choices=KINDS)
    p.add_argument("--show", action="store_true", help="print the current version and exit")
    args = p.parse_args()

    old = current_version()
    if args.show:
        print(old)
        return
    new = bump(old, args.kind)
    write_version(new)
    print(new)


if __name__ == "__main__":
    main()
