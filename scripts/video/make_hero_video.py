"""Builds the narrated, looping home hero video (assets/video/) and its scene list (hero_scenes.json).

    python3 scripts/video/make_voiceover.py <model.onnx> <voices.npz> <voice folder>
    python3 scripts/images/make_hero_images.py --film <3D folder>      # the two 3D stills
    python3 scripts/video/make_hero_video.py <Pexels folder> <3D folder> <voice folder>

Real footage comes from Pexels (free for commercial use, no credit required); save each as <id>.mp4:
  4770380  drone flying over a residential neighborhood
  5554470  mini excavator digging in a garden
Two scenes are our own 3D cutaways; the others are the site's job photos with a slow camera move.
The music bed is synthesised below. Needs ffmpeg, Pillow, numpy, fontTools and brotli.
"""
import json
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from make_voiceover import NARRATION  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / 'wp-content/uploads/2026'
LOGO = ROOT / 'wp-content/uploads/es-hero/logo-solid-640-1784744087.webp'
FONT = ROOT / 'wp-content/astra-local-fonts/plus-jakarta-sans/LDIoaomQNQcsA88c7O9yZ4KMCoOg4Ko20yw.woff2'
W, H, FPS, FADE, RATE = 1280, 720, 30, .5, 48000
LEAD, TAIL = .45, .4  # quiet time around each spoken line
GOLD, INK = (244, 197, 66), (9, 30, 28)
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p']
# One scene per narration line: source, move, small tag, title.
# Check every photo for signs and phone numbers before using it: some show a wrong number, cropped out here.
# clip: start second. photo / 3d: (centre x, centre y, zoom) at the start and at the end.
SCENES = [
    ('clip', '4770380', 14.0, 'East Texas', 'Your septic system\nworks every day'),
    ('clip', '5554470', 8.6, 'Local crew', 'We know\nthis ground'),
    ('photo', '09/septic-inspection-lufkin-tx-opt.webp', ((.5, .5, 1.0), (.46, .46, 1.14)), 'Elite Septic', 'Licensed, insured\n& Lufkin based'),
    ('3d', 'film_install', ((.42, .5, 1.0), (.56, .56, 1.25)), 'Installation', 'New systems,\npermits handled'),
    ('photo', '09/Sewer-line-repair-opt.webp', ((.6, 1, 1.42), (.54, 1, 1.56)), 'Repairs', 'Tanks, pipes\n& drain lines'),
    ('3d', 'film_tank', ((.4, .5, 1.0), (.6, .62, 1.3)), 'Inspections', 'See what’s\nunderground'),
    ('photo', '09/Septic-Inspection-for-Home-Buyers-and-Sellers-opt.webp', ((.52, .5, 1.13), (.5, .5, 1.0)), 'Flat-rate pricing', 'Your price,\nin writing'),
    ('photo', '10/Frame-24-opt.webp', ((.45, .5, 1.0), (.56, .5, 1.1)), '24/7 emergencies', 'Day or night,\nwe answer'),
    ('end', '4770380', 30.0, '', ''),
]
# Chapter buttons under the video: label and the scene they jump to.
CHAPTERS = [('Install', 3), ('Repair', 4), ('Inspect', 5), ('Emergency', 7)]


def ease(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


def fonts(tmp):
    from fontTools.ttLib import TTFont
    f = TTFont(FONT)
    f.flavor = None
    f.save(f'{tmp}/jakarta.ttf')


def font(tmp, size, weight=800):
    f = ImageFont.truetype(f'{tmp}/jakarta.ttf', size)
    f.set_variation_by_axes([weight])
    return f


def shade():
    """Soft dark corner behind the titles."""
    y, x = np.mgrid[0:H, 0:W]
    a = np.clip(1.15 - np.hypot(x / (W * .72), y / (H * .8)), 0, 1) ** 1.1 * 215
    im = Image.new('RGBA', (W, H), (*INK, 0))
    im.putalpha(Image.fromarray(a.astype('uint8')))
    return im


def title_layers(tmp, tag, title):
    """Tag and title lines as separate layers, so they can slide in one after another."""
    out = []
    im = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 62, 68, 92), 4, fill=GOLD)
    d.text((84, 77), tag, font=font(tmp, 28, 700), fill=GOLD, anchor='lm')
    out.append(im)
    for i, line in enumerate(title.split('\n')):
        im = Image.new('RGBA', (W, H))
        ImageDraw.Draw(im).text((58, 104 + i * 78), line, font=font(tmp, 68), fill='white')
        out.append(im)
    return out


def end_layers(tmp):
    im = Image.new('RGBA', (W, H))
    logo = Image.open(LOGO).convert('RGBA')
    white = Image.new('RGBA', logo.size, 'white')
    white.putalpha(logo.getchannel('A'))
    white = white.resize((420, round(420 * logo.height / logo.width)), Image.LANCZOS)
    im.alpha_composite(white, ((W - 420) // 2, 120))
    a = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(a)
    d.text((W / 2, 342), 'Call or text, day or night', font=font(tmp, 34, 600), fill='white', anchor='mm')
    d.text((W / 2, 424), '(936) 208-3153', font=font(tmp, 104), fill=GOLD, anchor='mm')
    b = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(b)
    f = font(tmp, 30, 700)
    w = d.textlength('Free estimate · Flat-rate price in writing', font=f)
    d.rounded_rectangle((W / 2 - w / 2 - 30, 506, W / 2 + w / 2 + 30, 566), 30, fill=(255, 255, 255, 34), outline=(255, 255, 255, 110), width=2)
    d.text((W / 2, 536), 'Free estimate · Flat-rate price in writing', font=f, fill='white', anchor='mm')
    return [im, a, b]


def place(frame, layer, k, dx=0, dy=0):
    if k <= 0:
        return
    if k < 1:
        layer = layer.copy()
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * k)))
    frame.paste(layer, (round(dx), round(dy)), layer)


def frames(scene, n, folders, tmp):
    kind, src, move = scene[:3]
    if kind in ('clip', 'end'):
        vf = f'scale={W}:{H}:flags=lanczos,fps={FPS},eq=saturation=1.06:contrast=1.03'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(move), '-i', f'{folders[0]}/{src}.mp4', '-vf', vf, '-frames:v', str(n),
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        last = None
        for _ in range(n):
            b = p.stdout.read(W * H * 3)
            last = Image.frombytes('RGB', (W, H), b) if len(b) == W * H * 3 else last
            yield last.copy()
        p.wait()
        return
    im = Image.open(PHOTOS / src if kind == 'photo' else f'{folders[1]}/{src}.png').convert('RGB')
    iw, ih = im.size
    (ax, ay, az), (bx, by, bz) = move
    for i in range(n):
        t = i / (n - 1)
        t = t * .75 + t * t * (3 - 2 * t) * .25  # gentle start and stop
        cx, cy, z = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
        ch = min(ih, iw * H / W) / z
        cw = ch * W / H
        x, y = min(max(cx * iw - cw / 2, 0), iw - cw), min(max(cy * ih - ch / 2, 0), ih - ch)
        yield im.resize((W, H), Image.BICUBIC, box=(x, y, x + cw, y + ch))  # sub-pixel crop keeps the move smooth


def build(job):
    i, secs, folders, tmp, out = job
    scene, n = SCENES[i], round(secs * FPS)
    end = scene[0] == 'end'
    layers = end_layers(tmp) if end else title_layers(tmp, scene[3], scene[4])
    dark = Image.new('RGBA', (W, H), (*INK, 205)) if end else shade()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', *ENC, out], stdin=subprocess.PIPE)
    for j, f in enumerate(frames(scene, n, folders, tmp)):
        t = j / FPS
        if end:
            f = f.filter(ImageFilter.GaussianBlur(7))
        place(f, dark, 1)
        for k, layer in enumerate(layers):
            # the first scene opens with its title in place: it is also the poster
            q = 1 if i == 0 else ease((t - .3 - k * .14) / .55)
            place(f, layer, q, 0 if end else (q - 1) * 46, (1 - q) * 26 if end else 0)
        p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed on scene {i}')


def music(secs):
    """Quiet, warm pad with soft plucked notes: D, A, Bm, G, eight seconds each pair."""
    n = int(secs * RATE)
    out = np.zeros(n)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(38, 57, 62, 66), (45, 57, 61, 64), (47, 59, 62, 66), (43, 59, 62, 67)]
    bar = 4.0
    for b in range(int(secs / bar) + 1):
        at, c = b * bar, chords[b % 4]
        s0 = int(at * RATE)
        t = np.arange(int(min((bar + 1.6) * RATE, n - s0))) / RATE
        if len(t) < 100:
            break
        env = np.clip(t / 1.1, 0, 1) * np.clip((bar + 1.6 - t) / 1.6, 0, 1)
        for m in c:
            for det in (-.05, .05):
                f = hz(m + det)
                out[s0:s0 + len(t)] += env * sum(np.sin(2 * np.pi * f * h * t) / h ** 2.3 for h in (1, 2, 3)) * (.05 if m < 50 else .032)
        for q, m in enumerate((c[1] + 12, c[2] + 12, c[3] + 12, c[2] + 12, c[1] + 24, c[3] + 12, c[2] + 12, c[1] + 12)):
            s = int((at + q * bar / 8) * RATE)
            u = np.arange(min(int(1.6 * RATE), n - s)) / RATE
            if len(u) > 100:
                out[s:s + len(u)] += np.clip(u / .006, 0, 1) * np.exp(-u * 4) * (np.sin(2 * np.pi * hz(m) * u) + .25 * np.sin(4 * np.pi * hz(m) * u)) * .045
    return out * np.clip(np.arange(n) / RATE / 1.2, 0, 1) * np.clip((n - np.arange(n)) / RATE / 1.8, 0, 1)


def write_wav(path, a):
    with wave.open(str(path), 'wb') as w:
        w.setparams((1, 2, RATE, 0, 'NONE', ''))
        w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())


def read_voice(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ar', str(RATE), '-ac', '1', '-f', 's16le', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, '<i2') / 32768


def main(clips, film, voice):
    out = ROOT / 'assets/video'
    lines = [read_voice(f'{voice}/{i}.wav') for i in range(len(SCENES))]
    assert len(NARRATION) == len(SCENES)
    step = [LEAD + len(a) / RATE + TAIL for a in lines]  # from one scene start to the next
    step[-1] += .9  # leave the phone number up a little longer
    starts = np.concatenate([[0], np.cumsum(step)])
    total = float(starts[-1])
    with tempfile.TemporaryDirectory() as tmp:
        fonts(tmp)
        parts = [f'{tmp}/{i}.mp4' for i in range(len(SCENES))]
        jobs = [(i, step[i] + (FADE if i < len(SCENES) - 1 else 0), (clips, film), tmp, parts[i]) for i in range(len(SCENES))]
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(build, jobs))
        mix = np.zeros(int(total * RATE))
        for s, a in zip(starts, lines):
            k = int((s + LEAD) * RATE)
            mix[k:k + len(a)] += a[:len(mix) - k]
        write_wav(f'{tmp}/voice.wav', mix)
        write_wav(f'{tmp}/music.wav', music(total))
        graph, last = [], '[0:v]'
        for i in range(1, len(SCENES)):
            graph.append(f'{last}[{i}:v]xfade=transition=fade:duration={FADE}:offset={starts[i]:.3f}[v{i}]')
            last = f'[v{i}]'
        n = len(SCENES)
        graph += [f'[{n}:a]highpass=f=75,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3800:t=q:w=1:g=2,'
                  'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,asplit[vo][key]',
                  f'[{n + 1}:a]volume=.5[m0]', '[m0][key]sidechaincompress=threshold=.03:ratio=4:attack=60:release=500[m]',
                  '[vo][m]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=8[a]']
        video = out / 'hero-septic.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *[x for p in parts for x in ('-i', p)], '-i', f'{tmp}/voice.wav', '-i', f'{tmp}/music.wav',
                        '-filter_complex', ';'.join(graph), '-map', last, '-map', '[a]', '-t', f'{total:.3f}',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '31', '-maxrate', '950k', '-bufsize', '1900k', '-profile:v', 'high',
                        '-pix_fmt', 'yuv420p', '-g', '60', '-c:a', 'aac', '-b:a', '96k', '-ar', str(RATE), '-ac', '1',
                        '-movflags', '+faststart', str(video)], check=True)
        # The poster is the first frame, so playback starts without a jump.
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-frames:v', '1', f'{tmp}/p.png'], check=True)
        Image.open(f'{tmp}/p.png').save(out / 'hero-septic-poster.webp', quality=78, method=6)
        for label, i in CHAPTERS:  # chapter thumbnails, without the burned-in title
            f = list(frames(SCENES[i], 3, (clips, film), tmp))[2 if SCENES[i][0] == '3d' else 0]
            f.resize((320, 180), Image.LANCZOS).save(out / f'chapter-{label.lower()}.webp', quality=74, method=6)
    data = {'seconds': round(total), 'scenes': [[round(float(s), 2), c] for s, (_, c) in zip(starts, NARRATION)],
            'chapters': [[label, round(float(starts[i]) + FADE, 2), round(float(starts[i + 1]), 2)] for label, i in CHAPTERS]}
    Path(__file__).with_name('hero_scenes.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    print(data)


if __name__ == '__main__':
    main(*sys.argv[1:4])
