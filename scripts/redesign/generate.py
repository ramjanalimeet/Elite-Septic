#!/usr/bin/env python3
"""Rebuild every public page from the mirrored WordPress source with the new design.

Reads   source/**/index.html  (original Elementor/WordPress export, used as the content source)
Writes  <path>/index.html     (clean, fast, framework-free pages using /assets/site.css + /assets/site.js)

Run from the repository root:  python3 -m scripts.redesign.generate
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from bs4 import BeautifulSoup, NavigableString, Tag

from .icons import icon
from .content_policy import RETIRED_PATHS, apply_business_copy
from .heroes import hero_art
from .site import contact_href, hero_style
from .site import (AREAS, NOT_SURE, PHONE, SERVICE_BY_KEY, SERVICE_BY_SLUG, SERVICES, SITE, TEL, e, footer, head,
                   header, quote_form, trust_strip)

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'source'

# --------------------------------------------------------------------------------------------- helpers


def is_container(el) -> bool:
    return isinstance(el, Tag) and el.get('data-element_type') == 'container'


def wtype(el) -> str:
    return (el.get('data-widget_type') or '').replace('.default', '') if isinstance(el, Tag) else ''


def kids(el: Tag) -> list[Tag]:
    """Direct Elementor children (containers or widgets), skipping wrapper divs."""
    out = []
    for c in el.children:
        if not isinstance(c, Tag):
            continue
        if is_container(c) or wtype(c):
            out.append(c)
        else:
            out.extend(kids(c))
    return out


def text(el) -> str:
    return re.sub(r'\s+', ' ', el.get_text(' ', strip=True)).strip() if el else ''


def classes(el) -> list[str]:
    return el.get('class') or [] if isinstance(el, Tag) else []


def local_exists(src: str) -> bool:
    if not src or not src.startswith('/'):
        return False
    return (ROOT / src.split('?')[0].lstrip('/')).exists()


def fix_img_src(src: str) -> str | None:
    """Return a local image path that exists, falling back to the unsized original."""
    if not src:
        return None
    src = src.split('?')[0]
    if local_exists(src):
        return src
    m = re.match(r'(.*)-\d+x\d+(\.\w+)$', src)
    if m and local_exists(m.group(1) + m.group(2)):
        return m.group(1) + m.group(2)
    return None


def svg_of(el: Tag) -> str:
    svg = el.find('svg') if el else None
    if not svg:
        return ''
    svg = BeautifulSoup(str(svg), 'lxml').find('svg')
    for a in ('class', 'width', 'height', 'style'):
        svg.attrs.pop(a, None)
    svg['aria-hidden'] = 'true'
    svg['focusable'] = 'false'
    return str(svg)


ALLOWED = {'p', 'a', 'strong', 'b', 'em', 'i', 'ul', 'ol', 'li', 'br', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
           'h2', 'h3', 'h4', 'h5', 'blockquote', 'figure', 'figcaption', 'img', 'span', 'sup', 'sub', 'caption', 'div',
           'code', 'small', 'hr', 'dl', 'dt', 'dd', 'cite', 'abbr'}


def clean_html(el: Tag) -> str:
    """Sanitise rich text from the source into plain semantic HTML."""
    el = BeautifulSoup(str(el), 'lxml').body or el
    for bad in el.find_all(['script', 'style', 'svg', 'noscript', 'form', 'iframe', 'button', 'input']):
        bad.decompose()
    for t in el.find_all(True):
        if t.name not in ALLOWED:
            t.unwrap()
            continue
        keep = {}
        if t.name == 'a' and t.get('href'):
            keep['href'] = re.sub(r'^/bookings/', '/contact/', t['href'])
            if t['href'].startswith('http') and 'elitesepticservice' not in t['href']:
                keep['rel'] = 'noopener'
                keep['target'] = '_blank'
        if t.name == 'img':
            src = fix_img_src(t.get('data-src') or t.get('src') or '')
            if not src:
                t.decompose()
                continue
            keep = {'src': src, 'alt': t.get('alt', ''), 'loading': 'lazy', 'decoding': 'async'}
            for a in ('width', 'height'):
                if t.get(a):
                    keep[a] = t[a]
        if t.name in ('td', 'th') and t.get('colspan'):
            keep['colspan'] = t['colspan']
        t.attrs = keep
    for t in el.find_all(['span', 'div']):
        if t.next_sibling is not None and isinstance(t.next_sibling, Tag) and t.next_sibling.name in ('span', 'div'):
            t.insert_after(' · ' if t.name == 'span' else ' ')
        t.unwrap()
    html = el.decode_contents() if el.name == 'body' else str(el)
    html = re.sub(r'<p>\s*(&nbsp;|\xa0)?\s*</p>', '', html)
    for tbl in re.findall(r'<table>.*?</table>', html, flags=re.S):
        html = html.replace(tbl, f'<div class="table-wrap">{tbl}</div>', 1)
    return html.strip()


def rich(el: Tag) -> str:
    """Text-editor widget body as paragraphs."""
    body = el.select_one('.elementor-widget-container') or el
    html = clean_html(body)
    html = re.sub(r'^<div[^>]*>|</div>$', '', html).strip()
    if html and not re.match(r'^\s*<(p|ul|ol|h\d|div|table|figure|blockquote)', html):
        html = f'<p>{html}</p>'
    return html


# ------------------------------------------------------------------------------------------- widgets

def heading_tag(w: Tag) -> tuple[str, str]:
    h = w.find(re.compile(r'^h[1-6]$|^p$|^div$'), class_=re.compile('elementor-heading-title')) or w
    tag = h.name if h.name and re.match(r'h[1-6]', h.name) else 'p'
    return tag, text(h)


def heading_html(w: Tag) -> str:
    h = w.find(class_=re.compile('elementor-heading-title')) or w
    a = h.find('a')
    inner = e(text(h))
    if a and a.get('href'):
        inner = f'<a href="{e(a["href"])}">{inner}</a>'
    return inner


def iconbox(w: Tag) -> dict:
    title_el = w.select_one('.elementor-icon-box-title')
    desc_el = w.select_one('.elementor-icon-box-description')
    link = None
    a = w.select_one('.elementor-icon-box-title a, a.elementor-icon')
    if a and a.get('href'):
        link = a['href']
    tag = title_el.name if title_el and re.match(r'h[1-6]', title_el.name or '') else 'h3'
    return {'title': text(title_el), 'desc': text(desc_el), 'desc_html': clean_html(desc_el) if desc_el else '',
            'svg': svg_of(w.select_one('.elementor-icon-box-icon')), 'link': link, 'tag': tag}


def is_eyebrow(w: Tag) -> bool:
    if wtype(w) != 'icon-box':
        return False
    b = iconbox(w)
    return bool(b['title']) and not b['desc'] and len(b['title']) < 48


def button(w: Tag) -> dict:
    a = w.find('a')
    return {'href': (a.get('href') if a else '') or '#', 'label': text(a or w)}


PAGE = {'service': '', 'path': '/'}
FORM_EVERYWHERE = ('/', '/contact/')


def desk_only() -> str:
    """Class that hides an inline form on phones for sub-pages."""
    return '' if PAGE['path'] in FORM_EVERYWHERE else ' desk-only'


def quote_button(label: str = 'Get a Free Estimate', service: str = '', cls: str = 'btn--primary', size: str = '') -> str:
    service = service or PAGE['service']
    ds = f' data-service="{e(service)}"' if service else ''
    short = 'Free Estimate' if label == 'Get a Free Estimate' else ('Emergency Help' if 'Emergency' in label else label)
    return (f'<a class="btn {cls}{(" " + size) if size else ""}" href="{e(contact_href(service))}" data-quote{ds}>'
            f'<span class="lbl-full">{e(label)}</span><span class="lbl-short">{e(short)}</span>{icon("arrow-right")}</a>')


def btn_html(b: dict, primary: bool = True, light: bool = False) -> str:
    href, label = b['href'], b['label']
    if href.startswith('/bookings/'):
        href = '/contact/' + href[len('/bookings/'):]
    label = re.sub(r'\s*→\s*$', '', label)
    if href.startswith('tel:'):
        cls = 'btn--ghost-light' if light else 'btn--outline'
        return f'<a class="btn {cls}" href="{e(href)}">{icon("phone")}<span class="lbl-full">{e(label)}</span><span class="lbl-short">Call now</span></a>'
    cls = 'btn--primary' if primary else ('btn--ghost-light' if light else 'btn--outline')
    if href.startswith('/contact/'):
        # Every quote/booking/contact button is the same action: open the estimate popup.
        q = parse_qs(urlparse(href).query)
        svc = SERVICE_BY_KEY.get((q.get('service') or [''])[0], '')
        urgent = 'emergency' in (label + svc).lower()
        return quote_button('Get Emergency Help' if urgent else 'Get a Free Estimate', svc, cls)
    attrs = ''
    return f'<a class="btn {cls}" href="{e(href)}"{attrs}>{e(label)}{icon("arrow-right")}</a>'


def buttons_html(btns: list[dict], light=False) -> str:
    # Primary action first, phone second.
    btns = sorted(btns, key=lambda b: b['href'].startswith('tel:'))
    out = [btn_html(b, primary=(i == 0 and not b['href'].startswith('tel:')), light=light) for i, b in enumerate(btns)]
    return f'<div class="btn-row">{"".join(out)}</div>'


def iconlist(w: Tag, light=False) -> str:
    items = w.select('.elementor-icon-list-item')
    links = [i.find('a') for i in items]
    if items and all(a is not None and a.get('href') for a in links):
        lis = ''.join(f'<li><a href="{e(a["href"])}">{e(text(i))}{icon("arrow-right")}</a></li>'
                      for i, a in zip(items, links))
        return f'<ul class="link-list">{lis}</ul>'
    lis = ''.join(f'<li>{icon("check")}<span>{e(text(i))}</span></li>' for i in items)
    return f'<ul class="ticks{" ticks--light" if light else ""}">{lis}</ul>'


def image(w: Tag, eager=False, cls='') -> str:
    img = w.find('img')
    if not img:
        return ''
    src = fix_img_src(img.get('data-src') or img.get('src'))
    if not src:
        return ''
    attrs = f'src="{e(src)}" alt="{e(img.get("alt", ""))}"'
    srcset = img.get('data-srcset') or img.get('srcset')
    if srcset:
        parts = [p.strip() for p in srcset.split(',') if p.strip() and local_exists(p.strip().split()[0])]
        if parts:
            attrs += f' srcset="{e(", ".join(parts))}" sizes="(max-width: 760px) 100vw, 640px"'
    for a in ('width', 'height'):
        if img.get(a):
            attrs += f' {a}="{e(img[a])}"'
    attrs += ' fetchpriority="high"' if eager else ' loading="lazy" decoding="async"'
    cap = w.find('figcaption')
    pic = f'<img {attrs}>'
    if cap and text(cap):
        return f'<figure class="figure {cls}">{pic}<figcaption>{e(text(cap))}</figcaption></figure>'
    return f'<figure class="figure {cls}">{pic}</figure>'


def accordion(w: Tag) -> str:
    items = []
    for it in w.select('.elementor-accordion-item'):
        q = text(it.select_one('.elementor-accordion-title, .elementor-tab-title'))
        a = it.select_one('.elementor-tab-content')
        items.append((q, rich(a) if a else ''))
    if not items:  # nested accordion
        for d in w.select('details'):
            s = d.find('summary')
            q = text(s.select_one('.e-n-accordion-item-title-text') or s)
            body = BeautifulSoup(str(d), 'lxml').find('details')
            body.find('summary').decompose()
            items.append((q, clean_html(body)))
    out = []
    for n, (q, a) in enumerate(items):
        a = a if a.strip().startswith('<') else f'<p>{a}</p>'
        out.append(f'<details class="faq__item"{" open" if n == 0 else ""}><summary><span>{e(q)}</span>'
                   f'<span class="faq__icon" aria-hidden="true"></span></summary><div class="faq__a">{a}</div></details>')
    return f'<div class="faq">{"".join(out)}</div>'


def reviews(w: Tag) -> str:
    cards = []
    for r in w.select('.ti-review-item'):
        name = text(r.select_one('.ti-name'))
        body = text(r.select_one('.ti-review-content, .ti-review-text-container'))
        if not name or not body:
            continue
        initials = ''.join(p[0] for p in name.split()[:2]).upper()
        stars = icon('star') * 5
        cards.append(f'<figure class="review"><div class="review__stars" role="img" aria-label="5 out of 5 stars">{stars}</div>'
                     f'<blockquote>“{e(body)}”</blockquote><figcaption><span class="review__avatar" aria-hidden="true">{e(initials)}</span>'
                     f'<span><strong>{e(name)}</strong><small>Google review</small></span></figcaption></figure>')
    summary = ('<div class="reviews-summary"><div class="reviews-summary__score">5.0</div><div><div class="review__stars">'
               + icon('star') * 5 + '</div><p><strong>Excellent</strong> · based on 29 Google reviews</p></div></div>')
    return f'{summary}<div class="reviews" data-reviews>{"".join(cards)}</div>'


# One photo per article, chosen from the site's own job photos to match the topic. The blog
# index, related-article rows, the author page and each article header all read from here.
POST_PHOTOS = {
    'septic-system-costs-east-texas': ('2026/07/Elite-septic-3-opt',
        'Elite Septic technician walking homeowners through a septic installation plan and price'),
    'warning-signs-septic-system-failing': ('2026/10/Technician-Diagnosing-Septic-Access-Riser-new-opt',
        'Technician diagnosing a septic problem at an open access riser'),
    'septic-permits-angelina-county-texas': ('2026/10/Septic-Installation-at-a-Rural-Home-2-opt',
        'New septic tank and piping laid out for inspection before the system is covered'),
    'aerobic-vs-conventional-septic-systems': ('2026/10/Frame-12-opt',
        'Technician servicing the control panel of an aerobic septic system'),
    'what-size-septic-tank-do-i-need-texas': ('2026/07/Septic-installation-opt',
        'Septic tank set in an excavated trench during a new installation'),
    'what-not-to-flush-septic-system': ('2026/10/Frame-25-opt',
        'Technician running a drain cleaning machine to clear a blocked line'),
    'septic-inspection-before-buying-home-lufkin': ('2026/09/septic-inspection-lufkin-tx-opt',
        'Elite Septic inspector checking an open septic tank in Lufkin, TX'),
    'why-drainfields-fail': ('2026/10/Elite-Septic-owner-measuring-sludge-levels-during-a-septic-tank-inspection-at-an-East-Texas-home-opt',
        'Elite Septic owner measuring sludge levels in a septic tank'),
}
AUTHOR_PHOTO = '/wp-content/uploads/2026/09/Damon-Malnar-300x300.jpg'
_post_info_cache: dict = {}


def post_slug(href: str) -> str:
    m = re.match(r'^(?:https?://[^/]+)?/blog/([^/]+)/?$', href or '')
    return m.group(1) if m and m.group(1) != 'author' else ''


def photo_variant(base: str, width: int) -> tuple[str, int, int]:
    """A resized copy of an upload (WordPress names them name-WxH.webp), with its size."""
    folder = ROOT / 'wp-content/uploads' / base.rsplit('/', 1)[0]
    name = base.rsplit('/', 1)[1]
    for f in sorted(folder.glob(f'{name}-{width}x*.webp')):
        h = re.search(rf'-{width}x(\d+)\.webp$', f.name)
        if h:
            return f'/wp-content/uploads/{base.rsplit("/", 1)[0]}/{f.name}', width, int(h.group(1))
    return f'/wp-content/uploads/{base}.webp', 1600, 900


def post_info(slug: str) -> dict:
    """Photo, date, category and reading time for an article, read from its source page."""
    if slug in _post_info_cache:
        return _post_info_cache[slug]
    info = {'slug': slug, 'date': '', 'category': 'Septic guide', 'minutes': 0, 'photo': None}
    src = SRC / 'blog' / slug / 'index.html'
    if src.exists():
        soup = BeautifulSoup(src.read_text(encoding='utf-8'), 'lxml')
        for w in soup.select('.elementor-widget-text-editor'):
            t = w.get_text(' ', strip=True)
            if re.search(r'20\d\d', t) and '·' in t:
                bits = [b.strip() for b in t.split('·')]
                info['date'] = bits[0]
                if len(bits) > 2:
                    info['category'] = bits[2]
                break
        root = soup.select_one('[data-elementor-type="wp-post"]') or soup
        words = sum(len(w.get_text(' ', strip=True).split()) for w in root.select('.elementor-widget-text-editor'))
        info['minutes'] = max(3, round(words / 230))
    if slug in POST_PHOTOS:
        base, alt = POST_PHOTOS[slug]
        info['photo'] = {'alt': alt, 'sm': photo_variant(base, 768), 'lg': photo_variant(base, 1024)}
    _post_info_cache[slug] = info
    return info


def post_photo(info: dict, sizes: str, eager: bool = False, alt: bool = False) -> str:
    ph = info.get('photo')
    if not ph:
        return ''
    (sm, sw, sh), (lg, lw, _) = ph['sm'], ph['lg']
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{e(sm)}" srcset="{e(sm)} {sw}w, {e(lg)} {lw}w" sizes="{sizes}" '
            f'alt="{e(ph["alt"]) if alt else ""}" width="{sw}" height="{sh}" {load} decoding="async">')


def short_date(d: str) -> str:
    return re.sub(r'^(January|February|March|April|May|June|July|August|September|October|November|December)',
                  lambda m: m.group(1)[:3], d)


def post_card(href: str, title: str, excerpt: str = '', feature: bool = False) -> str:
    info = post_info(post_slug(href))
    meta_bits = [b for b in [short_date(info['date']), f'{info["minutes"]} min read' if info['minutes'] else ''] if b]
    meta = (f'<p class="card__meta"><span class="card__cat">{e(info["category"])}</span>'
            f'<span>{" · ".join(e(b) for b in meta_bits)}</span></p>')
    sizes = '(min-width: 980px) 640px, 100vw' if feature else '(min-width: 980px) 380px, (min-width: 600px) 50vw, 85vw'
    byline = (f'<p class="card__by"><img src="{AUTHOR_PHOTO}" alt="" width="32" height="32" loading="lazy">'
              f'<span>Damon Malnar<small>Owner, TCEQ licensed installer</small></span></p>') if feature else ''
    return (f'<article class="card card--post{" card--feature" if feature else ""}">'
            f'<a class="card__media" href="{e(href)}" tabindex="-1" aria-hidden="true">{post_photo(info, sizes)}</a>'
            f'<div class="card__body">{meta}<h3 class="card__title"><a href="{e(href)}">{e(title)}</a></h3>'
            f'{f"<p>{e(excerpt)}</p>" if excerpt else ""}{byline}'
            f'<span class="card__more">Read the guide {icon("arrow-right")}</span></div></article>')


def blog_cards(w: Tag) -> str:
    cards = []
    here = post_slug(PAGE.get('path', ''))
    index = PAGE.get('path') == '/blog/'
    for c in w.select('.elementskit-post-image-card, .elementskit-post-card, .elementskit-blog-block-post'):
        a = c.select_one('.entry-title a') or c.find('a')
        if not a or not post_slug(a['href']) or post_slug(a['href']) == here:
            continue
        ex = c.find('p')
        cards.append(post_card(a['href'], text(a), text(ex) if ex else '', feature=index and not cards))
    if index and cards:
        return f'{cards[0]}<div class="grid grid--3 grid--posts grid--blog">{"".join(cards[1:])}</div>'
    return f'<div class="grid grid--3 grid--posts">{"".join(cards[:3])}</div>'


def loc_grid(w: Tag) -> str:
    cards = []
    for c in w.select('.es-loc-card'):
        region = text(c.select_one('.es-loc-region'))
        a = c.select_one('.es-loc-name a')
        fact = text(c.select_one('.es-loc-fact'))
        chips = ''.join(f'<a class="chip{" is-on" if "is-focus" in classes(x) else ""}" href="{e(x["href"])}">{e(text(x))}</a>'
                        for x in c.select('.es-loc-chip'))
        name = e(text(a)) if a else ''
        href = e(a['href']) if a else '#'
        cards.append(f'<article class="card card--loc"><p class="card__meta">{icon("pin")}{e(region)}</p>'
                     f'<h3 class="card__title"><a href="{href}">{name}</a></h3><p>{e(fact)}</p>'
                     f'<nav class="chips" aria-label="Septic services in {name}">{chips}</nav></article>')
    return f'<div class="grid grid--loc">{"".join(cards)}</div>'


def funfacts(ws: list[Tag]) -> str:
    out = []
    for w in ws:
        num = w.select_one('.number-percentage')
        wrap = w.select_one('.number-percentage-wraper')
        suffix = text(wrap).split(' ', 1)[1] if wrap and ' ' in text(wrap) else ''
        val = (num.get('data-value') if num else '') + suffix.replace(' ', '')
        val = val.replace('4.8', '5.0')  # the source export predates the current Google rating
        out.append(f'<div class="stat"><p class="stat__num">{e(val)}</p><p class="stat__label">{e(text(w.select_one(".funfact-title")))}</p></div>')
    return f'<div class="stats">{"".join(out)}</div>'


def default_service(sec: Tag) -> str:
    for s in sec.find_all('script'):
        m = re.search(r's\.value="([^"]+)"', s.string or '')
        if m:
            return m.group(1)
    return ''


def widget_html(w: Tag, ctx: dict, light=False) -> str:
    t = wtype(w)
    if t == 'heading':
        tag, txt = heading_tag(w)
        if not txt:
            return ''
        if re.fullmatch(r'\d{1,2}', txt):
            return f'<p class="num-badge">{e(txt)}</p>'
        if tag == 'h1':
            ctx['h1'] = True
        return f'<{tag} class="h-{tag}">{heading_html(w)}</{tag}>'
    if t == 'text-editor':
        imgs = w.find_all('img')
        if len(imgs) == 1 and 0 < len(text(w)) < 320 and int(imgs[0].get('width') or 999) <= 160:
            src = fix_img_src(imgs[0].get('src') or '')
            body = BeautifulSoup(str(w), 'lxml')
            body.find('img').decompose()
            photo = f'<img src="{e(src)}" alt="{e(imgs[0].get("alt", ""))}" width="64" height="64" loading="lazy">' if src else ''
            return f'<div class="author-note">{photo}<div class="prose">{rich(body.body)}</div></div>'
        return f'<div class="prose">{rich(w)}</div>' if text(w) or w.find('img') else ''
    if t == 'icon-list':
        return iconlist(w, light)
    if t == 'icon-box':
        b = iconbox(w)
        if not b['desc']:
            return f'<p class="eyebrow{" eyebrow--light" if light else ""}">{e(b["title"])}</p>'
        title = f'<a href="{e(b["link"])}">{e(b["title"])}</a>' if b['link'] else e(b['title'])
        ic = f'<span class="feature__ic">{b["svg"]}</span>' if b['svg'] else ''
        return f'<div class="feature">{ic}<div><h3 class="feature__title">{title}</h3><p>{e(b["desc"])}</p></div></div>'
    if t == 'button':
        return buttons_html([button(w)], light)
    if t == 'image':
        return image(w)
    if t in ('accordion', 'nested-accordion'):
        return accordion(w)
    if t == 'shortcode' or t == 'fluent-form-widget':
        if w.select_one('.ti-review-item'):
            return reviews(w)
        if w.select_one('.es-loc-card'):
            return loc_grid(w)
        if w.find('form'):
            if ctx['path'] in FORM_EVERYWHERE:
                return quote_form(ctx.get('service', ''))
            return (f'<div class="desk-only">{quote_form(ctx.get("service", ""))}</div>'
                    f'<div class="btn-row mobile-only">{quote_button(size="btn--lg")}</div>')
        return ''
    if t == 'elementskit-blog-posts':
        return blog_cards(w)
    if t == 'elementskit-funfact':
        return funfacts([w])
    if t == 'google_maps':
        return map_embed()
    return ''  # divider, html, social-icons, spacer


def map_embed() -> str:
    return ('<div class="map" data-map><iframe title="Elite Septic Service, Lufkin, TX" loading="lazy" '
            'data-src="https://maps.google.com/maps?q=Elite%20Septic%20Service%2C%20Lufkin%2C%20TX&amp;t=m&amp;z=9&amp;output=embed" '
            'referrerpolicy="no-referrer-when-downgrade"></iframe>'
            f'<p class="map__fallback">{icon("pin")}Based in Lufkin · serving Jasper and six East Texas counties</p></div>')


# ------------------------------------------------------------------------------------------- layout

def item_start(w: Tag) -> bool:
    t = wtype(w)
    if t == 'icon-box':
        return bool(iconbox(w)['desc'])
    if t == 'heading':
        tag, _ = heading_tag(w)
        return tag in ('h3', 'h4', 'h5', 'h6', 'p')
    return False


def card_like(c: Tag) -> bool:
    if not is_container(c):
        return False
    ch = kids(c)
    if any(is_container(x) for x in ch) or not ch or len(ch) > 6:
        return False
    types = [wtype(x) for x in ch]
    if any(wtype(x) == 'heading' and heading_tag(x)[0] in ('h1', 'h2') for x in ch) or len(text(c)) > 700:
        return False
    if types.count('image') > 1 or types.count('icon-list'):
        return False
    return ('icon-box' in types and any(iconbox(x)['desc'] for x in ch if wtype(x) == 'icon-box')) or \
        (types.count('heading') >= 1 and 'text-editor' in types)


def render_card(c: Tag, ctx: dict) -> str:
    ch = kids(c)
    img = next((x for x in ch if wtype(x) == 'image'), None)
    ib = next((iconbox(x) for x in ch if wtype(x) == 'icon-box' and iconbox(x)['desc']), None)
    heads = [heading_tag(x)[1] for x in ch if wtype(x) == 'heading']
    btn = next((button(x) for x in ch if wtype(x) == 'button'), None)
    body_html = ''.join(rich(x) for x in ch if wtype(x) == 'text-editor')
    num = ''
    if ib:
        title, desc, svg, link = ib['title'], f'<p>{e(ib["desc"])}</p>', ib['svg'], ib['link']
    else:
        if heads and re.fullmatch(r'\d{1,2}', heads[0]):
            num, heads = heads[0], heads[1:]
        title, desc, svg, link = (heads[0] if heads else ''), body_html, '', None
    m = re.match(r'^(\d{1,2})\.\s+(.*)$', title)
    if m:
        num, title = m.group(1), m.group(2)
    if btn and not btn['href'].startswith('tel:') and not link and not btn['href'].startswith(('/contact', '/bookings')):
        link = btn['href']
    media = image(img, cls='card__media') if img else ''
    if num:
        lead = f'<span class="step-num">{e(num.zfill(2))}</span>'
    elif svg and not media:
        lead = f'<span class="card__ic">{svg}</span>'
    else:
        lead = ''
    t = f'<a href="{e(link)}" class="card__link">{e(title)}</a>' if link else e(title)
    more = f'<span class="card__more">Learn more {icon("arrow-right")}</span>' if link else ''
    extra = ''
    if btn and not link:
        extra = buttons_html([btn])
    kind = ' card--step' if num else (' card--media' if media else '')
    return (f'<article class="card{kind}{" is-linked" if link else ""}">{media}<div class="card__body">{lead}'
            f'<h3 class="card__title">{t}</h3>{desc}{more}{extra}</div></article>')


def grid_cols(n: int) -> str:
    if n % 4 == 0 or n == 4:
        return 'grid--4'
    if n % 3 == 0 or n >= 5:
        return 'grid--3'
    return 'grid--2'


def render_grid(cards: list[Tag], ctx) -> str:
    html = ''.join(render_card(c, ctx) for c in cards)
    steps = 'card--step' in html
    cols = grid_cols(len(cards))
    if steps and len(cards) == 6:
        cols = 'grid--3'
    return f'<div class="grid {cols}{" grid--steps" if steps else ""}">{html}</div>'


def has_image(c: Tag) -> bool:
    return any(wtype(x) == 'image' for x in c.find_all(attrs={'data-widget_type': True}))


def render_media(c: Tag, ctx) -> str:
    """Image column: main image, optional inset image, optional overlay panel."""
    ch = kids(c)
    imgs = [x for x in ch if wtype(x) == 'image']
    panels = [x for x in ch if is_container(x)]
    other = [x for x in ch if not is_container(x) and wtype(x) != 'image']
    out = []
    if imgs:
        out.append(image(imgs[0], cls='media__main'))
    if len(imgs) > 1:
        out.append(image(imgs[1], cls='media__inset'))
    for p in panels:
        inner = render_flow(kids(p), ctx)
        if inner.strip():
            out.append(f'<div class="panel panel--accent">{inner}</div>')
    if other:
        out.append(render_flow(other, ctx))
    return f'<div class="media{" media--inset" if len(imgs) > 1 else ""}">{"".join(out)}</div>'


def render_container(c: Tag, ctx, light=False) -> str:
    return render_nodes(kids(c), ctx, light)


def render_nodes(ch: list[Tag], ctx, light=False) -> str:
    if not ch:
        return ''
    conts = [x for x in ch if is_container(x)]
    widgets = [x for x in ch if not is_container(x)]
    # Button group
    if all(wtype(x) == 'button' for x in ch):
        return buttons_html([button(x) for x in ch], light)
    # Grid of cards
    cardish = [x for x in conts if card_like(x)]
    if len(cardish) >= 2 and len(cardish) == len(conts):
        trailing = ''.join(widget_html(w, ctx, light) for w in widgets)
        return render_grid(cardish, ctx) + trailing
    # Grid of plain icon boxes (no wrappers)
    ibs = [x for x in widgets if wtype(x) == 'icon-box' and iconbox(x)['desc']]
    if not conts and len(ibs) >= 3 and len(ibs) == len(widgets):
        return f'<div class="grid {grid_cols(len(ibs))} grid--features">' + ''.join(
            f'<div class="feature feature--card"><span class="feature__ic">{iconbox(x)["svg"]}</span><div>'
            f'<h3 class="feature__title">{e(iconbox(x)["title"])}</h3><p>{e(iconbox(x)["desc"])}</p></div></div>' for x in ibs) + '</div>'
    if len(ibs) >= 3 and all(wtype(x) in ('icon-box', 'divider', 'heading', 'text-editor', 'button') for x in widgets) and not conts \
            and not any(wtype(x) == 'divider' for x in widgets):
        return render_flow(ch, ctx, light)
    # Split layout: two columns
    if len(conts) == 2 and not widgets:
        a, b = conts
        if has_image(a) and not has_image(b):
            return f'<div class="split split--media-left">{render_media(a, ctx)}<div class="split__body">{render_flow(kids(b), ctx, light)}</div></div>'
        if has_image(b) and not has_image(a):
            return f'<div class="split">{"<div class=split__body>" + render_flow(kids(a), ctx, light) + "</div>"}{render_media(b, ctx)}</div>'
        if min(len(text(a)), len(text(b))) < 140:
            return render_flow(kids(a), ctx, light) + render_flow(kids(b), ctx, light)
        if any(sum(card_like(y) for y in kids(x)) >= 3 for x in (a, b)):
            return render_container(a, ctx, light) + f'<div class="panel panel--note">{render_flow(kids(b), ctx, light)}</div>'
        return f'<div class="split split--even"><div class="panel">{render_flow(kids(a), ctx, light)}</div><div class="panel">{render_flow(kids(b), ctx, light)}</div></div>'
    # Funfacts row
    if conts and all(all(wtype(y) == 'elementskit-funfact' for y in kids(x)) for x in conts):
        return funfacts([y for x in conts for y in kids(x)])
    return render_flow(ch, ctx, light)


def render_flow(nodes: list[Tag], ctx, light=False) -> str:
    """Render a vertical sequence of nodes; groups items separated by dividers into a list."""
    if any(wtype(n) == 'divider' for n in nodes):
        return render_divided(nodes, ctx, light)
    out = []
    i = 0
    while i < len(nodes):
        n = nodes[i]
        # Consecutive buttons → one row
        if wtype(n) == 'button':
            group = []
            while i < len(nodes) and wtype(nodes[i]) == 'button':
                group.append(button(nodes[i]))
                i += 1
            out.append(buttons_html(group, light))
            continue
        if wtype(n) == 'elementskit-funfact':
            group = []
            while i < len(nodes) and wtype(nodes[i]) == 'elementskit-funfact':
                group.append(nodes[i])
                i += 1
            out.append(funfacts(group))
            continue
        out.append(render_container(n, ctx, light) if is_container(n) else widget_html(n, ctx, light))
        i += 1
    return ''.join(out)


def render_divided(nodes, ctx, light=False) -> str:
    segs, cur = [], []
    for n in nodes:
        if wtype(n) == 'divider':
            segs.append(cur)
            cur = []
        else:
            cur.append(n)
    segs.append(cur)
    first = segs[0]
    start = next((i for i, n in enumerate(first) if item_start(n)), len(first))
    intro, items = first[:start], ([first[start:]] if first[start:] else []) + segs[1:]
    trailing = []
    if items:
        last = items[-1]
        # Anything after the item's own heading/text (e.g. a CTA row) is trailing content.
        k = 1
        while k < len(last) and not is_container(last[k]) and wtype(last[k]) in ('text-editor', 'icon-list', 'image'):
            k += 1
        items[-1], trailing = last[:k], last[k:]
    rendered = []
    feature_mode = all(len(it) == 1 and wtype(it[0]) == 'icon-box' for it in items if it)
    for it in items:
        if not it:
            continue
        if feature_mode:
            rendered.append(widget_html(it[0], ctx, light))
        else:
            rendered.append(f'<div class="info-item">{render_flow(it, ctx, light)}</div>')
    cls = 'feature-list' if feature_mode else 'info-list'
    return render_flow(intro, ctx, light) + f'<div class="{cls}">{"".join(rendered)}</div>' + render_flow(trailing, ctx, light)


def section_head(nodes: list[Tag], ctx, light=False) -> tuple[str, list[Tag]]:
    """Pull eyebrow + h2 + intro text off the front of a section."""
    head_nodes = []
    i = 0
    if i < len(nodes) and is_eyebrow(nodes[i]):
        head_nodes.append(nodes[i])
        i += 1
    if i < len(nodes) and wtype(nodes[i]) == 'heading' and heading_tag(nodes[i])[0] in ('h2', 'h1'):
        head_nodes.append(nodes[i])
        i += 1
        if i < len(nodes) and wtype(nodes[i]) == 'text-editor':
            head_nodes.append(nodes[i])
            i += 1
    else:
        return '', nodes
    return f'<div class="section-head">{render_flow(head_nodes, ctx, light)}</div>', nodes[i:]


# ------------------------------------------------------------------------------------------- sections

def hero_image(soup_text: str) -> str | None:
    m = re.search(r'/wp-content/uploads/es-hero/hero-[\w-]+-d-\d+\.webp', soup_text)
    return m.group(0) if m and local_exists(m.group(0)) else None


def breadcrumbs(path: str, title: str) -> str:
    if path == '/':
        return ''
    names = {'/services/': 'Services', '/service-areas/': 'Service Areas', '/blog/': 'Blog', '/lufkin-tx/': 'Lufkin, TX',
             '/jasper-tx/': 'Jasper, TX'}
    for n, h, _ in AREAS:
        names[h] = n
    parts = [p for p in path.strip('/').split('/') if p]
    crumbs = ['<li><a href="/">Home</a></li>']
    acc = '/'
    for p in parts[:-1]:
        acc += p + '/'
        if acc in names:
            crumbs.append(f'<li><a href="{acc}">{e(names[acc])}</a></li>')
    crumbs.append(f'<li aria-current="page">{e(title)}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(crumbs)}</ol></nav>'


def short_title(path: str, h1: str) -> str:
    slug = path.strip('/').split('/')[-1] if path != '/' else ''
    if slug in SERVICE_BY_SLUG:
        return SERVICE_BY_SLUG[slug]
    return h1 if len(h1) < 60 else h1[:57] + '…'


def render_hero(sec: Tag, ctx: dict, bg: str | None) -> str:
    ch = kids(sec)
    conts = [x for x in ch if is_container(x)]
    form_col = next((c for c in conts if 'es-hero-form' in classes(c) or c.find('form')), None)
    content = [x for x in conts if x is not form_col]
    nodes = []
    for c in content:
        nodes.extend(kids(c))
    nodes.extend([x for x in ch if not is_container(x)])
    ctx['service'] = default_service(sec) or ctx.get('service', '')
    eyebrow = ''
    body = []
    btns = []
    h1 = ''
    for n in nodes:
        t = wtype(n)
        if is_container(n):
            inner = kids(n)
            if all(wtype(x) == 'button' for x in inner):
                btns.extend(button(x) for x in inner)
            continue
        if t == 'icon-box' and not eyebrow and is_eyebrow(n):
            eyebrow = iconbox(n)['title']
        elif t == 'heading':
            tag, txt = heading_tag(n)
            if not h1:
                h1 = txt
            else:
                body.append(f'<p class="hero__sub">{e(txt)}</p>')
        elif t == 'text-editor':
            body.append(f'<div class="hero__lead">{rich(n)}</div>')
        elif t == 'icon-list':
            body.append(iconlist(n, light=True))
        elif t == 'button':
            btns.append(button(n))
    ctx['h1_text'] = h1
    has_rating = 'serving East Texas' in text(sec) and '★' in text(sec)
    stars = f'<span class="stars" role="img" aria-label="5 stars">{icon("star") * 5}</span>'
    sub_line = '10+ years serving East Texas' if has_rating else '29 reviews · Licensed &amp; insured'
    rating = (f'<div class="hero__rating"><span class="avatars"><img src="/wp-content/uploads/2026/10/elite-septic-homeowner-avatars.webp" alt="" width="134" height="38"></span>'
              f'<span class="hero__rating-text"><span class="hero__rating-top">{stars}<strong>5.0 on Google</strong></span><small>{sub_line}</small></span></div>')
    form = ''
    if form_col or ctx.get('force_form'):
        title = 'Get a free estimate'
        sub = 'Flat-rate quote. Usually a same-day call-back.'
        if form_col:
            hs = [heading_tag(x)[1] for x in kids(form_col) if wtype(x) == 'heading']
            ts = [text(x) for x in kids(form_col) if wtype(x) == 'text-editor']
            title = hs[0] if hs else title
            sub = ts[0] if ts else sub
        inner = quote_form(ctx.get('service', ''), 'hero', title, sub)
        form = f'<div class="hero__form{desk_only()}">{inner}</div>'
    style = hero_style(bg)
    crumbs = breadcrumbs(ctx['path'], short_title(ctx['path'], h1))
    btn_html = buttons_html(btns, light=True) if btns else buttons_html(
        [{'href': '/contact/', 'label': 'Get a Free Estimate'}, {'href': TEL, 'label': f'Call {PHONE}'}], light=True)
    return f'''<section class="hero{" hero--art" if bg and bg.startswith("/assets/hero/") else ""}{" hero--form" if form else ""}{" hero--mform" if form and not desk_only() else ""}"{style}>
  <div class="wrap hero__in">
    <div class="hero__content">
      {crumbs}
      {f'<p class="eyebrow eyebrow--light">{e(eyebrow)}</p>' if eyebrow else (f'<p class="hero__pill">{icon("shield")}Locally owned · Licensed &amp; insured · TCEQ certified</p>' if ctx['path'] == '/' else '')}
      <h1>{e(h1)}</h1>
      {''.join(body)}
      {btn_html}
      {rating}
    </div>
    {form}
  </div>
</section>'''


def is_trust_image(sec: Tag) -> bool:
    imgs = sec.find_all('img')
    return len(kids(sec)) == 1 and imgs and 'Trust-1' in (imgs[0].get('src') or imgs[0].get('data-src') or '')


def is_trust_grid(sec: Tag) -> bool:
    ws = sec.find_all(attrs={'data-widget_type': True})
    return 3 <= len(ws) <= 4 and all(wtype(w) == 'icon-box' for w in ws) and '24/7' in text(sec)


def is_cta(sec: Tag) -> bool:
    if sec.find('img') or sec.find('form') or sec.select_one('.elementor-accordion, details'):
        return False
    heads = [heading_tag(w)[1] for w in sec.find_all(attrs={'data-widget_type': 'heading.default'})]
    btns = sec.find_all(attrs={'data-widget_type': 'button.default'})
    return len(heads) == 1 and bool(btns) and len(sec.find_all(attrs={'data-widget_type': True})) <= 9


GALLERY = [
    ('/wp-content/uploads/2026/07/Elite-septic-installation-opt-1024x670.webp', 'Concrete septic tank being set during a new installation', 'New installation'),
    ('/wp-content/uploads/2026/10/Technician-Diagnosing-Septic-Access-Riser-new-opt-1024x573.webp', 'Technician diagnosing a septic access riser', 'Repair diagnosis'),
    ('/wp-content/uploads/2026/10/Elite-Septic-owner-measuring-sludge-levels-during-a-septic-tank-inspection-at-an-East-Texas-home-opt-1024x573.webp', 'Measuring sludge levels during a septic inspection', 'Tank inspection'),
    ('/wp-content/uploads/2026/09/Sewer-line-repair-opt-1024x669.webp', 'Sewer line being repaired in an open trench', 'Sewer line repair'),
    ('/wp-content/uploads/2026/10/Septic-Tank-Installation-in-Progress-1-opt-1024x573.webp', 'Septic tank installation in progress', 'Tank installation'),
    ('/wp-content/uploads/2026/08/Elite-septic-team-opt-1024x477.webp', 'The Elite Septic crew in front of a service truck', 'Our local crew'),
]


def home_stats() -> str:
    items = [('10+', 'Years serving East Texas'), ('5.0★', 'Rating on Google'), ('8', 'Cities &amp; counties covered'), ('24/7', 'Emergency response')]
    li = ''.join(f'<li><strong>{n}</strong><span>{t}</span></li>' for n, t in items)
    return f'''<section class="stats-band" aria-label="Elite Septic by the numbers"><div class="wrap">
  <ul class="stats-band__list">{li}</ul>
</div></section>'''


def home_gallery() -> str:
    figs = ''.join(f'<figure class="gallery__item"><img src="{src}" alt="{e(alt)}" loading="lazy" decoding="async" width="1024" height="600">'
                   f'<figcaption>{e(cap)}</figcaption></figure>' for src, alt, cap in GALLERY if local_exists(src))
    return f'''<section class="section section--gallery"><div class="wrap">
  <div class="section-head section-head--row"><div><p class="eyebrow">Recent work</p><h2>Real jobs across East Texas</h2></div>
  <a class="text-link" href="/services/">See every service {icon("arrow-right")}</a></div>
  <div class="gallery">{figs}</div>
</div></section>'''


def render_cta(sec: Tag, ctx) -> str:
    ws = sec.find_all(attrs={'data-widget_type': True})
    h = next(heading_tag(w)[1] for w in ws if wtype(w) == 'heading')
    paras = ''.join(f'<p>{e(text(w))}</p>' for w in ws if wtype(w) == 'text-editor')
    ticks = ''.join(iconlist(w, light=True) for w in ws if wtype(w) == 'icon-list')
    btns = buttons_html([button(w) for w in ws if wtype(w) == 'button'], light=True)
    urgent = 'emergency' in h.lower()
    if urgent:
        return f'''<section class="section emergency">
  <div class="wrap emergency__in">
    <div class="emergency__text">
      <p class="emergency__badge"><span class="emergency__dot" aria-hidden="true"></span>24/7 emergency line</p>
      <h2>{e(h)}</h2>{paras}
      <ul class="emergency__signs">
        <li>{icon("alert")}Sewage backing up indoors</li><li>{icon("alert")}Alarm that won’t stop</li><li>{icon("alert")}Wet, smelly ground over the tank</li>
      </ul>
    </div>
    <div class="emergency__card">
      <p class="emergency__card-label">Call now — a real person answers</p>
      <a class="emergency__phone" href="{TEL}">{icon("phone")}{PHONE}</a>
      <p class="emergency__note">{icon("clock")}Day or night · often on site the same day</p>
      <a class="btn btn--outline btn--block" href="/contact/?service=emergency" data-quote data-service="Emergency Septic Service">Get Emergency Help{icon("arrow-right")}</a>
    </div>
  </div>
</section>'''
    return f'''<section class="section cta-band">
  <div class="wrap cta-band__in">
    <div class="cta-band__text"><h2>{e(h)}</h2>{paras}{ticks}</div>
    <div class="cta-band__actions">{btns}</div>
  </div>
</section>'''


def render_form_section(sec: Tag, ctx) -> str:
    """Any non-hero section that contains a lead form → conversion block."""
    nodes = kids(sec)
    head_html, rest = section_head(nodes, ctx)
    sub_heads = [heading_tag(w)[1] for w in sec.find_all(attrs={'data-widget_type': 'heading.default'})]
    title = next((h for h in sub_heads if 'estimate' in h.lower() or 'quote' in h.lower()), 'Request a free estimate')
    # Online booking was retired; keep the wording about estimates.
    head_html = head_html.replace('Book Your Service', 'Free Estimate').replace('Book Septic Service', 'Get Septic Service')
    return f'''<section class="section section--soft" id="estimate">
  <div class="wrap convert">
    <div class="convert__info">
      {head_html or '<div class="section-head"><p class="eyebrow">Book your service</p><h2>Get your septic sorted — fast</h2></div>'}
      <ul class="convert__points">
        <li><span>{icon("message")}</span><div><strong>1. Tell us what’s happening</strong><p>Fill in the short form or give us a call. It takes about a minute.</p></div></li>
        <li><span>{icon("phone")}</span><div><strong>2. We call you back</strong><p>Usually the same day, with a ballpark and an appointment time.</p></div></li>
        <li><span>{icon("tag")}</span><div><strong>3. Flat-rate price in writing</strong><p>Agreed before any work starts. No hourly surprises.</p></div></li>
      </ul>
      {f'<div class="btn-row mobile-only">{quote_button(size="btn--lg")}</div>' if desk_only() else ''}
      <a class="call-card" href="{TEL}"><span class="call-card__ic">{icon("phone")}</span><span><small>Prefer to talk? We answer 24/7</small><strong>{PHONE}</strong></span></a>
    </div>
    <div class="convert__form{desk_only()}">{quote_form(ctx.get("service", ""), "card", title)}</div>
  </div>
</section>'''


def render_section(sec: Tag, ctx: dict, n: int) -> str:
    nodes = kids(sec)
    if not nodes:
        return ''
    full = text(sec)
    if sec.select_one('.ti-review-item'):
        head_html, rest = section_head(nodes, ctx)
        rev = next(w for w in sec.find_all(attrs={'data-widget_type': True}) if w.select_one('.ti-review-item'))
        return (f'<section class="section section--reviews section--center"><div class="wrap">{head_html}{reviews(rev)}'
                f'<p class="center"><a class="text-link" href="https://www.google.com/search?q=Elite+Septic+Service+Lufkin+TX+reviews" '
                f'target="_blank" rel="noopener">Read all reviews on Google {icon("arrow-right")}</a></p></div></section>')
    if sec.find('form'):
        return render_form_section(sec, ctx)
    if is_cta(sec):
        return render_cta(sec, ctx)
    ctx['alt'] = not ctx.get('alt')
    bg = 'section--soft' if ctx['alt'] else ''
    has_faq = bool(sec.select_one('[data-widget_type="accordion.default"], [data-widget_type="nested-accordion.default"]'))
    if has_faq:
        head_html, rest = section_head(nodes, ctx)
        if not head_html:
            # FAQ sections sometimes wrap the heading in an inner container.
            flat = []
            for x in nodes:
                flat.extend(kids(x) if is_container(x) else [x])
            head_html, rest = section_head(flat, ctx)
        body = render_flow(rest, ctx)
        return f'''<section class="section {bg} section--faq" id="faq"><div class="wrap faq-layout">
  <div class="faq-layout__head">{head_html or '<div class="section-head"><h2>Frequently asked questions</h2></div>'}
    <div class="faq-help"><p><strong>Still have a question?</strong> Call us — a real person answers, 24/7.</p>
    <a class="btn btn--outline" href="{TEL}">{icon("phone")}{PHONE}</a></div></div>
  <div class="faq-layout__body">{body}</div></div></section>'''
    head_html, rest = section_head(nodes, ctx)
    body = render_nodes(rest, ctx)
    if not head_html and body.startswith('<div class="author-note">') and body.count('author-note') == 1:
        return f'<section class="section section--tight {bg}"><div class="wrap">{body}</div></section>'
    centered = ' section--center' if head_html and ('class="grid' in body[:400] or 'reviews' in body[:200] or 'stats' in body[:100]) else ''
    return f'<section class="section {bg}{centered}"><div class="wrap">{head_html}{body}</div></section>'


# ------------------------------------------------------------------------------------------- pages

KEEP_META = ('description', 'robots', 'twitter:card', 'twitter:label1', 'twitter:data1')


def absolute(url: str) -> str:
    """Search engines and social previews need absolute URLs in canonical, Open Graph and schema tags."""
    return SITE + url if isinstance(url, str) and url.startswith('/') and not url.startswith('//') else url


def absolute_schema(value):
    if isinstance(value, list):
        return [absolute_schema(v) for v in value]
    if isinstance(value, dict):
        return {k: absolute_schema(v) for k, v in value.items()}
    return absolute(value)


IMAGE_TYPES = {'.webp': 'image/webp', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png'}


def fix_description(soup: BeautifulSoup):
    """Replace descriptions left too thin (e.g. after the content policy removed pumping copy)."""
    meta = soup.find('meta', attrs={'name': 'description'})
    if not meta or len(meta.get('content', '')) >= 70 or not soup.title:
        return
    topic = soup.title.get_text().split('|')[0].strip()
    meta['content'] = f'{topic} by a licensed local crew. Flat-rate pricing and free estimates. Call +1 936-208-3153.'
    og = soup.find('meta', property='og:description')
    if og and len(og.get('content', '')) < 70:
        og['content'] = meta['content']


def head_extra(soup: BeautifulSoup, drop_faq: bool = False, extra: str = '') -> str:
    out = []
    fix_description(soup)
    image = soup.head.find('meta', property='og:image')
    image_ext = Path(urlparse(image.get('content', '')).path).suffix.lower() if image else ''
    for m in soup.head.find_all('meta'):
        prop = m.get('property') or m.get('name') or ''
        if prop in ('og:url', 'og:image', 'og:image:secure_url', 'twitter:image'):
            m['content'] = absolute(m.get('content', ''))
        if prop == 'og:image:type' and image_ext in IMAGE_TYPES:
            m['content'] = IMAGE_TYPES[image_ext]
        if m.get('name') in KEEP_META or (m.get('property') or '').startswith(('og:', 'article:')):
            out.append(str(m))
    for l in soup.head.find_all('link'):
        rel = ' '.join(l.get('rel') or [])
        if rel in ('canonical', 'prev', 'next'):
            l['href'] = absolute(l.get('href', ''))
        if rel in ('canonical', 'icon', 'apple-touch-icon', 'prev', 'next'):
            out.append(str(l))
    for s in soup.find_all('script', type='application/ld+json'):
        if drop_faq and '"FAQPage"' in (s.string or ''):
            continue
        try:
            data = json.dumps(absolute_schema(json.loads(s.string or '')), ensure_ascii=False, separators=(',', ':'))
        except ValueError:
            data = s.string or ''
        data = data.replace('</', '<\\/')  # never let schema text close the script tag
        out.append(f'<script type="application/ld+json">{data}</script>')
    if extra:
        out.append(extra)
    return '\n'.join(out)


def tidy(html: str) -> str:
    """Drop trailing whitespace and blank lines left by empty template slots."""
    lines = [l.rstrip() for l in html.split('\n')]
    return '\n'.join(l for l in lines if l) + '\n'


def page_shell(soup, path, main_html, preload=None, final=None, head_html=None) -> str:
    title = soup.title.string.strip() if soup.title and soup.title.string else 'Elite Septic Service'
    if len(title) > 60:  # keep titles from being cut off in search results
        title = title.replace(' | Elite Septic Service', ' | Elite Septic')
    if final is None:
        final = not re.search(r'class="section (cta-band|emergency)', main_html[-4000:])
    return (head({'title': title, 'extra': head_html if head_html is not None else head_extra(soup), 'preload': preload}) +
            f'\n<body class="page-{e(path.strip("/").replace("/", "-") or "home")}">\n{header(path)}\n<main id="main">\n{main_html}\n</main>\n{footer(final=final)}\n</body>\n</html>\n')


def build_elementor(soup, path) -> str:
    root = soup.select_one('[data-elementor-type="wp-page"], [data-elementor-type="wp-post"]')
    sections = [s for s in kids(root) if is_container(s)]
    bg = hero_art(path) or hero_image(str(soup))
    ctx = {'path': path, 'service': ''}
    slug = path.strip('/').split('/')[-1]
    if slug in SERVICE_BY_SLUG:
        ctx['service'] = SERVICE_BY_SLUG[slug]
    PAGE['service'] = ctx['service']
    PAGE['path'] = path
    out = []
    for i, sec in enumerate(sections):
        if 'es-sticky-bar' in classes(sec):
            continue
        if i == 0:
            out.append(render_hero(sec, ctx, bg))
            out.append(trust_strip())
            continue
        if is_trust_image(sec) or (i == 1 and is_trust_grid(sec)):
            continue
        html = render_section(sec, ctx, i)
        out.append(html)
        if path == '/':
            if 'Locally Owned Septic Company' in html:
                out.append(home_stats())
            elif 'Services We Provide' in html:
                out.append(home_gallery())
    return page_shell(soup, path, '\n'.join(out), bg)


def build_post(soup, path) -> str:
    root = soup.select_one('[data-elementor-type="wp-post"]')
    ws = root.find_all(attrs={'data-widget_type': True})
    crumbs_text = text(ws[0]) if ws and wtype(ws[0]) == 'text-editor' else ''
    h1 = next(heading_tag(w)[1] for w in ws if wtype(w) == 'heading')
    meta_w = next((w for w in ws if wtype(w) == 'text-editor' and re.search(r'20\d\d', text(w)) and '·' in text(w)), None)
    side_marker = next((w for w in ws if text(w) == 'Written by'), None)
    sidebar = side_marker.find_parent(is_container) if side_marker else None
    while sidebar is not None and len(sidebar.find_all(attrs={'data-widget_type': True})) < 5 and sidebar.find_parent(is_container):
        sidebar = sidebar.find_parent(is_container)
    article_col = None
    if sidebar is not None:
        parent = sidebar.find_parent(is_container)
        sibs = [k for k in kids(parent) if k is not sidebar and is_container(k)]
        article_col = max(sibs, key=lambda c: len(text(c))) if sibs else None
    if article_col is None:
        article_col = max((c for c in root.find_all(is_container)), key=lambda c: len(c.find_all(attrs={'data-widget_type': 'text-editor.default'})))
    ctx = {'path': path, 'service': ''}
    PAGE['path'] = path
    parts = []
    for w in article_col.find_all(attrs={'data-widget_type': True}):
        t = wtype(w)
        if w.find_parent(attrs={'data-widget_type': True}):
            continue
        if t == 'text-editor' and text(w).startswith('In this article'):
            links = ''.join(f'<li><a href="{e(a["href"])}">{e(text(a))}</a></li>' for a in w.find_all('a'))
            n = len(w.find_all('a'))
            parts.append(f'<nav class="toc" aria-label="In this article"><details class="toc__details" open data-toc>'
                         f'<summary class="toc__title">In this article<span class="toc__count">{n} sections</span>{icon("chevron-down")}</summary>'
                         f'<ul>{links}</ul></details></nav>')
        elif t == 'heading':
            tag, txt = heading_tag(w)
            tag = 'h2' if tag in ('h1', 'h2') else tag
            hid = re.sub(r'[^a-z0-9]+', '-', txt.lower()).strip('-')
            src_id = w.find(id=True)
            hid = src_id['id'] if src_id is not None and src_id.get('id') else hid
            parts.append(f'<{tag} id="{e(hid)}">{e(txt)}</{tag}>')
        elif t == 'text-editor':
            parts.append(rich(w))
        elif t == 'image':
            parts.append(image(w))
        elif t in ('accordion', 'nested-accordion'):
            parts.append(accordion(w))
        elif t == 'icon-list':
            parts.append(iconlist(w))
        elif t == 'button':
            parts.append(buttons_html([button(w)]))
    # Anchor ids from the TOC links (#slug) – ensure headings carry them.
    article_html = '\n'.join(p for p in parts if p)
    for href in re.findall(r'href="#([^"]+)"', article_html):
        if f'id="{href}"' not in article_html:
            pass
    author = f'''<aside class="author-box"><img src="{AUTHOR_PHOTO}" alt="Damon Malnar" width="96" height="96" loading="lazy">
      <div><p class="eyebrow">Written by</p><p class="author-box__name"><a href="/blog/author/damon-malnar/">Damon Malnar</a></p>
      <p>Owner &amp; founder of Elite Septic Service. 10 years installing, repairing and inspecting septic systems across East Texas. TCEQ licensed installer, site evaluator and maintenance provider.</p></div></aside>'''
    related = next((w for w in ws if wtype(w) == 'elementskit-blog-posts'), None)
    nxt = next((w for w in ws if text(w).startswith('Next →')), None)
    nxt_html = ''
    if nxt and nxt.find('a'):
        a = nxt.find('a')
        nxt_html = f'<a class="next-post" href="{e(a["href"])}"><small>Next article</small><strong>{e(text(a))}</strong>{icon("arrow-right")}</a>'
    info = post_info(post_slug(path))
    bg = hero_image(str(soup))
    photo = post_photo(info, '(min-width: 980px) 520px, 100vw', eager=True, alt=True)
    when = ' · '.join(b for b in [info['date'], f"{info['minutes']} min read" if info['minutes'] else ''] if b)
    main = f'''<section class="hero hero--post{' hero--post-photo' if photo else ''}">
  <div class="wrap hero__in post-hero"><div class="hero__content">
    {breadcrumbs(path, 'Article')}
    <p class="eyebrow eyebrow--light">{e(info['category'])}</p>
    <h1>{e(h1)}</h1>
    <div class="byline"><img src="{AUTHOR_PHOTO}" alt="" width="44" height="44">
      <p><a href="/blog/author/damon-malnar/">Damon Malnar</a><small>{e(when)}</small></p></div>
  </div>
  {f'<figure class="post-hero__photo">{photo}</figure>' if photo else ''}</div>
</section>
<div class="wrap post-layout">
  <article class="post prose prose--article">{article_html}{author}{nxt_html}</article>
  <aside class="post-aside"><div class="post-aside__sticky">
    <div class="desk-only">{quote_form('', 'card', 'Need help with your septic?', 'Free estimate from a local, licensed crew.')}</div>
    <div class="est-box mobile-only"><p class="qf-title">Need help with your septic?</p><p class="qf-sub">Free estimate from a local, licensed crew.</p>{quote_button(size='btn--lg btn--block')}</div>
    <a class="call-card" href="{TEL}"><span class="call-card__ic">{icon("phone")}</span><span><small>Emergency? We answer 24/7</small><strong>{PHONE}</strong></span></a>
  </div></aside>
</div>
{f'<section class="section section--soft"><div class="wrap"><div class="section-head section-head--row"><h2>Related articles</h2><a class="text-link" href="/blog/">All septic guides {icon("arrow-right")}</a></div>{blog_cards(related)}</div></section>' if related else ''}'''
    return page_shell(soup, path, main, bg)


def simple_hero(path: str, h1: str, lead: str = '', eyebrow: str = '') -> str:
    art = hero_art(path)
    return f'''<section class="hero hero--simple{" hero--art" if art else ""}"{hero_style(art)}><div class="wrap hero__in"><div class="hero__content">
    {breadcrumbs(path, h1)}{f'<p class="eyebrow eyebrow--light">{e(eyebrow)}</p>' if eyebrow else ''}<h1>{e(h1)}</h1>{f'<p class="hero__lead">{e(lead)}</p>' if lead else ''}
  </div></div></section>'''


def build_legal(soup, path) -> str:
    h1 = text(soup.select_one('.entry-title')) or soup.title.string.split('|')[0].strip()
    body = clean_html(soup.select_one('.entry-content'))
    main = simple_hero(path, h1, eyebrow='Legal') + f'<section class="section"><div class="wrap wrap--narrow"><div class="prose prose--article">{body}</div></div></section>'
    return page_shell(soup, path, main)


def build_author(soup, path) -> str:
    m = soup.select_one('main')
    for bad in m.find_all(['style', 'script']):
        bad.decompose()
    hero = m.select_one('.esa__hero')
    photo = hero.find('img')
    name = text(hero.find('h1'))
    role = text(hero.select_one('.esa__role'))
    lede = text(hero.select_one('.esa__lede'))
    facts = ''.join(f'<li>{icon("check")}{e(text(li))}</li>' for li in hero.select('.esa__fact'))
    src = fix_img_src(photo.get('src')) if photo else None
    photo_alt = photo.get('alt', '') if photo else ''
    hero.decompose()
    sections = []
    article_count = [0]
    for i, s in enumerate(m.find_all('section', recursive=False)):
        parts = []
        if s.select('.esa__card'):
            cards = []
            for c in s.select('.esa__card'):
                a = c.select_one('.esa__cardBody a') or c.find('a')
                # Skip retired guides (the content policy points their links elsewhere).
                if not a or not post_slug(a['href']):
                    continue
                ex = c.select_one('.esa__excerpt')
                cards.append(post_card(a['href'], text(c.find(["h2", "h3"]) or a), text(ex) if ex else ''))
            article_count[0] = len(cards)
            h = s.find('h2')
            sections.append(f'<section class="section"><div class="wrap"><div class="section-head"><h2>{e(text(h) if h else "Articles")}</h2></div>'
                            f'<div class="grid grid--3">{"".join(cards)}</div></div></section>')
            continue
        if s.select_one('.esa__cta'):
            continue  # the site-wide closing CTA covers this
        for col in s.select('.esa__split > div') or [s]:
            if 'esa__panel' in classes(col):
                title = text(col.select_one('.esa__panelTitle'))
                lis = []
                for li in col.find_all('li'):
                    issuer = li.select_one('.esa__credIssuer')
                    small = f'<small>{e(text(issuer))}</small>' if issuer else ''
                    lis.append(f'<li>{icon("check")}<span>{e(text(li.select_one(".esa__cred") or li))}{small}</span></li>')
                lis = ''.join(lis)
                parts.append(f'<div class="panel"><p class="panel__title">{e(title)}</p><ul class="ticks">{lis}</ul></div>')
            else:
                parts.append(f'<div class="prose">{clean_html(col)}</div>')
        bg = ' section--soft' if i % 2 else ''
        sections.append(f'<section class="section{bg}"><div class="wrap"><div class="split split--even">{"".join(parts)}</div></div></section>')
    # The "N articles published" fact comes from the old page; count what is actually listed.
    if article_count[0]:
        facts = re.sub(r'\d+ articles published', f'{article_count[0]} articles published', facts)
    team = photo_variant('2026/08/Elite-septic-team-opt', 1024)[0]
    main = f'''<section class="hero hero--simple hero--author" style="--hero-img:url({team});--hero-img-m:url({photo_variant('2026/08/Elite-septic-team-opt', 768)[0]})"><div class="wrap hero__in"><div class="hero__content author-hero">
    {f'<img class="author-hero__photo" src="{e(src)}" alt="{e(photo_alt)}" width="200" height="200">' if src else ''}
    <div>{breadcrumbs(path, name)}<p class="eyebrow eyebrow--light">About the author</p><h1>{e(name)}</h1><p class="hero__sub">{e(role)}</p>
    <p class="hero__lead">{e(lede)}</p><ul class="ticks ticks--light ticks--inline">{facts}</ul></div></div></div></section>
    {''.join(sections)}'''
    return page_shell(soup, path, main)


def build_contact(soup, path) -> str:
    h1 = 'Contact Elite Septic Service'
    areas = ''.join(f'<li><a href="{h}">{icon("pin")}<span><strong>{e(n)}</strong><small>{e(s)}</small></span>{icon("chevron-right")}</a></li>' for n, h, s in AREAS)
    main = f'''<section class="hero hero--simple hero--art"{hero_style(hero_art(path))}><div class="wrap hero__in"><div class="hero__content">
  {breadcrumbs(path, 'Contact')}<p class="eyebrow eyebrow--light">Free estimates · 24/7 emergencies</p><h1>{h1}</h1>
  <p class="hero__lead">Septic installation, repair and inspection across Lufkin, Jasper and East Texas. Send a few details and we will call you back with a free estimate — usually the same day.</p>
</div></div></section>
<section class="section section--overlap">
  <div class="wrap contact-layout">
    <div class="contact-layout__form">{quote_form('', 'page', 'Request a free quote', 'Fill in the form below and a local tech will call you back — usually the same day. Fields marked * are required.')}</div>
    <aside class="contact-layout__info">
      <a class="contact-tile contact-tile--primary" href="{TEL}"><span class="contact-tile__ic">{icon("phone")}</span><span><small>Prefer to talk? Call or text 24/7</small><strong>{PHONE}</strong><em>Fastest for emergencies</em></span></a>
      <div class="next-steps"><p class="next-steps__title">What happens next</p>
        <ol>
          <li><span>1</span><div><strong>We review your request</strong><p>A local tech reads it, not a call centre.</p></div></li>
          <li><span>2</span><div><strong>We call you back</strong><p>Usually the same day, to ask a few questions and book a time.</p></div></li>
          <li><span>3</span><div><strong>Flat-rate price in writing</strong><p>Agreed before any work starts. No surprises.</p></div></li>
        </ol>
      </div>
      <div class="contact-mini">
        <p>{icon("clock")}<span><strong>Emergencies 24/7</strong> · Office Mon–Sat, 8am–6pm</span></p>
        <p>{icon("mail")}<a href="mailto:elitesepticser@gmail.com">elitesepticser@gmail.com</a></p>
        <p>{icon("star")}<span><strong>5.0 on Google</strong> · Licensed &amp; insured</span></p>
      </div>
    </aside>
  </div>
</section>
<section class="section section--soft"><div class="wrap">
  <div class="section-head"><p class="eyebrow">Areas we serve</p><h2>Local crews across Deep East Texas</h2><div class="prose"><p>Pick your area to see local services, permit notes and typical response times. Not sure if we reach you? Just call and ask.</p></div></div>
  <div class="contact-areas"><ul class="area-list">{areas}</ul>{map_embed()}</div>
</div></section>'''
    return page_shell(soup, path, main)


def build_home(soup, path) -> str:
    """Home page uses hand-written copy (scripts/redesign/home.py) with the source's SEO tags."""
    from .home import build_home_main, faq_schema
    PAGE['service'], PAGE['path'] = '', '/'
    rev = next((w for w in soup.find_all(attrs={'data-widget_type': True}) if w.select_one('.ti-review-item')), None)
    bg = hero_image(str(soup))
    main = build_home_main(bg, reviews(rev) if rev else '', quote_button, home_stats, home_gallery)
    return page_shell(soup, path, main, bg, head_html=head_extra(soup, drop_faq=True, extra=faq_schema()))


def build_404() -> str:
    soup = BeautifulSoup('<html><head><title>Page not found | Elite Septic Service</title><meta name="robots" content="noindex"></head><body></body></html>', 'lxml')
    links = ''.join(f'<li><a href="/services/{s}/">{e(n)}{icon("arrow-right")}</a></li>' for s, n, _, _ in SERVICES[:6])
    main = simple_hero('/404/', 'We couldn’t find that page', 'The page may have moved. Try one of these, or call us — we’re happy to help.', 'Error 404') + \
        f'<section class="section"><div class="wrap wrap--narrow"><ul class="link-list">{links}</ul><div class="btn-row center"><a class="btn btn--primary" href="/">Back to home{icon("arrow-right")}</a><a class="btn btn--outline" href="{TEL}">{icon("phone")}{PHONE}</a></div></div></section>'
    return page_shell(soup, '/404/', main)


def build_thank_you() -> str:
    """Landing page for the no-JavaScript form fallback (the worker redirects here after saving a lead)."""
    soup = BeautifulSoup('<html><head><title>Request received | Elite Septic Service</title><meta name="robots" content="noindex"></head><body></body></html>', 'lxml')
    main = simple_hero('/thank-you/', 'Thanks — your request is in', 'A local tech will call you back, usually the same day.', 'Request received') + \
        f'<section class="section"><div class="wrap wrap--narrow"><div class="prose"><p>Need help right now? Call <a href="{TEL}">{PHONE}</a> — we answer 24/7 for emergencies.</p></div>' \
        f'<div class="btn-row center"><a class="btn btn--primary" href="/">Back to home{icon("arrow-right")}</a><a class="btn btn--outline" href="{TEL}">{icon("phone")}{PHONE}</a></div></div></section>'
    return page_shell(soup, '/thank-you/', main)


def write_seo_files(pages: list[tuple[str, str, Path]]):
    """sitemap.xml (indexable pages only), robots.txt and favicon.ico."""
    urls = []
    for path, html, src in sorted(pages, key=lambda p: (p[0] != '/', p[0])):
        if re.search(r'<meta[^>]+name="robots"[^>]+noindex|<meta[^>]+noindex[^>]+name="robots"', html):
            continue
        mod = re.search(r'content="([0-9T:+\-]+)" property="article:modified_time"', html) or \
            re.search(r'"dateModified":"([0-9T:+\-]+)"', html)
        lastmod = f'<lastmod>{mod.group(1)}</lastmod>' if mod else ''
        urls.append(f'<url><loc>{SITE}{path}</loc>{lastmod}</url>')
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + '\n'.join(urls) + '\n</urlset>\n')
    (ROOT / 'robots.txt').write_text('User-agent: *\nDisallow: /leads/\nDisallow: /api/\nDisallow: /thank-you/\n\n'
                                     f'Sitemap: {SITE}/sitemap.xml\n')
    icon_src = ROOT / 'wp-content/uploads/2026/09/cropped-Elite-Septic-Service-1-192x192.webp'
    try:
        from PIL import Image
        Image.open(icon_src).convert('RGBA').save(ROOT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    except ImportError:
        print('Pillow not installed: favicon.ico not regenerated')
    print(f'sitemap.xml: {len(urls)} URLs')


def build(path_file: Path) -> tuple[str, str]:
    PAGE['service'] = ''
    PAGE['path'] = ''
    rel = path_file.relative_to(SRC)
    path = '/' + str(rel.parent).replace('\\', '/').strip('.') + '/'
    path = path.replace('//', '/')
    soup = BeautifulSoup(path_file.read_text(), 'lxml')
    apply_business_copy(soup)
    if path == '/':
        html = build_home(soup, path)
    elif path == '/contact/':
        html = build_contact(soup, path)
    elif path.startswith('/blog/author/'):
        html = build_author(soup, path)
    elif soup.select_one('[data-elementor-type="wp-post"]'):
        html = build_post(soup, path)
    elif soup.select_one('[data-elementor-type="wp-page"]'):
        html = build_elementor(soup, path)
    else:
        html = build_legal(soup, path)
    return path, html


def main():
    # Online booking was retired; /bookings/ redirects to /contact/ (see _redirects).
    pages = [f for f in sorted(SRC.rglob('index.html')) if 'bookings' not in f.parts
             and '/' + f.relative_to(SRC).parent.as_posix().strip('.') + '/' not in RETIRED_PATHS]
    for path in RETIRED_PATHS:
        (ROOT / path.strip('/') / 'index.html').unlink(missing_ok=True)
    built = []
    for f in pages:
        path, html = build(f)
        built.append((path, html, f))
        out = ROOT / path.strip('/') / 'index.html' if path != '/' else ROOT / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(tidy(html))
        print(f'{path:60s} {len(html) // 1024:4d} KB')
    (ROOT / '404.html').write_text(tidy(build_404()))
    (ROOT / 'thank-you').mkdir(exist_ok=True)
    (ROOT / 'thank-you' / 'index.html').write_text(tidy(build_thank_you()))
    write_seo_files(built)
    print(f'Generated {len(pages)} pages + 404.html')


if __name__ == '__main__':
    main()
