"""Shared site data and page chrome (head, header, footer, contact form, popup)."""
from html import escape
from pathlib import Path
from .icons import icon

_ROOT = Path(__file__).resolve().parents[2]


def mobile_hero(bg: str | None) -> str | None:
    """The 524px portrait crop (~40 KB) made for each hero; phones otherwise download the 1920px desktop image."""
    if not bg or '-d-' not in bg:
        return None
    m = bg.replace('-d-', '-m55-')
    return m if (_ROOT / m.lstrip('/')).exists() else None


def hero_style(bg: str | None) -> str:
    if not bg:
        return ''
    m = mobile_hero(bg)
    return f' style="--hero-img:url({bg})' + (f';--hero-img-m:url({m})' if m else '') + '"'



PHONE = '(936) 208-3153'
TEL = 'tel:+19362083153'
EMAIL = 'elitesepticser@gmail.com'
FACEBOOK = 'https://www.facebook.com/profile.php?id=61576970316690'
INSTAGRAM = 'https://www.instagram.com/elitesepticservice'
GOOGLE_PROFILE = 'https://maps.app.goo.gl/yjvHR4GtMCmZ8pCSA'
ASSET_VERSION = '20270109'
SITE = 'https://elitesepticservice.net'
# Google tag carried over from the WordPress site (Site Kit). Feeds Analytics and
# the generate_lead / phone-click conversions sent from assets/site.js.
GOOGLE_TAG = 'GT-NMC3VLMX'

SERVICES = [
    ('septic-tank-installation', 'Septic Tank Installation', 'installation', 'New system'),
    ('septic-tank-repair', 'Septic Tank Repair', 'repair', 'Repair'),
    ('septic-tank-inspection', 'Septic Tank Inspection', 'inspection', 'Inspection'),
    ('septic-system-replacement', 'Septic System Replacement', 'replacement', 'Replacement'),
    ('emergency-septic-service', 'Emergency Septic Service', 'emergency', 'Emergency'),
    ('septic-system-maintenance', 'Septic System Maintenance', 'maintenance', 'System maintenance'),
    ('drain-cleaning', 'Drain Cleaning', 'drain', 'Drain cleaning'),
    ('sewer-line-repair', 'Sewer Line Repair', 'sewer', 'Sewer line repair'),
    ('sewer-camera-inspection', 'Sewer Camera Inspection', 'camera', 'Camera inspection'),
]
SERVICE_BY_KEY = {k: n for _, n, k, _ in SERVICES}
SERVICE_BY_SLUG = {s: n for s, n, _, _ in SERVICES}
NOT_SURE = 'Not sure / something else'

# Order of the quick-pick chips in the quote form (most common jobs first).
CHIP_ORDER = ['emergency', 'maintenance', 'repair', 'inspection', 'installation', 'replacement', 'drain', 'sewer', 'camera']

AREAS = [
    ('Lufkin, TX', '/lufkin-tx/', 'Angelina County'),
    ('Jasper, TX', '/jasper-tx/', 'Jasper County'),
    ('Polk County', '/service-areas/polk-county-tx/', 'Livingston & Lake Livingston'),
    ('Rusk County', '/service-areas/rusk-county-tx/', 'Henderson & surrounding'),
    ('Houston County', '/service-areas/houston-county-tx/', 'Crockett & surrounding'),
    ('Trinity County', '/service-areas/trinity-county-tx/', 'Groveton & Lake Livingston'),
    ('Sabine County', '/service-areas/sabine-county-tx/', 'Hemphill & Toledo Bend'),
]

LOGO_DARK = '/wp-content/uploads/es-hero/logo-solid-640-1784744087.webp'
LOGO_LIGHT = '/wp-content/uploads/2026/07/cropped-cropped-ChatGPT-Image-Jul-21-2026-01_38_48-AM-1-opt.webp'

FONT_FILES = [
    '/wp-content/astra-local-fonts/plus-jakarta-sans/LDIoaomQNQcsA88c7O9yZ4KMCoOg4Ko20yw.woff2',
    '/wp-content/astra-local-fonts/dm-sans/rP2Yp2ywxg089UriI5-g4vlH9VoD8Cmcqbu0-K4.woff2',
]


def e(text) -> str:
    return escape(str(text or ''), quote=True)


def head(meta: dict) -> str:
    """meta: title, extra (raw head markup kept from the source page), preload (hero image)."""
    preload = ''.join(f'<link rel="preload" href="{f}" as="font" type="font/woff2" crossorigin>' for f in FONT_FILES)
    if meta.get('preload'):
        m = mobile_hero(meta['preload'])
        if m:  # each device fetches only the hero it shows (see .hero::before in site.css)
            preload += (f'<link rel="preload" as="image" href="{e(m)}" media="(max-width: 767px)" fetchpriority="high">'
                        f'<link rel="preload" as="image" href="{e(meta["preload"])}" media="(min-width: 768px)" fetchpriority="high">')
        else:
            preload += f'<link rel="preload" as="image" href="{e(meta["preload"])}" fetchpriority="high">'
    return f'''<!doctype html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(meta["title"])}</title>
{meta.get("extra", "")}
<meta name="theme-color" content="#0f2b29">
{preload}
<link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}">
<script src="/assets/site.js?v={ASSET_VERSION}" defer></script>
<script async src="https://www.googletagmanager.com/gtag/js?id={GOOGLE_TAG}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GOOGLE_TAG}');</script>
</head>'''


def _service_links(prefix='/services/') -> str:
    return ''.join(f'<li><a href="{prefix}{slug}/">{e(name)}</a></li>' for slug, name, _, _ in SERVICES)


def header(path: str) -> str:
    def cur(href):
        active = path == href or (href != '/' and path.startswith(href))
        return ' aria-current="page"' if active and path == href else (' class="is-active"' if active else '')
    areas = ''.join(f'<li><a href="{h}"><strong>{e(n)}</strong><small>{e(s)}</small></a></li>' for n, h, s in AREAS)
    services = ''.join(
        f'<li><a href="/services/{slug}/"><strong>{e(name)}</strong></a></li>' for slug, name, _, _ in SERVICES)
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<div class="topbar">
  <div class="wrap topbar__in">
    <p class="topbar__msg">{icon("zap")}<span><strong>24/7 emergency septic service</strong><span class="hide-sm"> · Lufkin, Jasper &amp; East Texas</span></span></p>
    <p class="topbar__meta"><span class="hide-sm">{icon("clock")}Office Mon–Sat, 8am–6pm</span><a href="{TEL}">{icon("phone")}{PHONE}</a></p>
  </div>
</div>
<header class="site-header" data-header>
  <div class="wrap site-header__in">
    <a class="brand" href="/" aria-label="Elite Septic Service home"><img src="{LOGO_DARK}" alt="Elite Septic" width="640" height="217"></a>
    <nav class="nav" aria-label="Main" data-nav>
      <ul class="nav__list">
        <li><a href="/"{cur("/")}>Home</a></li>
        <li class="has-menu"><a href="/services/"{cur("/services/")}>Services</a><button class="nav__toggle" type="button" aria-expanded="false" aria-label="Show services">{icon("chevron-down")}</button>
          <div class="menu menu--services"><ul>{services}</ul><a class="menu__all" href="/services/">All septic services {icon("arrow-right")}</a></div></li>
        <li class="has-menu"><a href="/service-areas/"{cur("/service-areas/")}>Service Areas</a><button class="nav__toggle" type="button" aria-expanded="false" aria-label="Show service areas">{icon("chevron-down")}</button>
          <div class="menu menu--areas"><ul>{areas}</ul><a class="menu__all" href="/service-areas/">See full service area {icon("arrow-right")}</a></div></li>
        <li><a href="/about/"{cur("/about/")}>About</a></li>
        <li><a href="/blog/"{cur("/blog/")}>Blog</a></li>
        <li><a href="/contact/"{cur("/contact/")}>Contact</a></li>
      </ul>
      <div class="nav__mobile-cta">
        <a class="btn btn--primary btn--block" href="/contact/" data-quote>Get a Free Estimate</a>
        <a class="btn btn--outline btn--block" href="{TEL}">{icon("phone")}Call {PHONE}</a>
      </div>
    </nav>
    <div class="site-header__cta">
      <a class="header-phone" href="{TEL}">{icon("phone")}<span><small>Call or text 24/7</small>{PHONE}</span></a>
      <a class="btn btn--primary" href="/contact/" data-quote>Free Estimate</a>
      <a class="icon-btn hide-lg" href="{TEL}" aria-label="Call {PHONE}">{icon("phone")}</a>
      <button class="icon-btn menu-btn" type="button" aria-expanded="false" aria-label="Open menu" data-menu-btn>{icon("menu", "i i-open")}{icon("x", "i i-close")}</button>
    </div>
  </div>
</header>'''


def footer(final: bool = True) -> str:
    areas = ''.join(f'<li><a href="{h}">{e(n)}</a></li>' for n, h, _ in AREAS)
    cta = f'''<section class="final-cta">
  <div class="wrap">
    <div class="final-cta__card">
      <div class="final-cta__text">
        <p class="eyebrow">Free estimates · Flat-rate pricing</p>
        <h2>Septic problem? Talk to a local tech today.</h2>
        <p>Tell us what is going on and we will call you back, usually the same day. Emergencies are answered 24/7.</p>
      </div>
      <div class="final-cta__actions">
        <a class="btn btn--dark btn--lg" href="/contact/" data-quote>Get my free estimate {icon("arrow-right")}</a>
        <a class="btn btn--outline btn--lg" href="{TEL}">{icon("phone")}{PHONE}</a>
      </div>
    </div>
  </div>
</section>''' if final else ''
    return cta + f'''<footer class="site-footer">
  <div class="wrap">
    <ul class="footer-contact-bar">
      <li><a href="{TEL}"><span class="fc-ic">{icon("phone")}</span><span><small>Call or text · 24/7</small><strong>{PHONE}</strong></span></a></li>
      <li><a href="mailto:{EMAIL}"><span class="fc-ic">{icon("mail")}</span><span><small>Email us</small><strong>{EMAIL}</strong></span></a></li>
      <li><div><span class="fc-ic">{icon("clock")}</span><span><small>Office hours</small><strong>Mon–Sat, 8am–6pm</strong></span></div></li>
    </ul>
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand brand--light" href="/" aria-label="Elite Septic Service home"><img src="{LOGO_LIGHT}" alt="Elite Septic" width="1113" height="371" loading="lazy"></a>
        <p>Locally owned septic installation, repair, inspection and maintenance for Lufkin, Jasper and six East Texas counties.</p>
        <p class="footer-badges"><span>{icon("shield")}Licensed &amp; insured</span><span>{icon("star")}5.0 on Google</span></p>
        <nav class="footer-socials" aria-label="Follow Elite Septic Service">
          <a class="footer-social" href="{FACEBOOK}" rel="noopener" target="_blank" aria-label="Elite Septic Service on Facebook" title="Facebook">{icon("facebook")}</a>
          <a class="footer-social" href="{INSTAGRAM}" rel="noopener" target="_blank" aria-label="Elite Septic Service on Instagram" title="Instagram">{icon("instagram")}</a>
          <a class="footer-social" href="{GOOGLE_PROFILE}" rel="noopener" target="_blank" aria-label="Elite Septic Service on Google Business Profile" title="Google Business Profile">{icon("pin")}</a>
        </nav>
      </div>
      <nav class="footer-col" aria-label="Services"><h2 class="footer-h">Services</h2><ul class="footer-links">{_service_links()}</ul></nav>
      <nav class="footer-col" aria-label="Service areas"><h2 class="footer-h">Service Areas</h2><ul class="footer-links">{areas}<li><a href="/service-areas/">All service areas</a></li></ul></nav>
      <nav class="footer-col" aria-label="Company"><h2 class="footer-h">Company</h2><ul class="footer-links">
        <li><a href="/about/">About us</a></li><li><a href="/blog/">Septic guides</a></li><li><a href="/contact/">Contact</a></li>
        <li><a href="/privacy-policy/">Privacy Policy</a></li><li><a href="/terms-of-use/">Terms of Use</a></li><li><a href="/accessibility-statement/">Accessibility</a></li><li><a href="/cookie-policy/">Cookie Policy</a></li>
      </ul></nav>
    </div>
    <div class="footer-bottom">
      <p>© 2026 Elite Septic Service. All rights reserved.<span class="hide-sm-text"> · TCEQ licensed installer, site evaluator &amp; maintenance provider</span></p>
      <p class="footer-credit">Developer &amp; SEO Manager: <a href="https://ramjanaliakash.com/" target="_blank" rel="noopener">Ramjan Ali Akash</a></p>
    </div>
  </div>
</footer>
<div class="mobile-bar" data-mobile-bar>
  <a class="mobile-bar__call" href="{TEL}">{icon("phone")}Call now</a>
  <a class="mobile-bar__quote" href="/contact/" data-quote>Free estimate</a>
</div>
{quote_dialog()}'''


_uid = [0]


# Service dropdown: the plain service names, emergency first. Each choice also sets a
# matching prompt for the message box.
# Booking form tiles: service key, tile label, icon, and the hint shown in the details box.
# The last tile also takes any service without its own tile (from a service page or ?service=).
SERVICE_TILES = [
    ('repair', 'Repair', 'wrench', 'What are you noticing, and since when? Your town or address'),
    ('installation', 'New system', 'home', 'Where is the property, and is it a new build?'),
    ('inspection', 'Inspection', 'search', 'Property address, and a closing date if you have one'),
    ('maintenance', 'Maintenance', 'calendar', 'When was the system last serviced? Your town or address'),
    ('replacement', 'Replacement', 'refresh', 'Roughly how old is the system, what’s going wrong, and your town'),
    ('drain', 'Drain cleaning', 'droplet', 'Which drains, and since when? Your town or address'),
    ('emergency', 'Emergency', 'alert', 'What’s happening right now, and your address'),
    ('', 'Something else', 'message', 'Describe what’s happening and we’ll figure out the rest'),
]
MESSAGE_PLACEHOLDER = 'Your town or address, and what’s happening'


def _service_tiles(selected: str = '') -> str:
    own = {SERVICE_BY_KEY[k] for k, *_ in SERVICE_TILES if k}
    out = []
    for key, label, ic, msg in SERVICE_TILES:
        value = SERVICE_BY_KEY[key] if key else NOT_SURE
        if not key and selected and selected not in own:
            value = label = selected
        out.append(f'<label class="pick{" pick--urgent" if key == "emergency" else ""}"><input type="radio" name="service" value="{e(value)}" data-msg="{e(msg)}"'
                   f'{" checked" if value == selected else ""}{"" if key else " data-other"}><span>{icon(ic)}<b>{e(label)}</b></span></label>')
    return ''.join(out)


# When the visitor would like us to come. The same list is checked in worker.js (VISIT_TIMES).
VISIT_TIMES = ['As soon as possible', 'This week', 'Next week', 'Just need a price']
VISIT_LABELS = {'As soon as possible': 'ASAP', 'Just need a price': 'Just a price'}


def quote_form(service: str = '', variant: str = 'card', title: str = '', sub: str = '') -> str:
    """Booking form: two tap choices, then name and phone. Only name and phone are required,
    so nothing else can stop someone from sending a request."""
    _uid[0] += 1
    u = f'q{_uid[0]}'
    title = title or 'Get a free estimate'
    sub = sub or 'Leave your name and number. We usually call back the same day.'
    times = ''.join(f'<label class="pick"><input type="radio" name="when" value="{e(t)}"><span>{e(VISIT_LABELS.get(t, t))}</span></label>' for t in VISIT_TIMES)
    return f'''<form class="qf qf--{variant}" action="/api/submissions" method="post" data-quote-form novalidate>
  <div class="qf-head">
    <p class="qf-title">{e(title)}</p>
    <p class="qf-sub">{e(sub)}</p>
    <p class="qf-rating"><span class="stars" role="img" aria-label="5 stars">{icon("star") * 5}</span>5.0 from 29 Google reviews</p>
  </div>
  <div class="qf-body">
  <fieldset class="field need"><legend>What do you need help with?</legend><div class="need__opts">{_service_tiles(service)}</div>
    <p class="qf-urgent" data-urgent hidden>{icon("alert")}<span><strong>Sewage backing up?</strong> Call <a href="{TEL}">{PHONE}</a> for the fastest help, day or night. Or send this form and we’ll call you right back.</span></p></fieldset>
  <fieldset class="field when"><legend>When should we come out?</legend><div class="when__opts">{times}</div></fieldset>
  <div class="qf-grid">
    <div class="field"><label for="{u}-name">Full name <span class="req" aria-hidden="true">*</span></label>
      <div class="input-ic">{icon("user")}<input id="{u}-name" name="name" type="text" autocomplete="name" required placeholder="Your name" maxlength="120"></div></div>
    <div class="field"><label for="{u}-phone">Phone number <span class="req" aria-hidden="true">*</span></label>
      <div class="input-ic">{icon("phone")}<input id="{u}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="(936) 555-0123" maxlength="20"></div></div>
  </div>
  <details class="qf-more"><summary>{icon("plus")}<span>Add address or email <span class="opt">(optional)</span></span></summary><div class="qf-more__in">
    <div class="field"><label for="{u}-msg">Address &amp; details</label>
      <textarea id="{u}-msg" name="message" rows="3" maxlength="4000" placeholder="{MESSAGE_PLACEHOLDER}"></textarea></div>
    <div class="field"><label for="{u}-email">Email</label>
      <div class="input-ic">{icon("mail")}<input id="{u}-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" maxlength="200"></div></div></div></details>
  <div class="hp" aria-hidden="true"><label>Website <input name="website" tabindex="-1" autocomplete="off"></label></div>
  <div class="qf-status" role="status" aria-live="polite" tabindex="-1"></div>
  <div class="qf-foot"><button class="btn btn--primary btn--block btn--lg qf-submit" type="submit"><span>Book My Free Visit</span>{icon("arrow-right")}</button>
  <p class="qf-assure">{icon("lock")}Free &amp; no obligation · We never share your details</p></div>
  </div>
</form>'''


KEY_BY_SERVICE = {n: k for _, n, k, _ in SERVICES}


def contact_href(service: str = '') -> str:
    key = KEY_BY_SERVICE.get(service)
    return f'/contact/?service={key}' if key else '/contact/'


def quote_dialog() -> str:
    return f'''<dialog class="quote-dialog" id="quote-dialog" aria-label="Book a free visit">
  <div class="quote-dialog__panel">
    <button class="quote-dialog__close" type="button" data-close aria-label="Close">{icon("x")}</button>
    <div class="quote-dialog__aside">
      <div class="quote-dialog__photo" aria-hidden="true"></div>
      <p class="quote-dialog__lead">A local crew, a price in writing, no surprises</p>
      <ul class="ticks ticks--light">
        <li>{icon("check")}Call-back usually the same day</li>
        <li>{icon("check")}Licensed &amp; insured, TCEQ licensed</li>
        <li>{icon("check")}5.0★ from 29 Google reviews</li>
      </ul>
      <a class="quote-dialog__call" href="{TEL}">{icon("phone")}<span><small>Emergency? Call 24/7</small>{PHONE}</span></a>
    </div>
    {quote_form(variant="dialog", title="Book your free visit", sub="Takes under a minute. We usually call back the same day.")}
  </div>
</dialog>'''


def book_card(button: str, title: str = 'Book your free visit') -> str:
    """Photo card with one button that opens the booking popup."""
    return f'''<div class="book-card"><img src="/wp-content/uploads/2026/09/Septic-Inspection-for-Home-Buyers-and-Sellers-opt-768x432.webp" alt="Septic technician going over a job with two homeowners" loading="lazy" decoding="async" width="768" height="432">
  <div class="book-card__body"><h3>{e(title)}</h3><p>Pick a service, leave your number, and a local tech calls you back, usually the same day.</p>
    <p class="qf-rating"><span class="stars" role="img" aria-label="5 stars">{icon("star") * 5}</span>5.0 from 29 Google reviews</p>
    {button}<p class="qf-assure">{icon("lock")}Free &amp; no obligation · Takes under a minute</p></div></div>'''


def trust_strip() -> str:
    items = [
        ('star', '5.0 on Google', '29 verified reviews'),
        ('shield', 'Licensed &amp; insured', 'TCEQ-licensed installer'),
        ('tag', 'Flat-rate pricing', 'Agreed in writing first'),
        ('clock', '24/7 emergencies', 'A real person answers'),
    ]
    li = ''.join(f'<li><span class="trust__ic">{icon(i)}</span><span><strong>{t}</strong><small>{s}</small></span></li>'
                 for i, t, s in items)
    return f'<section class="trust" aria-label="Why homeowners trust us"><div class="wrap"><ul class="trust__list">{li}</ul></div></section>'
