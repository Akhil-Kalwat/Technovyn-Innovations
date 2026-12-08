# Product update prompt

## Easiest: let the automation do it
**GitHub:** Actions tab > `product-update` > Run workflow > type what changed (and optionally the page slugs). It opens a pull request, or publishes directly if `PUBLISH_MODE` is `auto`.

**Locally:** `export GEMINI_API_KEY=...` then
`python3 tools/apply_update.py --prompt "Kiosk now supports Arabic and Hindi screens" --pages kiosks --dry-run` (drop `--dry-run` to apply).

The model's instructions are in `prompts/product-update-system.md` (edit them there). `GEMINI_API_KEY` is read from the environment only.

Contact details, hours, social links, legal lines, brand, nav and reviews are protected and cannot be changed by an update.

## Manual: paste into any chat assistant
> You are updating the Technovyn Innovations website. Using the attached `site-data.json`, produce ONLY a JSON object `{"updates": [...]}`
> of operations for `tools/apply_update.py` (ops: `set`, `append`, `remove`, `update`; each has `path` in dot notation such as
> `pages.kiosks.points`). Rules: calm, factual, hospitality-first tone; do not invent customers, statistics, certifications, integrations
> or prices; never touch brand, contact, footer, nav or reviews; each point title under 6 words and each body under 30 words.
>
> What changed: [describe the update]
> Pages to touch: [kiosks, smart-locks, pms-sync, ai-concierge, ocr-verification, multi-property, ...]

Save the answer as `product-updates/<date>-<topic>.json` and run `python3 tools/apply_update.py product-updates/<file>.json`.
A backup is written to `assets/js/site-data.json.bak`.
