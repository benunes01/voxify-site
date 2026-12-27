# Voxify site

The public page of Voxify at https://usevoxify.com/, one page per app
language, plus the privacy policy, the terms and the refund policy. Static HTML built by a small Python script; GitHub Pages
serves the repo root (Jekyll skips this `_src` folder).

## The idea

Someone lands here from a search, an AI answer or a shared link and decides in
seconds. The page shows the real app (captures from the app repo, never
mockups), says in one sentence what it does, and sends them to the App Store.
Every fact is the App Store listing's own (`docs/store/listing_2.0.4.json` in
the app repo), so the page, the store and what AI assistants repeat agree. The one exception is Memes
(in the app since 2.0.5, not yet in the store description): its facts come
from the app's code (`lib/features/memes`) and its own strings.

Before designing, 9 comparable sites were looked at (Voicemod Mobile,
MagicCall, Funcalls, Fuvoch, VoiceWave; Halide, Overcast, Things, Just Press
Record). What most do, and this page follows: the app name first with one
sentence and a real screen beside it (7 of 9), one download button at the top
and again at the end (7 of 9), short sections, one accent color. What the best
indie ones do and voice changers don't: plain talk about price, no popups, no
invented proof.

## Sections and why they exist

| Section | Sells |
|---|---|
| Hero | Name, what it is, the store's first line, official App Store badge, the home screen with the effect grid. |
| 14 voice effects | The effect names are what people search for ("robot voice", "chipmunk"). Which are Pro, said plainly. |
| Studio (4 rows) | What no other voice changer has: conversations in different voices, a sound after a line, beats, trim/undo. |
| Memes | The newest thing to make and post: the voice in 18 ready scenes, all free, plus "Your video". A muted loop of the Breaking news scene, exported by the app. |
| Share as a video | The output people post. Muted loop of a real exported video; plus the WhatsApp import, a top search. |
| Free, or Pro once | Price in plain words, local price, no subscription. |
| Privacy | No account, on-device, and an honest line about analytics and ads. |
| Questions | The 8 questions people ask an assistant. Same text in the FAQPage JSON-LD. |

## For search engines and AI assistants

- JSON-LD per page: Organization, WebSite, WebPage, MobileApplication
  (screenshots, features, version, languages, free offer) and FAQPage.
- `hreflang` between the 6 pages + `x-default`, canonical URLs, Open Graph
  image per language (`assets/img/<lang>/og.jpg`).
- `sitemap.xml` with the alternates, `llms.txt` with the facts in plain text.
- Smart App Banner (`apple-itunes-app`) with the campaign token.
- `robots.txt` allows everything and names the sitemap.
- No third-party requests: fonts (Rubik, OFL) and the App Store badges
  (Apple Marketing Tools) are self-hosted. Germany has fined sites for
  loading Google Fonts from Google.

## Store links and campaigns

Every App Store link carries `pt=128666146&ct=website-<lang>`, so App
Analytics shows installs per page (`website-en`, `website-pt-br`, ...).

## Left out, on purpose

- Ratings and download counts: too few ratings yet; nothing invented.
- Android: in closed testing, not public. `llms.txt` says "not public yet".
  When it launches, add the Google Play badge and update `llms.txt`.
- Audio samples of the effects: the strongest proof would be 10 seconds of a
  real voice through 3 effects, but that needs a real recording.
- Legal pages in other languages: English only, one URL for all stores.

## The address

- GitHub Pages serves it, with `usevoxify.com` as the custom domain (the `CNAME` file). The DNS is
  at Cloudflare, "DNS only": 4 `A` and 4 `AAAA` records of GitHub's, and `www` to
  `benunes01.github.io`.
- The app and the stores open `benunes01.github.io/voxify-site/privacy.html` and `terms.html`:
  GitHub sends those to the new address by itself while the custom domain is set. Keep it set.
- DNS first, `CNAME` after: the other way round, the old address leads nowhere.
- When the full website (voxify-api) takes the domain over, it must answer `/privacy.html`,
  `/terms.html` and `/refunds.html` too.

## Rebuild

```
python3 _src/build_assets.py ../voxify   # screenshots, icons, video (Pillow, ffmpeg)
MEMES_DIR=/path/to/clips python3 _src/build_assets.py ../voxify   # also the meme clips
python3 _src/og.py                       # link preview images (Playwright)
python3 _src/build.py                    # pages, sitemap.xml, llms.txt (jinja2)
python3 _src/check.py /tmp/shots         # opens every page at 1440 and 390 px
```

Text: `_src/content/<lang>.json`. Legal text: `_src/legal/*.html`.
Version, prices and minimum iOS are in `_src/build.py` (APP) and in the
content files; update them with each release.

The meme clips are made in the app repo with
`flutter test integration_test/site_memes_video_test.dart -d <iPhone simulator>
--dart-define=SITE_MEMES_DIR=/path/to/clips`: the app's own mixer, painter and
encoder export the Breaking news scene with its default headline in each
language. Nothing plays while it runs.

Screens come from the app repo: `store_screenshots/iphone_6.9_v2/<locale>/`
(iPhone) and `store_screenshots/android_phone/ar/` (Arabic: the iOS store has
no Arabic captures; it is the same Flutter UI). Status bars are cut off.

## Before publishing

- The owner reads the six pages and the new privacy policy and terms.
- Push to `main`; GitHub Pages deploys in a minute.
- Then set the marketing URL of each App Store locale to its page, and the
  website in Play Console > Store settings.
