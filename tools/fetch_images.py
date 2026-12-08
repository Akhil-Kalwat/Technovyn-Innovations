#!/usr/bin/env python3
"""Download the product and hospitality images from the previous Technovyn site into assets/images/site/ and rebuild.

    python3 tools/fetch_images.py          # run on your own computer or in GitHub Actions (needs normal internet access)

Every image entry in site-data.json has {src: local path, remote: URL on the old site, fallback: bundled illustration}. build.py uses the local copy
once it exists; until then the page loads the live URL, and if that fails too, the illustration. So nothing ever shows as a broken image."""
import json, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
data = json.loads((ROOT / "assets/js/site-data.json").read_text(encoding="utf-8"))
found = {}


def collect(node):
    if isinstance(node, dict):
        if node.get("remote") and node.get("src"):
            found[node["src"]] = node["remote"]
        for v in node.values():
            collect(v)
    elif isinstance(node, list):
        for v in node:
            collect(v)


collect(data)
ok = bad = 0
for local, remote in sorted(found.items()):
    dest = ROOT / local.lstrip("./")
    if dest.exists() and dest.stat().st_size > 1000:
        continue
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(remote, headers={"User-Agent": "Mozilla/5.0 (Technovyn site build)"})
        blob = urllib.request.urlopen(req, timeout=40).read()
        if len(blob) < 1000:
            raise ValueError("response too small")
        dest.write_bytes(blob)
        ok += 1
        print("saved", local)
    except Exception as ex:
        bad += 1
        print("FAILED", remote, "->", ex)
print(f"{ok} downloaded, {bad} failed, {len(found)} total. Failed images keep using the live URL / illustration.")
if ok:
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)
