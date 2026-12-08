#!/usr/bin/env python3
"""Publish blog drafts into assets/js/site-data.json and rebuild.

    python3 pipeline/publish_drafts.py                # mode from PUBLISH_MODE env var, else site-data.json automation.publishMode
    python3 pipeline/publish_drafts.py --mode auto    # publish every new draft now
    python3 pipeline/publish_drafts.py --mode draft   # publish only drafts you set to "status": "approved"
    python3 pipeline/publish_drafts.py --no-build

draft mode: nothing goes live until you edit a draft and set "status": "approved" (merge the PR).
auto mode:  every draft with status "draft" or "approved" is published. Drafts flagged "confirm" (festival dates move every year) get a
            visible 'check official dates' note appended, so auto mode never states unverified dates as fact.
"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "assets/js/site-data.json"
data = json.loads(DATA.read_text(encoding="utf-8"))
arg = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else None
mode = (arg or os.environ.get("PUBLISH_MODE") or ("auto" if os.environ.get("AUTO_PUBLISH") == "true" else None)
        or data.get("automation", {}).get("publishMode", "draft")).lower()
if "--approve-all" in sys.argv:  # backwards compatible alias
    mode = "auto"
if mode not in ("draft", "auto"):
    sys.exit(f"Unknown mode {mode!r}; use draft or auto.")
blog = data["pages"]["blog"]
done = 0
for f in sorted((ROOT / "pipeline/drafts").glob("blog-*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if mode == "auto" and d.get("status") == "draft":
        d["status"] = "approved"
    if d.get("status") != "approved" or any(a["slug"] == d["slug"] for a in blog["articles"]):
        continue
    secs = list(d["sections"])
    if d.get("confirm"):
        secs.append({"t": "Check the official dates", "b": "Festival and event dates change every year. Confirm dates, venues and timings with the official organiser before planning staffing or guest communication."})
    art = {k: d[k] for k in ("slug", "title", "category", "date", "intro", "description")}
    art["sections"] = secs
    blog["articles"].insert(0, art)
    if art["category"] not in blog["categories"]:
        blog["categories"].append(art["category"])
    d["status"] = "published"
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    done += 1
if done:
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    if "--no-build" not in sys.argv:
        subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)
print(f"[{mode} mode] Published {done} article(s).")
