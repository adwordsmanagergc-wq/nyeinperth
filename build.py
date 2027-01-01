#!/usr/bin/env python3
"""Static site generator for NYE in Perth.

Edit data/events.json (and the CONFIG block below), then run:
    python3 build.py
The complete site is written to ./docs, which Vercel serves as-is (see vercel.json).
"""
import hashlib
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

# --------------------------------------------------------------------------------------
# CONFIG: change these before going live
# --------------------------------------------------------------------------------------
CONFIG = {
    "site_name": "NYE in Perth",
    "site_url": "https://nyeinperth.com",    # your live domain, no trailing slash
    "contact_email": "aj@metatapdigital.com",
    "listing_price": 450,                     # AUD, + GST
    "top6_price": 1950,                       # AUD, + GST, Top 6 featured placement
    # Listing submissions are emailed to contact_email via FormSubmit (no account needed;
    # the first submission sends a one-time activation email to that inbox).
    "form_endpoint": "https://formsubmit.co/ajax/aj@metatapdigital.com",
    # Stripe Payment Link (or similar) for the $450 + GST listing fee. While it still contains
    # "YOUR_", submitters see a thank-you message and you email them an invoice instead.
    "payment_link": "https://buy.stripe.com/YOUR_PAYMENT_LINK",
    "year": 2027,                 # the New Year's Eve the guide pages target
    "next_year": 2028,
    "past_year": 2026,            # events with no "season" in events.json ran on this NYE
}

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
EVENTS = json.loads((ROOT / "data" / "events.json").read_text())
TODAY = date.today().isoformat()
Y, NY = CONFIG["year"], CONFIG["next_year"]
URL = CONFIG["site_url"]
P = CONFIG["listing_price"]
T6 = f"{CONFIG['top6_price']:,}"
# Content hashes for cache busting: the CSS/JS URLs change whenever the files do.
VER = {f: hashlib.md5((ROOT / "src" / f).read_bytes()).hexdigest()[:10] for f in ("style.css", "main.js")}

CATEGORY_LABELS = {
    "party": "Parties",
    "dining": "Dinners",
    "fine-dining": "Fine dining",
    "cruise": "Cruises",
    "rooftop": "Rooftops",
    "river": "Riverfront",
    "family": "Family-friendly",
    "budget": "Under $250",
    "vantage": "Fireworks events",
    "free": "Free",
    "beach": "Beach",
}
AREAS = sorted({e["area"] for e in EVENTS})

NAV = [
    ("/#directory", "Events"),
    ("/new-years-eve-dinner-perth/", "Dinners"),
    ("/new-years-eve-cruises-perth/", "Cruises"),
    ("/new-years-eve-parties-perth/", "Parties"),
    ("/perth-fireworks-vantage-points/", "Vantage points"),
    ("/plan-your-night/", "Plan"),
]

# Photography: Wikimedia Commons, freely licensed. Resized to WebP in src/img
# ("-1920" is the large size, capped at the source width; "w" is its real width).
PHOTOS = {
    "quay": {
        "file": "elizabeth-quay-night-2019", "w": 1920, "h": 1280,
        "alt": "Elizabeth Quay at night, with the lit-up Perth city skyline reflected in the water",
        "credit": "Dietmar Rabich", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Perth_(AU),_Elizabeth_Quay_--_2019_--_0331-3.jpg",
    },
    "nye2020": {
        "file": "swan-river-nye-2020", "w": 1280, "h": 1059,
        "alt": "New Year's Eve fireworks bursting over the Swan River at midnight, seen from East Perth",
        "credit": "Orderinchaos", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Crown_Perth_-_2020_NYE_fireworks.jpg",
    },
    "nye2013": {
        "file": "burswood-nye-2013", "w": 1280, "h": 960,
        "alt": "New Year's Eve fireworks over the river at Burswood, with the city lights along the shore",
        "credit": "Orderinchaos", "license": "CC BY-SA 3.0", "license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Burswood_NYE_fireworks_2013.jpg",
    },
    "skyline": {
        "file": "perth-skyline-2016", "w": 1920, "h": 1109,
        "alt": "The Perth city skyline lit up at night across the Swan River, with the Elizabeth Quay Bridge on the waterfront",
        "credit": "Gary Tindale", "license": "CC BY 2.0", "license_url": "https://creativecommons.org/licenses/by/2.0/",
        "source": "https://commons.wikimedia.org/wiki/File:The_Changing_Face_Of_Perth.jpg",
    },
}
# Page slots -> photos: home hero, river/cruise, dinners, parties.
SLOTS = {"main": "quay", "river": "nye2020", "quay": "skyline", "party": "nye2013"}
CAT_PHOTO = {"cruise": "river", "dining": "quay", "fine-dining": "quay", "party": "party", "vantage": "main"}


PY = CONFIG["past_year"]
CITY, IN_CITY = "Perth", "in Perth"


def nye_day(y):
    return date(y, 12, 31).strftime("%A")


NYE_DAY = nye_day(Y)


def is_past(e):
    """Events are past unless events.json gives them "season": <current year>."""
    return e.get("season", PY) < Y


def tidy(text):
    """Drop 'still to be confirmed' wording from events that have already finished."""
    text = re.sub(r"[;,]?\s*(?:\b%d )?(?:prices? |pricing |times? |details )?(?:still )?TBC\b" % PY, "", text)
    text = text.replace(" \u2014 ", ", ")
    return re.sub(r"\(\s*\)", "", text).replace(" )", ")").strip()


STALE = re.compile(r"still to come|presale|on sale|book early|so book|book now|early bird|get in early|get on the|yet to be|to be confirmed|not (?:yet )?(?:been )?(?:announced|released)|\\bTBC\\b|tickets? (?:are )?(?:now|already)|already (?:out|live)|has confirmed it returns", re.I)
for _e in EVENTS:
    if is_past(_e):
        _keep = [x for x in re.split(r"(?<=[.!?]) (?=[A-Z0-9])", _e["blurb"]) if not STALE.search(x)]
        _e["blurb"] = " ".join(_keep) or f"Part of our New Year's Eve {PY} guide {IN_CITY}."
        _e["includes"] = [tidy(x) for x in _e["includes"] if tidy(x)]


def event_heading(e):
    name = e["name"]
    y = PY if is_past(e) else Y
    if str(y) in name:
        return name
    return f"{name} {y}" if ("NYE" in name or "New Year" in name) and not re.search(r"20\d\d", name) else f"{name}, NYE {y}"


def venue_short(e):
    v = e["venue"].split(",")[0].strip()
    return v.split("(")[0].strip() if v.count("(") != v.count(")") else v


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", "and").replace("'", "")).strip("-")


AREA_PREP = {
    "Howard Smith Wharves": "at", "North Shore": "on the", "Northern Beaches": "on the", "Eastern Suburbs": "in the",
    "Inner West": "in the", "Inner City": "in the", "Inner North": "in the", "Northern Gold Coast": "on the",
    "Western Suburbs & Coast": "in the", "South of the River": "", "Swan Valley": "in the", "Sydney CBD": "in the",
    "Melbourne CBD": "in the", "CBD & Eagle Street": "in the", "Gay Village & Oxford Road": "in the",
    "Northside & Bayside": "in",
}
GENERIC_AREAS = {"North Shore", "Northern Beaches", "Eastern Suburbs", "Inner West", "Inner City", "Inner North",
                 "Western Suburbs & Coast", "South of the River", "CBD & Eagle Street", "Northside & Bayside"}


def area_path(area):
    return f"/new-years-eve-{slugify(area)}/"


def area_events(area):
    return [e for e in EVENTS if e["area"] == area]


def area_in(area):
    return " ".join(x for x in (AREA_PREP.get(area, "in"), area) if x)


def area_name(area):
    return f"{area}, {CITY}" if area in GENERIC_AREAS else area


def area_facts(area):
    """Facts for an area page, all counted from events.json."""
    ev = [e for e in area_events(area) if is_past(e)]
    subs, cats, fw = {}, {}, {}
    for e in ev:
        subs[e["suburb"]] = subs.get(e["suburb"], 0) + 1
        for c in e["categories"]:
            cats[c] = cats.get(c, 0) + 1
        f = e["fireworks"]
        if not re.search(r"not stated|check|no view stated|not advertised|tbc", f, re.I):
            fw[f] = fw.get(f, 0) + 1
    top = lambda d, n: [k for k, _ in sorted(d.items(), key=lambda kv: -kv[1])[:n]]
    prices = sorted(e["price_from"] for e in ev if e.get("price_from"))
    free = sum(1 for e in ev if e.get("price_from") == 0)
    return ev, top(subs, 5), cats, [(k, fw[k]) for k in top(fw, 3)], prices, free


def listing(words_):
    words_ = list(words_)
    return words_[0] if len(words_) == 1 else ", ".join(words_[:-1]) + " and " + words_[-1]


def area_copy(area):
    ev, subs, cats, fw, prices, free = area_facts(area)
    where = area_in(area)
    kinds = [f"{cats[c]} {label}" for c, label in (("dining", "dinners"), ("party", "parties"), ("cruise", "cruises"),
             ("rooftop", "rooftops"), ("beach-club", "beach clubs"), ("family", "family-friendly options")) if cats.get(c, 0) > 1]
    suburbs = f" It covers {listing(subs)}." if len(subs) > 1 else ""
    unit = " (approximate AUD)" if CITY == "Bali" else ""
    cost = ""
    if prices:
        cost = (f"Starting prices ran from {money(prices[0])} to {money(prices[-1])} per person{unit} for NYE {PY}"
                if prices[0] != prices[-1] else f"Starting prices were {money(prices[0])} per person{unit} for NYE {PY}")
        cost += f", and {free} {'was' if free == 1 else 'were'} free." if free else "."
    elif free:
        cost = f"{free} of the NYE {PY} events were free."
    intro = (f"Planning New Year's Eve {Y} {where}? Start here.{suburbs} Our NYE {PY} guide had {len(ev)} events {where}"
             + (f", including {listing(kinds)}" if kinds else "") + f". Those nights have finished, but the same venues are a good place to start for {Y}.")
    faq = [
        (f"What's on {where} for New Year's Eve {Y}?",
         f"Venues have not released most NYE {Y} events yet. They usually go on sale from around October. On NYE {PY}, {listing([escape(e['name']) for e in ev[:3]])} were among the {len(ev)} events we listed {where}. New {Y} events are added to this page as they are listed."),
        (f"How much does New Year's Eve {where} cost?",
         (cost + f" Use that as a guide only, because {Y} prices are set by each venue.") if cost else f"Most venues {where} did not publish a price for NYE {PY}. Contact the venue for {Y} prices."),
    ]
    if fw:
        faq.append((f"Can you see fireworks {where}?",
                    f"It depends on the venue. For NYE {PY}, the most common descriptions {where} were: " + "; ".join(f"{escape(k)} ({n})" for k, n in fw)
                    + f". Always ask the venue about its own view before you book for {Y}."))
    return ev, intro, cost, faq


AREA_PAGES = [a for a in sorted({e["area"] for e in EVENTS}) if not a.startswith("On the ") and len(area_events(a)) >= 4]


def j(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")


def money(n):
    if n == 0:
        return "Free"
    return f"${n:,.0f}" if float(n).is_integer() else f"${n:,.2f}"


def icon(name):
    return f'<i class="ph ph-{name}" aria-hidden="true"></i>'


ARROW = icon("arrow-right")


def img(key, cls="", sizes="100vw", eager=False):
    p = PHOTOS[SLOTS.get(key, key)]
    f = p["file"]
    load = 'fetchpriority="high" loading="eager"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="{cls}" src="/img/{f}-1920.webp" srcset="/img/{f}-960.webp 960w, /img/{f}-1920.webp {p["w"]}w" '
            f'sizes="{sizes}" width="{p["w"]}" height="{p["h"]}" alt="{escape(p["alt"])}" {load}>')


def words(text, accent=None, start=0):
    """Wrap each word for the staggered headline reveal. `accent` words get the gold colour."""
    out, i = [], start
    for w in text.split():
        cls = ' class="accent"' if accent and w in accent else ""
        out.append(f'<span class="w"><span{cls} style="--i:{i}">{escape(w)}</span></span>')
        i += 1
    return " ".join(out)


def countdown(size="lg", label=None):
    units = [("d", "days"), ("h", "hrs"), ("m", "min"), ("s", "sec")]
    inner = "".join(
        f'<div class="cd-u"><span class="cd-n" data-u="{k}">00</span><span class="cd-l">{v}</span></div>'
        for k, v in units
    )
    lab = f'<p class="cd-cap">{label}</p>' if label else ""
    return (f'<div class="cd cd--{size}"><div class="cd-row" data-countdown role="timer" '
            f'aria-label="Countdown to midnight, New Year\'s Eve {Y} in Perth">{inner}</div>{lab}</div>')


def deadline():
    return f'<p class="cd-deadline">{icon("clock")} Midnight AWST, {NYE_DAY} 31 December {Y}</p>'


# --------------------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------------------
def layout(path, title, description, body, schema=None, og_type="website", active=None, head_extra="", og_image=None):
    canonical = URL + path
    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": CONFIG["site_name"],
            "url": URL + "/",
            "potentialAction": {
                "@type": "SearchAction",
                "target": URL + "/?q={search_term_string}#directory",
                "query-input": "required name=search_term_string",
            },
        }
    ] if path == "/" else []
    schemas += schema or []
    cur = ' aria-current="page"'
    nav = "".join(f'<li><a href="{h}"{cur if h == (active or path) else ""}>{t}</a></li>' for h, t in NAV)
    ld = "".join(f'<script type="application/ld+json">{j(s)}</script>' for s in schemas)
    og = og_image or f"{URL}/og.jpg"
    credits = " ".join(
        f'<a href="{p["source"]}" rel="noopener" target="_blank">Photo: {escape(p["credit"])}</a> '
        f'(<a href="{p["license_url"]}" rel="noopener license" target="_blank">{p["license"]}</a>), resized.'
        for p in PHOTOS.values()
    )
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="AU-WA"><meta name="geo.placename" content="Perth">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{CONFIG['site_name']}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{og}"><meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#080a10">
<script>document.documentElement.classList.add("js")</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Geist:wght@400..600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/@phosphor-icons/web@2.1.1/src/regular/style.css">
{head_extra}
<link rel="stylesheet" href="/style.css?v={VER['style.css']}">
{ld}
<script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav" data-nav><div class="wrap nav-in">
<a class="logo" href="/" aria-label="NYE in Perth, home">NYE <span>in</span> Perth</a>
<nav aria-label="Main"><ul id="menu">{nav}</ul></nav>
<a class="btn btn-gold btn-sm nav-cta" href="/list-your-event/">List your event</a>
<button class="menu-btn" aria-label="Open menu" aria-expanded="false" aria-controls="menu">{icon("list")}</button>
</div></header>
<main id="main">
<div class="nav-sentinel" aria-hidden="true"></div>
{body}
</main>
<footer class="foot"><div class="wrap">
<div class="foot-grid">
<div class="foot-brand"><a class="logo" href="/">NYE <span>in</span> Perth</a>
<p>The independent guide to New Year's Eve {Y} in Perth: fireworks vantage points, Swan River cruises, dinners and parties in one place.</p>
{countdown("sm")}</div>
<div><h2 class="foot-h">Explore</h2><ul>
<li><a href="/#directory">All NYE events</a></li><li><a href="/new-years-eve-dinner-perth/">NYE dinners</a></li>
<li><a href="/new-years-eve-cruises-perth/">NYE cruises</a></li><li><a href="/new-years-eve-parties-perth/">NYE parties</a></li>
<li><a href="/family-new-years-eve-perth/">Family NYE</a></li></ul></div>
<div><h2 class="foot-h">Plan</h2><ul>
<li><a href="/perth-fireworks-vantage-points/">Vantage points map</a></li><li><a href="/plan-your-night/">Fireworks times</a></li>
<li><a href="/plan-your-night/#transport">Transport</a></li><li><a href="/#faq">FAQ</a></li></ul></div>
<div><h2 class="foot-h">Venues</h2><ul>
<li><a href="/list-your-event/">List your event, ${P} + GST</a></li>
<li><a href="/about/">About NYE in Perth</a></li>
<li><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></li></ul></div>
</div>
<p class="fine">NYE in Perth is an independent guide and is not affiliated with the City of Perth, Visit Perth or any official New Year's Eve event. Prices and details are supplied by venues or based on published information and may change. Past event prices are from NYE 2026 or, where marked, 2025, and are a guide only. Always confirm with the venue before booking. We acknowledge the Whadjuk Noongar people, the Traditional Custodians of Boorloo (Perth) and the Derbarl Yerrigan (Swan River). © {Y} {CONFIG['site_name']}.</p>
<p class="fine credits">Photography via Wikimedia Commons. {credits}</p>
</div></footer>
<div class="grain" aria-hidden="true"></div>
<script src="/main.js?v={VER['main.js']}" defer></script>
</body>
</html>"""


def hero(photo, h1, sub, ctas, aside="", kind="full", crumbs="", pos="center"):
    return f"""<section class="hero hero--{kind}" data-hero style="--pos:{pos}">
<div class="hero-media">{img(photo, "hero-img", eager=True)}</div>
<canvas class="fx" data-fireworks aria-hidden="true"></canvas>
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap hero-grid">
<div class="hero-copy">{crumbs}<h1>{h1}</h1><p class="hero-sub reveal" style="--i:6">{sub}</p>
<div class="hero-ctas reveal" style="--i:7">{ctas}</div></div>
{f'<div class="hero-aside reveal" style="--i:8">{aside}</div>' if aside else ''}
</div></section>"""


# --------------------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------------------
def card(e, i):
    cats = " ".join(e["categories"])
    search = " ".join([e["name"], e["venue"], e["suburb"], e["area"], " ".join(e["categories"]), e["blurb"]]).lower()
    tags = "".join(f"<li>{CATEGORY_LABELS.get(c, c)}</li>" for c in e["categories"][:2])
    price = e["price_from"]
    price_html = (
        "<b>Free</b><span>see entry details</span>" if price == 0
        else f"<b>{money(price)}</b><span>from, per person</span>" if price
        else "<b>TBA</b><span>see venue</span>"
    )
    loc = e["suburb"] if e["suburb"] in e["area"] else f'{e["suburb"]}, {e["area"]}'
    rank = 2 if e.get("priority") else 1 if e.get("featured") else 0
    label = '<span class="ev-feat ev-prio">Priority</span>' if e.get("priority") else '<span class="ev-feat">Featured</span>' if e.get("featured") else ""
    past = is_past(e)
    if past:
        label = f'<span class="ev-past">Past event · NYE {PY}</span>'
        price_html = price_html.replace("from, per person", f"NYE {PY} price, pp").replace("ticket required", f"on NYE {PY}").replace("see details", f"on NYE {PY}").replace("see entry details", f"on NYE {PY}").replace("see venue", "price not listed").replace("TBA", "n/a")
    action = (f'<a class="btn btn-ghost btn-sm ev-book" href="/events/{e["slug"]}/">Look back</a>' if past else
              f'<a class="btn btn-gold btn-sm ev-book" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a>')
    return f"""<article class="ev reveal{' is-prio' if e.get('priority') else ' is-feat' if e.get('featured') else ''}" style="--i:{i % 6};view-transition-name:ev-{e['slug']}" data-cats="{cats}" data-area="{escape(e['area'])}" data-price="{price if price is not None else ''}" data-featured="{rank}" data-order="{i}" data-search="{escape(search)}">
<div class="ev-top"><span class="ev-loc">{icon("map-pin")} {escape(loc)}</span>{label}</div>
<h3><a class="ev-link" href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p>{escape(e['blurb'])}</p>
<ul class="ev-tags"><li class="ev-fw">{icon("sparkle")} {escape(tidy(e['fireworks']) or 'Not stated')}</li>{tags}</ul>
<div class="ev-foot"><div class="ev-price">{price_html}</div>
{action}</div>
</article>"""


def directory(events, heading, sub, show_filters=True, anchor="directory"):
    upcoming = [e for e in events if not is_past(e)]
    past_events = [e for e in events if is_past(e)]
    lead = upcoming_block(upcoming)
    if not past_events:
        return lead
    events = past_events
    sub = f"{sub} <b>Every event below is a past event from NYE {PY} and has finished.</b> Use them as a guide while {Y} events are announced."
    used = []
    for e in events:
        for c in e["categories"]:
            if c not in used:
                used.append(c)
    order = [c for c in CATEGORY_LABELS if c in used]
    chips = '<button class="chip" data-cat="all" aria-pressed="true">All</button>' + "".join(
        f'<button class="chip" data-cat="{c}" aria-pressed="false">{CATEGORY_LABELS[c]}</button>' for c in order
    )
    areas = '<option value="all">All areas</option>' + "".join(
        f'<option>{escape(a)}</option>' for a in AREAS if any(e["area"] == a for e in events)
    )
    filters = f"""<div class="dir-tools">
<label class="search">{icon("magnifying-glass")}<span class="sr">Search events</span><input id="q" type="search" placeholder="Search venue, suburb or vibe" autocomplete="off"></label>
<label class="sel"><span class="sr">Filter by area</span><select id="area">{areas}</select>{icon("caret-down")}</label>
<label class="sel"><span class="sr">Sort</span><select id="sort"><option value="featured">Featured first</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select>{icon("caret-down")}</label>
</div>
<div class="chips" role="group" aria-label="Filter by type">{chips}</div>
<p class="count" aria-live="polite"></p>""" if show_filters else ""
    cards = "".join(card(e, i) for i, e in enumerate(events))
    return lead + f"""<section class="sec" id="{anchor}" data-directory><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
{filters}
<div class="ev-grid">{cards}</div>
<p class="empty">No events match that search. Try another filter, or <a href="/list-your-event/">list yours</a>.</p>
</div></section>"""


def list_band():
    return f"""<section class="sec sec--tight"><div class="wrap"><div class="band reveal">
<div><h2>Selling NYE tickets in Perth?</h2><p>October to December is when Perth searches for its New Year's Eve plans. Be in front of them for ${P} + GST, no commission.</p></div>
<a class="btn btn-ink" href="/list-your-event/">List your event {ARROW}</a></div></div></section>"""


def item_list(events, name):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(events),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{URL}/events/{e['slug']}/", "name": e["name"]}
            for i, e in enumerate(events)
        ],
    }


def breadcrumbs(*pairs):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": URL + p} for i, (n, p) in enumerate(pairs)
        ],
    }


def crumb_html(*pairs):
    parts = [f'<a href="{p}">{escape(n)}</a>' for n, p in pairs[:-1]] + [f'<span aria-current="page">{escape(pairs[-1][0])}</span>']
    return f'<nav class="crumbs reveal" aria-label="Breadcrumb">{" / ".join(parts)}</nav>'


# --------------------------------------------------------------------------------------
# Content: FAQ, timeline, vantage points
# --------------------------------------------------------------------------------------
FAQ = [
    (f"What time are the Perth New Year's Eve fireworks in {Y}?",
     f"In 2025 the City of Perth ran two displays over the Swan River at Elizabeth Quay: a family fireworks show at 8:30pm (about 12 to 15 minutes) and the main show at midnight. The {Y} program is still to be announced, but the same format is expected on {NYE_DAY} 31 December {Y}. Mandurah and Rockingham hold their own shows at 9pm and midnight, and Rottnest has an early family display over Thomson Bay."),
    ("Where is the best place to watch the Perth NYE fireworks?",
     "The closest free views are at Elizabeth Quay, Barrack Square, the Supreme Court Gardens and the foreshore along Birdiya Drive and Langley Park. Views from South Perth and Kings Park can be partly blocked. For a guaranteed spot without arriving hours early, book a riverside dinner such as The Reveley or 6HEAD, a river cruise, or a ticketed party with a view."),
    ("Are the Perth New Year's Eve fireworks free?",
     "Yes. New Year's Eve in the City at Elizabeth Quay is free and you don't need a ticket. The Mandurah, Rockingham, Mindarie and Rottnest fireworks are free too, although on Rottnest you still need a ferry ticket. Some venues with their own midnight fireworks, like Gloucester Park and the SNACK festival, are ticketed."),
    ("Is there a New Year's Eve cruise on the Swan River?",
     "Yes. For NYE 2026, Captain Cook Cruises ran a cruise on the Swan River from 8pm to 12:30am, priced at $279 per adult, with dinner, a DJ and the midnight countdown on the water. Further south, Mandurah has family-friendly cruises that stop for the 9pm fireworks from about $65. Cruises are limited in Perth, so book early. See our <a href=\"/new-years-eve-cruises-perth/\">NYE cruises in Perth</a> list."),
    ("Where can I have dinner with a fireworks view in Perth?",
     "Elizabeth Quay is the place for a fireworks dinner. The Reveley (about $89pp in 2025), 6HEAD ($395 in 2026), The Island and Hearth at The Ritz-Carlton all sit on or beside the quay. C Restaurant revolves 33 floors above the CBD, and Fraser's in Kings Park looks over the city and river. See our <a href=\"/new-years-eve-dinner-perth/\">NYE dinners in Perth</a> list."),
    ("What time should I arrive at Elizabeth Quay?",
     "The riverside zones opened from about 5pm in 2025. For a front spot for the 8:30pm family fireworks, arrive in the late afternoon. The quay gets very crowded before midnight, so the Birdiya Drive foreshore and Langley Park are good back-ups with more space."),
    ("Is public transport free on New Year's Eve in Perth?",
     "Transperth travel is free from 12:01am to 6am on New Year's Day on all trains, buses and ferries, with no need to tag on. Trains ran through the night after NYE 2025, and extra buses ran to the CBD, Northbridge, Fremantle, Scarborough and Rockingham. Normal fares apply before midnight. Check transperth.wa.gov.au for the official timetable closer to the date."),
    ("Can I bring alcohol to the Perth NYE fireworks?",
     "The City of Perth's celebration at Elizabeth Quay is an alcohol-free event, although licensed venues on the quay and in the CBD trade as normal. Mandurah's foreshore event is smoke-free, alcohol-free and pet-free, and The Marina Mindarie is a licensed venue, so BYO alcohol, food and chairs aren't allowed. Check the rules for your spot before you go."),
    ("What are the best family-friendly NYE options in Perth?",
     "The 8:30pm family fireworks at Elizabeth Quay are made for kids, and in 2025 the Supreme Court Gardens hosted a free family fun zone with rides. Other good picks are the Rottnest family fireworks, the free Mandurah and Rockingham foreshore events, Zoo Year's Eve at Perth Zoo, the Aussie BBQ family party at The Vines and early dinner sittings with kids' pricing."),
    ("Is NYE in Perth the official Perth New Year's Eve website?",
     "No. NYE in Perth is an independent guide and event directory. The official celebration at Elizabeth Quay is run by the City of Perth. We bring together the free fireworks events and bookable dinners, cruises and parties so you can plan the whole night in one place."),
    ("How do I list my New Year's Eve event on NYE in Perth?",
     f"It's a one-off ${P} + GST fee with no commission, or ${T6} + GST for a Top 6 featured spot. Your event gets its own optimised page, a place in our directory and category pages, and a direct link to your booking page. <a href=\"/list-your-event/\">List your event here</a>."),
]


def faq_block(items, heading, sub):
    qs = "".join(
        f'<details class="reveal" style="--i:{i % 6}"><summary>{escape(q)}{icon("plus")}</summary><div class="ans"><p>{a}</p></div></details>'
        for i, (q, a) in enumerate(items)
    )
    return f"""<section class="sec" id="faq"><div class="wrap faq-grid">
<div class="faq-side"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="faq">{qs}</div></div></section>"""


def faq_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items
        ],
    }


# (label, description, sky 0 day / 1 dusk / 2 night / 3 midnight, burst: "", "family", "midnight")
TIMELINE = [
    ("From 2pm", "Staged road closures begin around Elizabeth Quay, Barrack Square and the Riverside Drive area.", 0, ""),
    ("4pm", "Rottnest Island's free family program starts on Thomson Bay.", 0, ""),
    ("From 5pm", "New Year's Eve in the City opens across Elizabeth Quay, Barrack Square and the Supreme Court Gardens, with rides, DJs and food trucks.", 1, ""),
    ("About 8pm", "Family fireworks over Thomson Bay on Rottnest Island.", 1, ""),
    ("8:30pm", "Family fireworks over the Swan River at Elizabeth Quay, about 12 to 15 minutes. Mindarie's marina show is around the same time.", 2, "family"),
    ("9:00pm", "First fireworks at the Mandurah and Rockingham foreshores.", 2, ""),
    ("Midnight", f"The main fireworks over the Swan River to welcome {NY}, plus midnight shows at Mandurah, Rockingham, Gloucester Park and the SNACK festival.", 3, "midnight"),
    ("After midnight", "Free Transperth trains, buses and ferries from 12:01am to 6am. Trains ran all night after NYE 2025, and the last ferries left Elizabeth Quay at 2am.", 2, ""),
]


def night_story(heading, sub):
    steps = "".join(
        f'<li class="step" data-step data-sky="{sky}" data-burst="{burst}" data-clock="{escape(t)}"><h3>{escape(t)}</h3><p>{escape(d)}</p></li>'
        for t, d, sky, burst in TIMELINE
    )
    return f"""<section class="sec night" id="night"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="night-grid">
<div class="stage" aria-hidden="true">
<div class="sky sky-0"></div><div class="sky sky-1"></div><div class="sky sky-2"></div><div class="sky sky-3"></div>
<canvas class="fx" data-fireworks="story"></canvas>
<div class="stage-clock" data-stage-clock>Morning</div>
<div class="stage-water"></div>
</div>
<ol class="steps">{steps}</ol>
</div></div></section>"""


# name, area, view, entry type, note, lat, lng (coordinates from OpenStreetMap)
VANTAGE = [
    ("Elizabeth Quay", "Perth CBD", "Front row, fireworks over the quay", "free", "Heart of the City of Perth event. Alcohol-free and the busiest spot", -31.9578, 115.8569),
    ("Barrack Square", "Perth CBD", "Riverside, beside the Bell Tower", "free", "Food trucks and seating in 2025. Close to Elizabeth Quay Station", -31.9597, 115.8584),
    ("Supreme Court Gardens", "Perth CBD", "Gardens just back from the river", "free", "Family fun zone with free rides in 2025", -31.9582, 115.8599),
    ("Birdiya Drive foreshore and Langley Park", "Perth CBD", "Wide riverfront east of the quay", "free", "More space than the quay, and a good back-up spot", -31.9618, 115.8699),
    ("Sir James Mitchell Park", "South Perth", "Across the river to the city skyline", "check", "Quieter, but views can be partly blocked", -31.9740, 115.8692),
    ("Kings Park", "Kings Park", "Elevated view over the city", "check", "Big skyline view, but fireworks can be partly hidden", -31.9608, 115.8447),
    ("Thomson Bay", "Rottnest Island", "Island beach and bay", "free-f", "Early family fireworks. Ferries sell out", -32.0023, 115.5497),
    ("Mandurah Eastern Foreshore", "Mandurah", "Over the water, 9pm and midnight", "free", "Smoke, alcohol and pet-free event", -32.5313, 115.7196),
    ("Rockingham Foreshore", "Rockingham", "Beachside, 9pm and midnight", "free", "Rides, live music and a low-sensory zone", -32.2744, 115.7305),
    ("The Marina Mindarie", "Mindarie", "Marina, early show", "free", "Licensed venue. No BYO alcohol, food or chairs", -31.6895, 115.7029),
    ("Gloucester Park", "East Perth", "Its own midnight show over the track", "paid", "From $35 adults in 2025. Under 12s free with a ticket", -31.9571, 115.8817),
]
PILL = {
    "free": ("Free", "free"),
    "free-t": ("Free, ticketed", "free"),
    "free-f": ("Free, ferry needed", "free"),
    "paid": ("Paid ticket", "paid"),
    "check": ("Partial view", "check"),
}


def pill(t):
    label, cls = PILL[t]
    return f'<span class="pill pill--{cls}">{label}</span>'


# --------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------
def marquee():
    links = "".join(
        f'<a href="{area_path(a) if a in AREA_PAGES else f"/?area={escape(a)}#directory"}">{escape(a)}</a>{icon("sparkle")}' for a in AREAS
    )
    dup = re.sub(r'<a ', '<a tabindex="-1" ', links)
    return f"""<nav class="marquee" aria-label="Browse events by area"><div class="mq-track">{links}</div><div class="mq-track" aria-hidden="true">{dup}</div></nav>"""


def priority_spotlight(prio):
    if not prio:
        return ""
    cells = ""
    for i, e in enumerate(prio[:3]):
        photo = next((CAT_PHOTO[c] for c in e["categories"] if c in CAT_PHOTO), "main")
        price = "Free" if e["price_from"] == 0 else f"From {money(e['price_from'])}" if e["price_from"] else "See venue"
        inc = "".join(f"<li>{icon('check')}{escape(x)}</li>" for x in e["includes"][:3])
        loc = e["suburb"] if e["suburb"] in e["area"] else f'{e["suburb"]}, {e["area"]}'
        cells += f"""<article class="pr pr-{i} reveal" style="--i:{i}">
<div class="pr-media">{img(photo, "", sizes="(max-width: 900px) 100vw, 60vw")}</div>
<div class="pr-copy">
<span class="pr-kicker">{icon("star")} {f"Past event · NYE {PY}" if is_past(e) else "Priority listing"}</span>
<h3><a href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p class="pr-loc">{icon("map-pin")} {escape(loc)} · {icon("sparkle")} {escape(e['fireworks'])}</p>
<p class="pr-blurb">{escape(e['blurb'])}</p>
<ul class="pr-inc">{inc}</ul>
<div class="pr-foot"><span class="pr-price">{price}<small>{escape(e['price_text'])}</small></span>
<span class="pr-ctas">{"" if is_past(e) else f'<a class="btn btn-gold btn-sm" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a>'}<a class="btn btn-ghost btn-sm" href="/events/{e['slug']}/">Details</a></span></div>
</div></article>"""
    return f"""<section class="sec sec--prio" aria-labelledby="prio-h"><div class="wrap">
<div class="sec-head split"><h2 id="prio-h" class="reveal">NYE {PY} highlights</h2><p class="reveal" style="--i:1">Three nights that helped make NYE {PY}. They have finished. Venues can <a href="/list-your-event/">claim a priority spot for {Y}</a>.</p></div>
<div class="prio">{cells}</div></div></section>"""


def featured_rail(featured):
    cards = "".join(
        f"""<a class="rc reveal" style="--i:{i};--gx:{(i * 37) % 100}%;--gy:{(i * 53) % 100}%" href="/events/{e['slug']}/">
<span class="rc-loc">{icon("map-pin")} {escape(e['suburb'])}</span>{f'<span class="ev-past">Past event · NYE {PY}</span>' if is_past(e) else ""}
<h3>{escape(e['name'])}</h3>
<p>{escape(e['blurb'])}</p>
<span class="rc-foot"><span class="rc-price">{money(e['price_from']) if e['price_from'] is not None else 'TBA'}</span><span class="rc-fw">{icon("sparkle")} {escape(e['fireworks'])}</span></span>
</a>""" for i, e in enumerate(featured)
    )
    return f"""<section class="sec sec--rail"><div class="wrap rail-head">
<h2 class="reveal">Featured on NYE {PY}</h2>
<div class="rail-btns"><button class="icon-btn" data-rail="-1" aria-label="Previous featured events">{icon("arrow-left")}</button><button class="icon-btn" data-rail="1" aria-label="Next featured events">{icon("arrow-right")}</button></div>
</div>
<div class="rail" data-rail-track tabindex="0" role="region" aria-label="Featured events">{cards}</div></section>"""


def bento():
    cells = [
        ("b-dinner", "quay", "/new-years-eve-dinner-perth/", "Dinners with a view", "From The Reveley to 6HEAD, right on Elizabeth Quay.", "See dinners"),
        ("b-cruise", "river", "/new-years-eve-cruises-perth/", "Out on the water", "Midnight on the Swan River, or a 9pm fireworks cruise in Mandurah.", "See cruises"),
        ("b-party", "party", "/new-years-eve-parties-perth/", "Parties and rooftops", "SNACK festival, CBD rooftops, Leederville, Fremantle and beach bars.", "See parties"),
        ("b-family", None, "/family-new-years-eve-perth/", "Home by ten", "The 8:30pm family fireworks, Rottnest, Perth Zoo and free foreshore events.", "See family picks"),
    ]
    out = ""
    for i, (cls, photo, href, h, p, cta) in enumerate(cells):
        media = f'<div class="b-media">{img(photo, "", sizes="(max-width: 768px) 100vw, 50vw")}</div>' if photo else '<div class="b-glow" aria-hidden="true"></div>'
        out += f'<a class="b {cls} reveal" style="--i:{i}" href="{href}">{media}<div class="b-copy"><h3>{h}</h3><p>{p}</p><span class="b-go">{cta} {ARROW}</span></div></a>'
    return f"""<section class="sec"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Pick your kind of night</h2><p class="reveal" style="--i:1">Four ways to see in {NY}, from a quayside table to a picnic rug on the Swan River foreshore.</p></div>
<div class="bento">{out}</div></div></section>"""


def vantage_teaser():
    rows = "".join(
        f'<li><div><b>{escape(n)}</b><span>{escape(a)}</span></div>{pill(t)}</li>' for n, a, v, t, note, *_ in VANTAGE[:6]
    )
    return f"""<section class="sec"><div class="wrap zig">
<figure class="zig-media reveal">{img("main", "", sizes="(max-width: 768px) 100vw, 50vw")}</figure>
<div class="zig-copy"><h2 class="reveal">Where to watch for free</h2>
<p class="reveal" style="--i:1">The city's fireworks are free to watch from the riverfront. Here's where to set up, and which spots fill first.</p>
<ul class="vlist reveal" style="--i:2">{rows}</ul>
<a class="btn btn-ghost reveal" style="--i:3" href="/perth-fireworks-vantage-points/">Open the vantage map {ARROW}</a></div>
</div></section>"""


def quick_form(fid, heading, prices=False):
    """Short listing form: event URL, company, contact, email, phone. Sends by email or WhatsApp."""
    pkg = (f'<fieldset class="qf-pkg"><legend>Package</legend>'
           f'<label class="qf-opt"><input type="radio" name="package" value="Standard listing, ${P} + GST" checked>'
           f'<span><b>${P}</b><small>+ GST</small><em>Standard listing</em></span></label>'
           f'<label class="qf-opt qf-top6"><input type="radio" name="package" value="Top 6 featured, ${T6} + GST">'
           f'<span><b>${T6}</b><small>+ GST</small><em>Top 6 featured</em></span></label></fieldset>')
    sub = (f'No commission. Live within one business day.' if prices
           else f'From ${P} + GST. No commission. Live within one business day.')
    return f"""<form class="listing qf" id="{fid}" data-endpoint="{CONFIG['form_endpoint']}" data-payment="{CONFIG['payment_link']}" data-email="{CONFIG['contact_email']}">
<div class="qf-head"><p class="qf-title" id="{fid}-title">{heading}</p><p class="qf-sub">{sub}</p></div>
{pkg}
<div class="fld full"><label for="{fid}-url">Event URL *</label><input id="{fid}-url" name="event_url" type="url" required placeholder="https://"></div>
<div class="fld full"><label for="{fid}-co">Company name *</label><input id="{fid}-co" name="company" required autocomplete="organization"></div>
<div class="fld full"><label for="{fid}-contact">Contact name *</label><input id="{fid}-contact" name="contact_name" required autocomplete="name"></div>
<div class="fld"><label for="{fid}-email">Email *</label><input id="{fid}-email" name="email" type="email" required autocomplete="email"></div>
<div class="fld"><label for="{fid}-phone">Phone *</label><input id="{fid}-phone" name="phone" type="tel" required autocomplete="tel"></div>
<input type="hidden" name="_subject" value="New {CONFIG['site_name']} listing request">
<input type="hidden" name="_template" value="table"><input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="fld full"><button class="btn btn-gold" type="submit">Send my listing request {ARROW}</button>
<p class="form-status" aria-live="polite"></p></div>
</form>"""


def page_home():
    prio = [e for e in EVENTS if e.get("priority")]
    featured = [e for e in EVENTS if e.get("featured") and not e.get("priority")]
    rest = [e for e in EVENTS if not e.get("featured") and not e.get("priority")]
    ordered = prio + featured + rest
    n = len(EVENTS)
    h1 = words("NYE in Perth", start=0) + " " + words(str(Y), accent={str(Y)}, start=3)
    body = f"""
{hero("main", h1, f"Plan New Year's Eve {Y} in Perth: dinners, cruises, parties and free fireworks spots for Perth New Year's Eve. Every NYE {PY} event is now a past event, and {Y} events are added as they are announced.",
      f'<a class="btn btn-gold" href="#directory">See the NYE {PY} events {ARROW}</a><a class="btn btn-ghost" href="/perth-fireworks-vantage-points/">Vantage points</a></div>'
      f'<div><button type="button" class="list-pill" data-open-list>{icon("megaphone-simple")}<span>List your event <b>from ${P} + GST</b></span></button>',
      aside=countdown("lg") + deadline(), pos="60% 40%")}
<dialog class="list-modal" id="list-modal" aria-labelledby="hero-list-title">
<button type="button" class="list-close" data-close-list aria-label="Close">&times;</button>
{quick_form("hero-list", "List your NYE event")}
</dialog>
{marquee()}
{area_links()}
{thanks_home()}
{priority_spotlight(prio)}
{featured_rail(featured)}
{bento()}
{directory(ordered, f"Every Perth NYE {PY} event", "Filter by type, area or budget. Every listing shows the published price, what was included and the fireworks view.")}
{night_story("The night, hour by hour", f"Scroll through 31 December. Timings are based on New Year's Eve 2025, and the City of Perth confirms the {Y} program closer to the night.")}
{vantage_teaser()}
{list_band()}
{faq_block(FAQ, "Questions, answered", "The things people ask most before the big night.")}
"""
    return layout(
        "/",
        f"NYE in Perth {Y}: New Year's Eve Fireworks, Events & Dinners",
        f"NYE in Perth {Y}: the live countdown, 8:30pm and midnight fireworks times over the Swan River, the best vantage points plus New Year's Eve dinners, cruises and parties.",
        body,
        head_extra=f'<link rel="preload" as="image" href="/img/{PHOTOS[SLOTS["main"]]["file"]}-1920.webp" imagesrcset="/img/{PHOTOS[SLOTS["main"]]["file"]}-960.webp 960w, /img/{PHOTOS[SLOTS["main"]]["file"]}-1920.webp {PHOTOS[SLOTS["main"]]["w"]}w" imagesizes="100vw">',
        schema=[item_list(ordered, f"Perth New Year's Eve {PY} past events"), faq_schema(FAQ),
                {"@context": "https://schema.org", "@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/",
                 "logo": URL + "/favicon.svg", "email": CONFIG["contact_email"]}],
    )


CATEGORY_PAGES = [
    {
        "path": "/new-years-eve-dinner-perth/", "more": "Want to compare a dinner with a cruise or a party? Our {link} puts every option side by side.", "anchor": 1, "photo": "quay", "pos": "50% 50%",
        "filter": lambda e: "dining" in e["categories"] or "fine-dining" in e["categories"],
        "title": f"NYE Dinner Perth {Y}: New Year's Eve Restaurants with Fireworks Views",
        "h1": ("New Year's Eve dinners in Perth", None),
        "short": "Elizabeth Quay tables, NYE degustations and early sittings with a view of the fireworks.",
        "desc": f"The best New Year's Eve dinners in Perth {Y}: Elizabeth Quay restaurants with fireworks views, NYE degustations, family sittings and set menus. See who was on for NYE {PY} and plan ahead for {Y}.",
        "intro": "A table on Elizabeth Quay is the most comfortable way to watch the Perth fireworks: no jostling for a spot on the grass, and a long dinner while you wait for midnight. Early sittings line up with the 8:30pm family show and cost less, while late sittings carry you through to the midnight fireworks.",
        "tips": ["Book early. Quayside tables with a view sell out first.", "Early sittings are the best-value way to see the 8:30pm fireworks.", "Ask whether your table has a fireworks view or only the venue does.", "Allow extra travel time, as road closures around the quay start from 2pm."],
    },
    {
        "path": "/new-years-eve-cruises-perth/", "more": "Not sold on the water? Browse {link}, from quayside dinners to free foreshore spots.", "anchor": 2, "photo": "river", "pos": "50% 40%",
        "filter": lambda e: "cruise" in e["categories"],
        "title": f"NYE Cruises Perth {Y}: Swan River & Mandurah New Year's Eve Cruises",
        "h1": ("New Year's Eve cruises in Perth", None),
        "short": "A Swan River dinner cruise through midnight, plus Mandurah fireworks cruises for families.",
        "desc": f"Compare New Year's Eve cruises in Perth for {Y}: a Swan River dinner cruise through midnight, plus Mandurah fireworks cruises for families. See who was on for NYE {PY} and plan ahead for {Y}.",
        "intro": "Perth has only a handful of ticketed NYE cruises, so they're worth booking early. The Swan River dinner cruise stays on the water through the midnight countdown, while the Mandurah boats tour the canal Christmas lights and stop for the 9pm fireworks, which suits families.",
        "tips": ["Check the boarding jetty and return time, as the city is busy after midnight.", "Free Transperth travel starts at 12:01am, handy after a late cruise.", "Mandurah cruises finish around 9:15pm, so they work well with kids.", "The Swan River dinner cruise is 18+. Check the age rules before booking."],
    },
    {
        "path": "/new-years-eve-parties-perth/", "more": "Looking for something calmer? The {link} also covers dinners, cruises and family picks.", "anchor": 3, "photo": "party", "pos": "50% 40%",
        "filter": lambda e: "party" in e["categories"] or "rooftop" in e["categories"],
        "title": f"NYE Parties Perth {Y}: Best New Year's Eve Parties, Rooftops & Festivals",
        "h1": ("The best New Year's Eve parties in Perth", None),
        "short": "SNACK festival, CBD rooftops, Leederville, Northbridge, Fremantle and beach bars, with prices and tickets.",
        "desc": f"Perth's best New Year's Eve parties for {Y}: SNACK festival, CBD rooftops, Leederville, Northbridge, Fremantle and beach bars. See who was on for NYE {PY} and plan ahead for {Y}.",
        "intro": "From the SNACK festival in Claremont to rooftop bars in the CBD and beach bars in Scarborough and Fremantle, these are the best NYE parties in Perth. Some sit right on the river with a view of the fireworks. Others are clubs, pubs and precinct parties where midnight is just part of the night.",
        "tips": ["Many parties release tickets in tiers, so the first release is the cheapest.", "Check whether drinks are included or pay-as-you-go.", "Most parties are 18+ with ID checks.", "Want the fireworks too? Pick a party near Elizabeth Quay or on the river."],
    },
    {
        "path": "/family-new-years-eve-perth/", "more": "For grown-up plans after the kids are asleep, see all the {link} in one place.", "anchor": 4, "photo": "main", "pos": "50% 50%",
        "filter": lambda e: "family" in e["categories"] or "vantage" in e["categories"],
        "title": f"Family New Year's Eve Perth {Y}: Kid-Friendly NYE & Early Fireworks",
        "h1": ("Family-friendly New Year's Eve in Perth", None),
        "short": "The 8:30pm family fireworks, Rottnest, Perth Zoo, free foreshore events and early dinners.",
        "desc": f"Kid-friendly ways to celebrate New Year's Eve {Y} in Perth: 8:30pm family fireworks at Elizabeth Quay, Rottnest, Perth Zoo, free foreshore events and family dinners.",
        "intro": "Perth does early fireworks well. The family show at Elizabeth Quay was at 8:30pm in 2025, Rottnest's was around 8pm, and Mandurah and Rockingham go at 9pm, so you can see a full display and be home before midnight. Free family zones with rides make the wait easy.",
        "tips": ["Aim for the 8:30pm family fireworks with younger kids.", "Arrive in the late afternoon to find a spot with shade.", "Pack hats, sunscreen, water, a picnic rug and ear protection for little ones.", "Agree on a meeting point in case anyone gets separated."],
    },
]


HOME_ANCHORS = ["NYE in Perth", "NYE in Perth guide", "every NYE in Perth event", "full NYE in Perth directory", "NYE in Perth events"]


def home_link(i):
    return f'<a href="/">{HOME_ANCHORS[i % len(HOME_ANCHORS)]}</a>'


def lede(intro, tips, side_title, more=""):
    t = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{x}</span></li>' for i, x in enumerate(tips))
    return f"""<section class="sec sec--tight"><div class="wrap lede">
<div><p class="lede-text reveal">{intro}</p>{f'<p class="lede-more reveal" style="--i:1">{more}</p>' if more else ''}</div>
<div class="lede-tips"><h2 class="reveal">{side_title}</h2><ul class="ticks">{t}</ul></div>
</div></section>"""


def page_category(c):
    events = [e for e in EVENTS if c["filter"](e)]
    events.sort(key=lambda e: (not e.get("priority"), not e.get("featured"), e["price_from"] if e["price_from"] is not None else 1e9))
    h1 = words(c["h1"][0]) + " " + words(str(Y), accent={str(Y)}, start=len(c["h1"][0].split()))
    body = f"""
{hero(c["photo"], h1, c["short"], f'<a class="btn btn-gold" href="#directory">See the NYE {PY} events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      aside=countdown("md") + deadline(), kind="page", pos=c["pos"], crumbs=crumb_html(("Home", "/"), (c["h1"][0], c["path"])))}
{lede(c["intro"], c["tips"], "Booking tips", c["more"].format(link=home_link(c["anchor"])))}
{directory(events, f"{len(events)} events from NYE {PY}", f"Prices are per person, as published for NYE {PY}.")}
{list_band()}"""
    return layout(
        c["path"], c["title"] + " | NYE in Perth", c["desc"], body,
        head_extra=f'<link rel="preload" as="image" href="/img/{PHOTOS[SLOTS[c["photo"]]]["file"]}-1920.webp" imagesrcset="/img/{PHOTOS[SLOTS[c["photo"]]]["file"]}-960.webp 960w, /img/{PHOTOS[SLOTS[c["photo"]]]["file"]}-1920.webp {PHOTOS[SLOTS[c["photo"]]]["w"]}w" imagesizes="100vw">',
        schema=[item_list(events, f"{c['h1'][0]}: NYE {PY} past events"), breadcrumbs(("Home", "/"), (c["h1"][0], c["path"]))],
    )


def page_event(e):
    path = f"/events/{e['slug']}/"
    past = is_past(e)
    EY = PY if past else Y
    venue = e["venue"].split(",")[0]
    e = {**e, "price_text": tidy(e["price_text"]), "time": tidy(e["time"]), "fireworks": tidy(e["fireworks"]) or "Not stated"} if past else e
    inc = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{escape(x)}</span></li>' for i, x in enumerate(e["includes"]))
    cats = ", ".join(CATEGORY_LABELS.get(c, c) for c in e["categories"])
    related = [x for x in EVENTS if x["slug"] != e["slug"] and (x["area"] == e["area"] or set(x["categories"]) & set(e["categories"]))][:3]
    photo = next((CAT_PHOTO[c] for c in e["categories"] if c in CAT_PHOTO), "main")
    offer = {"@type": "Offer", "url": e["url"], "priceCurrency": "AUD", "availability": "https://schema.org/InStock",
             "validFrom": f"{EY}-01-01"}
    if e["price_from"] is not None:
        offer["price"] = e["price_from"]
    schema = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": f"{e['name']}: New Year's Eve {EY}",
        "description": e["blurb"] + " Includes: " + "; ".join(e["includes"]) + ".",
        "startDate": f"{EY}-12-31",
        "endDate": f"{EY + 1}-01-01",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "image": [f"{URL}/img/{PHOTOS[SLOTS[photo]]['file']}-1920.webp", f"{URL}/og.jpg"],
        "location": {
            "@type": "Place", "name": e["venue"],
            "address": {"@type": "PostalAddress", "addressLocality": e["suburb"], "addressRegion": "WA", "addressCountry": "AU"},
        },
        "organizer": {"@type": "Organization", "name": e["venue"].split(",")[0], "url": e["url"]},
        "offers": offer,
    }
    if past:
        del schema["offers"]   # finished, so nothing is on sale
    price_big = "Free" if e["price_from"] == 0 else money(e["price_from"]) if e["price_from"] else "TBA"
    body = f"""
{hero(photo, words(e['name']), escape(e['blurb']),
      (f'<a class="btn btn-gold" href="/">Plan NYE {Y} {ARROW}</a><a class="btn btn-ghost" href="/nye-{PY}/">All NYE {PY} events</a>' if past else
       f'<a class="btn btn-gold" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a><a class="btn btn-ghost" href="/#directory">All events</a>'),
      kind="page", crumbs=crumb_html(("Home", "/"), ("Events", "/#directory"), (e["name"], path)))}
{thanks_event(e) if past else ""}
<section class="sec sec--tight"><div class="wrap event-layout">
<div class="event-main">
<h2 class="reveal">{"What was included" if past else "What's included"}</h2>
<ul class="ticks ticks--lg">{inc}</ul>
<div class="prose reveal">
<h2>About {escape(e['name'])}</h2>
<p>{escape(e['name'])} {'was' if past else 'is'} at {escape(e['venue'])} in {escape(e['suburb'])} ({escape(e['area'])}). {"It was" if past else "It's"} one of the {escape(cats.lower())} options for New Year's Eve {EY} in Perth. Fireworks: <b>{escape(e['fireworks'])}</b>. Age: <b>{escape(e['age'])}</b>.</p>
{"" if past else f"""<p>Still deciding? Compare it with {home_link([x["slug"] for x in EVENTS].index(e["slug"]))} or browse <a href="/perth-fireworks-vantage-points/">fireworks vantage points around Perth</a>. For the night itself, check the <a href="/plan-your-night/">fireworks timeline and transport tips</a>.</p>"""}
{f'<p>Planning ahead? See <a href="{area_path(e["area"])}">New Year&#39;s Eve {Y} {escape(area_in(e["area"]))}</a>.</p>' if e["area"] in AREA_PAGES else ""}
{past_notice(e) if past else f"""<p class="notice">Details are based on the venue's published NYE information and can change. Confirm the price, times and inclusions with {escape(venue_short(e))} before booking. Are you the venue? <a href="/list-your-event/">Claim and upgrade this listing</a>.</p>"""}
</div></div>
<aside class="side reveal" style="--i:2">
<div class="side-price"><b>{price_big}</b><span>{escape(e['price_text'])}{f' (NYE {PY} price, event finished)' if past else ''}</span></div>
<dl><dt>Date</dt><dd>{nye_day(EY)} 31 December {EY}</dd><dt>Time</dt><dd>{escape(e['time'])}</dd>
<dt>Where</dt><dd>{escape(e['venue'])}</dd><dt>Fireworks</dt><dd>{escape(e['fireworks'])}</dd><dt>Age</dt><dd>{escape(e['age'])}</dd></dl>
{f'<a class="btn btn-ghost btn-block" href="{e["url"]}" target="_blank" rel="noopener sponsored nofollow">Venue or event website {icon("arrow-up-right")}</a>' if past else f'<a class="btn btn-gold btn-block" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a>'}
{countdown("sm", f"until New Year's Eve {Y}")}
</aside>
</div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><h2 class="reveal">{f"More from NYE {PY}" if past else "You might also like"}</h2></div>
<div class="ev-grid">{''.join(card(x, i) for i, x in enumerate(related))}</div></div></section>
{list_band()}"""
    return layout(
        path,
        event_heading(e) + (" (Past Event)" if past else "")
        + f", {e['suburb']} | NYE in Perth",
        (f"Past event: {e['name']} was part of New Year's Eve {PY} in {e['suburb']}. See what was on and the NYE {PY} price, then plan New Year's Eve {Y} {IN_CITY}." if past else
        f"{e['name']} New Year's Eve {EY} in {e['suburb']}: {e['price_text']}. {e['blurb']}"[:300]),
        body, og_type="article", active="/#directory",
        schema=[schema, breadcrumbs(("Home", "/"), ("NYE events", "/#directory"), (e["name"], path))],
    )


def page_vantage():
    vp = [e for e in EVENTS if "vantage" in e["categories"]]
    faq = FAQ[1:3] + FAQ[5:6] + FAQ[7:8]
    points = [{"n": n, "a": a, "v": v, "t": PILL[t][0], "k": PILL[t][1], "note": note, "lat": lat, "lng": lng}
              for n, a, v, t, note, lat, lng in VANTAGE]
    rows = "".join(
        f'<li><button class="vp" data-vp="{i}"><span class="vp-top"><b>{escape(n)}</b>{pill(t)}</span><span class="vp-meta">{escape(a)}. {escape(v)}.</span><span class="vp-note">{escape(note)}</span></button></li>'
        for i, (n, a, v, t, note, *_) in enumerate(VANTAGE)
    )
    body = f"""
{hero("river", words("Perth fireworks vantage points") + " " + words(str(Y), accent={str(Y)}, start=4),
      "Free riverside spots around Elizabeth Quay, quieter foreshores, and the beach and island shows from Rottnest to Mandurah, mapped.",
      f'<a class="btn btn-gold" href="#map">Open the map {ARROW}</a><a class="btn btn-ghost" href="#ticketed">Fireworks events</a>',
      aside=countdown("md") + deadline(), kind="page", pos="50% 50%",
      crumbs=crumb_html(("Home", "/"), ("Vantage points", "/perth-fireworks-vantage-points/")))}
<section class="sec" id="map"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Perth's fireworks, mapped</h2><p class="reveal" style="--i:1">Pick a spot to fly to it. Event zones and entry rules are set each year by the City of Perth and local councils. Notes are based on New Year's Eve 2025.</p></div>
<div class="map-wrap reveal"><div id="vmap" class="vmap" role="region" aria-label="Map of Perth fireworks vantage points"></div>
<ol class="vps">{rows}</ol></div>
<script type="application/json" id="vp-data">{j(points)}</script>
</div></section>
{directory(vp, "Fireworks events around Perth", "Free public celebrations and ticketed venues with their own fireworks, from the CBD to the coast.", show_filters=False, anchor="ticketed")}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>How to choose a vantage point</h2>
<p><b>For the closest view</b>, head to Elizabeth Quay or Barrack Square. The fireworks launch over the river right in front of you, but these are the busiest spots on the night.</p>
<p><b>For more space</b>, walk east along the river to the Birdiya Drive foreshore and Langley Park. You're still close to the show, with room to spread out a rug.</p>
<p><b>For a quieter night</b>, try Sir James Mitchell Park in South Perth or Kings Park. The skyline views are great, but buildings and trees can hide some of the fireworks.</p>
<p><b>Outside the city</b>, Mandurah and Rockingham run free foreshore shows at 9pm and midnight, Mindarie has an early marina show, and Rottnest's fireworks light up Thomson Bay in the early evening.</p>
<p><b>With kids</b>, make the 8:30pm family fireworks your main event and arrive in the late afternoon for a spot near the family zone.</p>
<p><b>Rather have a table or a deck?</b> Our <a href="/">NYE in Perth guide</a> lists every riverside dinner, cruise and party with a fireworks view.</p></div>
<div class="lede-tips"><h2 class="reveal">What to bring</h2><ul class="ticks">
<li>{icon("check")}<span>Picnic rug and low chair (check whether chairs are allowed)</span></li><li>{icon("check")}<span>Water, snacks, a hat and sunscreen. Perth's NYE is often hot</span></li>
<li>{icon("check")}<span>Charged phone and a power bank</span></li><li>{icon("check")}<span>A light layer for the river breeze after dark</span></li><li>{icon("check")}<span>No glass, and no alcohol at the City of Perth event zone</span></li></ul></div>
</div></section>
{faq_block(faq, "Vantage point questions", "Free or ticketed, early or late: what to know before you pick a spot.")}
{list_band()}"""
    head = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">'
            '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin="" defer></script>')
    return layout(
        "/perth-fireworks-vantage-points/",
        f"Perth Fireworks New Year's Eve {Y}: Best Places to Watch | NYE in Perth",
        f"The best places to watch the Perth New Year's Eve fireworks in {Y}: a map of Elizabeth Quay, Langley Park, South Perth and Kings Park, plus the Rottnest, Mandurah and Rockingham shows and what time to arrive.",
        body, head_extra=head, schema=[faq_schema(faq), item_list(vp, "Perth NYE fireworks events"),
                                       breadcrumbs(("Home", "/"), ("Vantage points", "/perth-fireworks-vantage-points/"))],
    )


def page_plan():
    faq = [FAQ[0], FAQ[6], FAQ[7], FAQ[8]]
    body = f"""
{hero("quay", words("Plan your Perth NYE") + " " + words(str(Y), accent={str(Y)}, start=4),
      "Fireworks times, the night's run sheet, Transperth, road closures and what to bring.",
      f'<a class="btn btn-gold" href="#night">See the timeline {ARROW}</a><a class="btn btn-ghost" href="#transport">Transport</a>',
      aside=countdown("md") + deadline(), kind="page", crumbs=crumb_html(("Home", "/"), ("Plan your night", "/plan-your-night/")))}
{night_story("Fireworks times and the night's schedule", f"Times are based on New Year's Eve 2025. The City of Perth publishes the final {Y} program closer to the night. Perth is on AWST (UTC+8) with no daylight saving.")}
<section class="sec sec--tight" id="transport"><div class="wrap prose prose--wide reveal">
<p>Once you know how you're getting there, pick where you're going from <a href="/">every NYE in Perth event</a> in our directory.</p>
<h2>Getting there: Transperth</h2>
<p>Public transport is the easiest way in and out of the city on New Year's Eve. Elizabeth Quay Station and Elizabeth Quay Bus Station sit right next to the celebrations. For NYE 2025, the State Government made all Transperth trains, buses and ferries free from 12:01am to 6am on New Year's Day, with no need to tag on, and trains on every line ran through the night.</p>
<ul><li>Plan your trip on <a href="https://www.transperth.wa.gov.au/" rel="noopener" target="_blank">transperth.wa.gov.au</a> or the Transperth app and check the NYE timetable closer to the date.</li>
<li>In 2025, boarding points changed from 8:30pm to 10pm: Yanchep Line trains left from Perth Underground, Mandurah Line trains from Elizabeth Quay, and other lines from Perth Station.</li>
<li>Extra buses ran either side of midnight to and from the CBD, Northbridge, Fremantle, Scarborough Beach and Rockingham Beach.</li>
<li>Ferries ran before and after midnight, with the last departures at 2am from Elizabeth Quay and 2:15am from Mends Street.</li>
<li>After midnight, expect queues. Stay for a drink or snack and leave once the first wave has gone.</li></ul>
<h2 id="roads">Road closures and driving</h2>
<p>In 2025, staged road closures started from 2pm and ran until about 1am to 2am around Barrack Square, Riverside Drive, Geoffrey Bolton Avenue, William Street and The Esplanade, and Elizabeth Quay Inlet was closed to boats from 4pm to 1am. Rideshare pick-ups were directed to St Georges Terrace and Mounts Bay Road. If you have to drive, park at the Convention Centre, Terrace Road or Council House car parks early, or park outside the city and finish the trip by train.</p>
<h2 id="boating">Boating on the Swan River</h2>
<p>Water closures apply around the fireworks zone, and the river is busy all night. For most people a licensed <a href="/new-years-eve-cruises-perth/">NYE cruise</a> is the easiest way to see in the new year from the water.</p>
<h2 id="alcohol">Alcohol-free zones</h2>
<p>The City of Perth's celebration at Elizabeth Quay is alcohol-free, although licensed bars and restaurants on the quay and in the CBD trade as normal. Mandurah's foreshore event is smoke-free, alcohol-free and pet-free. The Marina Mindarie is a licensed venue, so BYO alcohol, food and chairs aren't allowed.</p>
<h2 id="accessibility">Accessibility</h2>
<p>In 2025 the City of Perth event had wheelchair-friendly paths, accessible toilets, Auslan interpreters, sensory spaces and assistance animal relief areas, plus an audio-described accessible viewing area run with DADAA. Rockingham's event included a low-sensory zone. Check the official accessibility information for your site, and contact venues in our directory to confirm step-free access.</p>
<h2>Safety and wellbeing</h2>
<ul><li>Drink plenty of water. Perth's NYE is often over 30°C.</li><li>Agree on a meeting point with your group.</li><li>Follow police and staff directions. Sites close when full.</li><li>Look after your mates, and get help from first-aid stations if you need it.</li></ul>
</div></section>
{faq_block(faq, "Planning questions", "Times, transport and the rules on the night.")}
{list_band()}"""
    return layout(
        "/plan-your-night/",
        f"Perth NYE {Y} Fireworks Times, Transport & Road Closures | NYE in Perth",
        f"Perth New Year's Eve {Y} planning guide: 8:30pm and midnight fireworks times, the schedule for the night, free Transperth travel after midnight, road closures, alcohol-free zones and accessibility.",
        body, schema=[faq_schema(faq), breadcrumbs(("Home", "/"), ("Plan your night", "/plan-your-night/"))],
    )


def season_section():
    months = [
        ("October", "Building", "Planning begins", "Festivals, cruises and fireworks dinners release tickets, and Perth starts searching \"NYE in Perth\". Early birds lock in plans and groups start comparing options.", "List now and you're live for the whole season."),
        ("November", "Climbing", "Comparing and booking", "Searchers compare prices, inclusions and fireworks views side by side. Riverside tables, cruises and party tickets get booked.", "Your price, inclusions and Book button win the comparison."),
        ("December", "Peak", "Peak searches, last-minute rush", "Search interest hits its peak. People chase the last tables, final release tiers and late tickets right up to 31 December.", "Sell your remaining tickets while demand is at its highest."),
    ]
    cols = "".join(
        f"""<div class="mo mo-{i} reveal" style="--i:{i}"><div class="mo-bar" aria-hidden="true"><span></span></div>
<p class="mo-num"><b>{n}</b> relative interest</p><h3><span>{m}</span>{t}</h3><p>{d}</p><p class="mo-win">{icon("arrow-right")} {w}</p></div>""" for i, (m, n, t, d, w) in enumerate(months)
    )
    return f"""<section class="sec" id="season"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Perth books New Year's Eve in three months</h2>
<p class="reveal" style="--i:1">Every year, searches like "NYE in Perth", "New Year's Eve Perth" and "NYE dinner Perth" climb from October and peak in the final weeks of December. That's when people choose a venue and buy tickets. If your event isn't in front of them then, they book somewhere else.</p></div>
<div class="months">{cols}</div>
<p class="fineprint reveal">Bars show the typical seasonal pattern of relative search interest, not exact search volumes.</p>
</div></section>"""


def page_list():
    has_pay = "YOUR_" not in CONFIG["payment_link"]
    form_sub = (f"Fill this in, then pay ${P} + GST securely. We'll publish your page and email you the link." if has_pay
                else f"Fill this in and we'll email you a ${P} + GST invoice (or ${T6} + GST for Top 6) within one business day. Your page goes live once it's paid.")
    submit_label = f"Continue to payment, ${P} + GST" if has_pay else "Send my listing request"
    cats = "".join(f'<option value="{k}">{v}</option>' for k, v in CATEGORY_LABELS.items() if k not in ("budget", "free"))
    faq = [
        ("What do I get for $" + str(P) + " + GST?", "A dedicated event page built for search, with Google Event structured data. You also get a listing in our main directory and the matching category pages (dinners, cruises, parties, family), a direct link to your own booking page, and edits until 31 December."),
        ("What is the Top 6 package?", "For $" + T6 + " + GST your event takes one of only six featured spots at the top of the home page and the directory, with a Featured badge, top placement on its category pages and everything in the standard listing. Spots are first come, first served."),
        ("Why should I list now rather than in December?", "Search interest in Perth New Year's Eve builds from October and peaks in the final weeks of December. Listing early means your page is live and indexed by Google for the whole season, not just the last-minute rush. New pages can take days or weeks to rank, so the earlier you're in, the more of the season you capture. It's the same $" + str(P) + " + GST whenever you list."),
        ("Do you take commission on bookings?", "No. Guests book directly with you through your own link, and you keep 100% of every ticket."),
        ("How long does my listing stay live?", f"Your listing stays live until New Year's Day {NY}, then rolls into our archive. Previous listers get first right to renew for next year."),
        ("How fast will my listing go live?", "Usually within one business day of payment. We'll email you the link."),
        ("Can I update prices or details?", "Yes. Email us any changes (sold-out tiers, price releases, new acts) and we'll update your page."),
    ]
    why = [
        ("target", "High-intent visitors", "People only visit a NYE guide when they're about to book."),
        ("magnifying-glass", "Our name is the search", '<a href="/">NYE in Perth</a> is built around the exact phrases people type into Google.'),
        ("file-text", "Your own SEO page", "A dedicated page with Google Event schema, eligible for event rich results."),
        ("squares-four", "Listed where people browse", "The main directory plus every matching category page."),
        ("hand-coins", "Zero commission", "Guests click straight through to your booking page."),
        ("pencil-simple", "Updates until NYE", "Change prices, add tiers or mark sold-out tiers any time."),
    ]
    why_html = "".join(
        f'<li class="reveal" style="--i:{i}">{icon(ic)}<div><b>{t}</b><span>{d}</span></div></li>' for i, (ic, t, d) in enumerate(why)
    )
    h1 = words("List your New Year's Eve event")
    body = f"""
{hero("quay", h1, "October to December is when Perth plans its New Year's Eve. Be the event they find.",
      f'<a class="btn btn-gold" href="#form">List your event {ARROW}</a><a class="btn btn-ghost" href="#season">See the season</a></div><div class="hero-cd">' + countdown("md", "left to sell this season") + deadline(),
      aside=quick_form("form", "Choose your package", prices=True), kind="page hero--form", pos="50% 35%",
      crumbs=crumb_html(("Home", "/"), ("List your event", "/list-your-event/")))}
{season_section()}
<section class="sec"><div class="wrap offer">
<div class="offer-why"><h2 class="reveal">Why venues list here</h2><ul class="why">{why_html}</ul>
<p class="payoff reveal">At typical riverside NYE prices of $90 to $400 a head, a handful of bookings covers your ${P} + GST listing. Everything after that is yours.</p></div>
<div class="tickets">
<div class="ticket reveal" style="--i:2">
<div class="ticket-main">
<p class="ticket-kicker">Admit one listing, NYE {Y}</p>
<div class="ticket-amt"><sup>$</sup>{P}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>Dedicated event page with Google Event schema</span></li>
<li>{icon("check")}<span>Directory and category page placement</span></li>
<li>{icon("check")}<span>Book button straight to your site</span></li>
<li>{icon("check")}<span>Unlimited edits until 31 December</span></li>
<li>{icon("check")}<span>Live within one business day</span></li>
</ul></div>
<div class="ticket-stub"><span>Valid to 31 December {Y}</span><a class="btn btn-gold btn-block" href="#form">List your event {ARROW}</a></div>
</div>
<div class="ticket ticket-top6 reveal" style="--i:3">
<div class="ticket-main">
<p class="ticket-kicker">Top 6 featured, only 6 spots</p>
<div class="ticket-amt"><sup>$</sup>{T6}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>One of 6 featured spots at the top of the home page</span></li>
<li>{icon("check")}<span>Top of the directory and your category pages</span></li>
<li>{icon("check")}<span>Featured badge on your listing</span></li>
<li>{icon("check")}<span>Everything in the standard listing</span></li>
</ul></div>
<div class="ticket-stub"><span>First come, first served</span><a class="btn btn-gold btn-block" href="#form">Get a Top 6 spot {ARROW}</a></div>
</div>
</div>
</div></section>
{faq_block(faq, "Listing questions", "Everything venues ask before they list.")}"""
    service = {
        "@context": "https://schema.org", "@type": "Service", "name": f"NYE {Y} event listing",
        "provider": {"@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/"},
        "areaServed": "Perth, WA",
        "offers": [{"@type": "Offer", "name": "Standard listing", "price": P, "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": P, "priceCurrency": "AUD", "valueAddedTaxIncluded": False}},
                   {"@type": "Offer", "name": "Top 6 featured", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "valueAddedTaxIncluded": False}}],
    }
    return layout(
        "/list-your-event/",
        f"List Your New Year's Eve Event in Perth, ${P} + GST | NYE in Perth",
        f"Promote your Perth New Year's Eve {Y} party, dinner or cruise. ${P} + GST flat fee or ${T6} + GST for a Top 6 spot, no commission: a dedicated SEO event page, directory placement and a direct booking link.",
        body, schema=[service, faq_schema(faq), breadcrumbs(("Home", "/"), ("List your event", "/list-your-event/"))],
    )


def page_about():
    body = f"""
{hero("river", words("About NYE in Perth"), "An independent guide to Perth's biggest night on the Swan River, built for people planning it.",
      f'<a class="btn btn-gold" href="/">See the NYE {PY} events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      kind="page", crumbs=crumb_html(("Home", "/"), ("About", "/about/")))}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>What we do</h2>
<p>NYE in Perth brings every way to see in the new year in Perth into one place. That means Elizabeth Quay dinners, Swan River cruises, rooftop parties, beach bars, family picks and the free fireworks events from Rottnest to Mandurah, each with its price, what's included and which fireworks you'll see.</p>
<p>Start with the <a href="/">NYE in Perth</a> directory, then filter by area, budget or type. Every listing links straight to the venue to book. We don't take commission, so the price you see is the venue's price.</p>
<h2>Independent, not official</h2>
<p>We're an independent guide. The official New Year's Eve celebration at Elizabeth Quay is run by the City of Perth, and councils such as Mandurah and Rockingham run their own foreshore shows. We follow their announcements and update our <a href="/plan-your-night/">planning guide</a> and <a href="/perth-fireworks-vantage-points/">vantage points map</a> as details are confirmed.</p>
<h2>For venues</h2>
<p>If you run a New Year's Eve event in Perth, you can <a href="/list-your-event/">list it for ${P} + GST</a>. You get your own event page, a place in the directory and a direct booking link, with no commission.</p>
</div>
<div class="lede-tips"><h2 class="reveal">Get in touch</h2><ul class="ticks">
<li>{icon("envelope-simple")}<span><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></span></li>
<li>{icon("whatsapp-logo")}<span><a href="https://wa.me/61488898835" target="_blank" rel="noopener">WhatsApp +61 488 898 835</a></span></li>
<li>{icon("clock")}<span>We reply within one business day</span></li></ul></div>
</div></section>
{list_band()}"""
    return layout(
        "/about/",
        f"About NYE in Perth: Independent Perth New Year's Eve Guide",
        f"About NYE in Perth, the independent guide to Perth New Year's Eve {Y}: how we list dinners, cruises, parties and fireworks vantage points, and how venues can list their event.",
        body, schema=[breadcrumbs(("Home", "/"), ("About", "/about/")),
                      {"@context": "https://schema.org", "@type": "AboutPage", "name": "About NYE in Perth", "url": URL + "/about/"}],
    )


def page_404():
    body = hero("party", words("This page fizzled out"), "The page you're after isn't here, but the fireworks still are.",
                f'<a class="btn btn-gold" href="/">Back to all events {ARROW}</a>', aside=countdown("md") + deadline(), kind="page")
    return layout("/404.html", "Page not found | NYE in Perth", "Page not found.", body).replace(
        'content="index,follow', 'content="noindex,follow')


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0b0e15"/><g stroke="#e3ac4c" stroke-linecap="round" stroke-width="3.5"><path d="M32 30V10"/><path d="M33.5 30.5 47 17"/><path d="M34 32h20"/><path d="M33.5 33.5 47 47"/><path d="M32 34v20"/><path d="M30.5 33.5 17 47"/><path d="M30 32H10"/><path d="M30.5 30.5 17 17"/></g><circle cx="32" cy="32" r="3.5" fill="#f2ead9"/></svg>"""

OG_HTML = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700..800&family=Geist:wght@500&display=swap" rel="stylesheet">
<style>body{{margin:0;width:1200px;height:630px;background:#080a10;color:#f2ead9;font-family:Geist,sans-serif;position:relative;overflow:hidden}}
img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:60% 40%}}
.s{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,10,16,.94) 0%,rgba(8,10,16,.75) 45%,rgba(8,10,16,.1) 100%)}}
.t{{position:absolute;left:72px;top:96px;width:640px}}h1{{font-family:'Bricolage Grotesque',sans-serif;font-size:92px;line-height:.95;letter-spacing:-.03em;margin:0}}
h1 span{{color:#e3ac4c}}p{{font-size:30px;color:#cfc6b4;margin:28px 0 0;line-height:1.35}}
.b{{position:absolute;left:72px;bottom:72px;font-size:24px;color:#e3ac4c;letter-spacing:.02em}}</style></head><body>
<img src="/img/{PHOTOS[SLOTS['main']]['file']}-1920.webp" alt=""><div class="s"></div>
<div class="t"><h1>Perth New Year's Eve <span>{Y}</span></h1><p>Dinners, cruises, parties and fireworks spots for the big night on the Swan River.</p></div>
<div class="b">nyeinperth.com</div>
</body></html>"""


# Photos that are safe to use on any page, in rotation
PHOTO_KEYS = ["quay", "river", "party", "main"]


def upcoming_block(events):
    if not events:
        return ""
    cards = "".join(card(e, i) for i, e in enumerate(events))
    return f"""<section class="sec" id="nye-{Y}"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">New Year's Eve {Y} events</h2><p class="reveal" style="--i:1">Confirmed for {NYE_DAY} 31 December {Y}.</p></div>
<div class="ev-grid">{cards}</div></div></section>"""


def thanks_event(e):
    return f"""<section class="thanks"><div class="wrap"><div class="thanks-in reveal">
<span class="ev-past">Past event · NYE {PY}</span>
<h2>Thank you, {escape(venue_short(e))}</h2>
<p>Thank you to everyone at {escape(e['name'])} for being part of an amazing NYE {PY} {IN_CITY}. This event has finished. We'll add New Year's Eve {Y} details here if the venue lists its next one.</p>
</div></div></section>"""


def past_notice(e):
    return f"""<p class="notice">This is a past event from New Year's Eve {PY}. Prices, times and inclusions are what was published for that night and are not an offer for {Y}. Are you the venue? <a href="/list-your-event/">Bring this listing back for NYE {Y}</a>.</p>"""


def thanks_home():
    n = sum(1 for e in EVENTS if is_past(e))
    return f"""<section class="thanks thanks--home" id="thank-you"><div class="wrap"><div class="thanks-in reveal">
<h2>Thank you for an amazing NYE {PY}</h2>
<p>To every venue, crew, performer and guest at the {n} events in our NYE {PY} guide: thank you. Those nights have finished and are marked as past events. Next up is New Year's Eve {Y}, on {NYE_DAY} 31 December {Y}.</p>
<div class="thanks-ctas"><a class="btn btn-gold" href="/nye-{PY}/">See every event we're thanking {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your NYE {Y} event</a></div>
</div></div></section>"""


def area_links():
    links = "".join(f'<li><a href="{area_path(a)}"><b>{escape(a)}</b><span>New Year\'s Eve {Y}</span></a></li>' for a in AREA_PAGES)
    return f"""<section class="sec sec--tight" id="areas"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">New Year's Eve {Y} by area</h2><p class="reveal" style="--i:1">Pick where you want to be at midnight and see what each part of {CITY} is like on the night.</p></div>
<ul class="areas reveal">{links}</ul></div></section>"""


def page_area(a):
    ev, intro, cost, faq = area_copy(a)
    photo = PHOTO_KEYS[AREA_PAGES.index(a) % len(PHOTO_KEYS)]
    title = f"New Year's Eve {area_in(a)}"
    label = area_name(a)
    tips = [cost] if cost else []
    tips += [f"Most venues release NYE tickets from around October, so check back then for {Y}.", "Ask whether a fireworks view is guaranteed for your table or ticket.", "Check transport and road closures before you lock in an area."]
    body = f"""
{hero(photo, words(title) + " " + words(str(Y), accent={str(Y)}, start=len(title.split())), f"NYE {Y} events, dinners and parties {escape(area_in(a))}, plus a look back at who made NYE {PY}.",
      f'<a class="btn btn-gold" href="#directory">See the NYE {PY} events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      aside=countdown("md") + deadline(), kind="page", crumbs=crumb_html(("Home", "/"), (title, area_path(a))))}
{lede(escape(intro), tips, f"Planning NYE {Y}", f'See <a href="/">{CONFIG["site_name"]} {Y}</a> for the whole city, or read the <a href="/plan-your-night/">fireworks times and transport guide</a>.')}
{directory(area_events(a), f"NYE {PY} {escape(area_in(a))}", "A look back at who was on.")}
{faq_block(faq, f"NYE {escape(area_in(a))}", f"Quick answers for New Year's Eve {Y}.")}
{list_band()}"""
    return layout(area_path(a), f"New Year's Eve {label} {Y}" + (f": NYE Events & Dinners" if len(label) < 26 else f" | {CONFIG['site_name']}"),
                  f"New Year's Eve {Y} {area_in(a)}, {CITY}: what to expect, typical prices, fireworks views and the {len(ev)} venues and events that made NYE {PY}.",
                  body, schema=[faq_schema(faq), item_list(ev, f"Past NYE {PY} events {area_in(a)}"), breadcrumbs(("Home", "/"), (title, area_path(a)))])


def page_thanks():
    groups = ""
    past = [e for e in EVENTS if is_past(e)]
    for a in AREAS:
        rows = "".join(f'<li><a href="/events/{e["slug"]}/">{escape(e["name"])}</a><span>{escape(venue_short(e))}</span></li>' for e in past if e["area"] == a)
        if rows:
            groups += f'<section class="ty-group"><h2>{escape(a)}</h2><ul>{rows}</ul></section>'
    path = f"/nye-{PY}/"
    body = f"""
{hero(PHOTO_KEYS[0], words("Thank you for an amazing NYE") + " " + words(str(PY), accent={str(PY)}, start=6),
      f"Every one of the {len(past)} events in our NYE {PY} guide, with our thanks. These are past events.",
      f'<a class="btn btn-gold" href="/">Plan NYE {Y} {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your {Y} event</a>',
      kind="page", crumbs=crumb_html(("Home", "/"), (f"NYE {PY}", path)))}
<section class="sec sec--tight"><div class="wrap ty">
<p class="lede-text">To the venues, kitchens, bar teams, crews, DJs, performers, security and everyone who came out: thank you. All of the events below ran in our New Year's Eve {PY} guide and have finished.</p>
{groups}</div></section>
{list_band()}"""
    return layout(path, f"NYE {PY} {IN_CITY}: Past Events and Thank You | {CONFIG['site_name']}",
                  f"Thank you to all {len(past)} venues and events in our New Year's Eve {PY} guide {IN_CITY}. A list of past NYE {PY} events, and how to plan for {Y}.",
                  body, schema=[item_list(past, f"Past NYE {PY} events {IN_CITY}"), breadcrumbs(("Home", "/"), (f"NYE {PY}", path))])


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    pages = {"/": page_home(), "/perth-fireworks-vantage-points/": page_vantage(),
             "/plan-your-night/": page_plan(), "/list-your-event/": page_list(), "/about/": page_about()}
    for c in CATEGORY_PAGES:
        pages[c["path"]] = page_category(c)
    for a in AREA_PAGES:
        pages[area_path(a)] = page_area(a)
    pages[f"/nye-{PY}/"] = page_thanks()
    for e in EVENTS:
        pages[f"/events/{e['slug']}/"] = page_event(e)
    for path, html in pages.items():
        f = OUT / path.strip("/") / "index.html" if path != "/" else OUT / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html)
    (OUT / "404.html").write_text(page_404())
    shutil.copy(ROOT / "src" / "style.css", OUT / "style.css")
    shutil.copy(ROOT / "src" / "main.js", OUT / "main.js")
    (OUT / "keep").mkdir(exist_ok=True)
    shutil.copy(ROOT / "src" / "keep.html", OUT / "keep" / "index.html")
    shutil.copytree(ROOT / "src" / "img", OUT / "img")
    (OUT / "favicon.svg").write_text(FAVICON)
    (OUT / "og.html").write_text(OG_HTML)
    if (ROOT / "src" / "og.jpg").exists():
        shutil.copy(ROOT / "src" / "og.jpg", OUT / "og.jpg")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /og.html\n\nSitemap: {URL}/sitemap.xml\n")
    prio = lambda p: "1.0" if p == "/" else "0.4" if p.startswith("/events/") or p == f"/nye-{PY}/" else "0.8"
    sm = "".join(
        f"<url><loc>{URL}{p}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{prio(p)}</priority></url>\n"
        for p in pages
    )
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    print(f"Built {len(pages)} pages into {OUT}")


if __name__ == "__main__":
    build()
