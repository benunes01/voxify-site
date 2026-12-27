#!/usr/bin/env python3
"""Builds the Voxify site: one page per language, the legal pages, 404,
sitemap.xml, robots.txt and llms.txt.

    python3 _src/build.py

Text lives in _src/content/<lang>.json (taken from the App Store listing,
docs/store/listing_<version>.json in the app repo). Images come from
_src/build_assets.py and _src/og.py. Needs jinja2 and Pillow.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from PIL import Image

SRC = Path(__file__).resolve().parent
SITE = SRC.parent

BASE = "https://usevoxify.com/"
BASE_PATH = "/"
LANGS = ["en", "pt-br", "es", "de", "ja", "ar"]
LEGAL = ("privacy", "terms", "refunds")
APP = {
    "id": "6760786758",
    "pt": "128666146",  # App Store Connect provider token for campaign links
    "email": "becaptainstudio@gmail.com",
    "version": "2.0.7",
    "minOs": "15.0",
    "languages": ["en", "pt", "es", "de", "ja", "ar"],
}
TODAY = dt.date.today()
VERSION = TODAY.strftime("%Y%m%d")


def store_url(campaign: str | None = None) -> str:
    url = f"https://apps.apple.com/app/id{APP['id']}"
    return f"{url}?pt={APP['pt']}&ct={campaign}" if campaign else url


def load() -> dict[str, dict]:
    return {l: json.loads((SRC / "content" / f"{l}.json").read_text()) for l in LANGS}


def rel(from_path: str, to_path: str) -> str:
    """Relative link between two language folders ('' is the site root)."""
    up = "../" * from_path.count("/")
    return (up + to_path) or "./"


def svg_size(path: Path) -> dict[str, int]:
    head = path.read_text()[:400]
    w = float(re.search(r'width="([\d.]+)"', head).group(1))
    h = float(re.search(r'height="([\d.]+)"', head).group(1))
    return {"w": round(w * 54 / h), "h": 54}


def jsonld(c: dict, url: str, shots: list[str]) -> Markup:
    org = BASE + "#org"
    app = url + "#app"
    features = [e["name"] for e in c["effects"]["items"]] + [r["title"] for r in c["studio"]["rows"]]
    if c.get("memes"):
        features += [c["memes"]["title"], c["memes"]["videoTitle"]]
    features.append(c["share"]["title"])
    graph = [
        {
            "@type": "Organization",
            "@id": org,
            "name": "BeCaptain Studio",
            "url": BASE,
            "email": APP["email"],
            "logo": BASE + "assets/img/icon-512.png",
        },
        {
            "@type": "WebSite",
            "@id": BASE + "#website",
            "url": BASE,
            "name": "Voxify",
            "inLanguage": [load_cache[l]["htmlLang"] for l in LANGS],
            "publisher": {"@id": org},
        },
        {
            "@type": "WebPage",
            "@id": url + "#page",
            "url": url,
            "name": c["title"],
            "description": c["description"],
            "inLanguage": c["htmlLang"],
            "isPartOf": {"@id": BASE + "#website"},
            "about": {"@id": app},
            "primaryImageOfPage": BASE + f"assets/img/{c['lang']}/og.jpg",
            "dateModified": TODAY.isoformat(),
        },
        {
            "@type": "MobileApplication",
            "@id": app,
            "name": "Voxify",
            "alternateName": c["storeName"],
            "description": f"{c['pitch']} {c['intro']}",
            "url": url,
            "sameAs": store_url(),
            "image": BASE + "assets/img/icon-512.png",
            "screenshot": shots,
            "operatingSystem": f"iOS {APP['minOs']} or later",
            "applicationCategory": "MultimediaApplication",
            "applicationSubCategory": c["h1Sub"],
            "inLanguage": APP["languages"],
            "softwareVersion": APP["version"],
            "installUrl": store_url(),
            "downloadUrl": store_url(),
            "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "availability": "https://schema.org/InStock", "url": store_url()},
            "featureList": features,
            "publisher": {"@id": org},
            "author": {"@id": org},
        },
        {
            "@type": "FAQPage",
            "@id": url + "#faq",
            "inLanguage": c["htmlLang"],
            "mainEntity": [
                {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                for f in c["faq"]["items"]
            ],
        },
    ]
    text = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return Markup(text.replace("</", "<\\/"))


load_cache: dict[str, dict] = {}


def main() -> None:
    global load_cache
    content = load()
    load_cache = content
    env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape(["html"]),
                      trim_blocks=False, lstrip_blocks=False)
    page = env.get_template("page.html")
    year = TODAY.year

    for lang in LANGS:
        c = content[lang]
        path = c["path"]
        url = BASE + path
        root = "../" * path.count("/")
        langs = [
            {**{k: content[l][k] for k in ("lang", "htmlLang", "hreflang", "nativeName", "ogLocale")},
             "url": BASE + content[l]["path"], "rel": rel(path, content[l]["path"])}
            for l in LANGS
        ]
        hints = {
            l: {"href": rel(path, content[l]["path"]), "text": content[l]["hint"]["text"],
                "lang": content[l]["htmlLang"], "code": l, "close": content[l]["hint"]["close"]}
            for l in LANGS if l != lang
        }
        with Image.open(SITE / f"assets/img/{lang}/effects.webp") as im:
            shot = {"w": im.width, "h": im.height}
        meme_video = (SITE / f"assets/video/meme-{lang}.mp4").exists()
        shots = [BASE + f"assets/img/{lang}/{n}.webp" for n in ("effects", "studio", "sounds", "music", "trim")]
        if meme_video:
            shots.append(BASE + f"assets/img/{lang}/meme.webp")
        html = page.render(
            c=c, url=url, base=BASE, root=root, langs=langs, app=APP, v=VERSION, year=year,
            campaign=f"website-{lang}", store=store_url(f"website-{lang}"),
            badge=svg_size(SITE / f"assets/img/badges/app-store-{lang}.svg"),
            shot=shot, video=(SITE / f"assets/video/share-{lang}.mp4").exists(), meme_video=meme_video,
            jsonld=jsonld(c, url, shots),
            hints=Markup(json.dumps(hints, ensure_ascii=False).replace("</", "<\\/")),
        )
        out = SITE / path / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html)
        print("page", out.relative_to(SITE))

    # legal pages and 404 (English)
    legal = env.get_template("legal.html")
    en = content["en"]
    for name in LEGAL:
        body = (SRC / "legal" / f"{name}.html").read_text()
        title = re.search(r"<h1>(.*?)</h1>", body).group(1)
        (SITE / f"{name}.html").write_text(legal.render(
            c=en, title=f"{title} | Voxify", body=Markup(body), url=BASE + f"{name}.html",
            root="", app=APP, v=VERSION, year=year, langs=[], base_path="",
        ))
        print("page", f"{name}.html")
    (SITE / "404.html").write_text(env.get_template("404.html").render(
        c=en, root=BASE_PATH, app=APP, v=VERSION, year=year,
        langs=[{"nativeName": content[l]["nativeName"], "href": BASE_PATH + content[l]["path"],
                "htmlLang": content[l]["htmlLang"]} for l in LANGS],
    ))
    print("page 404.html")

    # sitemap
    alt = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{content[l]["hreflang"]}" href="{BASE + content[l]["path"]}"/>'
        for l in LANGS
    ) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}"/>'
    urls = "".join(
        f"\n  <url>\n    <loc>{BASE + content[l]['path']}</loc>\n    <lastmod>{TODAY}</lastmod>{alt}\n  </url>"
        for l in LANGS
    ) + "".join(f"\n  <url>\n    <loc>{BASE}{n}.html</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>"
                for n in LEGAL)
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        f"{urls}\n</urlset>\n"
    )
    print("sitemap.xml")

    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    print("robots.txt")

    # llms.txt: the facts in plain text for AI assistants
    fx = en["effects"]["items"]
    lines = [
        "# Voxify",
        "",
        f"> Voxify (App Store name \"{en['storeName']}\") is a voice changer app for iPhone and iPad by BeCaptain Studio. "
        "Record your voice, apply one of 14 effects and share it as a video or audio file; the Studio turns recordings "
        "into conversations with different voices, sound effects, background sounds and beats made in the app, "
        "and Memes puts the voice into 18 ready scenes. "
        "Free with ads; Voxify Pro is a one-time purchase. No account. Audio is processed on the device.",
        "",
        "## Facts",
        "",
        f"- App Store: {store_url()} (iOS {APP['minOs']} or later, iPhone and iPad). Current version {APP['version']}.",
        "- App languages: English, Portuguese, Spanish, German, Japanese, Arabic.",
        "- Effects: " + ", ".join(e["name"] + (" (Pro)" if e.get("pro") else "") for e in fx) + ".",
        "- Female Voice and Male Voice adapt to the user's own voice. Effects keep the natural pace; only Slowed + Reverb and Nightcore change speed.",
        "- Free: 3 effects always free, 7 more after a short rewarded video; recordings up to 1 minute; Studio conversations of 2 lines, or up to 12 after a short video; the music maker is free.",
        "- Voxify Pro (one payment, no subscription; US$2.99 in the US, R$ 19,90 in Brazil, 2,99 EUR in Germany, 500 JPY in Japan): no ads, the 4 Pro voices, full Studio, recordings and imports up to 3 minutes.",
        "- Studio: answer yourself in another voice (up to 12 lines), 18 sounds to play after a line, background sounds (lo-fi, trap, funk, suspense, rain) that dip when someone talks, trim, undo, drafts save themselves, join saved recordings.",
        "- Music maker: start from funk, trap, lo-fi, pop, reggaeton or 8-bit and edit drums, bass, chords and melody on a step grid; every note fits the key.",
        "- Memes: 18 ready scenes the voice goes into, with sound and animation: Breaking news, Incoming call, "
        "Leaked audio, Good morning, Birthday, Friday, POV caption, Blown-out sound, Dramatic trailer, Airport "
        "announcement, Goal commentary, And the winner is, Nature documentary, Horror, Game over, Weather forecast, "
        "Next episode, Loudspeaker car. Record up to 30 seconds and pick the voice, or use a saved recording or beat; "
        "write the headline or name on the scene; share as a video or audio. All scenes are free; the voices keep "
        "their usual free, video and Pro rules.",
        "- Your video (in Memes): pick a video from the phone and change its voice, dub it or add audio, up to 60 seconds of it. It stays on the device.",
        "- Sharing: a vertical video with an animated waveform and the voice name as the title (TikTok, Reels, Stories, Shorts), or the audio file (WhatsApp, Telegram, iMessage).",
        "- Import: share a WhatsApp or Telegram voice message, or a Voice Memos recording, to Voxify to change its voice.",
        "- Privacy: no account; recordings are processed and stored on the device and never uploaded; the app uses Firebase Analytics, Crashlytics, Google AdMob (free version) and RevenueCat (purchases). Works offline.",
        "- Restore Pro on a new device: Settings > Restore Purchases, with the same Apple Account.",
        "- Android: not public yet.",
        "",
        "## Pages",
        "",
    ]
    for l in LANGS:
        c = content[l]
        lines.append(f"- [{c['nativeName']}]({BASE + c['path']}): {c['description']}")
    lines += [
        "",
        "## Policies",
        "",
        f"- [Privacy Policy]({BASE}privacy.html)",
        f"- [Terms of Use]({BASE}terms.html)",
        f"- [Refund Policy]({BASE}refunds.html)",
        f"- Contact: {APP['email']}",
        "",
    ]
    (SITE / "llms.txt").write_text("\n".join(lines))
    print("llms.txt")


if __name__ == "__main__":
    main()
