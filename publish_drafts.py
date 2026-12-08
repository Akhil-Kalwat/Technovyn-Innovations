#!/usr/bin/env python3
"""Publish drafts from pipeline/drafts/ into the site, then rebuild with build.py.

For each Gemini-generated draft:
  - the blog post is added to assets/js/site-data.json -> "posts"  (shown on blogs.html)
  - the newsletter is added to "newsletters" and saved as pipeline/published/newsletters/<id>.md (ready to paste into your mailer)
  - the draft moves from pipeline/drafts/ to pipeline/published/
Template (non-AI) drafts are skipped unless you pass --include-template.
Always finishes by running `python3 build.py`.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "assets" / "js" / "site-data.json"
DRAFTS_DIR = ROOT / "pipeline" / "drafts"
PUBLISHED_DIR = ROOT / "pipeline" / "published"
NEWSLETTER_DIR = PUBLISHED_DIR / "newsletters"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-template", action="store_true", help="Also publish offline template drafts")
    args = ap.parse_args()

    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    NEWSLETTER_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    posts = data.setdefault("posts", [])
    newsletters = data.setdefault("newsletters", [])
    known = {p["id"] for p in posts}
    published = 0

    for path in sorted(DRAFTS_DIR.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        if d.get("source") != "gemini" and not args.include_template:
            print(f"Skipped {path.name}: template draft (set GEMINI_API_KEY or use --include-template).")
            continue
        if d["id"] not in known:
            posts.append({k: d[k] for k in ("id", "title", "summary", "event", "region", "date", "body")})
            newsletters.append({"id": d["id"], "event": d["event"], "date": d["date"], **d["newsletter"]})
            known.add(d["id"])
            nl = d["newsletter"]
            (NEWSLETTER_DIR / f"{d['id']}.md").write_text(
                f"Subject: {nl['subject']}\nPreview: {nl.get('preview', '')}\n\n" + "\n\n".join(nl["body"]) + "\n",
                encoding="utf-8")
            published += 1
            print(f"Published: {d['id']}")
        path.replace(PUBLISHED_DIR / path.name)

    posts.sort(key=lambda p: p["date"], reverse=True)
    newsletters.sort(key=lambda n: n["date"], reverse=True)
    out = json.dumps(data, indent=2)
    json.loads(out)
    tmp = DATA_FILE.with_suffix(".json.tmp")
    tmp.write_text(out, encoding="utf-8")
    tmp.replace(DATA_FILE)
    print(f"{published} new post(s) published. Rebuilding site...")
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
