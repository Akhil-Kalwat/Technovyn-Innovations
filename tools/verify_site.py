#!/usr/bin/env python3
"""Check every HTML page: relative links/images/scripts exist, and external social links are correct and safe."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "assets" / "js" / "site-data.json").read_text(encoding="utf-8"))
EXPECTED = {
    "instagram": "https://www.instagram.com/technovyn_innovations",
    "twitter": "https://x.com/OpenWeaverInc",
    "linkedin": "https://www.linkedin.com/company/technovyn-innovations/",
    "facebook": "https://www.facebook.com/OpenWeaver/",
}
errors = []


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.anchors, self.ids = [], [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.refs.append((tag, k, a[k], a))


for key, url in EXPECTED.items():
    if data["socials"].get(key) != url:
        errors.append(f"site-data.json socials.{key} = {data['socials'].get(key)} (expected {url})")

pages = sorted(ROOT.glob("*.html"))
expected_pages = {p["slug"] for p in data["pages"]}
for slug in expected_pages - {p.name for p in pages}:
    errors.append(f"missing page {slug}")

social_seen = {k: 0 for k in EXPECTED}
ids_by_page = {}
parsed = {}
for page in pages:
    p = P()
    p.feed(page.read_text(encoding="utf-8"))
    parsed[page.name] = p
    ids_by_page[page.name] = p.ids

for name, p in parsed.items():
    for tag, attr, val, a in p.refs:
        if val.startswith(("mailto:", "tel:", "javascript:")):
            continue
        u = urlparse(val)
        if u.scheme in ("http", "https"):
            for k, url in EXPECTED.items():
                if val == url:
                    social_seen[k] += 1
                    if a.get("target") != "_blank" or "noopener" not in a.get("rel", "") or "noreferrer" not in a.get("rel", ""):
                        errors.append(f"{name}: {k} link missing target=_blank/rel=noopener noreferrer")
            continue
        if not val.startswith("./") and not val.startswith("#"):
            errors.append(f"{name}: non-relative path {val}")
            continue
        if val.startswith("#"):
            continue
        target = ROOT / u.path[2:]
        if not target.exists():
            errors.append(f"{name}: broken {attr} {val}")
        elif u.fragment and target.suffix == ".html" and u.fragment not in ids_by_page.get(target.name, set()):
            errors.append(f"{name}: missing anchor #{u.fragment} in {u.path}")

for k, n in social_seen.items():
    if n < 2 * len(pages):  # header + footer on every page
        errors.append(f"social '{k}' found {n} times, expected {2 * len(pages)} (header + footer on {len(pages)} pages)")

for prod in data["products"]:
    if not (ROOT / prod["image"][2:]).exists():
        errors.append(f"product {prod['id']}: image {prod['image']} missing")

if errors:
    print("VERIFY FAILED:")
    print("\n".join(" - " + e for e in errors))
    sys.exit(1)
print(f"OK: {len(pages)} pages, {len(data['products'])} products, all relative links/images valid, social links correct in header + footer.")
