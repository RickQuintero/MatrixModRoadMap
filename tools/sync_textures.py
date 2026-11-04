"""Copy block/item textures from the sibling mod projects into static/img/.

Run this from the MatrixModRoadMap folder after a mod's textures change:
    python tools/sync_textures.py

It only reads from the mod folders next to this one (../MatrixDesertOfTheReal etc.)
and overwrites the copies in static/img/<mod>/. The site itself never reads the
mod folders, so Cloudflare can build it without them.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT.parent

SOURCES = {
    "dotr": MODS / "MatrixDesertOfTheReal/src/main/resources/assets/desert_of_the_real/textures",
    "lnc": MODS / "CreateLegsAndCoils/src/main/resources/assets/aeronautics_ik/textures",
    "sentinels": MODS / "MatrixSentinels/src/main/resources/assets/matrixsentinels/textures",
}


def main():
    copied = 0
    for key, src in SOURCES.items():
        if not src.exists():
            print(f"[sync_textures] skipped {key}: {src} not found")
            continue
        dest = ROOT / "static" / "img" / key
        dest.mkdir(parents=True, exist_ok=True)
        for png in src.rglob("*.png"):
            shutil.copy2(png, dest / png.name)
            copied += 1
    print(f"[sync_textures] copied {copied} textures")


if __name__ == "__main__":
    main()
