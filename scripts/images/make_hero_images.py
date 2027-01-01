"""Models and renders the page hero images (assets/hero/) as original 3D scenes.

    python3 -m venv /tmp/blender && /tmp/blender/bin/pip install bpy pillow numpy
    /tmp/blender/bin/python scripts/images/make_hero_images.py            # everything
    /tmp/blender/bin/python scripts/images/make_hero_images.py drain --draft out/   # quick look

Every object is modelled in scene3d.py; no photos or stock art are used. The subject sits on the
right because the headline covers the left. scripts/redesign/heroes.py maps pages to images.
Writes <name>-d-2.webp (desktop) and <name>-m55-2.webp (portrait crop for phones).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scene3d import *  # noqa: E402,F403 (bpy has to load first)
from PIL import Image  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / 'assets/hero'
WIDE = dict(loc=(0, -17, 3.5), target=(0, 4, 1.25), lens=31)


def service_line(x=1.1, tank_x=4.2, field=(7.4, 13), y=-.06, **kw):
    """House drain, tank and drainfield along the cut face."""
    tube([(x, .3, .35), (x, y, -.1), (x, y, -.8), (tank_x - 1.5, y, -.92)], .08, pvc())
    cyl(.1, .06, (x, .3, .37), white())
    tank(tank_x, **kw)
    if field:
        tube([(tank_x + 1.5, y, -1.0), (field[0], y, -1.05)], .08, pvc())
        drainfield(*field)


def installation():
    ground(hole=(1.4, 7.4, 3.3, -2.0))
    woods()
    house(1.5, 15, 10)
    rocks(1500, (1.6, 7.2), (.2, 3.1), (-2.0, -1.88), (.04, .09), mat('gravel', '9b968c', .9, color2='c6c1b5', scale=12), 1)
    for x in (3.0, 5.2):
        riser(x, 1.5, .25, .5)
    tank(4.1, 3.4, 1.55, .25, .7, 1.7, filled=False, risers=False)
    box((3.4, .11, 1.55), (4.1, .75, -.52), concrete())
    cyl(.1, .3, (2.3, 1.5, -.15), pvc(), (0, math.pi / 2, 0))
    tip = excavator(9.6, 1.9, math.pi, ((0, 0), (2.1, 3.2), (4.6, 2.5)))
    hook = (4.1, 1.55, 2.6)
    for x in (2.7, 5.5):
        for y in (.95, 2.15):
            chain(hook, (x, y, .25))
    chain((tip[0], tip[1], tip[2] - .7), hook)
    dirt_pile(11.3, 5.6, 2.2, 1.5)
    sky(26, -42)
    camera(**WIDE)


def repair():
    ground()
    woods()
    house(1.5, 11.5, 10, style='cream', roof='4a3f38')
    service_line(1.3, 4.3, (7.2, 12), risers=False)
    riser(3.4, .7, -.55, .12, lid=False)
    riser(5.3, .7, -.55)
    cyl(.41, .07, (2.35, .55, .42), green(), (1.15, 0, .3), bevel=.02)
    p = mat('pump', '1d2b36', .35, coat=.5)
    cyl(.15, .5, (5.25, -.02, -1.72), p)
    cyl(.19, .1, (5.25, -.02, -2.0), p)
    tube([(5.25, -.02, -1.45), (5.25, -.02, -.75), (5.8, -.02, -.75)], .04, pvc())
    sphere(.09, (5.62, -.06, -1.25), mat('float', 'e2572b', .4), 3)
    tube([(5.62, -.06, -1.16), (5.5, -.06, -.95), (5.28, -.06, -.9)], .012, dark())
    toolbox(6.5, .7)
    van(8.8, 5.2, math.pi + .35)
    sky(28, -42)
    camera((1, -12.2, 3.0), (1, 4, .75), 31)


def inspection():
    ground()
    woods()
    house(2, 12, 10, style='white', roof='39464d')
    service_line(1.3, 4.3, (7.2, 12), risers=False)
    riser(3.4, .7, -.55, .12, lid=False)
    riser(5.3, .7, -.55)
    cyl(.41, .07, (2.45, .6, .1), green(), bevel=.02)
    w = mat('pole', 'e9d9a5', .4)
    cyl(.028, 3.6, (3.45, .05, -.25), w)
    for i in range(16):
        cyl(.03, .05, (3.45, .05, -1.9 + i * .22), mat('mark', 'c0392b', .5), bevel=0)
    spot((3.1, -2.2, 1.6), (3.5, 0, -1.3), 260, .5)
    box((.34, .46, .03), (6.5, .7, .3), mat('board', '8a5a33', .6), .01, (.9, 0, .2))
    box((.28, .38, .03), (6.495, .685, .315), white(), .002, (.9, 0, .2))
    toolbox(7.3, .9)
    sky(30, -42)
    camera((1, -12.2, 3.0), (1, 4, .75), 31)


def replacement():
    ground(hole=(1.0, 6.2, 3.2, -2.1))
    woods()
    house(0, 15, 10, style='blue')
    rocks(1300, (1.2, 6.0), (.2, 3.0), (-2.1, -1.98), (.04, .09), mat('gravel', '9b968c', .9, color2='c6c1b5', scale=12), 1)
    tank(3.6, 3.4, 1.5, -.45, .9, 1.7, filled=False, risers=False)
    box((3.4, .11, 1.5), (3.6, .95, -1.2), concrete())
    riser(2.7, 1.75, -.45, .15)
    riser(4.6, 1.75, -.45, .15)
    tube([(1.0, 1.75, -.85), (1.95, 1.75, -.9)], .09, pvc())
    tube([(5.2, 1.75, -.95), (6.3, 1.75, -1.0)], .09, pvc())
    # the old tank, lifted out: stained, chipped and leaning
    old = mat('oldtank', '4a4034', .95, color2='857a66', scale=2.4, bump=.9, bscale=12)
    box((2.3, 1.3, 1.15), (8.3, 1.7, .62), old, .05, (0, .06, -.25))
    for i in range(5):
        tube([(7.5 + i * .35, .93 + i * -.06, 1.1), (7.6 + i * .33, .9 + i * -.06, .75), (7.45 + i * .36, .89 + i * -.06, .35)], .012, dark())
    excavator(7.4, 6.6, math.pi + .25, ((0, 0), (2.0, 3.0), (4.2, 2.0)))
    dirt_pile(12, 5.5, 2.0, 1.4)
    sky(25, -42)
    camera(**WIDE)


def emergency():
    ground()
    woods()
    house(2.4, 8.5, 10, glow=5)
    service_line(1.2, 4.3, (7.4, 13))
    panel(6.9, 1.9, alarm=True)
    puddle(4.3, 1.5, 1.9, .55)
    van(10.2, 4.4, math.pi + .28, lights=True)
    area((3, -6, 1.5), (4.3, 0, -1.5), 130, 3, 'ffd9a0')
    sky(35, 40, .5, night=True)
    camera((.6, -15, 3.3), (.6, 4, 1.1), 31)


def maintenance():
    ground()
    woods()
    house(2, 12, 10, style='cream', roof='4a3f38')
    service_line(1.2, 4.2, None)
    tube([(5.7, -.06, -1.0), (8.6, -.06, -1.0), (8.6, .3, -.1)], .05, mat('purple', '6a3f9a', .4))
    panel(6.5, 1.6)
    sprinkler(8.6, 1.4)
    for x in (4.15,):
        bub = mat('bubble', 'd9f3f6', .05, coat=1)
        for i in range(160):
            sphere(.012 + .02 * RNG.random(), (RNG.uniform(4.85, 5.55), -.13, RNG.uniform(-2.0, -1.1)), bub, 1)
    shrub((.2, 3, 0), .5)
    sky(30, -42)
    camera((1, -14, 3.3), (1, 4, 1.0), 31)


def drain():
    ground(depth=5)
    woods()
    house(1.5, 12, 10)
    half_pipe(-14, 14, -1.55, .82, mat('oldpipe', 'b9bcb6', .4, color2='d5d7d0', scale=3), -.1)
    roots(6.9, -1.55, .82, 46, -.1)
    grease = mat('grease', '4a3a20', .5, color2='80683a', scale=6, bump=.9, bscale=10)
    for i in range(36):
        sphere(RNG.uniform(.09, .24), (RNG.uniform(6.1, 8.2), .22 + RNG.uniform(-.2, .2), -2.12 + RNG.uniform(0, .5) ** 1.5), grease, 3, (1.4, .8, .7))
    # jetting hose, nozzle and water
    tube([(-14, .1, -2.1), (2, .1, -2.08), (3.1, .05, -1.75), (3.9, .05, -1.6)], .07, mat('hose', 'd8541f', .4, coat=.4))
    cyl(.13, .5, (4.1, .05, -1.58), mat('brass', 'd1a545', .25, 1), (0, math.pi / 2, 0), r2=.07)
    water = mat('jet', 'dff4fb', .05, emit=.35)
    P = []
    for i in range(16000):
        t = RNG.random() ** .8
        a = RNG.uniform(0, 6.283)
        rr = .5 * t * RNG.random() ** .5
        P.append((4.35 + 2.3 * t, .05 + rr * math.cos(a) * .6 - .1 * t, -1.58 + rr * math.sin(a) - .12 * t * t))
    add(cards(np.array(P), .017, water, 'jet'), 'jet')
    box((28, .9, .14), (0, .3, -2.25), mat('flow', '5d8b90', .05, bump=.3, bscale=5, coat=1), .01)
    area((4, -5, 0), (5, 0, -1.6), 160, 2.5, 'fff0d8')
    sky(28, -42)
    camera((1, -9.6, .9), (1, 4, -.25), 29)


def sewer():
    ground(hole=(1.6, 7.6, 2.6, -1.9))
    woods()
    house(1, 13.5, 10, style='white', roof='39464d')
    rocks(1200, (1.8, 7.4), (.2, 2.4), (-1.9, -1.8), (.03, .07), mat('gravel', '9b968c', .9, color2='c6c1b5', scale=12), 1)
    clay = mat('clay', '7d4a30', .8, color2='9d6343', scale=5, bump=.4, bscale=12)
    z = -1.35
    cyl(.2, 1.5, (2.2, 1.0, z), clay, (0, math.pi / 2, 0))
    cyl(.2, 1.3, (7.2, 1.0, z), clay, (0, math.pi / 2, 0))
    cyl(.19, 3.7, (4.75, 1.0, z), pvc(), (0, math.pi / 2, 0))
    for x in (2.95, 6.55):
        cyl(.26, .42, (x, 1.0, z), dark(), (0, math.pi / 2, 0), bevel=.03)
        for s in (-.13, .13):
            cyl(.27, .035, (x + s, 1.0, z), steel(), (0, math.pi / 2, 0), bevel=0)
    for i in range(9):  # broken pieces of the old line
        box((RNG.uniform(.2, .45), .05, RNG.uniform(.15, .3)), (RNG.uniform(7.9, 9.4), RNG.uniform(.4, 1.2), .15), clay, .01, tuple(RNG.uniform(-.6, .6, 3)))
    excavator(10.2, 4.6, math.pi + .1, ((0, 0), (1.7, 2.6), (3.6, 1.3)), scale=.85)
    dirt_pile(-.9, 3.6, 1.7, 1.1)
    toolbox(8.2, 2.4)
    sky(26, -42)
    camera((.8, -12.6, 3.4), (.8, 4, .5), 30)


def camera_inspection():
    ground(depth=5)
    woods()
    house(1.5, 12, 10, style='cream', roof='4a3f38')
    half_pipe(-14, 14, -1.55, .82, mat('innerpipe', '8d8f8a', .5, color2='b6b8b1', scale=3), -.1)
    roots(8.0, -1.55, .82, 22, -.1)
    b = mat('bot', '22282b', .3, .5)
    cyl(.17, .95, (4.5, .1, -1.78), b, (0, math.pi / 2, 0), bevel=.04)
    cyl(.2, .2, (5.05, .1, -1.75), steel(), (0, math.pi / 2, 0), bevel=.03)
    cyl(.15, .03, (5.17, .1, -1.75), mat('lens', 'fffbe8', .1, emit=30), (0, math.pi / 2, 0))
    for x in (4.15, 4.8):
        for y in (-.1, .3):
            cyl(.15, .09, (x, y, -2.0), dark(), (math.pi / 2, 0, 0), bevel=.03)
    tube([(-14, .1, -2.05), (2.4, .1, -2.0), (4.0, .1, -1.78)], .035, mat('cable', 'f4c542', .4))
    spot((5.25, .1, -1.75), (9, .2, -1.65), 420, 1.3)
    box((28, .9, .12), (0, .3, -2.27), mat('flow', '5d7377', .05, bump=.3, bscale=5, coat=1), .01)
    # monitor case on the lawn
    box((.95, .55, .3), (7.2, 1.0, .2), dark(), .04)
    box((.95, .07, .65), (7.2, 1.28, .65), dark(), .03, (-.18, 0, 0))
    box((.78, .02, .5), (7.2, 1.225, .66), mat('screen', '7fd0e6', .1, emit=1.6), .01, (-.18, 0, 0))
    area((4, -5, 0), (4.5, 0, -1.6), 70, 2.5, 'cfe3ff')
    sky(28, -42)
    camera((1, -9.6, .9), (1, 4, -.25), 29)


def lufkin():
    ground()
    woods(n=70)
    house(4, 7.8, 10)
    service_line(.1, 4.3, (7.4, 13))
    plant(pine(12), (-2.6, 6, 0), 1)
    plant(pine(13), (11.6, 7.5, 0), 1)
    sky(24, -45)
    camera(**WIDE)


def jasper():
    ground('sand')
    lake(15)
    woods(58, 70, (-60, 60))
    house(3.4, 7.6, 9, style='blue')
    service_line(.1, 4.3, (7.4, 13))
    dock(10.6, 14)
    for p, s in (((-3, 7, 0), 1), ((9.9, 10.5, 0), .9), ((13.5, 8, 0), 1.05)):
        plant(pine(13), p, s)
    sky(22, -45)
    camera(**WIDE)


def polk():
    ground('sand')
    lake(16)
    woods(58, 70, (-60, 60))
    house(4.6, 8, 9.5, style='cream', roof='5a4538')
    service_line(.1, 4.3, (7.4, 13))
    plant(oak(tint=('4f7226', '7d9a35')), (-1.8, 7.5, 0), 1.2)
    plant(oak(), (12, 9.5, 0), 1.25)
    sky(30, -40)
    camera(**WIDE)


def rusk():
    ground('red')
    woods()
    barn(4.4, 15.5)
    house(9.5, 20, 9, style='white')
    fence(-14, 1.2, 6)
    service_line(.1, 4.3, (7.4, 13))
    for x, y in ((8.4, 7.5), (10.2, 8.4), (9.6, 6.2)):
        bale(x, y, .3)
    plant(oak(), (-2.5, 10, 0), 1.4)
    sky(24, -45)
    camera(**WIDE)


def houston():
    ground(dry=1)
    woods(30)
    house(4, 9, 11, style='white', roof='6b4b3a')
    fence(-14, 14, 4.6)
    service_line(.1, 4.3, (7.4, 13))
    plant(oak(), (-3, 9, 0), 1.45)
    plant(oak(), (12.3, 10.5, 0), 1.3)
    sky(17, -50, warm='ffd29a')
    camera(**WIDE)


def trinity():
    ground()
    woods(n=60, tint=('6d7a24', 'b5802a'))
    house(4, 8, 10, style='blue', roof='40464b', glow=2)
    service_line(.1, 4.3, (7.4, 13))
    plant(oak(tint=('a5651d', 'cf9033')), (-2.6, 7.5, 0), 1.25)
    plant(oak(tint=('8f6a20', 'c9a238')), (11.8, 9.5, 0), 1.25)
    sky(15, -52, warm='ffcf95')
    camera(**WIDE)


def sabine():
    ground('sand')
    lake(15, '5f6678')
    woods(58, 70, (-60, 60))
    house(3.6, 7.8, 9, style='cream', glow=4)
    service_line(.1, 4.3, (7.4, 13))
    dock(10.8, 14)
    plant(pine(13), (-2.6, 7, 0), 1)
    plant(pine(14), (13.2, 8.5, 0), 1)
    sky(8, -62, warm='ff9d52', sun=3.6)
    camera(**WIDE)


def areas():
    ground()
    woods(34, 70, (-50, 50))
    house(3.0, 8, 8, style='brick')
    house(12.5, 12, 8, style='blue')
    house(-5, 17, 8, style='cream', roof='5a4538')
    house(7.6, 23, 8, style='white')
    service_line(-.6, 3.0, (6.0, 9.6))
    plant(oak(), (8.2, 9.6, 0), .95)
    plant(pine(12), (-2.8, 9, 0), 1)
    sky(28, -42)
    camera((0, -17, 5.6), (0, 4, 1.35), 30)


def services():
    ground()
    woods()
    house(2.0, 10.5, 10)
    service_line(.4, 4.1, (7.2, 13))
    excavator(9.6, 5.2, math.pi + .5, ((0, 0), (1.9, 2.8), (3.7, 1.25)))
    dirt_pile(5.9, 3.6, 1.1, .7)
    sky(24, -45)
    camera(**WIDE)


def contact():
    ground()
    woods()
    house(3, 11, 10.5)
    van(7.6, 4.6, math.pi + .45)
    box((3.4, 9, .06), (10.4, 7, .07), concrete(), .01)
    service_line(.1, 4.3, (7.4, 13))
    plant(oak(), (-3.2, 8, 0), 1.25)
    sky(27, -42)
    camera((0, -14.5, 2.9), (0, 4, 1.35), 31)


def about():
    ground()
    woods(n=70)
    van(3.8, 3.7, math.pi + .5)
    excavator(9.3, 6.0, math.pi + .7, ((0, 0), (1.9, 2.9), (3.6, 1.35)))
    tank(6.9, 2.4, 1.2, 1.3, 1.2, 1.3, filled=False, risers=False)
    box((2.4, .11, 1.2), (6.9, 1.25, .7), concrete())
    riser(6.4, 1.85, 1.3, 1.55)
    riser(7.5, 1.85, 1.3, 1.55)
    for i, (x, z) in enumerate(((0, .2), (.28, .2), (.56, .2), (.14, .43), (.42, .43))):
        cyl(.11, 3, (9.2 + x, 1.3, z), pvc(), (1.45, 0, .5))
    sky(24, -45)
    camera((0, -12.5, 2.5), (0, 4, 1.55), 31)


def blog():
    ground()
    woods()
    house(1.5, 13, 10)
    service_line(1.1, 4.4, (7.3, 12), w=3.8, h=1.95)
    sky(28, -42)
    camera((1.2, -10.6, 2.0), (1.2, 4, .3), 30)


def home():
    ground()
    woods(n=60)
    house(3.6, 8.5, 11, glow=3)
    service_line(-.6, 4.0, (7.2, 13))
    plant(oak(), (-4, 7.5, 0), 1.3)
    plant(pine(13), (12, 8, 0), 1)
    sky(13, -55, warm='ffc98a', sun=3.5)
    camera(**WIDE)


def film_tank():
    """Wide still for the home video: the whole system below the lawn."""
    ground()
    woods()
    house(1, 11.5, 10, style='cream', roof='4a3f38')
    service_line(-3.4, .2, (3.2, 9), w=3.8, h=1.9)
    plant(oak(), (-7.5, 8, 0), 1.2)
    sky(28, -42)
    camera((.2, -11.5, 2.3), (.2, 4, .05), 30)


def film_install():
    """Wide still for the home video: a new tank going into the ground."""
    installation()
    camera((4.6, -13.5, 3.2), (4.6, 4, .95), 30)


FILM = {f.__name__: f for f in (film_tank, film_install)}
SCENES = {'camera': camera_inspection, **{f.__name__: f for f in (
    installation, repair, inspection, replacement, emergency, maintenance, drain, sewer, lufkin, jasper, polk, rusk,
    houston, trinity, sabine, areas, services, contact, about, blog, home)}}
# Horizontal centre of the phone crop, as a fraction of the picture.
FOCUS = {'drain': .7, 'camera': .68, 'about': .66}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--film', help='folder for the two 1600x900 stills used by scripts/video/make_hero_video.py')
    ap.add_argument('--draft', help='folder for small, fast PNG previews')
    a = ap.parse_args()
    if a.film:
        for name in a.names or FILM:
            reset()
            FILM[name]()
            render(Path(a.film) / f'{name}.png', 1600, 900, 64, .3)
        return
    for name in a.names or SCENES:
        reset()
        SCENES[name]()
        if a.draft:
            render(Path(a.draft) / f'{name}.png', 640, 273, 12)
            continue
        png = Path('/tmp') / f'hero-{name}.png'
        render(png, 1920, 820, 110)
        im = Image.open(png).convert('RGB')
        im.save(OUT / f'{name}-d-2.webp', quality=82, method=6)
        w = round(im.height * 640 / 960)
        x = min(max(round(FOCUS.get(name, .7) * im.width - w / 2), 0), im.width - w)
        im.crop((x, 0, x + w, im.height)).resize((640, 960), Image.LANCZOS).save(OUT / f'{name}-m55-2.webp', quality=70, method=6)
        print('done', name, flush=True)


if __name__ == '__main__':
    main()
