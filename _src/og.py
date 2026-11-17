#!/usr/bin/env python3
"""Renders the link preview image (1200x630) of each language page.

    python3 _src/og.py

Uses Playwright (Chromium) to draw an HTML card with the site's own font
and screenshots, then saves assets/img/<lang>/og.jpg. Run after
build_assets.py.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

SRC = Path(__file__).resolve().parent
SITE = SRC.parent
LANGS = ["en", "pt-br", "es", "de", "ja", "ar"]

CARD = """<!doctype html>
<html lang="{lang}" dir="{dir}"><head><meta charset="utf-8">
<style>
@font-face {{ font-family: Rubik; font-weight: 300 900; src: url("{site}/assets/fonts/rubik-latin.woff2") format("woff2"); }}
@font-face {{ font-family: Rubik; font-weight: 300 900; src: url("{site}/assets/fonts/rubik-arabic.woff2") format("woff2"); unicode-range: U+0600-06FF, U+FB50-FDFF, U+FE70-FEFC; }}
html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; background: #0D0D1A; }}
body {{ position: relative; font-family: Rubik, "Hiragino Sans", system-ui, sans-serif; color: #fff; }}
.text {{ position: absolute; top: 0; bottom: 0; inset-inline-start: 72px; width: 500px; display: flex; flex-direction: column; justify-content: center; }}
.icon {{ width: 96px; height: 96px; border-radius: 22px; }}
.word {{ margin-top: 28px; font-weight: 700; font-size: 120px; line-height: .95; letter-spacing: -2px;
  background: linear-gradient(135deg, #6C3FFF, #FF3F8E); -webkit-background-clip: text; color: transparent; direction: ltr; }}
[dir=rtl] .word {{ text-align: right; }}
.sub {{ margin-top: 22px; font-weight: 500; font-size: 38px; line-height: 1.25; word-break: auto-phrase; text-wrap: balance; }}
.store {{ margin-top: 14px; font-size: 26px; color: #B3B3CC; }}
.phones {{ position: absolute; inset-inline-end: 40px; top: 0; width: 560px; height: 630px; }}
.glow {{ position: absolute; inset: 120px 60px 0; background: radial-gradient(closest-side, rgba(108,63,255,.35), transparent); }}
.p {{ position: absolute; width: 236px; border-radius: 30px; overflow: hidden; border: 1px solid #2A2A45;
  box-shadow: 0 0 0 5px #16162B, 0 0 0 6px #22223a, 0 30px 60px -20px rgba(0,0,0,.7); }}
.p img {{ display: block; width: 100%; }}
.p1 {{ inset-inline-start: 0; top: 96px; }}
.p2 {{ inset-inline-start: 162px; top: 40px; z-index: 2; }}
.p3 {{ inset-inline-start: 324px; top: 116px; }}
</style></head>
<body>
<div class="text">
  <img class="icon" src="{site}/assets/img/icon-180.png" alt="">
  <div class="word">Voxify</div>
  <div class="sub">{sub}</div>
  <div class="store">{store}</div>
</div>
<div class="phones">
  <div class="glow"></div>
  <div class="p p1"><img src="{site}/assets/img/{code}/studio.webp"></div>
  <div class="p p2"><img src="{site}/assets/img/{code}/effects.webp"></div>
  <div class="p p3"><img src="{site}/assets/img/{code}/music.webp"></div>
</div>
</body></html>"""


def main() -> None:
    tmp = SRC / ".og"
    tmp.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for code in LANGS:
            c = json.loads((SRC / "content" / f"{code}.json").read_text())
            html = CARD.format(lang=c["htmlLang"], dir=c["dir"], site=SITE.as_uri(), code=code,
                               sub=c["h1Sub"], store=c["storeSubtitle"])
            f = tmp / f"{code}.html"
            f.write_text(html)
            page.goto(f.as_uri())
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready")
            png = page.screenshot(type="png")
            out = SITE / "assets/img" / code / "og.jpg"
            Image.open(io.BytesIO(png)).convert("RGB").save(out, "JPEG", quality=86, optimize=True, progressive=True)
            print(out.relative_to(SITE), out.stat().st_size // 1024, "KB")
        browser.close()
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()


if __name__ == "__main__":
    main()
