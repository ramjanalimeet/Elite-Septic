# Elite Septic website copy

This repository contains a static copy of the public pages at [elitesepticservice.net](https://elitesepticservice.net/), including service and location pages, blog posts, images, styles, and scripts. The pages are saved at their original URL paths.

## Run locally

From the repository root:

```sh
python3 -m http.server 3001
```

Open `http://localhost:3001/`. No build or package installation is needed.

## How the pages are built

The public pages are generated from the original WordPress export kept in `source/`. The generator reads each page's content (headings, text, images, FAQs, SEO tags and JSON-LD) and renders it into a clean, framework-free design that uses only `assets/site.css` and `assets/site.js`.

```sh
python3 -m scripts.redesign.generate
```

Needs Python 3 with `beautifulsoup4` and `lxml`. Generated pages are committed, so deploys need no Python. Edit design or layout in `scripts/redesign/` (`site.py` for the header, footer and quote form; `generate.py` for page layouts), then run the generator again.

To pull fresh content from the live site into `source/`, run `python3 scripts/mirror_site.py`, then run the generator.

## Deploy to Cloudflare Workers

Commit and push the website and deployment files to the branch connected to Cloudflare first. Use the repository root as the root directory and these build settings:

| Setting | Value |
| --- | --- |
| Build command | `npm run build` |
| Deploy command | `npm run deploy` |
| Preview command | `npm run preview` |

Cloudflare installs the dependencies from `package-lock.json`. `wrangler.jsonc` sets the required compatibility date and serves the generated `dist/` directory. Wrangler also runs the build automatically, so direct `npx wrangler deploy` works. Remove the previous `--assets .` override: it would publish the repository root instead of the prepared website directory.

To check the deployment package locally without publishing:

```sh
npm ci
npm run deploy -- --dry-run
```

### Out-of-order deploy guard

Cloudflare can finish a queued build late, after a newer one. A plain `wrangler deploy` would then put older code live. `npm run deploy` runs `scripts/deploy.mjs` instead:

- Every production deploy is tagged with its commit time (`--tag commit-<unix time>`) and a short message.
- Before deploying, the script reads the live version's tag. If the live code came from a newer commit, it skips the deploy and logs why.
- If it can't read the live version (no tag yet, an API error, unexpected output), it deploys normally.
- `FORCE_DEPLOY=1 npm run deploy` skips the check, for example to roll back on purpose.

Recommended Cloudflare setting: Worker → Settings → Builds, untick **Builds for non-production branches**. Preview builds of feature branches otherwise share the build queue and can delay production builds.

## Contact form

The contact form appears inline on every page on desktop and tablet. On phones (under 768px) only Home and Contact keep the inline form; other pages hide it (`desk-only`) and show a simple "Get a Free Estimate" button (`mobile-only`). All Free Estimate and quote buttons (`data-quote`, optional `data-service`) open the same form in a popup; on `/contact/` they jump to the page form instead. Name, phone and service (a styled dropdown that becomes a bottom sheet on phones) are required; email and message are optional. Service pages preselect their service, and `/contact/?service=repair` (or `installation`, `inspection`, `replacement`, `emergency`, `maintenance`, `drain`, `sewer`, `camera`) preselects one too. All forms post to `/api/submissions` and store leads in the D1 inbox. Online booking was removed: `/bookings/` redirects to `/contact/` through `_redirects`, keeping any `?service=` value.

## Lead dashboard

`/leads/` is a responsive dashboard backed by protected APIs and Cloudflare D1. On desktop it has a sidebar; on phones, a bottom tab bar.

- **Leads:** cards with call/email buttons, a one-tap status menu (New, Called, Scheduled, Done, Spam), and notes.
- **All leads:** one simple list of every lead, newest first, with CSV export. Click a row to open it.
- **Summary, Settings:** pipeline counts, recent requests and account details.
- Search, filters and manual lead entry are available. Leads cannot be deleted: there is no delete button and the API has no delete route. Mark unwanted requests as Spam instead.

Public quote forms send requests to `/api/submissions`. The production inbox starts empty; local test data is not published.

Run the dashboard locally:

```sh
npm ci
npx wrangler d1 migrations apply elite-septic-leads --local
npm run dev
```

Set `DASHBOARD_PASSWORD` in an ignored `.dev.vars` file for local sign-in. The dashboard requires a username and password. The production username is configured as `DASHBOARD_USERNAME` in `wrangler.jsonc`; set it in `.dev.vars` to override it locally. The Worker falls back to `admin` only when no username is configured. For production, configure `DASHBOARD_PASSWORD` as a Cloudflare Worker secret and apply D1 migrations with `npx wrangler d1 migrations apply elite-septic-leads --remote` before deployment. Keep the password secret and never commit it. The D1 binding is declared in `wrangler.jsonc`.

Sessions use a random token in a secure, HttpOnly, SameSite cookie. API mutations require a matching origin; login and public form submissions are rate limited. Public requests are saved as new leads.
