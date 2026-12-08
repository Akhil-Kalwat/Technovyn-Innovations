#!/usr/bin/env python3
"""Optional: post the newest newsletter draft to your email tool through a webhook (Make, Zapier, n8n, Brevo/Mailchimp automation).
Set NEWSLETTER_WEBHOOK_URL (GitHub secret). The JSON body is {"subject", "html", "text", "month"}. Without the variable nothing is sent.
Run only in auto mode, or after you have reviewed the draft."""
import json, os, sys, urllib.request
from pathlib import Path

url = os.environ.get("NEWSLETTER_WEBHOOK_URL")
files = sorted((Path(__file__).parent / "drafts").glob("newsletter-*.json"))
if not url or not files:
    sys.exit("No NEWSLETTER_WEBHOOK_URL or no newsletter draft: nothing sent.")
f = files[-1]
body = json.loads(f.read_text(encoding="utf-8"))
if body.get("sent"):
    sys.exit(f"{f.name} was already sent.")
body["month"] = f.stem.removeprefix("newsletter-")
urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"}), timeout=30)
body["sent"] = True
f.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Sent {f.name}")
