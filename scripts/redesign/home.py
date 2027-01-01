"""Hand-written home page (copy rewritten for clarity and conversion).

Facts are kept to what the business already states elsewhere on the site: 10+ years,
Lufkin/Jasper + Angelina, Polk, Rusk, Houston, Trinity and Sabine counties, licensed
and insured (TCEQ), flat-rate written pricing, free estimates, same-week scheduling,
24/7 emergencies, 5.0 on Google from 29 reviews.
"""
import glob
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

from .icons import icon
from .site import ASSET_VERSION, PHONE, TEL, e, hero_style, quote_form, trust_strip

ROOT = Path(__file__).resolve().parents[2]


def _img(src: str, width: str = '768x') -> str:
    """Prefer a mid-sized copy of an upload when one exists."""
    base = re.sub(r'(-\d+x\d+)?\.webp$', '', src)
    hits = sorted(glob.glob(str(ROOT / (base.lstrip('/') + f'-{width}*.webp'))))
    if hits:
        return '/' + str(Path(hits[0]).relative_to(ROOT))
    return src


SERVICES = [
    ('Septic Tank Installation', '/services/septic-tank-installation/', '/wp-content/uploads/2026/07/Septic-Installation-opt.webp',
     'New conventional and aerobic systems, sized for your soil and permitted before we break ground.'),
    ('Septic Tank Repair', '/services/septic-tank-repair/', '/wp-content/uploads/2026/07/Septic-Repair-opt.webp',
     'We find the part that failed — pump, float, baffle, lid or line — and fix it at a flat rate.'),
    ('Septic Tank Inspection', '/services/septic-tank-inspection/', '/wp-content/uploads/2026/07/Septic-Inspection-2-opt.webp',
     'Routine and real-estate inspections with a written report you can hand to a buyer or lender.'),
    ('Septic System Replacement', '/services/septic-system-replacement/', '/wp-content/uploads/2026/07/Septic-replacement-opt.webp',
     'When a system is truly worn out, we design, permit and install the replacement — and say so when a repair will do.'),
    ('Emergency Septic Service', '/services/emergency-septic-service/', '/wp-content/uploads/2026/08/Emergency-septic-service-opt.webp',
     'Backups, overflows and alarms that won’t stop. Call any hour and a technician heads your way.'),
    ('Septic System Maintenance', '/services/septic-system-maintenance/', '/wp-content/uploads/2026/08/Emergency-septic-opt.webp',
     'System checks and aerobic service visits that keep small problems from turning into a new drainfield.'),
    ('Drain Cleaning', '/services/drain-cleaning/', '/wp-content/uploads/2026/09/Septic-Drain-cleaning-opt.webp',
     'Slow and blocked lines cleared at the source, so the clog doesn’t come straight back.'),
    ('Sewer Line Repair', '/services/sewer-line-repair/', '/wp-content/uploads/2026/09/Sewer-line-repair-opt.webp',
     'Cracked, sagging or root-filled lines between the house and tank, found and fixed with as little digging as possible.'),
    ('Sewer Camera Inspection', '/services/sewer-camera-inspection/', '/wp-content/uploads/2026/08/Septic-inspection-1-opt.webp',
     'A camera inside the line shows exactly what’s wrong and where — before anyone digs up your yard.'),
]

AREAS = [
    ('Lufkin, TX', '/lufkin-tx/', 'Our home base. Same-week scheduling across Lufkin and the surrounding acreage.'),
    ('Jasper, TX', '/jasper-tx/', 'Homes, shops, ranches and lake lots around Jasper and Sam Rayburn.'),
    ('Angelina County', '/lufkin-tx/', 'Permit-ready installs and inspections, with the paperwork handled for you.'),
    ('Polk County', '/service-areas/polk-county-tx/', 'Sandy soil and lake lots — systems sized for how the ground drains.'),
    ('Rusk County', '/service-areas/rusk-county-tx/', 'Heavy clay needs a different design. We build around it.'),
    ('Houston County', '/service-areas/houston-county-tx/', 'Repairs, maintenance, inspections and full replacements county-wide.'),
    ('Trinity County', '/service-areas/trinity-county-tx/', 'Rural and lake properties, including hard-to-reach sites.'),
    ('Sabine County', '/service-areas/sabine-county-tx/', 'Scheduled service plus 24/7 emergency callouts, seven days a week.'),
]

STEPS = [
    ('Tell us what’s going on', 'Call, text or send the form. We ask a few quick questions and book a time that suits you — usually the same week.'),
    ('We inspect on site', 'A technician opens the system and checks the tank, lines and drainfield to find the real cause.'),
    ('You get a flat-rate price', 'One written price before any work starts. No hourly billing and no surprise add-ons.'),
    ('We fix it and clean up', 'We do the work, test the system, handle any permits and leave your yard the way we found it.'),
]

WHY = [
    ('award', 'A decade on East Texas soil', 'From sandy Polk County ground to Rusk County clay, we know what each soil needs and which systems last.'),
    ('shield', 'Licensed, insured and permit-ready', 'TCEQ-licensed installer and site evaluator. We file the permits so your install passes inspection.'),
    ('tag', 'Straight answers, flat-rate prices', 'We recommend a repair when a repair will hold, and you see the price in writing before we start.'),
    ('clock', 'Fast response, tidy job sites', 'Same-week appointments, 24/7 emergency callouts and a crew that hauls the mess away.'),
]

# Hero video: scene times, captions and chapters are written by scripts/video/make_hero_video.py.
HERO = json.loads((ROOT / 'scripts/video/hero_scenes.json').read_text())
# Short promises under the hero video.
FILM_STEPS = [
    ('calendar', 'Free on-site visit', 'Usually within the same week'),
    ('tag', 'One written price', 'Agreed before any work starts'),
    ('check', 'Fixed and tested', 'Your yard left clean and tidy'),
]

FAQ = [
    ('How much does a new septic system cost in Lufkin or Jasper?',
     'It depends on tank size, whether you need a conventional or aerobic system, how much drainfield your soil requires, and permit fees. '
     'That’s why we price it after a free on-site visit — and the number we give you is flat-rate and in writing.',
     ('/blog/septic-system-costs-east-texas/', 'What drives septic costs in East Texas')),
    ('How should I plan septic system maintenance?',
     'The right maintenance plan depends on your system type, condition and local requirements. We check components, alarms and treatment equipment and explain the recommended service schedule.',
     ('/services/septic-system-maintenance/', 'Explore system maintenance')),
    ('What are the signs my septic system is failing?',
     'Slow drains throughout the house, gurgling pipes, sewage smells, standing water or extra-green grass over the drainfield, and backups in the lowest fixtures. '
     'If you notice any of these, call sooner rather than later — early fixes are smaller fixes.',
     ('/blog/warning-signs-septic-system-failing/', 'See every warning sign')),
    ('Do I need a permit for a new septic system in Angelina County?',
     'Yes. Texas requires a permit and a site evaluation for every new on-site sewage system. '
     'We take care of the soil evaluation, the paperwork and the inspections as part of the job.',
     ('/blog/septic-permits-angelina-county-texas/', 'How the permit process works')),
    ('Do you offer emergency septic service?',
     f'Yes — 24 hours a day, 7 days a week. If your system is backing up, overflowing or pooling in the yard, call {PHONE} '
     'and we’ll get a technician to you, usually the same day.', None),
    ('How soon can you come out?',
     'Most non-emergency jobs are scheduled within the same week. Emergencies are handled the day you call, weekends included.', None),
    ('Should I choose an aerobic or a conventional system?',
     'It depends on your lot size, your soil and how much drainfield fits. Sandy soil often supports a conventional system; '
     'heavy clay or a tight lot usually calls for aerobic treatment. We’ll walk you through both, with real costs and upkeep.',
     ('/blog/aerobic-vs-conventional-septic-systems/', 'Compare aerobic and conventional')),
    ('Do you charge for estimates?',
     'No. Estimates are free with no obligation, and you get a flat-rate price in writing before any work begins.', None),
]

GUIDES = [
    ('/blog/septic-system-costs-east-texas/', '/wp-content/uploads/2026/07/Elite-septic-services-opt-768x384.webp'),
    ('/blog/warning-signs-septic-system-failing/', '/wp-content/uploads/2026/08/Septic-tank-repair-opt-768x430.webp'),
    ('/blog/septic-inspection-before-buying-home-lufkin/', '/wp-content/uploads/2026/07/Septic-Inspection-2-opt.webp'),
]


def _guide_meta(path: str) -> tuple[str, str]:
    src = ROOT / 'source' / path.strip('/') / 'index.html'
    soup = BeautifulSoup(src.read_text(), 'lxml')
    title = (soup.find('meta', attrs={'property': 'og:title'}) or {}).get('content') or soup.title.string
    title = re.sub(r'\s*\|\s*Elite Septic.*$', '', title).strip()
    desc = (soup.find('meta', attrs={'name': 'description'}) or {}).get('content', '')
    return title, desc


def faq_schema() -> str:
    data = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a, _ in FAQ]}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def section_head(eyebrow: str, title: str, lead: str = '') -> str:
    return (f'<div class="section-head"><p class="eyebrow">{e(eyebrow)}</p><h2>{e(title)}</h2>'
            + (f'<div class="prose"><p>{lead}</p></div>' if lead else '') + '</div>')


def build_home_main(bg: str | None, reviews_html: str, quote_button, home_stats, home_gallery) -> str:
    stars = f'<span class="stars" role="img" aria-label="5 stars">{icon("star") * 5}</span>'
    style = hero_style(bg)
    film_steps = ''.join(f'<li>{icon(i)}<strong>{t}</strong><span>{d}</span></li>' for i, t, d in FILM_STEPS)
    hero = f'''<section class="hero hero--form hero--home"{style}>
  <div class="wrap hero__in">
    <div class="hero__content">
      <p class="hero__pill">{icon("shield")}Locally owned · Licensed &amp; insured · TCEQ certified</p>
      <h1>Septic Tank Services in Lufkin &amp; Jasper, TX</h1>
      <div class="hero__lead"><p>Installs, repairs, inspections and maintenance from a local, licensed crew. You get a flat-rate price in writing before we start — and a real person on the phone, day or night.</p></div>
      <p class="hero__phone">Call or text <a href="{TEL}">{PHONE}</a></p>
      <ul class="ticks ticks--light hero__ticks">
        <li>{icon("check")}<span>Free estimates, flat-rate pricing</span></li>
        <li>{icon("check")}<span>Same-week appointments</span></li>
        <li>{icon("check")}<span>24/7 emergency response</span></li>
        <li>{icon("check")}<span>Lufkin, Jasper &amp; 6 counties</span></li>
      </ul>
      <div class="btn-row">{quote_button(cls="btn--primary")}<a class="btn btn--ghost-light" href="{TEL}">{icon("phone")}<span class="lbl-full">{PHONE}</span><span class="lbl-short">Call now</span></a></div>
      <div class="hero__rating"><span class="avatars"><img src="/wp-content/uploads/2026/10/elite-septic-homeowner-avatars.webp" alt="" width="134" height="38"></span>
        <span class="hero__rating-text"><span class="hero__rating-top">{stars}<strong>5.0 on Google</strong></span><small>Trusted by East Texas homeowners for 10+ years</small></span></div>
    </div>
    <div class="film" data-hero-video data-scenes="{e(json.dumps(HERO['scenes'], ensure_ascii=False))}">
      <div class="film__intro"><h2>Septic work done right, start to finish</h2>
        <p>See how our crew installs, repairs and inspects septic systems.</p></div>
      <figure class="film__screen">
        <video muted loop playsinline preload="none" width="1280" height="720" poster="/assets/video/hero-septic-poster.webp?v={ASSET_VERSION}" aria-label="Narrated tour of our septic installation, repair, inspection and emergency work"><source src="/assets/video/hero-septic.mp4?v={ASSET_VERSION}" type="video/mp4"></video>
        <figcaption data-video-caption>{e(HERO['scenes'][0][1])}</figcaption>
        <button class="film__toggle" type="button" data-video-toggle aria-label="Play video">{icon("play", "i i-play")}{icon("pause", "i i-pause")}</button>
        <button class="film__sound" type="button" data-video-sound aria-pressed="false">{icon("volume-off", "i i-off")}{icon("volume", "i i-on")}<span data-video-sound-label>Play with sound</span></button>
        <span class="film__bar" aria-hidden="true"><i data-video-bar></i></span>
      </figure>
      <ul class="film__steps">{film_steps}</ul>
    </div>
  </div>
</section>'''

    about = f'''<section class="section"><div class="wrap"><div class="split split--media-left">
  <div class="media media--inset">
    <figure class="figure media__main"><img src="{_img('/wp-content/uploads/2026/08/Emergency-septic-maintance-opt.webp', '1024x')}" alt="Elite Septic technician servicing a septic tank in East Texas" loading="lazy" decoding="async" width="1024" height="576"></figure>
    <figure class="figure media__inset"><img src="/wp-content/uploads/2026/08/Elite-septic-owner-opt-244x300.webp" alt="Damon Malnar, owner of Elite Septic Service" loading="lazy" decoding="async" width="244" height="300"></figure>
  </div>
  <div class="split__body">
    <p class="eyebrow">Who we are</p>
    <h2>A local septic company that treats your yard like its own</h2>
    <div class="prose"><p>Elite Septic Service is locally owned and based in Lufkin. For more than 10 years we’ve installed, repaired and maintained septic systems across Lufkin, Jasper and the surrounding East Texas counties.</p>
    <p>Soil changes a lot from one county to the next, and it decides which system works and how long it lasts. We size every job for the ground it sits in, explain your options in plain English, and quote one flat price before any work begins.</p></div>
    <ul class="ticks">
      <li>{icon("check")}<span>Licensed, insured and TCEQ certified</span></li>
      <li>{icon("check")}<span>Free estimates with flat-rate, written pricing</span></li>
      <li>{icon("check")}<span>Same-week appointments, 24/7 emergencies</span></li>
      <li>{icon("check")}<span>The crew that quotes your job is the crew that does it</span></li>
    </ul>
    <div class="btn-row">{quote_button()}<a class="btn btn--outline" href="/about/">About our team{icon("arrow-right")}</a></div>
  </div>
</div></div></section>'''

    cards = ''.join(f'''<article class="card card--media is-linked"><figure class="figure card__media"><img src="{_img(img)}" alt="{e(t)}" loading="lazy" decoding="async" width="768" height="502"></figure>
  <div class="card__body"><h3 class="card__title"><a href="{h}" class="card__link">{e(t)}</a></h3><p>{e(d)}</p><span class="card__more">Learn more {icon("arrow-right")}</span></div></article>'''
                    for t, h, img, d in SERVICES)
    services = f'''<section class="section section--center"><div class="wrap">
  {section_head("Our services", "Every part of your septic system, handled by one crew", "From a brand-new install to a 2 a.m. backup — tank, lines and drainfield. One call, one local team.")}
  <div class="grid grid--3">{cards}</div>
  <div class="btn-row center"><a class="btn btn--outline" href="/services/">View all services{icon("arrow-right")}</a>{quote_button()}</div>
</div></section>'''

    steps = ''.join(f'<article class="card card--step"><div class="card__body"><span class="step-num">0{i}</span><h3 class="card__title">{e(t)}</h3><p>{e(d)}</p></div></article>'
                    for i, (t, d) in enumerate(STEPS, 1))
    how = f'''<section class="section section--soft section--center"><div class="wrap">
  {section_head("How it works", "Getting your septic sorted is simple", "No mystery pricing and no waiting weeks for a call-back. Here’s what happens after you reach out.")}
  <div class="grid grid--4 grid--steps">{steps}</div>
</div></section>'''

    feats = ''.join(f'<div class="feature"><span class="feature__ic">{icon(ic)}</span><div><h3 class="feature__title">{e(t)}</h3><p>{e(d)}</p></div></div>' for ic, t, d in WHY)
    why = f'''<section class="section"><div class="wrap"><div class="split">
  <div class="split__body">
    <p class="eyebrow">Why choose us</p>
    <h2>Why Lufkin &amp; Jasper homeowners call Elite Septic</h2>
    <div class="feature-list">{feats}</div>
    <div class="btn-row">{quote_button()}</div>
  </div>
  <div class="media"><figure class="figure media__main"><img src="{_img('/wp-content/uploads/2026/07/Elite-septic-3-opt.webp', '729x')}" alt="Elite Septic technician walking customers through a septic installation plan" loading="lazy" decoding="async" width="729" height="1024"></figure></div>
</div></div></section>'''

    emergency = f'''<section class="section emergency">
  <div class="wrap emergency__in">
    <div class="emergency__text">
      <p class="emergency__badge"><span class="emergency__dot" aria-hidden="true"></span>24/7 emergency line</p>
      <h2>Septic emergency? We answer 24/7.</h2>
      <p>Sewage backing up, water pooling in the yard or a smell you can’t ignore? Call now — a real person answers, and a technician can often be there the same day.</p>
      <ul class="emergency__signs"><li>{icon("alert")}Sewage backing up indoors</li><li>{icon("alert")}Alarm that won’t stop</li><li>{icon("alert")}Wet, smelly ground over the tank</li></ul>
    </div>
    <div class="emergency__card">
      <p class="emergency__card-label">Call now — a real person answers</p>
      <a class="emergency__phone" href="{TEL}">{icon("phone")}{PHONE}</a>
      <p class="emergency__note">{icon("clock")}Day or night · often on site the same day</p>
      {quote_button("Get Emergency Help", "Emergency Septic Service", "btn--outline btn--block")}
    </div>
  </div>
</section>'''

    area_cards = ''.join(f'<article class="card is-linked"><div class="card__body"><span class="card__ic">{icon("pin")}</span><h3 class="card__title"><a href="{h}" class="card__link">{e(n)}</a></h3><p>{e(d)}</p><span class="card__more">Learn more {icon("arrow-right")}</span></div></article>'
                         for n, h, d in AREAS)
    areas = f'''<section class="section section--soft section--center"><div class="wrap">
  {section_head("Service areas", "Septic service across Lufkin, Jasper & East Texas", "Two cities and six counties, served from one local yard — so a real technician shows up, not a dispatcher from three hours away.")}
  <div class="grid grid--4">{area_cards}</div>
  <div class="btn-row center"><a class="btn btn--outline" href="/service-areas/">See the full service area{icon("arrow-right")}</a></div>
</div></section>'''

    revs = f'''<section class="section section--reviews section--center"><div class="wrap">
  {section_head("Reviews", "Rated 5.0 by East Texas homeowners", "29 verified Google reviews. Most say the same three things: we showed up on time, the price was straight, and the job was done right.")}
  {reviews_html}
  <p class="center"><a class="text-link" href="https://www.google.com/search?q=Elite+Septic+Service+Lufkin+TX+reviews" target="_blank" rel="noopener">Read all reviews on Google {icon("arrow-right")}</a></p>
</div></section>'''

    faq_items = []
    for n, (q, a, link) in enumerate(FAQ):
        more = f' <a href="{link[0]}">{e(link[1])} →</a>' if link else ''
        faq_items.append(f'<details class="faq__item"{" open" if n == 0 else ""}><summary><span>{e(q)}</span><span class="faq__icon" aria-hidden="true"></span></summary>'
                         f'<div class="faq__a"><p>{e(a)}{more}</p></div></details>')
    faq = f'''<section class="section section--faq" id="faq"><div class="wrap faq-layout">
  <div class="faq-layout__head">{section_head("FAQ", "Questions we hear every week", "Straight answers to what East Texas homeowners ask us most.")}
    <div class="faq-help"><p><strong>Still have a question?</strong> Call us — a real person answers, 24/7.</p>
    <a class="btn btn--outline" href="{TEL}">{icon("phone")}{PHONE}</a></div></div>
  <div class="faq-layout__body"><div class="faq">{"".join(faq_items)}</div></div></div></section>'''

    gcards = []
    for href, img in GUIDES:
        title, desc = _guide_meta(href)
        gcards.append(f'''<article class="card card--post"><a class="card__media" href="{href}" tabindex="-1" aria-hidden="true"><img src="{img}" alt="" loading="lazy" decoding="async" width="768" height="432"></a>
  <div class="card__body"><h3 class="card__title"><a href="{href}">{e(title)}</a></h3><p>{e(desc)}</p><span class="card__more">Read the guide {icon("arrow-right")}</span></div></article>''')
    guides = f'''<section class="section section--soft"><div class="wrap">
  <div class="section-head section-head--row"><div><p class="eyebrow">Septic guides</p><h2>Straight answers from our crew</h2></div>
  <a class="text-link" href="/blog/">All septic guides {icon("arrow-right")}</a></div>
  <div class="grid grid--3 grid--posts">{"".join(gcards)}</div>
</div></section>'''

    estimate = f'''<section class="section section--soft" id="estimate">
  <div class="wrap convert">
    <div class="convert__info">
      <div class="section-head"><p class="eyebrow">Easy booking</p><h2>Book your free visit in under a minute</h2>
      <div class="prose"><p>Tell us what’s happening and we’ll call you back — usually the same day. Need help right now? Call <a href="{TEL}">{PHONE}</a>, we answer 24/7.</p></div></div>
      <ul class="convert__points">
        <li><span>{icon("message")}</span><div><strong>1. Send a short request</strong><p>Your name, phone number and a day that suits you. That’s all we need.</p></div></li>
        <li><span>{icon("phone")}</span><div><strong>2. We call you back</strong><p>Usually the same day, with a ballpark and an appointment time.</p></div></li>
        <li><span>{icon("tag")}</span><div><strong>3. Flat-rate price in writing</strong><p>Agreed before any work starts. No hourly surprises.</p></div></li>
      </ul>
      <a class="call-card" href="{TEL}"><span class="call-card__ic">{icon("phone")}</span><span><small>Prefer to talk? We answer 24/7</small><strong>{PHONE}</strong></span></a>
    </div>
    <div class="convert__form">{quote_form('', 'card', 'Book a Free Estimate', 'Only your name and phone are required. We usually call back the same day.')}</div>
  </div>
</section>'''

    return '\n'.join([hero, trust_strip(), estimate, about, home_stats(), services, home_gallery(), how, why, emergency, areas, revs, faq, guides])
