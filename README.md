# Daily PC Game Deals

An automated, $0 website that publishes the best PC game deals every day.

- **Data:** [CheapShark API](https://www.cheapshark.com/api/) — free, no key, no signup.
- **Build:** `build.py` (Python standard library only — no dependencies to install).
- **Hosting + daily cron:** GitHub Actions → GitHub Pages — free, runs even when
  your own computer is off.
- **Money:** Google AdSense (display ads) + game-store affiliate links.

Once it's set up, you do nothing day to day. The Action rebuilds and republishes
the site automatically every morning.

---

## One-time setup (about 15 minutes)

These are the only manual steps — they're account sign-ups nobody can do for you.
After this, it's hands-off.

### 1. Create a free GitHub account
Go to <https://github.com> and sign up (free).

### 2. Put this project on GitHub
Easiest path: on GitHub click **New repository**, name it (e.g. `game-deals`),
make it **Public** (public repos get unlimited free Actions minutes), then use the
**"uploading an existing file"** link and drag in every file from this folder.

> Or, if you're comfortable with git, from this folder run:
> ```
> git init && git add -A && git commit -m "initial site"
> git branch -M main
> git remote add origin https://github.com/<your-username>/game-deals.git
> git push -u origin main
> ```

### 3. Turn on GitHub Pages
In the repo: **Settings → Pages → Build and deployment → Source: GitHub Actions.**

### 4. Run it once
Go to the **Actions** tab → select **"Build & deploy game deals site"** → **Run
workflow.** After ~1 minute your site is live at:
`https://<your-username>.github.io/<repo-name>/`

### 5. (Optional) Tell the site its own address
For best SEO, set the real URL: **Settings → Secrets and variables → Actions →
Variables → New variable**, name `SITE_URL`, value your Pages URL (no trailing
slash). Re-run the workflow.

That's the whole setup. From here it updates itself daily.

---

## Turning it into money (do these once there's traffic)

The site is built to monetize — these just flip it on:

1. **Google AdSense** (display ads). Apply at <https://adsense.google.com> *after*
   the site has been live a couple of weeks with real visitors (they require
   content + some traffic to approve). Once approved, add a repo Variable
   `ADSENSE_CLIENT` = your `ca-pub-...` id and re-run. Ads start showing.
2. **Affiliate links.** The deal buttons already point through CheapShark's
   redirect. Join store affiliate programs (Humble Partner, Fanatical/GreenManGaming
   via affiliate networks, etc.) and swap the redirect for your affiliate link in
   `deal_url()` inside `build.py`.

### Honest expectations
Expect roughly **$0 for the first 1–3 months** while Google discovers and starts
ranking the pages, then a slow climb. Income scales with traffic. This is a real,
repeatable skill — not a get-rich-quick scheme. Submit the site to
[Google Search Console](https://search.google.com/search-console) early to speed
up indexing.

---

## Run / preview locally
```
python3 build.py
# then open public/index.html in a browser
```

## Customize
- Edit the `PAGES` list in `build.py` to add/change which deal views get pages.
- Change the daily run time via the `cron:` line in `.github/workflows/build.yml`.

Game pricing data provided by [CheapShark](https://www.cheapshark.com). This
project is not affiliated with any game store.
