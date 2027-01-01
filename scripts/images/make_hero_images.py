"""Composes the page hero images in assets/hero/ from the site's own job photos.

    python3 scripts/images/make_hero_images.py

Each desktop image (<name>-d-1.webp) puts the subject on the right and fades into the brand
green on the left, where the headline sits; <name>-m55-1.webp is the portrait crop for phones.
The tables in scripts/redesign/heroes.py decide which page shows which image.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / 'wp-content/uploads/2026'
OUT = ROOT / 'assets/hero'
W, H = 1920, 820
MW, MH = 640, 960
INK = (15, 43, 41)
# name: photo, subject centre (x, y, as fractions of the photo), zoom, brightness
IMAGES = {
    'installation': ('10/Septic-Tank-Installation-in-Progress-1-opt.webp', .5, .55, 1.0, 1.0),
    'repair': ('10/Home-septic-tank-repair-in-progress-2-opt.webp', .52, .5, 1.0, 1.0),
    'inspection': ('10/Elite-Septic-owner-measuring-sludge-levels-during-a-septic-tank-inspection-at-an-East-Texas-home-opt.webp', .58, .45, 1.0, 1.0),
    'replacement': ('10/Frame-19-1.webp', .55, .5, 1.0, 1.05),
    'emergency': ('10/Frame-24-opt.webp', .5, .5, 1.0, 1.12),
    'maintenance': ('10/2-opt.webp', .53, .5, 1.0, 1.0),
    'drain': ('10/Frame-25-opt.webp', .5, .28, 1.0, 1.0),
    'sewer': ('10/Septic-Installation-at-a-Rural-Home-2-opt.webp', .6, .5, 1.0, 1.0),
    'camera': ('10/Technician-Diagnosing-Septic-Access-Riser-new-opt.webp', .5, .5, 1.0, 1.0),
    'lufkin': ('09/Septic-inspection-2-opt.webp', .5, .5, 1.0, 1.0),
    'jasper': ('07/Septic-installation-opt.webp', .55, .5, 1.0, 1.0),
    'polk': ('07/Elite-septic-installation-opt.webp', .5, .5, 1.0, 1.0),
    'rusk': ('07/Septic-Installation-opt.webp', .5, .5, 1.0, 1.0),
    'houston': ('08/Best-Septic-Tank-Installation-in-Lufkin-TX-opt.webp', .6, .5, 1.0, 1.05),
    'trinity': ('08/Septic-Installation-opt.webp', .5, .5, 1.0, 1.05),
    'sabine': ('10/Frame-26-1-opt.webp', .42, .5, 1.0, 1.05),
    'areas': ('07/Elite-septic-service-near-me--opt.webp', .55, .5, 1.0, 1.0),
    'services': ('09/Site-Evaluation-Planning-1.webp', .8, .45, 1.3, 1.0),
    'contact': ('09/Septic-Inspection-for-Home-Buyers-and-Sellers-opt.webp', .55, .4, 1.0, 1.0),
    'about': ('08/Elite-septic-team-opt.webp', .5, .42, 1.0, 1.08),
    'blog': ('08/Septic-inspection-opt.webp', .62, .5, 1.0, 1.12),
}


def crop(im, w, h, cx, cy, zoom=1.0):
    """Largest w:h window around (cx, cy), moved inward at the edges."""
    iw, ih = im.size
    ch = min(ih, iw * h / w) / zoom
    cw = ch * w / h
    x = min(max(cx * iw - cw / 2, 0), iw - cw)
    y = min(max(cy * ih - ch / 2, 0), ih - ch)
    return im.resize((w, h), Image.LANCZOS, box=(x, y, x + cw, y + ch))


def build(item):
    name, (src, cx, cy, zoom, light) = item
    photo = ImageEnhance.Brightness(Image.open(PHOTOS / src).convert('RGB')).enhance(light)
    # The photo covers the right part of the canvas; its left edge melts into the brand colour.
    pw = 1290
    right = crop(photo, pw, H, cx, cy, zoom).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
    fade = 420
    mask = Image.new('L', (pw, 1), 255)
    for x in range(fade):
        t = x / fade
        mask.putpixel((x, 0), round(255 * t * t * (3 - 2 * t)))
    canvas = Image.new('RGB', (W, H), INK)
    canvas.paste(right, (W - pw, 0), mask.resize((pw, H)))
    canvas.save(OUT / f'{name}-d-1.webp', quality=78, method=6)
    crop(photo, MW, MH, cx, cy, zoom).save(OUT / f'{name}-m55-1.webp', quality=66, method=6)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        list(pool.map(build, IMAGES.items()))
