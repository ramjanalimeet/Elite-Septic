"""Builds the silent, seamlessly looping home hero video (assets/video/).

    python3 scripts/video/make_hero_video.py <folder with the Pexels clips>

Real footage comes from Pexels (free for commercial use, no credit required); save each as <id>.mp4:
  4770380  drone flying over a residential neighborhood
  5554470  mini excavator digging in a garden
  4376245  excavator bucket pouring soil
The other scenes are the site's own job photos with a slow camera move.
Needs ffmpeg, Pillow. Scene start times are mirrored in HERO_SCENES in scripts/redesign/home.py.
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / 'wp-content/uploads/2026'
W, H, FPS, FADE = 1280, 720, 30, 0.5
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
# The last scene is the lead-in to the first one, so the loop point is invisible.
SCENES = [
    # clip, start, seconds, crop (ffmpeg, before scaling to 16:9), colour
    ('clip', '4770380', 14.0, 3.5, 'null', 'eq=saturation=1.05'),
    ('clip', '5554470', 9.0, 3.9, 'null', 'eq=saturation=1.02'),
    ('clip', '4376245', 6.0, 3.4, 'crop=1280:720:0:300',  # keeps street signs out of frame
     'eq=brightness=0.06:contrast=1.08:saturation=1.1'),
    # photo, seconds, (centre x, centre y, zoom) at the start and at the end
    ('photo', '07/Elite-septic-installation-opt.webp', 3.8, (.44, .46, 1.14), (.56, .5, 1.14)),
    ('photo', '10/Septic-Installation-at-a-Rural-Home-2-opt.webp', 3.8, (.50, .5, 1.0), (.54, .5, 1.14)),
    ('photo', '10/Technician-Diagnosing-Septic-Access-Riser-new-opt.webp', 3.8, (.56, .52, 1.16), (.5, .5, 1.0)),
    ('clip', '4770380', 11.0, 3.0, 'null', 'eq=saturation=1.05'),
]


def clip(src, start, secs, crop, grade, out):
    vf = (f"{crop},scale={W}:{H}:flags=lanczos,fps={FPS},{grade},format=yuv420p")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(secs), '-i', src, '-vf', vf, '-an', *ENC, out], check=True)


def photo(src, secs, a, b, out):
    im = Image.open(src).convert('RGB')
    iw, ih = im.size
    n = round(secs * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', *ENC, out], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / (n - 1)
        cx, cy, z = (a[k] + (b[k] - a[k]) * t for k in range(3))
        ch = min(ih, iw * H / W) / z
        cw = ch * W / H
        x = min(max(cx * iw - cw / 2, 0), iw - cw)  # sub-pixel crop keeps the move smooth
        y = min(max(cy * ih - ch / 2, 0), ih - ch)
        p.stdin.write(im.resize((W, H), Image.BICUBIC, box=(x, y, x + cw, y + ch)).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f'ffmpeg failed on {src}')


def main(clips):
    out = ROOT / 'assets/video'
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        parts = [f'{tmp}/{i}.mp4' for i in range(len(SCENES))]

        def build(i):
            s = SCENES[i]
            if s[0] == 'clip':
                clip(f'{clips}/{s[1]}.mp4', s[2], s[3], s[4], s[5], parts[i])
            else:
                photo(PHOTOS / s[1], s[2], s[3], s[4], parts[i])
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(build, range(len(SCENES))))
        graph, last, at = [], '[0:v]', 0.0
        for i in range(1, len(SCENES)):
            at += (SCENES[i - 1][3] if SCENES[i - 1][0] == 'clip' else SCENES[i - 1][2]) - FADE
            graph.append(f'{last}[{i}:v]xfade=transition=fade:duration={FADE}:offset={at:.3f}[v{i}]')
            last = f'[v{i}]'
            print(f'scene {i + 1} starts at {at:.1f}s')
        inputs = [x for p in parts for x in ('-i', p)]
        video = out / 'hero-septic.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(graph), '-map', last, '-an', '-c:v', 'libx264',
                        '-preset', 'slow', '-crf', '30', '-maxrate', '1300k', '-bufsize', '2600k', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                        '-g', '60', '-movflags', '+faststart', str(video)], check=True)
        # The poster is the first frame, so playback starts without a jump.
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-frames:v', '1', f'{tmp}/p.png'], check=True)
        Image.open(f'{tmp}/p.png').save(out / 'hero-septic-poster.webp', quality=78, method=6)


if __name__ == '__main__':
    main(sys.argv[1])
