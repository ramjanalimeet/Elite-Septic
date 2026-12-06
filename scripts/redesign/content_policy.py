"""Published copy must not offer septic-tank pumping.

Keep the original WordPress export as a reference, and apply this business rule
before rendering every page and its SEO/schema. Equipment pumps remain relevant
to installation and repair; tank emptying/pump-out services are not offered.
"""
from __future__ import annotations
import json
from copy import deepcopy
import re
from bs4 import NavigableString, Tag

RETIRED_PATHS = {'/blog/how-often-pump-septic-tank-east-texas/'}
PUMPING = re.compile(
    r'\bpumping\b|\bpump[\s\-–—]*outs?\b|\bpumpouts?\b|\bdesludg\w*\b|'
    r'\btank\s+(?:cleaning|cleaned out|clean[ -]?outs?)\b|\bemptying\b|\bseptage\b|\bsludge removal\b|\bvacuum trucks?\b|'
    r'\bpump(?:ed)?\s+(?:out\b|(?:my|your|the|a|our)\s+(?:old\s+|septic\s+)?tank\b)|'
    r'\btanks?\s+(?:(?:must|should|can|needs?|had|has|have|is|was|were|be|been|being|last|properly|regularly|recently|to|fully|then|not|will|it|gets?)\s+){0,8}(?:pumped|emptied)\b|'
    r'\bafter (?:a|every) pump\b|\btank nobody can pump\b', re.I)


def retired(value: str) -> bool:
    return any(path.rstrip('/') in str(value) for path in RETIRED_PATHS)


def clean_copy(value: str, heading: bool = False) -> str:
    text = re.sub(r'\s+', ' ', str(value)).strip()
    if not PUMPING.search(text):
        return text
    # Remove pumping from mixed service lists without changing the services kept.
    text = re.sub(r'\bpumping stations?\b', 'lift stations', text, flags=re.I)
    text = re.sub(r'\bpumping chambers?\b', 'pump chambers', text, flags=re.I)
    text = re.sub(r'\b(?:pumping\s*(?:&|and)\s*maintenance|maintenance\s*(?:&|and)\s*pumping)\b', 'Maintenance', text, flags=re.I)
    text = re.sub(r'\bpumping\s+and\s+ongoing maintenance\b', 'ongoing maintenance', text, flags=re.I)
    text = re.sub(r'\s*(?:&|and)\s+pumping(?=\s+(?:in|across|throughout|for)\b|[,.;]|$)', '', text, flags=re.I)
    text = re.sub(r'\b(?:routine\s+|scheduled\s+)?pump[\s\-–—]*outs?\s*,\s*', '', text, flags=re.I)
    text = re.sub(r'\bpump[\s\-–—]*outs?\s+and\s+', '', text, flags=re.I)
    text = re.sub(r',\s*pumping\s*(?=,|and\b)', '', text, flags=re.I)
    text = re.sub(r'\band pumping\s+(?=from\b)', 'and maintenance ', text, flags=re.I)
    text = re.sub(r'\b(?:routine|scheduled) pump[\s\-–—]*outs? that\b', 'Scheduled system checks that', text, flags=re.I)
    text = re.sub(r'\bpumping schedules?\b', 'maintenance planning', text, flags=re.I)
    text = re.sub(r'\s+,', ',', text)
    text = re.sub(r'\binstallation, repair, inspection(?=\s+(?:in|across|throughout)\b)', 'installation, repair and inspection', text, flags=re.I)
    if not PUMPING.search(text):
        if str(value).lstrip()[:1].isupper() and text[:1].islower():
            text = text[:1].upper() + text[1:]
        return text
    if heading:
        if re.search(r'pumping and inspecting the tank', text, re.I):
            return 'Tank condition checks'
        if re.search(r'backup|backing|holds|fortnight', text, re.I):
            return 'Recurring system backups'
        if re.search(r'cost|price|budget', text, re.I):
            return 'Maintenance planning and costs'
        return 'System maintenance and inspections'
    # Preserve independent sentences about supported work. Do not turn a tank
    # emptying interval or price into an invented inspection interval or price.
    kept = [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', text) if not PUMPING.search(s)]
    if kept:
        return ' '.join(kept)
    if re.search(r'cost|price|quote|estimate', text, re.I):
        return 'The work needed depends on the system and its condition. We inspect the property and provide a written estimate before starting.'
    if re.search(r'backup|backing|drainfield|overflow|sewage', text, re.I):
        return 'Recurring backups or drainage problems need a professional diagnosis. We inspect the system to identify the cause and recommend appropriate repairs.'
    if re.search(r'abandon|decommission|old tank|remov', text, re.I):
        return 'We assess the existing system, confirm local requirements and explain the scope before replacement work begins.'
    return 'Regular system checks, component servicing and inspections help identify problems early. The recommended maintenance plan depends on the system and local requirements.'


def clean_schema(value):
    if isinstance(value, list):
        return [item for v in value if (item := clean_schema(v)) is not None]
    if isinstance(value, dict):
        kind = value.get('@type', '')
        if kind == 'Question' and PUMPING.search(str(value.get('name', ''))):
            return None
        if any(retired(value.get(k, '')) for k in ['url', '@id', 'item']):
            return None
        return {k: clean_schema(v) for k, v in value.items()}
    if isinstance(value, str):
        if retired(value):
            return '/services/septic-system-maintenance/'
        return clean_copy(value)
    return value


def replace_copy(tag: Tag, value: str, heading: bool = False):
    """Retain supported inline links when a mixed paragraph needs rewriting."""
    anchors = [deepcopy(a) for a in tag.find_all('a', href=True) if not retired(a['href'])]
    tag.clear()
    tag.append(value)
    for anchor in anchors:
        label = clean_copy(anchor.get_text(' ', strip=True), heading=heading)
        if not label:
            continue
        anchor.clear()
        anchor.append(label)
        for node in list(tag.find_all(string=True)):
            if node.find_parent('a') or label not in str(node):
                continue
            before, _, after = str(node).partition(label)
            node.replace_with(NavigableString(before), anchor, NavigableString(after))
            break


def apply_business_copy(soup):
    # Keep rewritten article headings and their table-of-contents links in sync.
    for anchor in soup.select('a[href^="#"]'):
        if PUMPING.search(anchor['href']):
            label = clean_copy(anchor.get_text(' ', strip=True), heading=True)
            new_id = re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')
            target = soup.find(id=anchor['href'][1:])
            if target:
                target['id'] = new_id
            anchor['href'] = '#' + new_id
            anchor.string = label
    # Remove retired article cards and pumping-specific FAQ entries as complete
    # units, keeping their answer/excerpt from being stranded under another title.
    for a in list(soup.select('a[href]')):
        if a.parent is None or not retired(a.get('href', '')):
            continue
        card = a.find_parent(class_=lambda c: c and any(x in str(c).split() for x in ['post-item', 'elementskit-post-image-card']))
        if card:
            card.decompose()
        else:
            a['href'] = '/services/septic-system-maintenance/'
            a.string = 'system maintenance and inspections'
    for row in list(soup.find_all('tr')):
        if PUMPING.search(row.get_text(' ', strip=True)):
            row.decompose()
    for item in list(soup.select('.elementor-accordion-item, details')):
        title = item.select_one('.elementor-tab-title, summary')
        if title and PUMPING.search(title.get_text(' ', strip=True)):
            item.decompose()
    for script in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(script.string or script.get_text())
        except (TypeError, ValueError):
            continue
        script.string = json.dumps(clean_schema(data), ensure_ascii=False, separators=(',', ':'))
    for meta in soup.find_all('meta', content=True):
        if PUMPING.search(meta['content']):
            meta['content'] = clean_copy(meta['content'])
    for image in soup.find_all('img', alt=True):
        if PUMPING.search(image['alt']):
            image['alt'] = 'Septic system inspection and maintenance'
    if soup.title and PUMPING.search(soup.title.get_text()):
        soup.title.string = clean_copy(soup.title.get_text(), heading=True) + ' | Elite Septic Service'
    # Process semantic copy blocks before Elementor is rendered. This preserves
    # the existing page layout and keeps the archived source out of publication.
    for tag in list(soup.find_all(['p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'td', 'th', 'figcaption', 'summary'])):
        if tag.parent is None or tag.find(['p', 'li', 'h1', 'h2', 'h3', 'h4', 'td', 'th']):
            continue
        original = tag.get_text(' ', strip=True)
        if PUMPING.search(original):
            heading = tag.name.startswith('h') or tag.name in ['th', 'summary']
            replace_copy(tag, clean_copy(original, heading=heading), heading=heading)
    # Some Elementor titles are spans/divs rather than semantic heading tags.
    for node in list(soup.find_all(string=True)):
        if node.parent and node.parent.name not in ['script', 'style'] and PUMPING.search(str(node)):
            node.replace_with(NavigableString(clean_copy(str(node), heading=True)))
