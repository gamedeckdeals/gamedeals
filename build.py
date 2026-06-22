#!/usr/bin/env python3
"""
Daily PC Game Deals — static site builder.

Fetches current PC game deals from the free CheapShark API and generates a
static website into ./public. No API key, no database, no paid services.

Data source: https://www.cheapshark.com/api/  (free; attribution required)

Run locally:   python3 build.py
The GitHub Action runs this every day and publishes ./public to the web.
"""

import html
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://www.cheapshark.com/api/1.0"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "public")

SITE_NAME = "Daily PC Game Deals"
TAGLINE = "Today's best PC game discounts across Steam, GOG, Humble and more."

# Set once the site is live (used for canonical tags + sitemap). Safe to leave
# as-is until then; the site still works.
# Use `or` (not a get default) so an empty env var from CI falls back to this,
# rather than overriding it with "".
SITE_URL = (os.environ.get("SITE_URL") or "https://gamedeckdeals.github.io/gamedeals").rstrip("/")

# Paste your Google AdSense client id (e.g. "ca-pub-1234567890123456") once
# approved. Blank = no ads rendered.
ADSENSE_CLIENT = os.environ.get("ADSENSE_CLIENT", "").strip()

# Google Search Console verification token. This is public by design (it shows
# as a <meta> tag on every page) — safe to commit.
GOOGLE_VERIFY = os.environ.get("GOOGLE_VERIFY", "CwiffUvAYvslENAsU9uiuXY_EODdNggmb_wq9Ai6bpQ").strip()

USER_AGENT = "DailyGameDeals/1.0 (static site generator; +https://www.cheapshark.com)"

# Each page is a different useful view of the same live data.
PAGES = [
    {
        "slug": "index",
        "h1": "Best PC Game Deals Right Now",
        "title": "Best PC Game Deals Today — Steam, GOG, Humble & More",
        "desc": "Live, updated-daily list of the best-rated PC game deals across "
                "all major stores. Find the cheapest price before you buy.",
        "intro": "These are the highest-rated active discounts on PC games right "
                 "now, refreshed automatically every day. Prices are pulled live "
                 "from major stores — click any deal to jump straight to the store.",
        "params": {"sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "biggest-discounts",
        "h1": "Biggest PC Game Discounts",
        "title": "Biggest PC Game Discounts Today (Up to 90%+ Off)",
        "desc": "The deepest PC game price cuts available right now, sorted by "
                "percentage off. Updated daily.",
        "intro": "Sorted by how much you save. These are the steepest active price "
                 "cuts on PC games today.",
        "params": {"sortBy": "Savings", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "cheap-games-under-5",
        "h1": "Best PC Games Under $5",
        "title": "Best PC Games Under $5 on Sale Today",
        "desc": "Great PC games you can grab for under five dollars right now, "
                "ranked by deal quality. Updated daily.",
        "intro": "Every game here is on sale for under $5 right now, ranked by deal "
                 "quality so the good ones float to the top.",
        "params": {"upperPrice": 5, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "best-rated-on-sale",
        "h1": "Highly Rated PC Games on Sale",
        "title": "Highly Rated PC Games on Sale (Metacritic-Ranked)",
        "desc": "Critically acclaimed PC games currently discounted, sorted by "
                "Metacritic score. Updated daily.",
        "intro": "Critically acclaimed games that happen to be discounted right "
                 "now, sorted by Metacritic score.",
        "params": {"sortBy": "Metacritic", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "free-games",
        "h1": "Free PC Games Right Now",
        "title": "Free PC Games Right Now — Claim Them Before They're Gone",
        "desc": "PC games you can grab for $0 right now. Free giveaways come and go "
                "fast — updated daily so you never miss one.",
        "intro": "Games going for $0 right now. Free giveaways disappear fast, so "
                 "claim anything here while it lasts.",
        "params": {"upperPrice": 0, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "cheap-games-under-10",
        "h1": "Best PC Games Under $10",
        "title": "Best PC Games Under $10 on Sale Today",
        "desc": "Great PC games on sale for under ten dollars right now, ranked by "
                "deal quality. Updated daily.",
        "intro": "Every game here is discounted to under $10 right now, ranked so "
                 "the best deals rise to the top.",
        "params": {"upperPrice": 10, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "cheap-games-under-20",
        "h1": "Best PC Games Under $20",
        "title": "Best PC Games Under $20 on Sale Today",
        "desc": "Quality PC games on sale for under twenty dollars right now. "
                "Updated daily.",
        "intro": "On-sale games under $20 right now, including bigger titles that "
                 "have dropped into range.",
        "params": {"upperPrice": 20, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "steam-deals",
        "h1": "Best Steam Deals Today",
        "title": "Best Steam Deals Today — Top Discounts on Steam",
        "desc": "The best PC game discounts on Steam right now, ranked by deal "
                "quality. Updated daily.",
        "intro": "The top active discounts on Steam right now.",
        "params": {"storeID": 1, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "epic-deals",
        "h1": "Best Epic Games Store Deals Today",
        "title": "Best Epic Games Store Deals Today",
        "desc": "Current PC game discounts on the Epic Games Store, ranked by deal "
                "quality. Updated daily.",
        "intro": "The best active discounts on the Epic Games Store right now.",
        "params": {"storeID": 25, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "gog-deals",
        "h1": "Best GOG Deals Today",
        "title": "Best GOG Deals Today — DRM-Free PC Game Discounts",
        "desc": "Top DRM-free PC game discounts on GOG.com right now. Updated daily.",
        "intro": "The best active discounts on GOG.com — all DRM-free.",
        "params": {"storeID": 7, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "humble-deals",
        "h1": "Best Humble Store Deals Today",
        "title": "Best Humble Store Deals Today",
        "desc": "Current PC game discounts at the Humble Store, ranked by deal "
                "quality. Updated daily.",
        "intro": "The best active discounts at the Humble Store right now.",
        "params": {"storeID": 11, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
    {
        "slug": "fanatical-deals",
        "h1": "Best Fanatical Deals Today",
        "title": "Best Fanatical Deals Today — PC Game Discounts",
        "desc": "Top PC game discounts on Fanatical right now, ranked by deal "
                "quality. Updated daily.",
        "intro": "The best active discounts on Fanatical right now.",
        "params": {"storeID": 15, "sortBy": "Deal Rating", "pageSize": 60, "onSale": 1},
    },
]


def fetch_json(url, retries=3):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # network hiccup, rate limit, etc.
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def get_stores():
    """Map storeID -> store info (name + icon). Empty dict on failure."""
    try:
        stores = fetch_json(f"{API}/stores")
        return {s["storeID"]: s for s in stores}
    except Exception as e:
        print(f"warning: could not fetch stores ({e})", file=sys.stderr)
        return {}


def get_deals(params):
    return fetch_json(f"{API}/deals?{urllib.parse.urlencode(params)}")


def deal_url(deal_id):
    # CheapShark redirect — this is the link you later turn into an affiliate link.
    return f"https://www.cheapshark.com/redirect?dealID={urllib.parse.quote(deal_id)}"


def store_icon(store, stores):
    s = stores.get(store)
    if not s:
        return ""
    img = s.get("images", {}).get("icon", "")
    if not img:
        return ""
    return "https://www.cheapshark.com" + img


def money(val):
    try:
        return f"${float(val):.2f}"
    except (TypeError, ValueError):
        return ""


def deal_card(d, stores):
    title = html.escape(d.get("title", "Unknown game"))
    sale = money(d.get("salePrice"))
    normal = money(d.get("normalPrice"))
    try:
        pct = round(float(d.get("savings", 0)))
    except (TypeError, ValueError):
        pct = 0
    thumb = html.escape(d.get("thumb", ""))
    link = html.escape(deal_url(d.get("dealID", "")))
    store_name = html.escape(stores.get(d.get("storeID"), {}).get("storeName", ""))
    icon = html.escape(store_icon(d.get("storeID"), stores))
    meta = d.get("metacriticScore")
    meta_badge = (
        f'<span class="meta" title="Metacritic score">MC {html.escape(str(meta))}</span>'
        if meta and str(meta) not in ("0", "")
        else ""
    )
    strike = f'<span class="was">{normal}</span>' if normal and normal != sale else ""
    icon_img = f'<img class="store-icon" src="{icon}" alt="" loading="lazy">' if icon else ""

    return f"""
    <a class="card" href="{link}" rel="nofollow sponsored noopener" target="_blank">
      <div class="thumb-wrap"><img class="thumb" src="{thumb}" alt="{title}" loading="lazy"></div>
      <div class="body">
        <div class="title">{title}</div>
        <div class="price-row">
          <span class="now">{sale}</span> {strike}
          {'<span class="pct">-' + str(pct) + '%</span>' if pct else ''}
        </div>
        <div class="store-row">{icon_img}<span>{store_name}</span> {meta_badge}</div>
      </div>
    </a>"""


def jsonld(deals):
    items = []
    for i, d in enumerate(deals[:30], start=1):
        items.append({
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Product",
                "name": d.get("title", ""),
                "image": d.get("thumb", ""),
                "offers": {
                    "@type": "Offer",
                    "price": d.get("salePrice", ""),
                    "priceCurrency": "USD",
                    "availability": "https://schema.org/InStock",
                },
            },
        })
    data = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": items}
    return '<script type="application/ld+json">' + json.dumps(data) + "</script>"


def adsense_head():
    if not ADSENSE_CLIENT:
        return ""
    return (
        '<script async crossorigin="anonymous" '
        f'src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={html.escape(ADSENSE_CLIENT)}">'
        "</script>"
    )


CSS = """
:root{--bg:#0f1115;--card:#1a1d24;--card2:#21252e;--text:#e8eaed;--muted:#9aa0a6;
--accent:#4ade80;--accent2:#22c55e;--pct:#16a34a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:inherit;text-decoration:none}
header{padding:28px 20px 8px;text-align:center}
header h1{margin:0;font-size:1.7rem}
header p{color:var(--muted);margin:.4rem 0 0}
nav{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;padding:16px 14px}
nav a{background:var(--card);padding:8px 14px;border-radius:999px;font-size:.9rem;
border:1px solid #2a2f3a}
nav a:hover,nav a.active{background:var(--accent2);color:#06210f;border-color:var(--accent2)}
main{max-width:1100px;margin:0 auto;padding:8px 16px 40px}
.intro{color:var(--muted);max-width:760px;margin:6px auto 22px;text-align:center}
.updated{color:var(--muted);font-size:.82rem;text-align:center;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
.card{background:var(--card);border-radius:12px;overflow:hidden;border:1px solid #262b35;
transition:transform .08s ease,border-color .08s ease;display:flex;flex-direction:column}
.card:hover{transform:translateY(-3px);border-color:var(--accent2)}
.thumb-wrap{aspect-ratio:460/215;background:#11141a;overflow:hidden}
.thumb{width:100%;height:100%;object-fit:cover;display:block}
.body{padding:11px 13px 13px}
.title{font-weight:600;font-size:.98rem;margin-bottom:8px;
display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.6em}
.price-row{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.now{color:var(--accent);font-weight:700;font-size:1.15rem}
.was{color:var(--muted);text-decoration:line-through;font-size:.85rem}
.pct{margin-left:auto;background:var(--pct);color:#fff;font-size:.78rem;
padding:2px 7px;border-radius:6px;font-weight:700}
.store-row{display:flex;align-items:center;gap:6px;color:var(--muted);
font-size:.8rem;margin-top:9px}
.store-icon{width:16px;height:16px;border-radius:3px}
.meta{margin-left:auto;background:var(--card2);padding:2px 7px;border-radius:6px;
font-size:.74rem;color:#cbd5e1}
footer{color:var(--muted);font-size:.8rem;text-align:center;padding:28px 16px;
border-top:1px solid #20242d;margin-top:20px}
footer a{color:var(--accent)}
.empty{text-align:center;color:var(--muted);padding:60px 20px}
"""


def render_page(page, deals, stores, now):
    nav = "".join(
        f'<a href="{("index.html" if p["slug"]=="index" else p["slug"]+".html")}" '
        f'class="{"active" if p["slug"]==page["slug"] else ""}">{html.escape(p["h1"])}</a>'
        for p in PAGES
    )
    canonical = f'{SITE_URL}/{"" if page["slug"]=="index" else page["slug"]+".html"}'
    verify_meta = (f'<meta name="google-site-verification" content="{html.escape(GOOGLE_VERIFY)}">'
                   if GOOGLE_VERIFY else "")
    cards = "".join(deal_card(d, stores) for d in deals) if deals else \
        '<div class="empty">No deals loaded this run — check back after the next update.</div>'

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{verify_meta}
<title>{html.escape(page["title"])}</title>
<meta name="description" content="{html.escape(page["desc"])}">
<link rel="canonical" href="{html.escape(canonical)}">
<meta property="og:title" content="{html.escape(page["title"])}">
<meta property="og:description" content="{html.escape(page["desc"])}">
<meta property="og:type" content="website">
{adsense_head()}
<style>{CSS}</style>
{jsonld(deals)}
</head>
<body>
<header>
  <h1>{html.escape(page["h1"])}</h1>
  <p>{html.escape(TAGLINE)}</p>
</header>
<nav>{nav}</nav>
<main>
  <p class="intro">{html.escape(page["intro"])}</p>
  <p class="updated">Last updated {now.strftime('%B %d, %Y at %H:%M UTC')}</p>
  <div class="grid">{cards}</div>
</main>
<footer>
  <p>Prices update automatically every day. Deal links may earn a commission.</p>
  <p>Game pricing data by <a href="https://www.cheapshark.com" rel="noopener" target="_blank">CheapShark</a>.
  Not affiliated with any game store.</p>
</footer>
</body>
</html>"""


def write_sitemap(now):
    urls = []
    for p in PAGES:
        loc = f'{SITE_URL}/{"" if p["slug"]=="index" else p["slug"]+".html"}'
        urls.append(
            f"<url><loc>{html.escape(loc)}</loc>"
            f"<lastmod>{now.strftime('%Y-%m-%d')}</lastmod>"
            f"<changefreq>daily</changefreq></url>"
        )
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           + "".join(urls) + "</urlset>")
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    now = datetime.now(timezone.utc)
    stores = get_stores()

    for page in PAGES:
        try:
            deals = get_deals(page["params"])
        except Exception as e:
            print(f"warning: {page['slug']} deals failed ({e})", file=sys.stderr)
            deals = []
        html_out = render_page(page, deals, stores, now)
        fname = "index.html" if page["slug"] == "index" else f'{page["slug"]}.html'
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            f.write(html_out)
        print(f"built {fname} ({len(deals)} deals)")
        time.sleep(0.5)  # be polite to the API

    write_sitemap(now)
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
