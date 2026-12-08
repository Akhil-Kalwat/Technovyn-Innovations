#!/usr/bin/env python3
"""Add or update a product / feature entry in assets/js/site-data.json.

Three ways to use it:
  1. --prompt "Add product X: category ...; summary ..."   (Gemini if GEMINI_API_KEY is set, otherwise a built-in parser)
  2. --product-name / --category / --summary / --image flags
  3. both (flags override anything extracted from the prompt)

Safe by design: an existing entry is MERGED (only the fields you give change), an existing image
is never replaced unless you pass --image, existing image files are never overwritten, and the
JSON is validated before it is written.  Use --dry-run to preview.  Run `python3 build.py` afterwards.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
DATA_FILE = ROOT / "assets" / "js" / "site-data.json"
IMAGES_DIR = ROOT / "assets" / "images"
PROMPT_FILE = ROOT / "prompts" / "product-update-prompt.md"

LABELS = {
    "type": "type", "name": "name", "product name": "name", "product": "name", "feature": "name",
    "title": "name", "category": "category", "summary": "summary", "description": "summary",
    "image": "image", "id": "id", "belongs to": "parent", "for product": "parent",
}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_prompt_offline(prompt):
    """Parse 'Add product X: category A; summary B' / 'Name: X' style prompts without an LLM."""
    text = prompt.strip()
    fields = {}
    m = re.match(r"(?is)^\s*(?:please\s+)?(?:add|create|update|edit)\s+(?:a\s+|the\s+|new\s+)*(product|feature)\s+(.+)$", text)
    if m:
        fields["type"] = m.group(1).lower()
        text = m.group(2)
    # split on ; | or newlines, then look for "label: value" / "label = value" chunks
    parts = [p.strip() for p in re.split(r"[;|\n]+", text) if p.strip()]
    for i, part in enumerate(parts):
        lm = re.match(r"(?is)^[-*\s]*\**([a-z ]+?)\**\s*[:=]\s*(.+)$", part)
        if lm and lm.group(1).strip().lower() in LABELS:
            label = lm.group(1).strip().lower()
            target = LABELS[label]
            # in a feature request, "product: X" names the parent product, not the feature
            if label in ("product", "product name") and fields.get("type") == "feature" and "name" in fields:
                target = "parent"
            fields[target] = lm.group(2).strip().strip("*").strip()
        elif i == 0 and "name" not in fields:
            # first chunk like "Guest Pulse: category X"  or just "Guest Pulse"
            name_part = re.split(r"\s*[:\-–]\s+", part, maxsplit=1)
            fields["name"] = name_part[0].strip().strip("\"'")
            if len(name_part) > 1:
                rest = name_part[1]
                cm = re.match(r"(?is)^(category|summary|description)\s*(?:is|:|=)?\s*(.+)$", rest)
                if cm:
                    fields[LABELS[cm.group(1).lower()]] = cm.group(2).strip()
                elif "summary" not in fields:
                    fields["summary"] = rest.strip()
    # "category X" chunks without a colon (e.g. "Add product Guest Pulse: category Feedback")
    for key in ("category", "summary"):
        if key not in fields:
            km = re.search(rf"(?is)\b{key}\s+(?:is\s+)?(.+?)(?:;|\||$)", text)
            if km:
                fields[key] = km.group(1).strip()
    return fields


def parse_prompt_llm(prompt):
    import gemini_client
    system = PROMPT_FILE.read_text(encoding="utf-8") if PROMPT_FILE.exists() else None
    data = gemini_client.generate_json(prompt, system=system)
    if isinstance(data, list):
        data = data[0] if data else {}
    return {k: v for k, v in data.items() if isinstance(v, str) and v.strip()}


def make_product_svg(name, category, seed):
    """Generate a unique product visual in the same style as the existing ones."""
    h = int(hashlib.sha256(seed.encode()).hexdigest()[:6], 16) % 360
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" width="640" height="420">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="hsl({h},55%,26%)"/>
      <stop offset="100%" stop-color="hsl({h},45%,10%)"/>
    </linearGradient>
  </defs>
  <rect width="640" height="420" rx="28" fill="url(#g)"/>
  <circle cx="515" cy="95" r="78" fill="hsl({h},85%,65%)" opacity="0.22"/>
  <rect x="46" y="46" width="548" height="328" rx="20" fill="rgba(255,255,255,0.10)" stroke="rgba(255,255,255,0.25)"/>
  <rect x="78" y="84" width="170" height="252" rx="16" fill="#111827" opacity="0.85"/>
  <rect x="96" y="106" width="134" height="156" rx="10" fill="hsl({h},85%,62%)" opacity="0.9"/>
  <circle cx="163" cy="296" r="14" fill="#ffffff" opacity="0.85"/>
  <text x="282" y="150" fill="#ffffff" font-family="Arial, sans-serif" font-size="30" font-weight="bold">{esc(name[:22])}</text>
  <text x="282" y="192" fill="#e5e7eb" font-family="Arial, sans-serif" font-size="16">{esc(category[:34])}</text>
  <rect x="282" y="226" width="240" height="12" rx="6" fill="#ffffff" opacity="0.25"/>
  <rect x="282" y="252" width="185" height="12" rx="6" fill="#ffffff" opacity="0.18"/>
  <rect x="282" y="290" width="142" height="38" rx="19" fill="hsl({h},85%,62%)"/>
  <text x="353" y="314" text-anchor="middle" fill="#111827" font-family="Arial, sans-serif" font-size="13" font-weight="bold">TECHNOVYN SUITE</text>
</svg>
"""


def find_index(items, item_id, name, key_name):
    for i, it in enumerate(items):
        if it.get("id") == item_id or it.get(key_name, "").strip().lower() == name.strip().lower():
            return i
    return None


def main():
    ap = argparse.ArgumentParser(description="Add or update a product/feature in site-data.json")
    ap.add_argument("--prompt", help="Free-text update request (see prompts/product-update-prompt.md)")
    ap.add_argument("--type", choices=["product", "feature"], help="Entry type (default: product)")
    ap.add_argument("--product-name", help="Product name (or feature title)")
    ap.add_argument("--id", help="Explicit id (default: slug of the name)")
    ap.add_argument("--category", help="Product category")
    ap.add_argument("--summary", help="Short description")
    ap.add_argument("--image", help="Relative image path, e.g. ./assets/images/product-x.svg")
    ap.add_argument("--product", help="For features: the product it belongs to")
    ap.add_argument("--offline", action="store_true", help="Never call Gemini, use the built-in parser")
    ap.add_argument("--dry-run", action="store_true", help="Show the result without writing anything")
    args = ap.parse_args()

    fields = {}
    if args.prompt:
        import gemini_client
        if gemini_client.has_key() and not args.offline:
            try:
                fields = parse_prompt_llm(args.prompt)
                print("Parsed prompt with Gemini.")
            except Exception as exc:  # fall back rather than fail
                print(f"Gemini unavailable ({exc}); using built-in parser.")
        if not fields:
            fields = parse_prompt_offline(args.prompt)
    for key, val in (("type", args.type), ("name", args.product_name), ("id", args.id), ("category", args.category),
                     ("summary", args.summary), ("image", args.image), ("parent", args.product)):
        if val:
            fields[key] = val
    if "product" in fields and "parent" not in fields and fields.get("type") == "feature":
        fields["parent"] = fields.pop("product")

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if not fields.get("name"):
        print(f"Nothing to apply. Currently {len(data['products'])} products and {len(data.get('features', []))} features.")
        print('Example: python3 tools/apply_update.py --prompt "Add product Guest Pulse: category Feedback; summary Collects in-stay feedback."')
        return 0

    kind = (fields.get("type") or "product").lower()
    name = fields["name"].strip()
    item_id = slugify(fields.get("id") or name)
    if not item_id:
        print("Could not derive an id from the name.", file=sys.stderr)
        return 1

    if kind == "feature":
        items = data.setdefault("features", [])
        idx = find_index(items, item_id, name, "title")
        old = items[idx] if idx is not None else {}
        new = dict(old)
        new.update({"id": old.get("id", item_id), "title": name})
        if fields.get("summary"):
            new["summary"] = fields["summary"]
        if fields.get("parent"):
            new["product"] = fields["parent"]
        if not new.get("summary"):
            print("A new feature needs a summary (--summary or in the prompt).", file=sys.stderr)
            return 1
    else:
        items = data["products"]
        idx = find_index(items, item_id, name, "name")
        old = items[idx] if idx is not None else {}
        new = dict(old)
        new["id"] = old.get("id", item_id)
        new["name"] = name if idx is None else old.get("name", name)
        if idx is not None and name != old.get("name") and name.lower() == old.get("name", "").lower():
            new["name"] = name
        if fields.get("category"):
            new["category"] = fields["category"]
        if fields.get("summary"):
            new["summary"] = fields["summary"]
        if idx is None:
            new.setdefault("category", "Hospitality Module")
            new.setdefault("summary", "Streamlined hospitality capability.")
        # image handling: never touch an existing image unless explicitly asked
        requested = fields.get("image")
        if requested:
            if not requested.startswith("./"):
                requested = "./" + requested.lstrip("/")
            if (ROOT / requested[2:]).exists():
                new["image"] = requested
            else:
                print(f"Image {requested} not found; keeping current/generated image instead.")
        if not new.get("image"):
            rel = f"./assets/images/product-{new['id']}.svg"
            target = ROOT / rel[2:]
            if not target.exists() and not args.dry_run:
                target.write_text(make_product_svg(new["name"], new["category"], new["id"]), encoding="utf-8")
                print(f"Generated new product visual: {rel}")
            new["image"] = rel

    if idx is None:
        items.append(new)
        action = "Added"
    else:
        items[idx] = new
        action = "Updated"
    print(f"{action} {kind}: {json.dumps(new, ensure_ascii=False)}")

    out = json.dumps(data, indent=2)
    json.loads(out)  # validate
    if args.dry_run:
        print("Dry run - nothing written.")
        return 0
    tmp = DATA_FILE.with_suffix(".json.tmp")
    tmp.write_text(out, encoding="utf-8")
    tmp.replace(DATA_FILE)
    print(f"Saved {DATA_FILE.relative_to(ROOT)}. Now run: python3 build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
