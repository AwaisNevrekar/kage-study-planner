"""Copy the ThreeUI Kage landing page files into landing/vendor/ and verify them.

Usage (from the project root):
    npm install @designcodeio/threeui
    python tools/setup_landing.py

Every file is copied byte for byte from the installed package and its SHA-256
is checked against landing/manifest.json (taken from the ThreeUI source bundle).
landing/vendor/ is in .gitignore, so these files are never published by this project.
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "landing" / "manifest.json"
VENDOR = ROOT / "landing" / "vendor"
PACKAGE_PAGES = Path("node_modules") / "@designcodeio" / "threeui" / "lib-dist" / "assets" / "landing-pages"


def sha256_of(path: Path) -> str:
    """Return the SHA-256 of a file as a hex string."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_package() -> Path:
    """Return the folder of landing pages inside the installed ThreeUI package.

    Looks in the project folder first, then in a folder given on the command line.
    """
    places = [ROOT]
    if len(sys.argv) > 1:
        places.insert(0, Path(sys.argv[1]))
    for place in places:
        if (place / PACKAGE_PAGES / "kage.html").exists():
            return place / PACKAGE_PAGES
    raise SystemExit("ThreeUI package not found. Run: npm install @designcodeio/threeui")


def main() -> None:
    """Copy each file in the manifest and stop if any checksum is wrong."""
    source_folder = find_package()
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    for entry in entries:
        source = source_folder / entry["path"]
        target = VENDOR / entry["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if sha256_of(target) != entry["sha256"]:
            raise SystemExit(f"Checksum mismatch: {entry['path']}")
        print("verified", entry["path"])
    print(f"{len(entries)} files copied to {VENDOR} and verified.")


if __name__ == "__main__":
    main()
