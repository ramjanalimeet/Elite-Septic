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

The contact form appears inline on every page on desktop and tablet. On phones (under 768px) only Home and Contact keep the inline form; other pages hide it (`desk-only`) and show a simple "Get a Free Estimate" button (`mobile-only`). All Free Estimate and quote buttons (`data-quote`, optional `data-service`) open the same form in a popup; on `/contact/` they jump to the page form instead. The home page shows the form right under the hero (`#estimate`), because the hero itself holds the video. Name and phone come first, then "Service needed": a dropdown of the service names (Emergency first, with an icon on each row) that opens as a centred popup over a fading backdrop on every screen size. The choices live in `SERVICE_CHOICES` in `scripts/redesign/site.py`. Below it are four tap-to-choose visit times (`VISIT_TIMES`, listed in both `site.py` and `worker.js`; the choice is saved at the top of the message as "Preferred visit: …"), an optional details box and a folded optional email. Only name and phone are required: a blank choice is sent as "Not sure / something else" (the Worker does the same for no-JS posts), and "Not sure" stays pinned at the bottom of the list. Choosing Emergency shows a call-now prompt, and each choice sets a matching message prompt. `assets/site.js` also sends `form_start` and `service_selected` events so the form funnel can be measured. Service pages preselect their service, and `/contact/?service=repair` (or `installation`, `inspection`, `replacement`, `emergency`, `maintenance`, `drain`, `sewer`, `camera`) preselects one too. All forms post to `/api/submissions` and store leads in the D1 inbox. The form also works without JavaScript: the Worker accepts the native form post (also on `/contact/`, for old cached pages), saves the lead and redirects to `/thank-you/`. Online booking was removed: `/bookings/` redirects to `/contact/` through `_redirects`, keeping any `?service=` value.

### Spam filter

Most junk here is sales pitches typed into the form, not bots, so `lib/spam-filter.mjs` scores what each public submission says (SEO, website, ad and directory offers, links, opt-out wording) plus fake details (invalid US number, our own number, "Test" names, sent within 2.5 seconds of opening the page, a sender already marked as spam). Septic-problem wording lowers the score. At `SPAM_SCORE` (4) or more:

- the submission is saved with the **Spam** status and a note such as `Auto-filtered: website pitch, link in message`;
- no email is sent and no `generate_lead` conversion is counted;
- the sender still sees the normal thank-you message.

Nothing is deleted. Check the Spam filter in the dashboard now and then; changing a lead from Spam to New restores it and sends its email within five minutes. Leads added by hand are never filtered. To tune it, edit the rules and add an example to `tests/spam-filter.test.mjs`.

## Home hero video

`assets/video/hero-septic.mp4` is a narrated 50-second loop. It autoplays muted with captions; "Play with sound" restarts it with the voice. The heading above it and the three promises below it are in `scripts/redesign/home.py`.

1. `scripts/video/make_voiceover.py` speaks the script in `NARRATION` (Kokoro, Apache-2.0, offline).
2. `scripts/images/make_hero_images.py --film <folder>` renders the two 3D cutaways (Blender).
3. `scripts/video/make_hero_video.py <Pexels folder> <3D folder> <voice folder>` cuts it together with titles and music, and writes the poster and `hero_scenes.json` (times and captions read by `scripts/redesign/home.py`).

Afterwards bump `ASSET_VERSION` and regenerate. It loads after the page, pauses off screen, and does not autoplay for visitors with reduced motion or data saving on.

## Page hero images

In progress: these are being replaced by original 3D scenes (`scripts/images/scene3d.py`, rendered by `make_hero_images.py` as `<name>-d-2.webp`). Until those are rendered, pages use the photo-based `-1` files described here.

`assets/hero/` holds one composed image per service, area and main page, built by `python3 scripts/images/make_hero_images.py` from the site's own job photos (subject on the right, brand green on the left, plus a portrait crop for phones). `scripts/redesign/heroes.py` maps pages to images. To change one, edit its photo or framing in the script, run it, then run the generator. Home (video), articles and legal pages do not use them.

## SEO and tracking

- The generator writes `sitemap.xml` (indexable pages only), `robots.txt` and `favicon.ico`, and makes canonical, Open Graph and JSON-LD URLs absolute. Thin meta descriptions get a fallback built from the page title.
- The Worker runs first for every request (`run_worker_first: true`) so it can 301 `www.` to the apex domain. Old WordPress URLs and sitemaps redirect through `_redirects`.
- The Google tag (`GOOGLE_TAG` in `scripts/redesign/site.py`) loads on every page. `assets/site.js` sends `generate_lead` on form success and `phone_call_click` / `email_click` on contact links; mark them as key events in Google Analytics.
- `npm test` checks canonicals, sitemap coverage, descriptions and form fallback.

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

### Resend notifications and info inbox

New website submissions and manually added leads send notifications from `info@elitesepticservice.net` to `LEAD_EMAIL_TO` (currently `elitesepticser@gmail.com`) through Resend. The compact green/gold HTML email embeds the business logo as a PNG inline attachment and retains a plain-text alternative. The messages include customer details, service, message, East Texas receipt time, call/email actions and the dashboard link. Email Now opens an editable personalized reply draft in the user's email app. Sending from the info address itself requires replying through the Resend Inbox or configuring that address in the email app.

The verified Resend domain has click and open tracking disabled. Gmail decides inbox categories; using Resend does not guarantee Primary placement. Keep `RESEND_API_KEY` in encrypted Worker secrets. The notification binding formerly used for Cloudflare sending is no longer needed in production.

The `info@elitesepticservice.net` Resend Inbox is connected through an address-specific Cloudflare Email Routing rule to its Resend-provisioned receiving address, preserving the existing domain MX records. The Resend Inbox ID is configured in `RESEND_INBOX_ID`. Other inboxes on the same Resend account are ignored by this application's webhook.

`POST /api/resend/inbox` verifies the raw webhook body using `RESEND_WEBHOOK_SECRET`, checks a five-minute timestamp window, and only handles inbound email events for the configured inbox. It forwards original messages and attachments to `LEAD_EMAIL_TO` through Resend's native forwarding API. Spam/trash events are ignored. A D1 processing lease, a persistent sent marker, and provider idempotency keys protect against duplicate forwards. Failures return a retryable response to Resend.

Resend's inbox agent is configured to prepare concise personalized reply drafts only. It does not send replies automatically; a human reviews and sends them in the Resend Inbox.

Apply D1 migrations before deploying:

```sh
npx wrangler d1 migrations apply elite-septic-leads --remote
npm test
npm run deploy
```

Lead records and notification jobs are stored in one D1 transaction. Sending runs in the background; a five-minute cron retries failures with backoff up to six hours. A lease prevents concurrent sends. Resend notifications use a stable per-lead idempotency key and payload for retries. Existing historical leads are not emailed by the migrations. Tests cover authentication, template escaping, mailto drafts, transaction rollback, retries, webhook signatures, cross-inbox isolation, forwarding duplicates, and provider payloads.

## Service availability in published copy

Elite Septic does not offer septic-tank pumping, pump-outs, or tank-emptying services. The generator applies `scripts/redesign/content_policy.py` before rendering public content, metadata and JSON-LD so the original WordPress archive cannot reintroduce those claims. The pumping-focused blog guide is retired and redirects to the system maintenance page. Equipment pumps used in supported installation, inspection and repair work remain valid technical content.

Run `PYTHONPATH=<your Python dependency environment> python3 -m scripts.redesign.generate` after editing content, then `npm test` and `npm run build`. The content checks cover all published HTML and confirm that the retired guide stays unpublished and maintenance/repair remain available.

## Blog photos

Each article has one header photo, picked from the site's own job photos to match its topic and not repeat a photo inside that article. The choices and their alt text live in `POST_PHOTOS` in `scripts/redesign/generate.py`; the blog index (newest article as a large featured card), related-article rows, the author page and each article header all read from it. Dates, categories and reading times come from the source pages. Card and header images use the 768px and 1024px WordPress copies (`name-768xH.webp`, `name-1024xH.webp`); add those copies when choosing a photo that lacks them.
