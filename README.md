# Technovyn Innovations - Static Site & Automation Bundle

A 20-page static site (relative `./` paths, no framework). All content lives in `assets/js/site-data.json`; `build.py` turns it into the HTML pages.

```bash
python3 build.py              # regenerate all 20 HTML pages
python3 tools/verify_site.py  # check links, images and social links
```

## Social links
Instagram, X, LinkedIn and Facebook are defined once under `socials` in `assets/js/site-data.json` and appear in the header and footer of every page, each with `target="_blank" rel="noopener noreferrer"`:

| Network | URL |
|---|---|
| Instagram | https://www.instagram.com/technovyn_innovations |
| X (Twitter) | https://x.com/OpenWeaverInc |
| LinkedIn | https://www.linkedin.com/company/technovyn-innovations/ |
| Facebook | https://www.facebook.com/OpenWeaver/ |

To change one, edit it in `site-data.json` and run `python3 build.py`.

## Prompt-driven product / feature updates
`tools/apply_update.py` adds or updates entries in `site-data.json`. Existing entries are **merged** (only the fields you give change), an existing product image is never replaced unless you pass `--image`, and existing image files are never overwritten. A brand-new product automatically gets its own generated visual (`assets/images/product-<id>.svg`).

**Example - run a prompt update, then rebuild**
```bash
python3 tools/apply_update.py --prompt "Add product Guest Pulse: category Feedback & Reputation; summary Collects in-stay guest feedback and routes issues to the right team."
python3 build.py
```

**Other ways**
```bash
# Edit one field of an existing product (image stays as-is)
python3 tools/apply_update.py --product-name "Staflo" --summary "New one-line description."

# Add a feature (shown in a "Platform Features" section on products.html)
python3 tools/apply_update.py --type feature --product-name "Offline Mode" --product "Scan-Inn" --summary "Keeps scanning running when the internet drops."

# Preview without writing
python3 tools/apply_update.py --dry-run --prompt "..."
```
With `GEMINI_API_KEY` set in your shell (`export GEMINI_API_KEY=...`), free-form prompts are interpreted by Gemini using `prompts/product-update-prompt.md`. Without a key (or with `--offline`) a built-in parser reads prompts written as `Add product <Name>: category <...>; summary <...>` or `Name: ...; Category: ...; Summary: ...`.

## Festival / tourism blog & newsletter automation
| File | Role |
|---|---|
| `pipeline/calendar.json` | Festival & tourism calendar (India, UAE, Saudi). Drafts are written `lead_months` (default 1) ahead. Lunar-calendar events use `months_by_year` - **review/extend yearly**. |
| `pipeline/generate_drafts.py` | Calls Gemini (`GEMINI_API_KEY`) and writes a blog post + newsletter draft to `pipeline/drafts/`. |
| `publish_drafts.py` | Adds Gemini drafts to `site-data.json` (`posts`, `newsletters`), saves each newsletter as `pipeline/published/newsletters/<id>.md`, then runs `python3 build.py`. Posts appear on `blogs.html`. |
| `.github/workflows/ai-pipeline.yml` | Runs the above on the 1st of every month (09:00 IST) and on demand (**Actions > Run workflow**, optional month/force), verifies the site, and commits the result. |

Notes
- If `GEMINI_API_KEY` is missing or the API call fails, only a *template* draft is written and it is **not** auto-published (`--include-template` overrides this).
- Newsletters are generated and archived on the site, but **not emailed**. Paste the `.md` from `pipeline/published/newsletters/` into your mailing tool.
- Run manually: `export GEMINI_API_KEY=...; python3 pipeline/generate_drafts.py --month 10; python3 publish_drafts.py`
- Review generated posts on the site after publishing; remove any entry from `posts` in `site-data.json` and rebuild if needed.

## One-time manual setup
1. **Push to GitHub** - create a new repository, then from this folder:
   ```bash
   git init && git add -A && git commit -m "Technovyn site"
   git branch -M main
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
2. **Add the Gemini key** - repo **Settings > Secrets and variables > Actions > New repository secret**, name `GEMINI_API_KEY`, value = your key from Google AI Studio.
3. **Allow the workflow to push** - repo **Settings > Actions > General > Workflow permissions > Read and write permissions** (the workflow already requests `contents: write`).
4. **Connect GitHub to Netlify** - Netlify **Add new site > Import an existing project > GitHub**, pick the repo, branch `main`, **Build command: (leave empty)**, **Publish directory: `.`**, then Deploy. Every push (including the bot's monthly commit) now auto-deploys.
5. **Test it** - GitHub **Actions > Festival & Tourism Content Pipeline > Run workflow**. Check the new commit and the live Blogs page.

The HTML files are committed, so Netlify needs no build step. To use Netlify Drop instead, drag the folder (not the ZIP) onto https://app.netlify.com/drop - automation then needs the GitHub route above.
