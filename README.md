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

### New lead email notifications

New website submissions and manually added leads send a branded notification to `LEAD_EMAIL_TO` (`raakashofficial@gmail.com`) from `LEAD_EMAIL_FROM` (`leads@elitesepticservice.net`). The `LEAD_EMAIL` binding is restricted to that verified recipient. Email Routing must be enabled for the sender domain, and the destination must be verified in Cloudflare.

The message contains the customer contact details, requested service, message, East Texas receipt time, call and email actions side by side, and a full-width dashboard action below them. Email Now opens the default email app with the customer address, a service-specific subject, and a personalized reply draft using their first name. The draft requests the service address and a convenient callback time, includes the business phone and signature, and remains editable before sending. The action is disabled when the customer did not provide an email address. When a customer provides an email address, Reply-To points to the customer. Both HTML and plain-text bodies are included; customer content is escaped in HTML. The compact HTML layout uses a text brand header without a logo or image attachment. Each lead has a unique subject containing its lead number, customer name and service, plus a unique delivery reference; messages are not sent with reply/thread headers. Long messages show a 320-character preview linking to the dashboard; the plain-text alternative retains the full message.

Apply D1 migrations before deploying this feature:

```sh
npx wrangler d1 migrations apply elite-septic-leads --remote
npm test
npm run deploy
```

The lead and its notification job are stored in one D1 transaction. Sending happens in the background so mail delivery does not delay the form response. A five-minute cron retries delivery failures with backoff up to six hours; a processing lease prevents simultaneous request/cron sends. Successfully sent jobs are not sent again in normal processing. Delivery is at least once: a process interruption after provider acceptance but before the sent marker can produce a duplicate. Spam leads are excluded from pending delivery. Existing historical leads are not emailed by the migration.

For local testing, use the same commands with `--local` migrations and `wrangler dev`; Miniflare captures email without delivering it. `node --test tests/lead-email.test.mjs` checks the template, transactions, retry handling, concurrent processors, spam exclusion, and form behavior during email failures.
