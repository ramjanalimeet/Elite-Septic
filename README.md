# Elite Septic website copy

This repository contains a static copy of the public pages at [elitesepticservice.net](https://elitesepticservice.net/), including service and location pages, blog posts, images, styles, and scripts. The pages are saved at their original URL paths.

## Run locally

From the repository root:

```sh
python3 -m http.server 3001
```

Open `http://localhost:3001/`. No build or package installation is needed.

## Refresh the copy

```sh
python3 scripts/mirror_site.py
```

The refresh script reads the public XML sitemaps and downloads their pages and first party assets. It requires access to `elitesepticservice.net`. Generated pages retain the original site design and internal links.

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

## Forms and external services

The public website retains its static page design. Estimate and booking forms use `mirror.js` to submit to the Worker API and store requests in the protected lead inbox. Booking requests require administrator confirmation. Analytics and external WordPress widgets are not hosted here.

## Lead dashboard

`/leads/` is a responsive dashboard with protected APIs, Cloudflare D1 storage, search, status/service filters, notes, booking dates, manual lead entry, deletion, and CSV export. Public quote and booking forms send requests to `/api/submissions`. The production inbox starts empty; local test data is not published.

Run the dashboard locally:

```sh
npm ci
npx wrangler d1 migrations apply elite-septic-leads --local
npm run dev
```

Set `DASHBOARD_PASSWORD` in an ignored `.dev.vars` file for local sign-in. The username is `admin`. For production, configure `DASHBOARD_PASSWORD` as a Cloudflare Worker secret and apply D1 migrations with `npx wrangler d1 migrations apply elite-septic-leads --remote` before deployment. Never commit credentials. The D1 binding is declared in `wrangler.jsonc`.

Sessions use a random token in a secure, HttpOnly, SameSite cookie. API mutations require a matching origin; login and public form submissions are rate limited. Public requests are saved as new leads; a preferred booking date is a request until the administrator marks it Scheduled.

## Quote popup and mobile homepage

Public pages load `assets/quote-popup.js` and `assets/quote-popup.css` through the build. Book Now, Free Estimate, and quote links open a native dialog with a blurred backdrop. The dialog reuses the `/api/submissions` form handler and saves requests to the existing D1 lead inbox. The normal Contact navigation and direct `/bookings/` route remain available.

On mobile, the homepage's inline quote forms are hidden after the dialog initializes. The transparent header scrolls away rather than becoming a sticky white bar; the bottom call/quote actions remain available. Desktop inline forms and the protected lead dashboard retain their layout.

`mirror.js` exposes an idempotent `EliteForms.init(form)` helper for the generated dialog. It handles required fields, duplicate-submit prevention, in-flight status, confirmation, and errors without discarding details after a failed request.


## Service choices and performance

`assets/service-select.js` enhances service fields with a searchable, keyboard-accessible list. The original select value is retained for submission, and `mirror.js` validates the enhanced field. Escape closes the list before closing the dialog. Popup entry/exit uses short opacity/transform animations, preserves page width and scroll position, and respects reduced-motion preferences.

The build replaces the old first-interaction script burst with `assets/site-performance.js`. Legacy widget dependencies initialize in order during idle periods, with work paused while the quote popup is open. Unused WordPress form handlers and speculative page prefetch are omitted; embedded maps load near the viewport. The Contact and homepage booking sections have scoped responsive styles in `assets/contact-sections.css`. The marked composite review-logo strip was removed from the homepage; benefit cards and customer reviews remain.
