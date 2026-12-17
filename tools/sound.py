"""The newscast's music and effects, made from scratch with math, so there is nothing to license.   python tools/sound.py
   theme.mp3 came from ElevenLabs Music. This makes a spare one, theme-spare.mp3.
   Swap in your own by replacing the files in studio/assets. The logo lands 7 seconds into the theme."""
import os, subprocess, numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; R = np.random.default_rng(4); A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio', 'assets')
T = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
flt = lambda x, f, k='low', n=2: sosfilt(butter(n, f, k, fs=SR, output='sos'), x)
saw = lambda f, x, ph=0: 2 * ((f * x + ph) % 1) - 1
def brass(ms, d, v=1., fall=.35):
    x = T(d); y = 0
    for m in ms:
        for c in (-.07, 0, .06): y = y + saw(hz(m + c) * (1 + .0022 * np.sin(2 * np.pi * 5.1 * x) * np.minimum(1, x / .5)), x, R.random())
    e = np.minimum(1, x / .035) * (.72 + .28 * np.exp(-x * 5)) * np.clip((d - x) / fall, 0, 1); b = flt(y, 900) * .8 + flt(y, 2900) * np.exp(-x * 3) * .7 + flt(y, 1700) * .5
    return b * e * v * .06
def strings(m, d, v=1.):  # short, bowed notes for the ostinato
    x = T(d); y = sum(saw(hz(m + c), x, R.random()) for c in (-.09, -.03, .04, .1)); return flt(flt(y, 3400), 180, 'high') * np.minimum(1, x / .008) * np.exp(-x * 9) * v * .085
def pad(ms, d, v=1.):
    x = T(d); y = sum(saw(hz(m + c), x, R.random()) for m in ms for c in (-.08, 0, .07)); return flt(y, 1300) * np.minimum(1, x / .6) * np.clip((d - x) / .9, 0, 1) * v * .03
def timp(m, v=1.): x = T(1.5); f = hz(m) * (1 + .12 * np.exp(-x * 26)); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 3.4) + flt(R.normal(size=len(x)), 420) * np.exp(-x * 30) * 1.4) * v * .5
def boom(v=1.): x = T(2.4); return (np.sin(2 * np.pi * (38 * x + 22 * (1 - np.exp(-x * 14)) / 14 * 3)) * np.exp(-x * 1.9) + flt(R.normal(size=len(x)), [200, 2400], 'band') * np.exp(-x * 16) * .5) * v * .7
def cym(d, v=1., up=False): x = T(d); e = (x / d) ** 2.6 if up else np.exp(-x * 2.1); return flt(R.normal(size=len(x)), 4200, 'high') * e * v * .12
def tick(v=1.): x = T(.05); return flt(R.normal(size=len(x)), [3200, 8000], 'band') * np.exp(-x * 150) * v * .3
def ping(m, v=1.): x = T(1.6); return (np.sin(2 * np.pi * hz(m) * x) + .4 * np.sin(2 * np.pi * hz(m) * 2.01 * x) * np.exp(-x * 4)) * np.exp(-x * 3.2) * np.minimum(1, x / .003) * v * .14
def snare(v=1.): x = T(.22); return (flt(R.normal(size=len(x)), [900, 7000], 'band') * np.exp(-x * 24) + np.sin(2 * np.pi * 190 * x) * np.exp(-x * 32) * .5) * v * .34
def horn(v=1.): x = T(.26); y = sum(np.tanh(3 * np.sin(2 * np.pi * f * x)) for f in (415, 523)); return flt(y, 2600) * np.minimum(1, x / .01) * np.clip((.26 - x) / .03, 0, 1) * v * .08
class Mix:
    def __init__(s, d): s.b = np.zeros((int(d * SR), 2))
    def put(s, at, y, pan=0.): i = int(at * SR); y = y[:max(0, len(s.b) - i)]; s.b[i:i + len(y), 0] += y * np.sqrt(.5 * (1 - pan)); s.b[i:i + len(y), 1] += y * np.sqrt(.5 * (1 + pan))
    def save(s, name, wet=.22, room=1.8, out=.8):
        n = int(room * SR); x = np.arange(n) / SR; b = s.b.copy()
        for c in (0, 1): ir = flt(R.normal(size=n), 4600) * np.exp(-x * 4.6 / room); ir /= np.sqrt((ir ** 2).sum()); b[:, c] += fftconvolve(s.b[:, c], ir)[:len(b)] * wet
        m = int(out * SR); b[-m:] *= np.linspace(1, 0, m)[:, None] ** 1.5; b = np.tanh(b / np.abs(b).max() * 1.5) / np.tanh(1.5) * .89
        with wave.open('/tmp/x.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((b * 32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/x.wav', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=9', '-ar', '44100', '-b:a', '160k', os.path.join(A, name)], check=True); print(name, round(len(b) / SR, 1), 's')
def theme():
    # 132 beats a minute in D minor: an urgent string figure, a rising brass call, and the last hit on the logo at 4.9 seconds
    M = Mix(8.9); q = 60 / 132; chords = [(38, 62), (38, 62), (34, 58), (36, 60), (31, 55), (33, 57)]; fig = (0, 12, 7, 12, 3, 12, 7, 15)
    for bar in range(5):
        root = (50, 50, 46, 48, 45)[bar]
        for k in range(4 if bar < 5 else 0):
            for j in (0, 1, 2, 3): t = (bar * 2 + k * .5) * q + j * q / 8 * 1.0; t = bar * 2 * q + (k * 4 + j) * q / 8; t < 4.75 and M.put(t, strings(root + 12 + fig[(k * 4 + j) % 8], .2, .55 + .4 * (j % 2 == 0)), -.3 + .2 * (j % 3))
        M.put(bar * 2 * q, timp(root - 12, .85)); M.put((bar * 2 + 1.5) * q, timp(root - 12, .45))
    for i in range(int(4.8 / (q / 2))): M.put(i * q / 2, tick(.9 if i % 2 == 0 else .5), .35)
    for at, ms, d, v in ((0, (50, 57, 62), 1.7, 1.), (4 * q, (46, 53, 58, 65), .85, 1.), (6 * q, (48, 55, 60, 67), .85, 1.1), (8 * q, (49, 57, 61, 64, 69), 1.15, 1.25)): M.put(at, brass(ms, d, v)); M.put(at, pad([m - 12 for m in ms], d + .4, 1.))
    M.put(3.5, cym(1.4, 1.2, True)); M.put(0, boom(.7)); H = 4.9
    M.put(H, boom(1.35)); M.put(H, timp(38, 1.3)); M.put(H, cym(3.4, 1.5)); M.put(H, brass((38, 50, 57, 62, 66, 69, 74), 2.9, 1.55, 1.7)); M.put(H, pad((38, 50, 57, 62, 66), 3.9, 1.6))
    for i, m in enumerate((74, 78, 81, 86)): M.put(H + .75 + i * .16, ping(m, .9), -.3 + .2 * i)
    M.save('theme-spare.mp3', .26, 2.4, 1.3)
def traffic():
    M = Mix(4.4); q = 60 / 126
    for b in range(6): M.put(b * q, boom(.5) if b % 2 == 0 else snare(1.)); [M.put(b * q + j * q / 4, tick(.8 if j % 2 else 1.2), .3) for j in range(4)]
    for i, m in enumerate((40, 40, 43, 40, 45, 40, 47, 45, 40, 40, 43, 47)): x = T(.22); M.put(i * q / 2, flt(saw(hz(m), x) + saw(hz(m + .05), x), 900) * np.exp(-x * 7) * .34)
    for at, ms in ((0, (64, 68, 71)), (1.5, (64, 69, 73)), (2.5, (66, 71, 75)), (4, (64, 68, 71, 76))): M.put(at * q, brass(ms, .34 if at < 4 else 1.3, 1.1, .1 if at < 4 else .8))
    M.put(3.0 * q, horn(1.2), -.5); M.put(3.5 * q, horn(1.2), -.5); M.put(5 * q, cym(1.6, .8)); M.save('traffic.mp3', .16, 1.2, .9)
def sting(): M = Mix(2.4); M.put(0, timp(38, .7)); M.put(0, brass((50, 57, 62), .5, .7, .3)); M.put(.12, ping(74, .8), .2); M.put(.26, ping(81, .6), -.2); M.save('sting.mp3', .3, 1.8, 1.)
def whoosh(): x = T(.85); n = R.normal(size=len(x)); e = np.sin(np.pi * np.clip(x / .85, 0, 1)) ** 2; y = np.zeros(len(x)); [np.add(y, flt(n, [f, f * 1.9], 'band') * np.exp(-((x - c) / .13) ** 2), out=y) for f, c in ((400, .2), (900, .32), (1900, .43), (1000, .56), (450, .68))]; M = Mix(.95); M.put(0, y * e * .8); M.save('whoosh.mp3', .1, .6, .2)
theme(); traffic(); sting(); whoosh()
