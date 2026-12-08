import json
import os
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "assets" / "js" / "site-data.json"

with open(DATA_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

brand = data["brand"]
socials = data["socials"]
products = data["products"]
reviews = data["reviews"]
pages = data["pages"]
posts = data.get("posts", [])
newsletters = data.get("newsletters", [])
features = data.get("features", [])

top_nav_slugs = ["index.html", "careers.html", "reviews.html", "services.html", "products.html", "blogs.html"]
nav_items = [p for p in pages if p["slug"] in top_nav_slugs]

def render_header(active_slug):
    links_html = []
    for item in nav_items:
        cls = ' class="active"' if item["slug"] == active_slug else ""
        links_html.append(f'<a href="./{item["slug"]}"{cls}>{item["nav"]}</a>')
    all_page_links = "".join(
        f'<a href="./{p["slug"]}">{p["nav"]}</a>' for p in pages
    )
    return f"""<header>
  <div class="container nav-wrap">
    <a class="brand-link" href="./index.html" aria-label="{brand['name']} Home">
      <img src="{brand['logo']}" alt="{brand['name']} Logo" height="42" />
    </a>
    <nav class="primary-nav" aria-label="Main Navigation">
      {"".join(links_html)}
    </nav>
    <div class="nav-actions">
      <button id="theme-toggle" type="button" class="btn btn-ghost">Dark Mode</button>
      <a href="./contact.html?type=demo" class="btn btn-primary">Book a Live Demo</a>
    </div>
  </div>
  <div class="container" style="padding: 6px 20px 10px; border-top: 1px solid var(--border); font-size: 0.78rem; display: flex; gap: 10px; flex-wrap: wrap; color: var(--muted);">
    <span>All Pages:</span>
    {all_page_links}
    <span style="margin-left: auto; display: flex; gap: 10px; flex-wrap: wrap;">
      <span>Follow:</span>
      <a href="{socials['instagram']}" target="_blank" rel="noopener noreferrer">Instagram</a>
      <a href="{socials['twitter']}" target="_blank" rel="noopener noreferrer">X</a>
      <a href="{socials['linkedin']}" target="_blank" rel="noopener noreferrer">LinkedIn</a>
      <a href="{socials['facebook']}" target="_blank" rel="noopener noreferrer">Facebook</a>
    </span>
  </div>
</header>"""

def render_footer():
    return f"""<footer>
  <div class="container footer-grid">
    <div>
      <img src="{brand['logo']}" alt="{brand['name']}" height="38" />
      <p style="color: var(--muted); font-size: 0.9rem; margin-top: 10px;">
        Smart digital hospitality software, contactless check-in, kiosks, and connected operations.
      </p>
      <div class="social-row">
        <a class="social-pill" href="{socials['linkedin']}" target="_blank" rel="noopener noreferrer">LinkedIn</a>
        <a class="social-pill" href="{socials['instagram']}" target="_blank" rel="noopener noreferrer">Instagram</a>
        <a class="social-pill" href="{socials['twitter']}" target="_blank" rel="noopener noreferrer">X (Twitter)</a>
        <a class="social-pill" href="{socials['facebook']}" target="_blank" rel="noopener noreferrer">Facebook</a>
      </div>
    </div>
    <div>
      <strong>Contact & Hours</strong>
      <ul class="footer-links">
        <li>Email: <a href="mailto:{brand['contactEmail']}">{brand['contactEmail']}</a></li>
        <li>Hours: {brand['hours']}</li>
        <li>Pune Office: <a href="{brand['puneMapUrl']}" target="_blank" rel="noopener noreferrer">Open Google Maps Pin</a></li>
      </ul>
    </div>
    <div>
      <strong>Explore</strong>
      <ul class="footer-links">
        <li><a href="./products.html">All Products</a></li>
        <li><a href="./reviews.html">Client Reviews</a></li>
        <li><a href="./contact.html?type=feedback#feedback">Share Feedback</a></li>
        <li><a href="./privacy-policy.html">Privacy Policy</a></li>
        <li><a href="./terms-of-service.html">Terms of Service</a></li>
      </ul>
    </div>
  </div>
  <div class="container legal-bar">
    <span>{brand['legalLine']}</span>
    <span><a href="{brand['puneMapUrl']}" target="_blank" rel="noopener noreferrer">Pune Location</a></span>
  </div>
</footer>
<div class="floating-actions" aria-label="Quick Actions">
  <a class="fab" href="./contact.html?type=demo">Call / Demo</a>
  <a class="fab" href="./contact.html?type=feedback#feedback">WhatsApp / Feedback</a>
</div>"""

def render_products_grid():
    cards = []
    for p in products:
        cards.append(f"""<article class="card">
      <img src="{p['image']}" alt="{p['name']} - {p['category']}" />
      <div class="card-body">
        <span class="badge">{p['category']}</span>
        <h3>{p['name']}</h3>
        <p>{p['summary']}</p>
      </div>
    </article>""")
    return f'<div class="grid">{"".join(cards)}</div>'

def render_features():
    if not features:
        return ""
    cards = []
    for ft in features:
        parent = f'<span class="badge">{escape(ft["product"])}</span>' if ft.get("product") else ""
        cards.append(f"""<article class="card">
      <div class="card-body">
        {parent}
        <h3>{escape(ft['title'])}</h3>
        <p>{escape(ft['summary'])}</p>
      </div>
    </article>""")
    return f"""<section class="section">
  <div class="section-header"><div><h2>Platform Features</h2><p>Capabilities available across the Technovyn suite.</p></div></div>
  <div class="grid">{"".join(cards)}</div>
</section>"""

def render_blog_extras():
    if not posts and not newsletters:
        return ""
    out = []
    if posts:
        cards = []
        for p in posts:
            paras = "".join(f"<p>{escape(t)}</p>" for t in p["body"])
            cards.append(f"""<article class="card blog-card" id="{escape(p['id'])}">
      <div class="card-body">
        <span class="badge">{escape(p['event'])} &middot; {escape(p['region'])}</span>
        <h3>{escape(p['title'])}</h3>
        <p class="blog-date">{escape(p['date'])}</p>
        <p><strong>{escape(p.get('summary', ''))}</strong></p>
        {paras}
      </div>
    </article>""")
        out.append(f"""<section class="section">
  <div class="section-header"><div><h2>Festival & Tourism Insights</h2><p>Seasonal guidance for hospitality teams across India, the UAE and Saudi Arabia.</p></div></div>
  <div class="grid blog-grid">{"".join(cards)}</div>
</section>""")
    if newsletters:
        items = []
        for n in newsletters:
            paras = "".join(f"<p>{escape(t)}</p>" for t in n["body"])
            items.append(f"""<article class="card blog-card">
      <div class="card-body">
        <span class="badge">{escape(n['event'])}</span>
        <h3>{escape(n['subject'])}</h3>
        <p class="blog-date">{escape(n['date'])}</p>
        {paras}
      </div>
    </article>""")
        out.append(f"""<section class="section">
  <div class="section-header"><div><h2>Newsletter Archive</h2><p>Past editions of the Technovyn hospitality newsletter.</p></div></div>
  <div class="grid blog-grid">{"".join(items)}</div>
</section>""")
    return "\n".join(out)

def render_reviews_grid():
    cards = []
    for r in reviews:
        cards.append(f"""<article class="card review-card">
      <p class="review-quote">"{r['quote']}"</p>
      <div class="review-author">— {r['author']}</div>
    </article>""")
    return f'<div class="grid">{"".join(cards)}</div>'

def render_contact_form():
    return """<div id="feedback" class="form-box">
  <h2 id="form-heading" style="margin-top: 0;">Send an Inquiry or Feedback</h2>
  <form id="contact-form">
    <div class="form-group">
      <label for="inquiry-type">Request Type</label>
      <select id="inquiry-type" name="type">
        <option value="general">General Inquiry</option>
        <option value="demo">Book a Live Demo</option>
        <option value="feedback">Share Feedback</option>
      </select>
    </div>
    <div class="form-group">
      <label for="name">Your Name</label>
      <input id="name" name="name" type="text" required placeholder="Enter your full name" />
    </div>
    <div class="form-group">
      <label for="email">Work Email</label>
      <input id="email" name="email" type="email" required placeholder="name@hotelgroup.com" />
    </div>
    <div class="form-group">
      <label for="message">Message / Feedback</label>
      <textarea id="message" name="message" rows="4" required placeholder="Tell us about your property or feedback..."></textarea>
    </div>
    <button type="submit" class="btn btn-primary">Submit</button>
    <p id="form-status" style="margin-top: 12px; font-weight: 600; color: var(--accent-strong);"></p>
  </form>
</div>"""

def render_body(page):
    slug = page["slug"]
    if slug == "index.html":
        hero = data["hero"]
        return f"""<section class="hero">
  <div>
    <span class="badge">{hero['badge']}</span>
    <h1>{hero['title']}</h1>
    <p>{hero['subtitle']}</p>
    <div style="display: flex; gap: 12px; flex-wrap: wrap;">
      <a href="{hero['primaryCta']['href']}" class="btn btn-primary">{hero['primaryCta']['label']}</a>
      <a href="{hero['secondaryCta']['href']}" class="btn btn-ghost">{hero['secondaryCta']['label']}</a>
    </div>
  </div>
  <div>
    <div id="hero-floating-visual" class="hero-visual-box" tabindex="0">
      <img src="{hero['floatingImage']['src']}" alt="{hero['floatingImage']['alt']}" />
      <p class="hero-touch-hint">Hover, move pointer, or tap to interact</p>
    </div>
  </div>
</section>
<section class="section">
  <div class="section-header">
    <div>
      <h2>Hospitality Products & Modules</h2>
      <p>Distinct visuals for each product across onboarding, kiosks, PMS, and access control.</p>
    </div>
    <a href="./products.html" class="btn btn-ghost">View All Products</a>
  </div>
  {render_products_grid()}
</section>
<section class="section">
  <div class="section-header">
    <div>
      <h2>What Hospitality Teams Say</h2>
      <p>Highlights from reviews and hospitality stories.</p>
    </div>
    <a href="./contact.html?type=feedback#feedback" class="btn btn-primary">Share Feedback</a>
  </div>
  {render_reviews_grid()}
</section>"""
    if slug == "products.html":
        return f"""<section class="section">
  <div class="section-header">
    <div>
      <h1>Hospitality Software & Hardware Products</h1>
      <p>Every product mapped with a dedicated visual and clear operational role.</p>
    </div>
  </div>
  {render_products_grid()}
</section>
{render_features()}"""
    if slug in ("reviews.html", "case-studies.html"):
        return f"""<section id="reviews" class="section">
  <div class="section-header">
    <div>
      <h1>{page['title'].split(' | ')[0]}</h1>
      <p>Feedback and operational outcomes from hoteliers and partners.</p>
    </div>
    <a href="./contact.html?type=feedback#feedback" class="btn btn-primary">Share Feedback</a>
  </div>
  {render_reviews_grid()}
</section>"""
    if slug == "contact.html":
        return f"""<section class="section">
  <div class="section-header">
    <div>
      <h1>Contact & Feedback</h1>
      <p>Connect with {brand['name']} or visit our Pune office (<a href="{brand['puneMapUrl']}" target="_blank" rel="noopener noreferrer" style="text-decoration: underline;">View Map</a>).</p>
    </div>
  </div>
  {render_contact_form()}
</section>"""
    generic = f"""<section class="section">
  <span class="badge">{page['section'].upper()}</span>
  <h1 style="margin: 10px 0 12px;">{page['title'].split(' | ')[0]}</h1>
  <p style="color: var(--muted); max-width: 760px;">
    {brand['name']} delivers cloud-enabled hospitality technology, streamlined check-in workflows, and automated operational tools built for modern properties.
  </p>
  <div style="margin-top: 24px;">
    <a href="./contact.html?type=demo" class="btn btn-primary">Book a Live Demo</a>
    <a href="./contact.html?type=feedback#feedback" class="btn btn-ghost" style="margin-left: 8px;">Share Feedback</a>
  </div>
</section>"""
    if slug == "blogs.html":
        return generic + render_blog_extras()
    return generic

for page in pages:
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{page['title']}</title>
  <link rel="stylesheet" href="./assets/css/theme.css" />
</head>
<body>
  {render_header(page['slug'])}
  <main class="container">
    {render_body(page)}
  </main>
  {render_footer()}
  <script src="./assets/js/app.js"></script>
</body>
</html>
"""
    with open(ROOT / page["slug"], "w", encoding="utf-8") as f:
        f.write(html)

print(f"Built {len(pages)} pages successfully.")
