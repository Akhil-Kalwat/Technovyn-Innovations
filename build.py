#!/usr/bin/env python3
"""Technovyn static site generator.

Usage:
    python3 build.py                      # regenerate all HTML pages from assets/js/site-data.json
    python3 build.py --laravel PATH.php   # also export the same data as a Laravel config file

Edit assets/js/site-data.json, run the command, upload the folder. No dependencies beyond Python 3.
"""
import json
import re
import sys
from html import escape as e
from urllib.parse import quote, urlsplit
from pathlib import Path

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "assets/js/site-data.json").read_text(encoding="utf-8"))
BRAND, CONTACT, FLAGS, PAGES = DATA["brand"], DATA["contact"], DATA["flags"], DATA["pages"]
EXTRA = DATA.get("extraLinks", {})
REVIEWS = DATA["reviews"]
HERO_SVG = (ROOT / "assets/partials/hero.svg.html").read_text(encoding="utf-8")
ORDER = ["index", "about", "solutions", "kiosks", "smart-locks", "pms-sync", "ai-concierge", "roi-calculator",
         "ocr-verification", "multi-property", "integrations", "security", "deployment", "case-studies",
         "pricing", "faq", "blog", "careers", "privacy-policy", "contact"]
IMG_FALLBACK_JS = ("<script>function tvImg(i){var n=(i.getAttribute('data-next')||'').split('|').filter(Boolean);"
                   "if(n.length){i.setAttribute('data-next',n.slice(1).join('|'));i.src=n[0]}else{i.onerror=null;i.classList.add('is-broken')}}</script>")


def img_tag(im, cls="", w=1200, h=750, lazy=False, alt=None):
    """One <img> per product. Source order: local copy (if downloaded) > live URL on the previous site > bundled illustration.
    onerror walks down that list so a visitor never sees a broken image."""
    if not im:
        return ""
    local, remote, fb = (im.get("src") or "").strip(), (im.get("remote") or "").strip(), (im.get("fallback") or "").strip()
    chain = []
    if local and (ROOT / local.lstrip("./")).exists():
        chain.append(local)
    if remote:
        chain.append(remote)
    if fb:
        chain.append(fb)
    if not chain and local:
        chain.append(local)
    if not chain:
        return ""
    nxt = e("|".join(chain[1:]), quote=True)
    a = e(im.get("alt", "") if alt is None else alt)
    return (f'<img{f" class=\"{cls}\"" if cls else ""} src="{e(chain[0], quote=True)}" alt="{a}" width="{w}" height="{h}" '
            f'{"loading=\"lazy\" " if lazy else ""}decoding="async" referrerpolicy="no-referrer" data-next="{nxt}" onerror="tvImg(this)">')


ARROW = '<span aria-hidden="true">↗</span>'
DEMO = CONTACT.get("demoCta", {"label": "Book a Live Demo", "short": "Book a Demo", "href": "./contact.html?type=demo"})
THEME_INIT = ("<script>(function(){var d=document.documentElement,t;try{t=localStorage.getItem('tv-theme')}catch(e){}"
              "if(t!=='light'&&t!=='dark'){t='__DEF__'==='system'?(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):'__DEF__'}"
              "d.setAttribute('data-theme',t)})()</script>").replace("__DEF__", BRAND.get("defaultTheme", "dark"))
SOCIAL_ICONS = {
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/>',
    "facebook": '<path d="M14 9h3V5h-3a4 4 0 0 0-4 4v2H7v4h3v6h4v-6h3l1-4h-4V9.4c0-.2.2-.4.4-.4Z" fill="currentColor" stroke="none"/>',
    "youtube": '<rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="M10 9.5v5l4.5-2.5z" fill="currentColor" stroke="none"/>',
    "x": '<path d="M4 4l16 16M20 4L4 20"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5V17M8 7.5v.01M12 17v-6.5M12 13.5a3 3 0 0 1 6 0V17"/>',
}
SOCIAL_HOME = {"instagram": ("instagram.com",), "facebook": ("facebook.com", "fb.com"), "youtube": ("youtube.com", "youtu.be"),
               "x": ("x.com", "twitter.com"), "linkedin": ("linkedin.com",)}


HANDLE_RE = {"instagram": r"[A-Za-z0-9._]{1,30}", "x": r"[A-Za-z0-9_]{1,15}"}  # account-name rules for the two platforms that need a handle
PLACEHOLDER_WORDS = ("your", "example", "username", "handle", "placeholder", "todo", "tbd", "xxx", "changeme")


def valid_social(x):
    """Return a safe https URL for a social entry.

    Accepts only https URLs on the platform's own domain. Instagram and X must also carry a real account handle (no empty path,
    no placeholder text, no spaces). twitter.com is normalised to x.com, and tracking query strings / fragments are dropped.
    Anything else falls back to the platform home page and prints a warning, so a bad value can never ship as a dead link."""
    key, u = x["name"].strip().lower(), (x.get("url") or "").strip()
    domains = SOCIAL_HOME.get(key, ())
    parts = urlsplit(u) if u else None
    host = (parts.hostname or "").lower().removeprefix("www.") if parts else ""
    ok = bool(parts) and parts.scheme == "https" and host and (not domains or any(host == d or host.endswith("." + d) for d in domains))
    if ok and key in HANDLE_RE:
        segs = [seg for seg in parts.path.split("/") if seg]
        ok = bool(segs) and re.fullmatch(HANDLE_RE[key], segs[0]) is not None and not any(w in segs[0].lower() for w in PLACEHOLDER_WORDS)
    if ok:
        if key == "x" and host == "twitter.com":
            host = "x.com"
        path = parts.path or "/"
        return f"https://{'www.' if parts.hostname.lower().startswith('www.') else ''}{host}{path}"
    fallback = "https://" + (domains[0] if domains else "example.com") + "/"
    print(f"WARNING: social link '{x['name']}' ({u or 'empty'}) is not a valid https account URL; using {fallback}", file=sys.stderr)
    return fallback


def loc_resolve(l):
    """Resolve one office to exact map targets. Priority: placeUrl > lat/lng > address > mapQuery (brand + city) fallback."""
    lat, lng = l.get("lat"), l.get("lng")
    if lat not in (None, "") and lng not in (None, ""):
        q, precise = f"{lat},{lng}", True
    elif (l.get("address") or "").strip():
        q, precise = f"Technovyn Innovations, {l['address'].strip()}", True
    else:
        q, precise = (l.get("mapQuery") or f"Technovyn Innovations, {l['label']}"), False
    place = (l.get("placeUrl") or "").strip()
    open_url = place if place.startswith("http") else f"https://www.google.com/maps/search/?api=1&query={quote(q)}"
    embed = (l.get("embedUrl") or "").strip() or f"https://maps.google.com/maps?q={quote(q)}&z={16 if precise else 11}&output=embed"
    return {"open": open_url, "directions": f"https://www.google.com/maps/dir/?api=1&destination={quote(q)}", "embed": embed,
            "precise": precise or place.startswith("http"), "address": (l.get("address") or "").strip() or l.get("addressFallback", "")}


def map_url(l):
    return loc_resolve(l)["open"]


def url(slug):
    if slug in EXTRA:
        return EXTRA[slug]["href"]
    return "./index.html" if slug == "index" else f"./{slug}.html"


def label(slug):
    return EXTRA[slug]["label"] if slug in EXTRA else PAGES[slug]["label"]


def tel_href():
    return "tel:" + CONTACT["phone"].replace(" ", "")


def wa_href():
    num = "".join(ch for ch in CONTACT["whatsapp"] if ch.isdigit())
    msg = CONTACT.get("whatsappMessage", "")
    return f"https://wa.me/{num}" + (f"?text={quote(msg)}" if msg else "")


# ---------- mockups (original SVG art) ----------
def mockup(kind):
    """Inline, glowing SVG UI mockups live in assets/partials/mock-<kind>.svg.html (no external images)."""
    return (ROOT / f"assets/partials/mock-{kind}.svg.html").read_text(encoding="utf-8").strip()


BADGES = {"kiosk": "Self check-in", "lock": "TTLock / Sciener", "sync": "Two-way sync", "chat": "AI concierge", "id": "OCR capture", "grid": "Portfolio view"}


# ---------- shared chrome ----------
def og_image():
    img = BRAND["ogImage"]
    if BRAND["siteUrl"]:
        return BRAND["siteUrl"].rstrip("/") + "/" + img.lstrip("./")
    return img


def head(title, description, canonical_slug=None, depth_note=""):
    full = f"{title} | {BRAND['name']}" if title != BRAND["name"] else title
    canon = ""
    if BRAND["siteUrl"] and canonical_slug is not None:
        canon = f'<link rel="canonical" href="{e(BRAND["siteUrl"].rstrip("/"))}/{"" if canonical_slug == "index" else canonical_slug + ".html"}">'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0B0F19">
{THEME_INIT}
{IMG_FALLBACK_JS}
<title>{e(full)}</title>
<meta name="description" content="{e(description)}">
{canon}
<link rel="icon" href="./assets/images/favicon.ico" sizes="48x48">
<link rel="icon" href="./assets/images/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="./assets/images/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(BRAND['name'])}">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{e(og_image())}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;600;700;800&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="./assets/css/style.css">
<link rel="stylesheet" href="./assets/css/extras.css">
<link rel="stylesheet" href="./assets/css/theme.css">
<link rel="stylesheet" href="./assets/css/polish.css">
</head>
<body>
<a class="skip-link" href="#main-content">Skip to content</a>
"""


def topbar():
    if not FLAGS.get("showTopBar", True):
        return ""
    items = []
    if CONTACT["phone"]:
        items.append(f'<a href="{e(tel_href())}">{e(CONTACT.get("phoneDisplay") or CONTACT["phone"])}</a>')
    if CONTACT["email"]:
        items.append(f'<a href="mailto:{e(CONTACT["email"])}">{e(CONTACT["email"])}</a>')
    if CONTACT["workingHours"]:
        items.append(f'<span>{e(CONTACT["workingHours"])}</span>')
    locs = " | ".join(l["label"] for l in CONTACT["locations"])
    loc = f'<a class="topbar-loc" href="./contact.html#locations">{e(locs)}</a>' if locs else ""
    return f'<div class="topbar"><div class="container topbar-inner"><div class="topbar-contact">{"".join(items)}</div>{loc}</div></div>\n'


def brand_html(extra=""):
    logo, dark = BRAND.get("logo") or "", BRAND.get("logoDark") or ""
    alt = e(BRAND.get("logoAlt") or BRAND["name"])
    if logo:
        imgs = (f'<img class="brand-logo-full brand-logo--light" src="{e(logo)}" alt="{alt}" width="186" height="64" decoding="async">'
                + (f'<img class="brand-logo-full brand-logo--dark" src="{e(dark)}" alt="" aria-hidden="true" width="186" height="64" decoding="async">' if dark else ""))
        inner = f'<span class="brand-logo-wrap{"" if dark else " no-dark"}">{imgs}</span>'
    else:
        inner = ('<span class="brand-mark" aria-hidden="true"><span></span><span></span><span></span></span>'
                 f'<span class="brand-name">{e(BRAND["short"])}<span>{e(BRAND["suffix"])}</span></span>')
    return f'<a class="brand{extra}" href="./index.html" aria-label="{e(BRAND["name"])} home">{inner}</a>'


THEME_BTN = ('<button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch colour theme" title="Switch between Bright and Dark mode">'
             '<span class="tt-opt tt-sun" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></span>'
             '<span class="tt-opt tt-moon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg></span>'
             '<span class="sr-only" data-theme-label>Theme</span></button>')


def nav(current):
    items = []
    for it in DATA["nav"]:
        if "pages" in it:
            links = "".join(f'<a href="{url(s)}"{" aria-current=\"page\"" if s == current else ""}>{e(label(s))}</a>' for s in it["pages"])
            items.append(f'<details class="nav-dropdown"><summary>{e(it["label"])} <span aria-hidden="true">⌄</span></summary><div class="nav-dropdown-menu">{links}</div></details>')
        else:
            s = it["page"]
            cur = ' aria-current="page"' if s == current else ""
            items.append(f'<a href="{url(s)}"{cur}>{e(it["label"])}</a>')
    cta = f'<a class="nav-cta" href="{e(DEMO["href"])}"><span class="cta-long">{e(DEMO["label"])}</span><span class="cta-short">{e(DEMO["short"])}</span> {ARROW}</a>'
    return topbar() + f"""<header class="site-header" id="top" data-header>
<div class="container nav-shell">
{brand_html()}
<nav class="primary-nav" id="primary-navigation" aria-label="Main navigation" data-navigation>
{''.join(items)}
</nav>
<div class="nav-actions">{THEME_BTN}{cta}<button class="menu-toggle" type="button" aria-expanded="false" aria-controls="primary-navigation" data-menu-toggle><span class="sr-only">Toggle navigation</span><span class="menu-toggle-lines" aria-hidden="true"></span></button></div>
</div>
</header>
"""


def socials():
    links = "".join(
        f'<a href="{e(valid_social(x))}" target="_blank" rel="noopener noreferrer" aria-label="{e(BRAND["name"])} on {e(x["name"])}" title="{e(x["name"])}">'
        f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{SOCIAL_ICONS.get(x["name"].lower(), "")}</svg><span class="sr-only">{e(x["name"])}</span></a>'
        for x in CONTACT["social"])
    return f'<div class="social-links" aria-label="Social media">{links}</div>' if links else ""


def footer_contact():
    rows = []
    if CONTACT["phone"]:
        rows.append(f'<a href="{e(tel_href())}">{e(CONTACT.get("phoneDisplay") or CONTACT["phone"])}</a>')
    if CONTACT["email"]:
        rows.append(f'<a href="mailto:{e(CONTACT["email"])}">{e(CONTACT["email"])}</a>')
    for l in CONTACT["locations"]:
        rows.append(f'<a href="{e(map_url(l))}" target="_blank" rel="noopener noreferrer">{e(l["label"])}</a>')
    if CONTACT["workingHours"]:
        rows.append(f'<span class="footer-hours">{e(CONTACT["workingHours"])}</span>')
    return f'<div class="footer-column footer-contact"><p class="footer-heading">Contact</p>{"".join(rows)}</div>'


def floating_buttons():
    out = []
    icons = {
        "whatsapp": '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 1.8a8.2 8.2 0 1 1-4.2 15.3l-.3-.2-2.9.8.8-2.8-.2-.3A8.2 8.2 0 0 1 12 3.8Zm-3 4.1c-.2 0-.5.1-.7.4-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 4.9 4.3 2.4 1 2.9.8 3.4.7.5-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4l-.5-.3-1.7-.8c-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.600 6.600 0 0 1-3.300-2.900c-.2-.4.2-.4.700-1.300.1-.2 0-.3 0-.5l-.8-1.900c-.2-.5-.4-.4-.6-.4Z"/></svg>',
        "call": '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M6.600 10.800a15.100 15.100 0 0 0 6.600 6.600l2.200-2.200a1 1 0 0 1 1-.25c1.100.37 2.300.57 3.600.57a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.500a1 1 0 0 1 1 1c0 1.300.2 2.500.57 3.600a1 1 0 0 1-.25 1l-2.200 2.200Z"/></svg>',
    }
    for b in CONTACT.get("floatingButtons", []):
        if not b.get("enabled", True):
            continue
        if b["type"] == "whatsapp" and CONTACT["whatsapp"]:
            out.append(f'<a class="fab fab--whatsapp" href="{e(wa_href())}" target="_blank" rel="noopener noreferrer" aria-label="{e(b["label"])}" title="{e(b["label"])}">{icons["whatsapp"]}<span class="sr-only">{e(b["label"])}</span></a>')
        elif b["type"] == "call" and CONTACT["phone"]:
            out.append(f'<a class="fab fab--call" href="{e(tel_href())}" aria-label="{e(b["label"])}" title="{e(b["label"])}">{icons["call"]}<span class="sr-only">{e(b["label"])}</span></a>')
    return f'<div class="fab-stack">{"".join(out)}</div>\n' if out else ""


def footer():
    cols = "".join(
        f'<div class="footer-column"><p class="footer-heading">{e(c["heading"])}</p>' + "".join(f'<a href="{url(s)}">{e(label(s))}</a>' for s in c["pages"]) + "</div>"
        for c in DATA["footer"]["columns"])
    legal = "".join(f'<a href="{url(s)}">{e(label(s))}</a>' for s in DATA["footer"]["legal"])
    return f"""<footer class="site-footer"><div class="container">
<div class="footer-main"><div class="footer-brand-block">{brand_html(" brand--footer")}<p>{e(BRAND['tagline'])}</p>{socials()}</div>{cols}{footer_contact()}</div>
<div class="footer-bottom"><span>{e(BRAND['copyright'])}</span><span>{e(BRAND['operatedBy'])}</span><a href="#top" data-back-to-top>Back to top <span aria-hidden="true">↑</span></a></div>
<nav class="footer-legal" aria-label="Legal information">{legal}</nav>
</div></footer>
<script src="./assets/js/site.js" defer></script>
<script src="./assets/js/widgets.js" defer></script>
<script src="./assets/js/hero.js" defer></script>
{floating_buttons()}</body>
</html>
"""


def breadcrumbs(slug):
    trail = [("Home", "./index.html")] if slug != "index" else []
    return '<nav class="breadcrumbs container" aria-label="Breadcrumb"><ol>' + "".join(f'<li><a href="{h}">{e(l)}</a></li>' for l, h in trail) + f'<li><span aria-current="page">{e(PAGES[slug]["label"])}</span></li></ol></nav>'


def page_hero(p, note=False):
    draft = f'<p class="tv-draft">{e(FLAGS["draftNoteText"])}</p>' if (note and FLAGS["showDraftNotes"]) else ""
    im = p.get("image") or {}
    visual = (f'<figure class="tv-visual reveal">{img_tag(im)}</figure>' if img_tag(im) else
              '<span class="page-hero-mark" aria-hidden="true"><span></span><span></span><span></span></span>')
    cls = " has-visual" if img_tag(im) else ""
    return f"""<section class="page-hero container{cls}"><div class="page-hero-copy reveal">{draft}<p class="eyebrow">{e(p['eyebrow'])}</p><h1>{e(p.get('heading') or p.get('title'))}</h1><p class="page-hero-intro">{e(p['intro'])}</p></div>{visual}</section>"""


def demo_cta():
    return f"""<section class="section section-demo" id="demo" aria-labelledby="demo-title"><div class="container"><div class="demo-panel reveal"><div class="demo-decoration" aria-hidden="true"><span></span><span></span><span></span></div><div class="demo-copy"><p class="eyebrow eyebrow--light">See it on your own property</p><h2 id="demo-title">Technology that makes<br><span>hospitality smarter.</span></h2><p>Book a live walkthrough: guest check-in, ID verification, digital keys and PMS sync, shown against your own workflow.</p><div class="hero-actions"><a class="button button-light" href="{e(DEMO["href"])}">{e(DEMO["label"])} {ARROW}</a><a class="text-link" href="{e(wa_href())}" target="_blank" rel="noopener noreferrer">Ask on WhatsApp <span aria-hidden="true">↗</span></a></div></div><span class="demo-asterisk" aria-hidden="true">✳</span></div></div></section>"""


def locations_section(heading="Where to find us"):
    locs = [(l, loc_resolve(l)) for l in CONTACT["locations"]]
    items = ""
    for i, (l, r) in enumerate(locs):
        addr = f'<p class="loc-addr">{e(r["address"])}</p>' if r["address"] else ""
        items += (f'<div class="loc-item{" is-active" if i == 0 else ""}" data-loc-item data-embed="{e(r["embed"])}" data-label="{e(l["label"])}">'
                  f'<button type="button" class="loc-head" data-loc-select aria-pressed="{"true" if i == 0 else "false"}"><h3>{e(l["city"])}</h3><p>{e(l["country"])}</p></button>{addr}'
                  f'<div class="loc-actions"><a href="{e(r["open"])}" target="_blank" rel="noopener noreferrer">Open in Maps {ARROW}</a>'
                  f'<a href="{e(r["directions"])}" target="_blank" rel="noopener noreferrer">Directions</a></div></div>')
    first = locs[0][1]["embed"] if locs else ""
    hours = f'<p class="tv-hours"><strong>Working hours:</strong> {e(CONTACT["workingHours"])}</p>' if CONTACT["workingHours"] else ""
    return (f'<section class="section tv-alt" id="locations"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">Locations</p><h2>{e(heading)}</h2>{hours}</div>'
            f'<div class="loc-layout reveal"><div class="loc-list">{items}</div>'
            f'<div class="loc-map"><iframe title="Office map" src="{e(first)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" data-loc-frame></iframe><span class="loc-pin" data-loc-pin>{e(locs[0][0]["label"]) if locs else ""}</span></div></div></div></section>')


def stars(n):
    n = max(0, min(5, int(n or 0)))
    return f'<span class="stars" role="img" aria-label="{n} out of 5 stars">' + "★" * n + f'<span class="off">' + "★" * (5 - n) + "</span></span>"


def reviews_section(limit=None):
    r = REVIEWS
    all_items = r["items"]
    items = all_items[:limit] if limit else all_items
    cta = f'<a class="button button-primary review-cta" href="{e(r["ctaHref"])}" data-share-feedback>{e(r["ctaLabel"])} {ARROW}</a>'
    more = (f'<a class="text-link" href="{e(EXTRA["reviews"]["href"])}">{e(r.get("homeCta", "Read all reviews"))} <span aria-hidden="true">↗</span></a>'
            if limit and len(all_items) > limit else "")
    rated = [i["rating"] for i in all_items if i.get("rating")]
    summary = (f'<div class="review-summary"><strong>{sum(rated) / len(rated):.1f}</strong><span>{stars(round(sum(rated) / len(rated)))}<br>{len(rated)} review{"s" if len(rated) != 1 else ""}</span></div>' if rated else "")
    if items:
        def card(i):
            st = stars(i["rating"]) if i.get("rating") else ""
            tag = f'<span class="review-tag">{e(i["tag"])}</span>' if i.get("tag") else ""
            role = f'<small>{e(i["role"])}</small>' if i.get("role") else (f'<small>{e(r["source"])}</small>' if r.get("source") else "")
            return (f'<article class="review-card reveal"><span class="review-mark" aria-hidden="true">“</span>{tag}{st}<blockquote>{e(i["quote"])}</blockquote>'
                    f'<footer><span class="review-avatar" aria-hidden="true">{e(i["name"][:1].upper())}</span><span><cite>{e(i["name"])}</cite>{role}</span></footer></article>')
        body = f'<div class="review-grid">{"".join(card(i) for i in items)}</div>' + (f'<p class="review-more reveal">{more}</p>' if more else "")
    else:
        prompts = "".join(f"<li>{e(p)}</li>" for p in r.get("prompts", []))
        body = (f'<div class="review-empty reveal"><div><h3>{e(r["emptyTitle"])}</h3><p>{e(r["emptyBody"])}</p>{cta}</div>'
                f'<ul class="review-prompts" aria-label="What to include in your feedback">{prompts}</ul></div>')
    head = f'<div class="reviews-head reveal"><div class="tv-section-head"><p class="eyebrow">{e(r.get("eyebrow", "Reviews"))}</p><h2>{e(r["heading"])}</h2><p>{e(r["intro"])}</p></div>' + (f'<div class="reviews-actions">{summary}{cta}</div>' if items else "") + "</div>"
    return f'<section class="section" id="reviews" aria-labelledby="reviews-title"><div class="container">{head.replace("<h2>", "<h2 id=\"reviews-title\">", 1)}{body}</div></section>'


def suite_section():
    s = DATA.get("suite")
    if not s:
        return ""
    cards = "".join(
        f'<a class="suite-card reveal" href="{url(x["href"])}"><span class="suite-img">{img_tag(x["image"], lazy=True, w=800, h=500)}</span>'
        f'<span class="suite-body"><span class="suite-tag">{e(x["tag"])}</span><strong>{e(x["name"])}</strong><span>{e(x["body"])}</span><em>Explore {ARROW}</em></span></a>'
        for x in s["items"])
    return (f'<section class="section tv-alt" id="suite"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">{e(s["eyebrow"])}</p><h2>{e(s["heading"])}</h2><p>{e(s["intro"])}</p></div>'
            f'<div class="suite-grid">{cards}</div></div></section>')


def widget(kind, heading, intro):
    cfg = e(json.dumps(DATA["widgets"][kind], ensure_ascii=False), quote=True)
    return f"""<section class="section tv-alt" id="demo-{kind}"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">Interactive</p><h2>{e(heading)}</h2><p>{e(intro)}</p></div><div class="tv-widget reveal" data-widget="{kind}" data-config="{cfg}"><p>Interactive preview needs JavaScript.</p></div></div></section>"""


def points_section(p):
    pts = p.get("points", [])
    if not pts:
        return ""
    rows = "".join(
        f'<div class="tv-feature reveal"><span>{i:02d}</span><h3>{e(x["t"])}</h3><p>{e(x["b"])}' + (f' <a href="{url(x["href"])}">Open {ARROW}</a>' if x.get("href") else "") + "</p></div>"
        for i, x in enumerate(pts, 1))
    list_html = f'<div class="tv-feature-list">{rows}</div>'
    if p.get("mockup"):
        badge = BADGES.get(p["mockup"], "")
        return f'<section class="section"><div class="container tv-split"><div class="tv-mock reveal" aria-hidden="false"><span class="tv-badge">{e(badge)}</span><div class="tv-float">{mockup(p["mockup"])}</div></div>{list_html}</div></section>'
    cards = "".join(
        f'<article class="standard-content-card reveal"><p class="standard-content-index">{i:02d}</p><h2>{e(x["t"])}</h2><p>{e(x["b"])}</p>' + (f'<a class="card-link" href="{url(x["href"])}">Explore {ARROW}</a>' if x.get("href") else "") + "</article>"
        for i, x in enumerate(pts, 1))
    return f'<section class="section standard-content"><div class="container standard-content-grid">{cards}</div></section>'


def steps_section(p):
    if not p.get("steps"):
        return ""
    items = "".join(f"<li>{e(s)}</li>" for s in p["steps"])
    return f'<section class="section tv-alt"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">How it works</p><h2>Step by step</h2></div><ol class="tv-steps reveal">{items}</ol></div></section>'


def table_section(p):
    t = p.get("table")
    if not t:
        return ""
    head_ = "".join(f"<th scope=\"col\">{e(h)}</th>" for h in t["head"])
    rows = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in t["rows"])
    return f'<section class="section"><div class="container"><div class="tv-table-wrap reveal"><table class="tv-table"><thead><tr>{head_}</tr></thead><tbody>{rows}</tbody></table></div></div></section>'


def cards_section(p):
    out = ""
    if p.get("tiers"):
        cards = "".join(
            f'<article class="tv-card reveal"><h3>{e(t["t"])}</h3><p>{e(t["b"])}</p><ul>' + "".join(f"<li>{e(i)}</li>" for i in t["list"]) + f'</ul><a class="button button-primary tv-price" href="./contact.html?type=demo">Get a quote {ARROW}</a></article>'
            for t in p["tiers"])
        out += f'<section class="section"><div class="container"><div class="tv-cards">{cards}</div></div></section>'
    if p.get("cases"):
        cards = "".join(f'<article class="tv-card tv-card--ghost reveal"><h3>{e(c["t"])}</h3><p>{e(c["b"])}</p></article>' for c in p["cases"])
        out += f'<section class="section"><div class="container"><div class="tv-cards">{cards}</div></div></section>'
    if p.get("faq"):
        items = "".join(f"<details><summary>{e(f['q'])}</summary><p>{e(f['a'])}</p></details>" for f in p["faq"])
        out += f'<section class="section"><div class="container"><div class="tv-faq reveal">{items}</div></div></section>'
    return out


def standard_page(slug):
    p = PAGES[slug]
    body = points_section(p) + table_section(p) + steps_section(p) + cards_section(p)
    if slug == "case-studies":
        body = reviews_section() + body
    if slug == "solutions":
        body += suite_section()
    if slug == "about":
        body += locations_section()
    if p.get("widget"):
        body += widget(p["widget"], p["widgetHeading"], p["widgetIntro"])
    main = f'<main id="main-content" class="inner-page">{breadcrumbs(slug)}{page_hero(p, p.get("review"))}{body}{demo_cta() if slug != "contact" else ""}</main>'
    return head(p["title"], p["description"], slug) + nav(slug) + main + footer()


def thumb(slug):
    im = PAGES[slug].get("image") or {}
    return img_tag(im, "card-thumb", lazy=True)


def journey_section():
    j = PAGES["index"].get("journey")
    if not j:
        return ""
    steps = "".join(f'<li><h3>{e(s["t"])}</h3><p>{e(s["b"])}</p>' + (f'<a href="{url(s["href"])}">See how {ARROW}</a>' if s.get("href") else "") + "</li>" for s in j["steps"])
    return f'<section class="section" id="journey"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">{e(j["eyebrow"])}</p><h2>{e(j["heading"])}</h2></div><ol class="journey reveal">{steps}</ol></div></section>'


def hero_visual(p):
    im = p.get("heroImage") or {}
    tag = img_tag(im, "hero-img", alt=im.get("alt", ""))
    return f'<figure class="tv-visual hero-figure">{tag}</figure>' if tag else HERO_SVG


def home_page():
    p = PAGES["index"]
    cards = "".join(
        f'<article class="content-card reveal">{thumb(s)}<p class="content-card-eyebrow">{e(PAGES[s]["eyebrow"].split("·")[-1].strip())}</p><h3>{e(PAGES[s]["label"])}</h3><p class="content-card-description">{e(PAGES[s]["intro"])}</p><a href="{url(s)}" class="card-link">Explore {ARROW}</a></article>'
        for s in p["cards"])
    values = "".join(f'<div><span>{i:02d}</span><p><strong>{e(v["t"])}</strong><br>{e(v["b"])}</p></div>' for i, v in enumerate(p["values"], 1))
    chips = p.get("heroChips") or [{"t": "Made for hospitality", "b": "People first."}, {"t": "One considered experience", "b": "From the team to the guest."}]
    hero = f"""<section class="hero-section" aria-labelledby="hero-title"><div class="container hero-layout">
<div class="hero-copy reveal"><p class="eyebrow"><span class="eyebrow-dot"></span> {e(p['eyebrow'])}</p><h1 id="hero-title">{p['heroTitle']}</h1><p class="hero-lede">{e(p['heroLede'])}</p>
<div class="hero-actions"><a class="button button-primary" href="{e(DEMO["href"])}">{e(DEMO["label"])} {ARROW}</a><a class="text-link" href="#try-it">Try the live check-in <span aria-hidden="true">↓</span></a></div>
<p class="hero-note"><span class="note-rule"></span> Designed for the people behind every stay.</p></div>
<div class="hero-visual reveal reveal-delay" data-hero-stage><div class="hero-visual-glow" aria-hidden="true"></div><span class="hero-ring hero-ring--a" aria-hidden="true"></span><span class="hero-ring hero-ring--b" aria-hidden="true"></span>
<div class="hero-tilt" data-hero-tilt tabindex="0" role="group" aria-label="Interactive preview: move, hover or tap to play with it"><div class="tv-float-slow hero-float">{hero_visual(p)}<span class="hero-sheen" aria-hidden="true"></span></div></div>
<div class="visual-caption visual-caption--top" aria-hidden="true" data-depth="1"><span class="caption-icon">✳</span><span><strong>{e(chips[0]["t"])}</strong><small>{e(chips[0]["b"])}</small></span></div>
<div class="visual-caption visual-caption--bottom" aria-hidden="true" data-depth="1.6"><span class="caption-orbit"><i></i><i></i><i></i></span><span><strong>{e(chips[1]["t"])}</strong><small>{e(chips[1]["b"])}</small></span></div>
<span class="visual-index" aria-hidden="true">01 <i></i> 04</span></div></div>
<div class="container hero-bottom"><span>{e(BRAND['tagline'])}</span><span class="scroll-cue">Scroll to explore <span aria-hidden="true">↓</span></span></div></section>"""
    platform = f'<section class="section" id="platform"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">{e(p["cardsEyebrow"])}</p><h2>{e(p["cardsHeading"])}</h2></div><div class="content-grid">{cards}</div></div></section>'
    teasers = f"""<section class="section tv-alt" id="try-it"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">Interactive</p><h2>Try it yourself.</h2><p>A simulated guest check-in and a scripted concierge preview. Everything runs in your browser.</p></div>
<div class="tv-teaser-grid"><div class="tv-widget reveal" data-widget="checkin" data-config="{e(json.dumps(DATA['widgets']['checkin']), quote=True)}"></div><div class="tv-widget reveal" data-widget="concierge" data-config="{e(json.dumps(DATA['widgets']['concierge'], ensure_ascii=False), quote=True)}"></div></div>
<p class="reveal" style="margin-top:28px"><a class="text-link" href="./roi-calculator.html">Estimate your savings with the ROI calculator <span aria-hidden="true">↗</span></a></p></div></section>"""
    values_sec = f'<section class="section section-values" id="about"><div class="container values-layout"><div class="values-art reveal" aria-hidden="true"><div class="values-art-orbit values-art-orbit--outer"></div><div class="values-art-orbit values-art-orbit--inner"></div><div class="values-center"><span class="brand-mark brand-mark--large"><span></span><span></span><span></span></span><span>TECHNOLOGY<br>WITH PURPOSE</span></div><span class="orbit-label orbit-label--one">People</span><span class="orbit-label orbit-label--two">Experience</span><span class="orbit-label orbit-label--three">Operations</span></div><div class="values-copy reveal reveal-delay"><p class="eyebrow">Why Technovyn</p><h2>Technology should feel <span>like good hospitality.</span></h2><p class="values-lede">Considered, useful and always in service of people.</p><div class="value-points">{values}</div></div></div></section>'
    main = f'<main id="main-content">{hero}{platform}{suite_section()}{journey_section()}{teasers}{reviews_section(REVIEWS.get("homeCount", 3))}{values_sec}{locations_section()}{demo_cta()}</main>'
    return head(BRAND["name"], p["description"], "index") + nav("index") + main + footer()


def opt(items):
    return "".join(f"<option>{e(i)}</option>" for i in items)


def contact_page():
    p = PAGES["contact"]
    fb = p["feedback"]
    d = []
    if CONTACT["email"]:
        d.append(f'<span>Email: <a href="mailto:{e(CONTACT["email"])}">{e(CONTACT["email"])}</a></span>')
    if CONTACT["phone"]:
        d.append(f'<span>Phone: <a href="{e(tel_href())}">{e(CONTACT.get("phoneDisplay") or CONTACT["phone"])}</a></span>')
    if CONTACT["whatsapp"]:
        d.append(f'<span>WhatsApp: <a href="{e(wa_href())}" target="_blank" rel="noopener noreferrer">{e(CONTACT.get("phoneDisplay") or CONTACT["whatsapp"])}</a></span>')
    if CONTACT["address"]:
        d.append(f'<span>{e(CONTACT["address"])}</span>')
    if CONTACT["workingHours"]:
        d.append(f'<span>Working hours: {e(CONTACT["workingHours"])}</span>')
    d.append("<span>Offices: " + " | ".join(f'<a href="{e(map_url(l))}" target="_blank" rel="noopener noreferrer">{e(l["label"])}</a>' for l in CONTACT["locations"]) + "</span>")
    d.append(f'<span>{e(CONTACT["supportNote"])}</span>')

    def fld(name, label, kind="text", auto="", req=True):
        return (f'<label><span class="field-label">{label} ' + ('<b class="field-required" aria-hidden="true">*</b>' if req else '<i class="field-optional">Optional</i>') +
                f'</span><input type="{kind}" name="{name}"{" required" if req else ""}{f" autocomplete=\"{auto}\"" if auto else ""}></label>')

    hp = '<div class="honeypot" aria-hidden="true"><label>Leave this field empty<input name="website" type="text" tabindex="-1" autocomplete="off"></label></div>'
    enquiry = f"""<form class="enquiry-form" name="contact" method="POST" action="./contact.html" data-netlify="true" netlify-honeypot="website" novalidate data-enquiry-form data-static-form>
<input type="hidden" name="form-name" value="contact">{hp}
<div class="form-grid">
{fld('full_name', 'Full name', 'text', 'name')}{fld('business_email', 'Business email', 'email', 'email')}{fld('company_name', 'Company', 'text', 'organization')}{fld('country', 'Country', 'text', 'country-name')}{fld('phone', 'Phone / WhatsApp', 'tel', 'tel')}
<label><span class="field-label">Product interest <b class="field-required" aria-hidden="true">*</b></span><select name="product_interest" required><option value="">Select a product</option>{opt(p['products'])}</select></label>
<label><span class="field-label">Enquiry type <b class="field-required" aria-hidden="true">*</b></span><select name="enquiry_type" required data-enquiry-type><option value="">Select enquiry type</option>{opt([t for t in p['enquiryTypes'] if t != 'Feedback'])}</select></label>
{fld('pms_name', 'Current PMS', 'text', '', False)}
<label class="form-span"><span class="field-label">Message <b class="field-required" aria-hidden="true">*</b></span><textarea name="message" rows="6" required></textarea></label>
</div>
<p class="form-error" role="alert" data-form-alert hidden></p>
<button class="button button-primary" type="submit" data-submit-button><span class="button-label" data-button-label>Send enquiry</span> <span class="button-icon" aria-hidden="true">↗</span></button>
</form>
<div class="form-success" role="status" data-form-success hidden><strong>Thank you. Your enquiry has been received.</strong> <span data-form-success-detail></span></div>"""
    rating = "".join(f'<input type="radio" id="rate{n}" name="rating" value="{n}"><label for="rate{n}" title="{n} star{"s" if n > 1 else ""}"><span class="sr-only">{n} star{"s" if n > 1 else ""}</span>★</label>' for n in range(5, 0, -1))
    feedback = f"""<form class="enquiry-form" name="feedback" method="POST" action="./contact.html" data-netlify="true" netlify-honeypot="website" novalidate data-enquiry-form data-static-form data-needs-rating>
<input type="hidden" name="form-name" value="feedback">{hp}
<div class="form-grid">
{fld('full_name', 'Your name', 'text', 'name')}{fld('business_email', 'Email', 'email', 'email')}{fld('company_name', 'Property or company', 'text', 'organization', False)}
<label><span class="field-label">Product you used <i class="field-optional">Optional</i></span><select name="product_interest"><option value="">Select a product</option>{opt(fb['products'])}</select></label>
<fieldset class="rating-wrap form-span" data-rating><legend class="field-label">Overall rating <b class="field-required" aria-hidden="true">*</b></legend><div class="rating">{rating}</div></fieldset>
<label class="form-span"><span class="field-label">Your feedback <b class="field-required" aria-hidden="true">*</b></span><textarea name="message" rows="6" required placeholder="What worked, what did not, and what should we improve next?"></textarea></label>
<label class="consent form-span"><input type="checkbox" name="publish_permission" value="yes"><span>You may publish my feedback in Reviews, with my name and property.</span></label>
</div>
<p class="form-error" role="alert" data-form-alert hidden></p>
<button class="button button-primary" type="submit" data-submit-button><span class="button-label" data-button-label>{e(fb['submitLabel'])}</span> <span class="button-icon" aria-hidden="true">↗</span></button>
</form>
<div class="form-success" role="status" data-form-success hidden><strong>Thank you. Your feedback has been received.</strong> <span data-form-success-detail></span></div>"""
    heroes = e(json.dumps({"enquiry": {"eyebrow": p["eyebrow"], "heading": p["heading"], "intro": p["intro"], "title": p["title"]},
                           "feedback": {"eyebrow": fb["eyebrow"], "heading": fb["heading"], "intro": fb["intro"], "title": "Share feedback"}}, ensure_ascii=False), quote=True)
    tabs = '<div class="mode-tabs" id="feedback" role="tablist" aria-label="Contact mode"><button type="button" role="tab" id="tab-enquiry" aria-selected="true" aria-controls="panel-enquiry" data-mode="enquiry">Enquiry</button><button type="button" role="tab" id="tab-feedback" aria-selected="false" aria-controls="panel-feedback" data-mode="feedback">Feedback</button></div>'
    main = f"""<main id="main-content" class="inner-page" data-contact data-heroes="{heroes}">{breadcrumbs('contact')}{page_hero(p)}
<section class="section contact-section"><div class="container contact-wrap"><div class="contact-intro"><p class="eyebrow" data-mode-eyebrow>Enquiry form</p><h2 data-mode-title data-title-enquiry="A clearer next step|starts here." data-title-feedback="Your words shape|what we build next.">A clearer next step <span>starts here.</span></h2><p>Fields marked * are required.</p><div class="tv-contact-details">{''.join(d)}</div></div>
<div>{tabs}<div role="tabpanel" id="panel-enquiry" aria-labelledby="tab-enquiry" data-panel="enquiry">{enquiry}</div><div role="tabpanel" id="panel-feedback" aria-labelledby="tab-feedback" data-panel="feedback" hidden>{feedback}</div></div></div></section>{locations_section()}</main>"""
    return head(p["title"], p["description"], "contact") + nav("contact") + main + footer() + CONTACT_JS


CONTACT_JS = """
<script>
document.addEventListener('DOMContentLoaded', function () {
    var root = document.querySelector('[data-contact]');
    if (!root) { return; }
    var heroes = JSON.parse(root.getAttribute('data-heroes'));
    var params = new URLSearchParams(location.search);
    var hero = root.querySelector('.page-hero');
    var tabs = root.querySelectorAll('[data-mode]');
    var panels = root.querySelectorAll('[data-panel]');
    var baseTitle = document.title.split(' | ').slice(1).join(' | ');
    function setMode(mode, push) {
        tabs.forEach(function (t) { t.setAttribute('aria-selected', String(t.dataset.mode === mode)); });
        panels.forEach(function (p) { p.hidden = p.dataset.panel !== mode; });
        var h = heroes[mode];
        hero.querySelector('.eyebrow').textContent = h.eyebrow;
        hero.querySelector('h1').textContent = h.heading;
        hero.querySelector('.page-hero-intro').textContent = h.intro;
        root.querySelector('[data-mode-eyebrow]').textContent = mode === 'feedback' ? 'Feedback form' : 'Enquiry form';
        document.title = h.title + (baseTitle ? ' | ' + baseTitle : '');
        var t = root.querySelector('[data-mode-title]'), parts = t.getAttribute('data-title-' + mode).split('|');
        t.textContent = parts[0] + ' ';
        var sp = document.createElement('span'); sp.textContent = parts[1]; t.appendChild(sp);
        root.classList.toggle('is-feedback', mode === 'feedback');
        if (push) { history.replaceState(null, '', mode === 'feedback' ? './contact.html?type=feedback#feedback' : './contact.html'); }
    }
    tabs.forEach(function (t) { t.addEventListener('click', function () { setMode(t.dataset.mode, true); }); });
    var type = (params.get('type') || '').toLowerCase();
    var wantsFeedback = type === 'feedback' || location.hash === '#feedback';
    setMode(wantsFeedback ? 'feedback' : 'enquiry', false);
    if (wantsFeedback) { root.querySelector('.contact-section').scrollIntoView({ block: 'start' }); }
    var select = root.querySelector('[data-enquiry-type]');
    if (type && select && !wantsFeedback) { Array.prototype.forEach.call(select.options, function (o) { if (o.value.toLowerCase() === type) { select.value = o.value; } }); }
    window.addEventListener('hashchange', function () { if (location.hash === '#feedback') { setMode('feedback', false); } });
    root.querySelectorAll('[data-static-form]').forEach(function (form) {
        /* Registered on DOMContentLoaded so it runs after the validation handler in site.js (deferred); only acts when the form is valid. */
        form.addEventListener('submit', function (event) {
            if (event.defaultPrevented) { return; }
            event.preventDefault();
            var ok = form.parentNode.querySelector('[data-form-success]');
            var done = function (detail) {
                form.hidden = true; ok.hidden = false;
                ok.querySelector('[data-form-success-detail]').textContent = detail;
                ok.scrollIntoView({ behavior: 'smooth', block: 'center' });
            };
            fetch(form.getAttribute('action') || './contact.html', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(new FormData(form)).toString() })
                .then(function (r) { if (!r.ok) { throw new Error('not ok'); } done('We will review it and follow up.'); })
                .catch(function () { done('Preview mode: the form validated, but nothing was delivered because this site is not on a host with form handling (e.g. Netlify).'); });
        });
    });
});
</script>
"""


def article_page(a):
    secs = "".join(f'<article class="standard-content-card reveal"><p class="standard-content-index">{i:02d}</p><h2>{e(s["t"])}</h2><p>{e(s["b"])}</p></article>' for i, s in enumerate(a["sections"], 1))
    crumbs = f'<nav class="breadcrumbs container" aria-label="Breadcrumb"><ol><li><a href="./index.html">Home</a></li><li><a href="./blog.html">Blogs</a></li><li><span aria-current="page">{e(a["title"])}</span></li></ol></nav>'
    others = "".join(f'<a href="./{x["slug"]}.html">{e(x["title"])}</a>' for x in PAGES["blog"]["articles"] if x["slug"] != a["slug"])
    more = f'<section class="section tv-alt"><div class="container"><div class="tv-section-head reveal"><p class="eyebrow">Keep reading</p><h2>More perspectives</h2></div><div class="blog-more">{others}<a href="./blog.html">All articles</a></div></div></section>'
    main = f'<main id="main-content" class="inner-page">{crumbs}{page_hero({"eyebrow": a["category"] + " · " + a["date"], "heading": a["title"], "intro": a["intro"]})}<section class="section standard-content"><div class="container standard-content-grid">{secs}</div></section>{more}{demo_cta()}</main>'
    return head(a["title"], a["description"], a["slug"]) + nav("blog") + main + footer()


def blog_page():
    p = PAGES["blog"]
    chips = '<button type="button" class="tv-chip is-active" data-filter="all">All</button>' + "".join(f'<button type="button" class="tv-chip" data-filter="{e(c)}">{e(c)}</button>' for c in p["categories"])
    cards = "".join(
        f'<article class="content-card reveal" data-category="{e(a["category"])}"><p class="content-card-eyebrow">{e(a["category"])}</p><h3>{e(a["title"])}</h3><p class="content-card-description">{e(a["description"])}</p><a href="./{a["slug"]}.html" class="card-link">Read article {ARROW}</a></article>'
        for a in p["articles"])
    filt = """<script>
(function(){var chips=document.querySelectorAll('[data-filter]');var cards=document.querySelectorAll('[data-category]');
chips.forEach(function(c){c.addEventListener('click',function(){chips.forEach(function(x){x.classList.toggle('is-active',x===c);});
cards.forEach(function(card){card.hidden=!(c.dataset.filter==='all'||card.dataset.category===c.dataset.filter);});});});})();
</script>"""
    main = f'<main id="main-content" class="inner-page">{breadcrumbs("blog")}{page_hero(p)}<section class="section inner-collection"><div class="container"><div class="tv-chips blog-filter" role="group" aria-label="Filter by category">{chips}</div><div class="content-grid">{cards}</div></div></section>{demo_cta()}</main>'
    return head(p["title"], p["description"], "blog") + nav("blog") + main + footer() + filt


def not_found():
    main = f'<main id="main-content" class="inner-page">{page_hero({"eyebrow": "404", "heading": "That page isn’t here.", "intro": "The link may be old or mistyped. Try the home page or the contact form."})}<section class="section"><div class="container"><a class="button button-primary" href="./index.html">Back to home {ARROW}</a></div></section></main>'
    return head("Page not found", "Page not found.") + nav("") + main + footer()


def write(name, html):
    (ROOT / name).write_text(html, encoding="utf-8")


def main():
    for slug in ORDER:
        if slug == "index":
            html = home_page()
        elif slug == "contact":
            html = contact_page()
        elif slug == "blog":
            html = blog_page()
        else:
            html = standard_page(slug)
        write("index.html" if slug == "index" else f"{slug}.html", html)
    for art in PAGES["blog"]["articles"]:
        write(f"{art['slug']}.html", article_page(art))
    write("404.html", not_found())
    write(".nojekyll", "")
    write("robots.txt", "User-agent: *\nAllow: /\n" + (f"Sitemap: {BRAND['siteUrl'].rstrip('/')}/sitemap.xml\n" if BRAND["siteUrl"] else ""))
    if BRAND["siteUrl"]:
        base = BRAND["siteUrl"].rstrip("/")
        urls = "".join(f"<url><loc>{base}/{'' if s == 'index' else s + '.html'}</loc></url>" for s in ORDER)
        urls += "".join(f"<url><loc>{base}/{a['slug']}.html</loc></url>" for a in PAGES["blog"]["articles"])
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    if "--laravel" in sys.argv:
        target = Path(sys.argv[sys.argv.index("--laravel") + 1])
        payload = json.dumps({**DATA, "mockups": {k: mockup(k) for k in BADGES}, "badges": BADGES}, ensure_ascii=False, indent=2)
        target.write_text("<?php\n\n/**\n * Generated by build.py from assets/js/site-data.json. Edit the JSON, then re-run:\n * python3 build.py --laravel config/platform.php\n */\n\nreturn json_decode(<<<'JSON'\n" + payload + "\nJSON, true, 512, JSON_THROW_ON_ERROR);\n", encoding="utf-8")
    print(f"Built {len(ORDER)} pages + {len(PAGES["blog"]["articles"])} articles + 404 in {ROOT}")


if __name__ == "__main__":
    main()
