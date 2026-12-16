#!/usr/bin/env python3
"""Opens every page in Chromium and checks it, the way a visitor would see it.

    python3 _src/check.py [screenshot dir]

Serves the site at http://127.0.0.1:<port>/voxify-site/ (same path as
GitHub Pages) with caching off, then for each page at 1440 and 390 px:
console errors, failed requests, broken images, anything wider than the
screen, forbidden text (null, undefined, NaN, em dash), JSON-LD that does
not parse, and one h1. Saves full-page screenshots when a dir is given.
"""
from __future__ import annotations

import functools
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent
PAGES = ["", "pt-br/", "es/", "de/", "ja/", "ar/", "privacy.html", "terms.html", "404.html", "missing/page"]
SIZES = {"desktop": (1440, 900), "phone": (390, 844)}
BAD = ["undefined", "NaN", "null", "—", "[object"]


class NoStore(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404:  # like GitHub Pages: serve the site's 404.html
            body = (SITE / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, *a):
        pass


def main() -> None:
    shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp())
    (root / "voxify-site").symlink_to(SITE)
    # Chrome opens many connections at once; the default queue of 5 resets some of them.
    http.server.ThreadingHTTPServer.request_queue_size = 128
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(NoStore, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/voxify-site/"
    problems: list[str] = []

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:  # Playwright's own Chromium missing: the installed Chrome
            browser = pw.chromium.launch(channel="chrome")
        for size, (w, h) in SIZES.items():
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                      locale="en-US", reduced_motion="no-preference")
            for path in PAGES:
                page = ctx.new_page()
                errors: list[str] = []
                page.on("console", lambda m, e=errors, p=path: e.append(f"console {m.type}: {m.text}")
                        if m.type == "error" and not (p == "missing/page" and "404" in m.text) else None)
                page.on("pageerror", lambda ex, e=errors: e.append(f"js: {ex}"))
                # a video's range request is aborted when the page closes or the video pauses
                page.on("requestfailed", lambda r, e=errors: e.append(f"failed: {r.url} {r.failure}")
                        if not (r.resource_type == "media" and "ABORTED" in (r.failure or "")) else None)
                page.on("response", lambda r, e=errors, p=path: e.append(f"{r.status}: {r.url}")
                        if r.status >= 400 and not (p == "missing/page" and r.url.endswith("missing/page")) else None)
                page.goto(base + path, wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                # load lazy images
                page.evaluate("""async () => { for (const i of document.images) { i.loading = 'eager'; }
                  await Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))); }""")
                info = page.evaluate("""() => {
                  const vw = document.documentElement.clientWidth;
                  const wide = [...document.querySelectorAll('body *')].filter(el => {
                    const r = el.getBoundingClientRect(); return r.width && (r.right > vw + 1 || r.left < -1);
                  }).filter(el => !el.closest('.skip')).slice(0, 5).map(el => el.tagName + '.' + el.className + ' ' + Math.round(el.getBoundingClientRect().right));
                  const broken = [...document.images].filter(i => !i.naturalWidth).map(i => i.src);
                  const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => { try { JSON.parse(s.textContent); return 'ok'; } catch (e) { return 'bad: ' + e.message; } });
                  return { wide, broken, ld, h1: document.querySelectorAll('h1').length, text: document.body.innerText,
                           scrollW: document.documentElement.scrollWidth, vw, title: document.title, height: document.body.scrollHeight };
                }""")
                for e in errors:
                    problems.append(f"[{size}] {path or '/'} {e}")
                if info["wide"] or info["scrollW"] > info["vw"]:
                    problems.append(f"[{size}] {path or '/'} wider than screen ({info['scrollW']} > {info['vw']}): {info['wide']}")
                if info["broken"]:
                    problems.append(f"[{size}] {path or '/'} broken images: {info['broken']}")
                if any(x != "ok" for x in info["ld"]):
                    problems.append(f"[{size}] {path or '/'} JSON-LD: {info['ld']}")
                if info["h1"] != 1:
                    problems.append(f"[{size}] {path or '/'} has {info['h1']} h1")
                for bad in BAD:
                    if bad in info["text"]:
                        problems.append(f"[{size}] {path or '/'} text contains {bad!r}")
                print(f"{size:7} {path or '/':14} h={info['height']:5} ld={len(info['ld'])} {info['title'][:60]}")
                if shots and path in ("", "ja/", "ar/", "privacy.html", "pt-br/"):
                    name = (path.strip('/').replace('.html', '') or 'en')
                    page.screenshot(path=str(shots / f"{name}-{size}.png"), full_page=True)
                page.close()
            ctx.close()
        browser.close()
    server.shutdown()
    (root / "voxify-site").unlink()
    root.rmdir()
    print("\n".join(problems) if problems else "no problems found")


if __name__ == "__main__":
    main()
