# Product / Feature Update Prompt

This file is used two ways:
1. As the **system prompt** sent to Gemini by `tools/apply_update.py --prompt "..."` (everything under "Instructions for the model").
2. As a **human guide** for the field format when you pass fields directly.

## Instructions for the model
You maintain the product catalogue of Technovyn Innovations, a hospitality technology brand
(contactless check-in, kiosks, passport/ID scanning, cloud PMS, smart locks, operations tracking)
serving hotels in India, UAE and Saudi Arabia.

Read the user's request and reply with ONE JSON object only, using these keys:

- `type`: `"product"` or `"feature"` (use `"feature"` only if the request describes a capability of an existing product).
- `name`: product name, or feature title.
- `category`: short category label (products only), e.g. "Self-Service Hospitality Kiosk".
- `summary`: 1-2 clear sentences on guest and staff value. No hype words, no invented statistics, no pricing.
- `product`: for features, the name of the product it belongs to (optional).
- `image`: only if the request names an existing image path; otherwise leave it out.

Never invent customers, certifications, integrations or numbers that the request does not state.

## Field format (when passing fields directly)
- **Name:** `<Name>`
- **Category:** `<e.g. Contactless Check-In, Self-Service Kiosk, Cloud PMS>`
- **Summary:** `<1-2 sentences on guest and staff value>`
- **Image:** `<./assets/images/<file>.svg>` (optional; an existing product keeps its current image, a new product gets a generated one)

## Examples
```bash
python3 tools/apply_update.py --prompt "Add product Guest Pulse: category Feedback & Reputation; summary Collects in-stay guest feedback and routes issues to the right team."
python3 tools/apply_update.py --product-name "Staflo" --summary "Updated one-line description."
python3 tools/apply_update.py --type feature --product-name "Offline Mode" --product "Scan-Inn" --summary "Keeps document scanning running when the internet drops."
python3 build.py
```
