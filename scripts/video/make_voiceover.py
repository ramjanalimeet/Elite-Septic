"""Narration for the home hero video: one WAV per line, spoken by Kokoro (Apache-2.0, runs offline).

    pip install kokoro-onnx soundfile
    python3 scripts/video/make_voiceover.py <model.onnx> <voices.npz> <output folder>

Edit NARRATION to change what is said, then run make_hero_video.py: scene lengths follow the voice.
"""
import sys
from pathlib import Path

VOICE, SPEED = 'am_michael', .98
# (spoken text, caption on the page). Only say what the site already promises.
NARRATION = [
    ('Out here in East Texas, your septic system works hard, every single day.',
     'Out here in East Texas, your septic system works hard every single day.'),
    ('So when it needs attention, you want a local crew that knows this ground.',
     'When it needs attention, you want a local crew that knows this ground.'),
    ("We're Elite Septic. Licensed, insured, and based right here in Lufkin.",
     'We’re Elite Septic: licensed, insured and based right here in Lufkin.'),
    ('We install new systems, sized for your soil, and we handle the permits for you.',
     'We install new systems sized for your soil, and handle the permits.'),
    ('We repair tanks, pipes, and drain lines.',
     'We repair tanks, pipes and drain lines.'),
    ("And our inspections show you exactly what's going on underground.",
     'Our inspections show you exactly what’s going on underground.'),
    ('You get one flat-rate price, in writing, before any work begins.',
     'You get one flat-rate price, in writing, before any work begins.'),
    ("And if it's an emergency? A real person answers, day or night.",
     'Emergency? A real person answers, day or night.'),
    ('Call or text nine three six, two oh eight, three one five three. Elite Septic. Your estimate is free.',
     'Call or text (936) 208-3153. Your estimate is free.'),
]


def main(model, voices, out):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(model, voices)
    Path(out).mkdir(parents=True, exist_ok=True)
    for i, (text, _) in enumerate(NARRATION):
        a, rate = k.create(text, voice=VOICE, speed=SPEED)
        loud = np.flatnonzero(np.abs(a) > .01)
        a = a[max(loud[0] - 400, 0):loud[-1] + 3000]
        sf.write(f'{out}/{i}.wav', a, rate)
        print(i, f'{len(a) / rate:.2f}s', text)


if __name__ == '__main__':
    main(*sys.argv[1:4])
