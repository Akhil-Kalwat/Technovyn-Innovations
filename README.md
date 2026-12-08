# Technovyn Innovations: static site (20 pages + 3 articles)

Preview: open `index.html`, or drag this whole folder onto Netlify Drop (forms on `contact.html` are detected automatically).
Everything is driven by `assets/js/site-data.json`. After editing it run `python3 build.py` (no dependencies) to regenerate every page. All paths are relative (`./`).

## Where to paste things
| What | Where in `assets/js/site-data.json` |
|---|---|
| Official logo | `brand.logo` (SVG or PNG, square works best). Drop the file in `assets/images/`. Also replace `favicon.*` and `og-image.png` if the logo changes. |
| Exact office pins | `contact.locations[i]`: `placeUrl` (Google Maps Share > Copy link), or `lat` + `lng`, or `address`. Priority: placeUrl > lat/lng > address > "Technovyn Innovations, City" search. Optional `embedUrl` for a custom map embed. |
| Social links | `contact.social[]` (Instagram, Facebook, YouTube, X, LinkedIn). `build.py` accepts only https account URLs on the platform's own domain (Instagram and X must carry a real handle; twitter.com is rewritten to x.com). Empty, `#`, placeholder or wrong-domain values fall back to the platform home page and print a warning. Every link opens in a new tab with `rel="noopener noreferrer"`. |
| Product images | Every page/product has `image: {src, remote, fallback, alt}`; the home hero uses `pages.index.heroImage`; the 7-product suite is `suite.items[]`. `src` = local copy in `assets/images/site/`, `remote` = the image on the previous site, `fallback` = bundled illustration. Run `python3 tools/fetch_images.py` once on a normal internet connection to save the local copies. |
| Reviews | `reviews.items[]`: `{quote, name, role, tag, rating}`. `rating` is optional (the six carried over from the old site have none, so no stars are shown). Home shows `reviews.homeCount`, `case-studies.html#reviews` shows all. |
| Demo button | `contact.demoCta` (label, short label, link). |
| Default theme | `brand.defaultTheme`: `dark`, `light` or `system`. Visitor choice is saved in `localStorage` (`tv-theme`). |
| Domain / sitemap | `brand.siteUrl` (set to `https://technovyn.netlify.app`; enables canonical tags, absolute `og:image` and `sitemap.xml`). Change it if the domain changes. |

## Theme
`assets/css/theme.css` (loaded last) holds both themes as tokens at the top: Obsidian (dark) and Daylight (bright). Toggle sits in the header; an inline script in `<head>` applies the saved theme before paint (no flash).

## Contact, enquiry and feedback
`contact.html` has two Netlify forms: `contact` (Enquiry) and `feedback`. `?type=feedback` or `#feedback` opens Feedback mode; `?type=demo` etc. preselect the enquiry type. Reviews and Share Feedback buttons link to `./contact.html?type=feedback#feedback`.

## Images from the previous site
`python3 tools/fetch_images.py` downloads every image listed in `site-data.json` into `assets/images/site/` and rebuilds. Until you run it each `<img>` loads the live URL from technovyninnovations.com, and if that is unavailable the bundled illustration, so nothing shows as broken. Which old image maps to which page is set in `site-data.json`; change `remote`/`src` to remap.

## Hero motion
`assets/js/hero.js` + `assets/css/polish.css`: the hero image floats slowly; pointer hover tilts it in 3D, touch drags it, a click/tap sends a ripple and a small pop. Only the hero and its two chips move; cards just lift a few pixels on hover. All of it is off under `prefers-reduced-motion`.

## Automation (blogs, newsletters, product updates)
**One-time setup (about 15 minutes)**
1. Create a GitHub repo and push this folder. Netlify > Add new site > Import from Git > build command `python3 build.py`, publish directory `.`. Every push now redeploys.
2. GitHub repo > Settings > Secrets and variables > Actions: add secret `GEMINI_API_KEY` (key from Google AI Studio). Optional: variable `GEMINI_MODEL`, secret `ANTHROPIC_API_KEY` (alternative provider), secret `NEWSLETTER_WEBHOOK_URL`.
3. Settings > Actions > General > Workflow permissions: Read and write, and tick "Allow GitHub Actions to create pull requests".
4. Add variable `PUBLISH_MODE`: `draft` (review first, default) or `auto` (fully hands-off). Flip it any time.
5. Test: Actions > `monthly-content` > Run workflow. Then Actions > `product-update` > Run workflow with a sentence such as "Kiosk now supports Arabic and Hindi screens".

**What runs**
* `monthly-content` (25th of each month) reads `pipeline/calendar.json`, writes next month's festival/tourism blog drafts and a newsletter (`pipeline/drafts/newsletter-YYYY-MM.html/.txt/.json`). `draft` mode opens a pull request: merge it after setting `"status": "approved"` on the drafts you want. `auto` mode publishes, rebuilds and pushes to main, so Netlify deploys with no action from you.
* Events marked `confirm` (festival dates move yearly) get a visible "check official dates" section in auto mode, and AI text containing `%`, currency or malformed output is rejected in favour of the template draft. Still skim the live blog now and then.
* Newsletters are only emailed if you set `NEWSLETTER_WEBHOOK_URL` (Make, Zapier, n8n or a Brevo/Mailchimp automation that receives `{subject, html, text}`) and run in auto mode. Otherwise the file is ready to paste into your email tool.
* `product-update` workflow, or locally `python3 tools/apply_update.py --prompt "..." [--pages kiosks] [--dry-run]`. See `prompts/product-update-prompt.md`. Contact, legal, brand, nav and reviews are protected.

Local run without GitHub: `export GEMINI_API_KEY=...; python3 pipeline/generate_drafts.py --month 2027-01; python3 publish_drafts.py --mode auto`.

**AI prompts and key handling**
* All instructions to the model live in `prompts/`: `blog-system.md` (voice, product list, accuracy rules), `blog-user.md` (per-event article brief), `newsletter-intro-user.md`, and `product-update-system.md` (website edits). Edit the wording there; `{placeholders}` are filled by `tools/llm.py` (`load_prompt`). `prompts/product-update-prompt.md` is the human guide.
* `tools/gemini_client.py` talks to Gemini. `GEMINI_API_KEY` is read only from the environment (GitHub secret in CI, `export` locally); it is never written to a file, URL or log. `tools/llm.py` picks the provider and can fall back to `ANTHROPIC_API_KEY`.
* AI output is rejected, and the template draft used instead, if it has digits, dates, percentages, currency, links, markup, hype or guarantee wording, or the wrong length. Festival dates still need a human check.

## Checks
`python3 tools/check_layout.py` prints `Layout OK` when: the flat root layout is intact, every page exists, every local link / image / CSS url / anchor resolves, X and Instagram links are valid and safe, prompts and scripts exist, and no API key is hardcoded. The workflows run it before anything is committed.

## Repository layout (everything directly in the repo root, no wrapper folder)
`index.html` + the other generated pages, `build.py`, `publish_drafts.py` (launcher for `pipeline/publish_drafts.py`), `netlify.toml`, `assets/`, `pipeline/`, `tools/`, `prompts/`, `product-updates/`, `.github/workflows/`.

`python3 build.py --laravel config/platform.php` still exports the same data for the Laravel app.
