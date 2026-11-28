"""Builds the resized WebP copy of every shipped image ahead of time.

Run while building the Docker image, so visitors never wait for a resize and a restart does
not lose the work. Small hosts such as Render's free plan resize large photos very slowly.
Images uploaded later through the admin are still resized on first request.

Run from backend/:  python prewarm_media.py
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from config import Config
from site_server import ALLOWED_WIDTHS, RESIZABLE_SUFFIXES, cache_path, effective_width, write_resized

ASSETS_ROOT = os.path.join(Config.FRONTEND_DIST, "assets")


def _resize_one(relative):
    source = os.path.join(ASSETS_ROOT, *relative.split("/"))
    made = 0
    for width in sorted({effective_width(source, allowed) for allowed in ALLOWED_WIDTHS}):
        target = cache_path(relative, source, width)
        if not os.path.exists(target):
            write_resized(source, target, width)
            made += 1
    return made


def main():
    if not os.path.isdir(ASSETS_ROOT):
        sys.exit(f"No built site at {ASSETS_ROOT}. Build the frontend first.")
    images = []
    for folder, _dirs, files in os.walk(ASSETS_ROOT):
        for name in files:
            if name.lower().endswith(RESIZABLE_SUFFIXES):
                images.append(os.path.relpath(os.path.join(folder, name), ASSETS_ROOT).replace(os.sep, "/"))
    # Two processes keep memory modest while still using the build machine's spare CPU.
    with ProcessPoolExecutor(max_workers=int(os.environ.get("PREWARM_WORKERS", "2"))) as pool:
        made = sum(pool.map(_resize_one, images, chunksize=4))
    print(f"Prepared {made} resized images for {len(images)} source images.")


if __name__ == "__main__":
    main()
