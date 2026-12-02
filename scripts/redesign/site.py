"""Shared site data and page chrome (head, header, footer, quote form, dialog)."""
from html import escape
from .icons import icon

PHONE = '(936) 208-3153'
TEL = 'tel:+19362083153'
EMAIL = 'elitesepticser@gmail.com'
FACEBOOK = 'https://www.facebook.com/profile.php?id=61576970316690'
ASSET_VERSION = '20261202'

SERVICES = [
    ('septic-tank-installation', 'Septic Tank Installation', 'installation', 'New system'),
    ('septic-tank-repair', 'Septic Tank Repair', 'repair', 'Repair'),
    ('septic-tank-inspection', 'Septic Tank Inspection', 'inspection', 'Inspection'),
    ('septic-system-replacement', 'Septic System Replacement', 'replacement', 'Replacement'),
    ('emergency-septic-service', 'Emergency Septic Service', 'emergency', 'Emergency'),
    ('septic-system-maintenance', 'Septic System Maintenance', 'maintenance', 'Pumping & maintenance'),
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
        <p class="footer-badges"><span>{icon("shield")}Licensed &amp; insured</span><span>{icon("star")}4.8 on Google</span></p>
        <a class="footer-social" href="{FACEBOOK}" rel="noopener" target="_blank" aria-label="Elite Septic Service on Facebook">{icon("facebook")}</a>
      </div>
      <nav class="footer-col" aria-label="Services"><h2 class="footer-h">Services</h2><ul class="footer-links">{_service_links()}</ul></nav>
      <nav class="footer-col" aria-label="Service areas"><h2 class="footer-h">Service Areas</h2><ul class="footer-links">{areas}<li><a href="/service-areas/">All service areas</a></li></ul></nav>
      <nav class="footer-col" aria-label="Company"><h2 class="footer-h">Company</h2><ul class="footer-links">
        <li><a href="/about/">About us</a></li><li><a href="/blog/">Septic guides</a></li><li><a href="/contact/">Contact</a></li><li><a href="/bookings/">Book online</a></li>
      </ul>
      <h2 class="footer-h footer-h--spaced">Legal</h2><ul class="footer-links">
        <li><a href="/privacy-policy/">Privacy Policy</a></li><li><a href="/terms-of-use/">Terms of Use</a></li><li><a href="/accessibility-statement/">Accessibility</a></li><li><a href="/cookie-policy/">Cookie Policy</a></li>
      </ul></nav>
    </div>
    <div class="footer-bottom">
      <p>© 2026 Elite Septic Service. All rights reserved. · TCEQ licensed installer, site evaluator &amp; maintenance provider</p>
      <p class="footer-credit">Developer &amp; SEO Manager: <a href="https://ramjanaliakash.com/" target="_blank" rel="noopener">Ramjan Ali Akash</a></p>
    </div>
  </div>
</footer>
<div class="mobile-bar" data-mobile-bar>
  <a class="mobile-bar__call" href="{TEL}">{icon("phone")}Call now</a>
  <a class="mobile-bar__quote" href="/contact/" data-quote>Free estimate</a>
</div>
{quote_dialog()}'''


def _chips(selected: str = '') -> str:
    out = []
    for key in CHIP_ORDER:
        name = SERVICE_BY_KEY[key]
        short = next(s for _, n, k, s in SERVICES if k == key)
        checked = ' checked' if name == selected else ''
        cls = ' qf-chip--urgent' if key == 'emergency' else ''
        out.append(f'<label class="qf-chip{cls}"><input type="radio" name="service" value="{e(name)}" required{checked}>'
                   f'<span>{icon("alert") if key == "emergency" else icon("check", "i qf-tick")}{e(short)}</span></label>')
    checked = ' checked' if selected == NOT_SURE else ''
    out.append(f'<label class="qf-chip"><input type="radio" name="service" value="{NOT_SURE}" required{checked}>'
               f'<span>{icon("check", "i qf-tick")}Not sure</span></label>')
    return ''.join(out)


_uid = [0]


def quote_form(service: str = '', variant: str = 'card', title: str = '', sub: str = '') -> str:
    """Two-step lead form. Step 1: tap a service. Step 2: name + phone (email/details optional).

    Without JavaScript both steps are visible and the form posts nowhere harmful; site.js enhances it.
    """
    _uid[0] += 1
    u = f'q{_uid[0]}'
    title = title or 'Get a free estimate'
    sub = sub or 'Takes 30 seconds. Just your name and number.'
    start = ' data-start="2"' if service else ''
    h1 = ' hidden' if service else ''
    h2 = '' if service else ' hidden'
    on2 = ' class="is-on"' if service else ''
    return f'''<form class="qf qf--{variant} is-enhanced" action="/contact/" method="post" data-quote-form{start} novalidate>
  <div class="qf-head">
    <p class="qf-title">{e(title)}</p>
    <p class="qf-sub">{e(sub)}</p>
    <ol class="qf-steps" aria-hidden="true"><li class="is-on"><span>1</span>Service</li><li{on2}><span>2</span>Your details</li></ol>
  </div>
  <fieldset class="qf-step" data-step="1"{h1}>
    <legend class="qf-legend">What do you need help with?</legend>
    <div class="qf-chips">{_chips(service)}</div>
    <p class="qf-error" data-error-for="service" hidden>Please choose a service (or “Not sure”).</p>
    <p class="qf-hint">Tap one to continue — next we just need your name and number.</p>
  </fieldset>
  <fieldset class="qf-step" data-step="2"{h2}>
    <legend class="qf-legend">Where should we call you back?</legend>
    <div class="qf-picked" data-picked{"" if service else " hidden"}><span>{icon("check-circle")}<span data-picked-name>{e(service)}</span></span><button type="button" class="qf-link" data-change>Change</button></div>
    <div class="qf-row">
      <div class="field"><label for="{u}-name">Full name <span class="req" aria-hidden="true">*</span></label>
        <input id="{u}-name" name="name" type="text" autocomplete="name" required placeholder="Jane Smith" maxlength="120"></div>
      <div class="field"><label for="{u}-phone">Phone <span class="req" aria-hidden="true">*</span></label>
        <input id="{u}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="(936) 555-0123" maxlength="20"></div>
    </div>
    <details class="qf-more">
      <summary>{icon("message")}Add email or details <span class="opt">(optional)</span></summary>
      <div class="field"><label for="{u}-email">Email</label>
        <input id="{u}-email" name="email" type="email" autocomplete="email" placeholder="you@example.com" maxlength="200"></div>
      <div class="field"><label for="{u}-msg">Address or what’s happening</label>
        <textarea id="{u}-msg" name="message" rows="2" maxlength="4000" placeholder="e.g. Lufkin · alarm going off · best time to call"></textarea></div>
    </details>
    <div class="hp" aria-hidden="true"><label>Website <input name="website" tabindex="-1" autocomplete="off"></label></div>
    <button class="btn btn--primary btn--block btn--lg qf-submit" type="submit"><span>Get My Free Estimate</span>{icon("arrow-right")}</button>
    <p class="qf-assure">{icon("lock")}Free &amp; no obligation · We call back, usually same day</p>
  </fieldset>
  <div class="qf-status" role="status" aria-live="polite" tabindex="-1"></div>
</form>'''


def quote_dialog() -> str:
    return f'''<dialog class="quote-dialog" id="quote-dialog" aria-labelledby="quote-dialog-title">
  <div class="quote-dialog__panel">
    <button class="quote-dialog__close" type="button" data-close aria-label="Close">{icon("x")}</button>
    <div class="quote-dialog__aside">
      <p class="eyebrow eyebrow--light" id="quote-dialog-title">Free estimate</p>
      <p class="quote-dialog__lead">Local septic pros. Flat-rate prices in writing.</p>
      <ul class="ticks ticks--light">
        <li>{icon("check")}Call-back usually the same day</li>
        <li>{icon("check")}Licensed &amp; insured, TCEQ licensed</li>
        <li>{icon("check")}4.8★ from 25 Google reviews</li>
      </ul>
      <a class="quote-dialog__call" href="{TEL}">{icon("phone")}<span><small>Emergency? Call 24/7</small>{PHONE}</span></a>
    </div>
    {quote_form(variant="dialog", title="Get your free estimate", sub="Two quick steps. No obligation.")}
  </div>
</dialog>'''


def trust_strip() -> str:
    items = [
        ('star', '4.8 on Google', '25 verified reviews'),
        ('shield', 'Licensed &amp; insured', 'TCEQ-licensed installer'),
        ('tag', 'Flat-rate pricing', 'Agreed in writing first'),
        ('clock', '24/7 emergencies', 'A real person answers'),
    ]
    li = ''.join(f'<li><span class="trust__ic">{icon(i)}</span><span><strong>{t}</strong><small>{s}</small></span></li>'
                 for i, t, s in items)
    return f'<section class="trust" aria-label="Why homeowners trust us"><div class="wrap"><ul class="trust__list">{li}</ul></div></section>'
