#!/usr/bin/env python3
"""Builds the site's images and videos from the Voxify app repo.

    python3 _src/build_assets.py [path/to/voxify]

Sources (in the app repo, default ../voxify next to this repo):
- store_screenshots/iphone_6.9_v2/<locale>/  raw iPhone captures (1320x2868)
  and video.mp4, the "share as video" output, for en, pt, es, de, ja;
- store_screenshots/android_phone/ar/  raw captures for Arabic (the iOS
  store has no Arabic screenshots; the app UI is the same Flutter code);
- ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png;
- the meme clips, only when MEMES_DIR is set: meme-<app language>.mp4,
  the Breaking news scene exported by the app itself
  (integration_test/site_memes_video_test.dart in the app repo). Without
  MEMES_DIR the meme files already in assets/ are kept.

Output goes to assets/img and assets/video. Status bar and home indicator
are cut off, so iPhone and Android captures look the same on the page.
Needs Pillow and ffmpeg.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

SITE = Path(__file__).resolve().parent.parent
APP = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else SITE.parent / "voxify"

# site language -> (capture folder, crop top px, crop bottom px)
SOURCES = {
    "en": ("store_screenshots/iphone_6.9_v2/en-US", 150, 80),
    "pt-br": ("store_screenshots/iphone_6.9_v2/pt-BR", 150, 80),
    "es": ("store_screenshots/iphone_6.9_v2/es-ES", 150, 80),
    "de": ("store_screenshots/iphone_6.9_v2/de-DE", 150, 80),
    "ja": ("store_screenshots/iphone_6.9_v2/ja", 150, 80),
    "ar": ("store_screenshots/android_phone/ar", 70, 54),
}
SCREENS = {
    "effects": "04_effects.png",
    "studio": "01_studio.png",
    "sounds": "03_sounds.png",
    "music": "06_music.png",
    "trim": "05_trim.png",
}
# site language -> the app's language code in the meme clip's file name
MEME_CODES = {"en": "en", "pt-br": "pt", "es": "es", "de": "de", "ja": "ja", "ar": "ar"}
MEME_POSTER_S = 4.5  # mid-voice: the headline and the live mark are on screen
WIDTH = 720  # 2x for a phone shown about 360 CSS px wide
QUALITY = 80


def screen(src: Path, dst: Path, top: int, bottom: int) -> tuple[int, int]:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    im = im.crop((0, top, w, h - bottom))
    nh = round(im.height * WIDTH / im.width)
    im = im.resize((WIDTH, nh), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "WEBP", quality=QUALITY, method=6)
    return im.size


def icon(src: Path, out: Path) -> None:
    im = Image.open(src).convert("RGBA")
    out.mkdir(parents=True, exist_ok=True)
    for size in (32, 96, 180, 512):
        im.resize((size, size), Image.LANCZOS).save(out / f"icon-{size}.png", optimize=True)


def video(src: Path, mp4: Path, poster: Path, poster_s: float = 6) -> None:
    mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an",
         "-vf", "scale=540:-2:flags=lanczos", "-c:v", "libx264", "-preset", "slow",
         "-crf", "29", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)],
        check=True,
    )
    tmp = poster.with_suffix(".png")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(poster_s), "-i", str(src), "-frames:v", "1",
         "-vf", "scale=540:-2:flags=lanczos", str(tmp)],
        check=True,
    )
    Image.open(tmp).convert("RGB").save(poster, "WEBP", quality=QUALITY, method=6)
    tmp.unlink()


def main() -> None:
    if not (APP / "pubspec.yaml").exists():
        sys.exit(f"Voxify app repo not found at {APP}")
    img = SITE / "assets/img"
    sizes: dict[str, dict[str, tuple[int, int]]] = {}
    for lang, (folder, top, bottom) in SOURCES.items():
        sizes[lang] = {}
        for name, file in SCREENS.items():
            sizes[lang][name] = screen(APP / folder / file, img / lang / f"{name}.webp", top, bottom)
        clip = APP / folder / "video.mp4"
        if clip.exists():
            video(clip, SITE / f"assets/video/share-{lang}.mp4", img / lang / "share.webp")
    memes = os.environ.get("MEMES_DIR")
    if memes:
        for lang, code in MEME_CODES.items():
            video(Path(memes) / f"meme-{code}.mp4", SITE / f"assets/video/meme-{lang}.mp4",
                  img / lang / "meme.webp", MEME_POSTER_S)
            print("meme", lang)
    icon(APP / "ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png", img)
    for lang, s in sizes.items():
        print(lang, {k: f"{w}x{h}" for k, (w, h) in s.items()})
    print("ffmpeg:", shutil.which("ffmpeg"))


if __name__ == "__main__":
    main()
