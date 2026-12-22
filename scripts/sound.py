"""Music bed + SFX generated from shots.json, ducked under the voiceover, loudness-normalised, muxed.
Usage: python3 sound.py PROJECT/shots.json PROJECT/video_noaudio.mp4 "PROJECT/Final Title.mp4"

Music: emotional piano + strings at 70 BPM in D minor (look A), swelling into taiko drums + low brass
from music.epic_from (look B). SFX are placed automatically from each shot's transition ("in") and type.
Optional shots.json keys:  "music": {"epic_from": 22.0, "silence": [[13.25, 13.85]]}, "music_db": 0
Per shot: "ambience": "wind" | "fire" | "battle" | "radio" | "none"
"""
import os, sys, json, shutil, subprocess
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

def ffmpeg_bin():
    f = shutil.which("ffmpeg")
    if f: return f
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

CFGP = sys.argv[1]; PROJ = os.path.dirname(os.path.abspath(CFGP)); cfg = json.load(open(CFGP)); shots = cfg["shots"]
for i, s in enumerate(shots): s["end"] = shots[i + 1]["start"] if i + 1 < len(shots) else cfg["duration"]
SR, DUR = 44100, cfg["duration"]; FF = ffmpeg_bin()
N = int(SR * DUR); T = np.arange(N) / SR; rng = np.random.default_rng(3)
MUS = cfg.get("music", {})

def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR / 2 - 100)], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def hz(n): return 440 * 2 ** ((n - 69) / 12)
def at(sig, t0, out):
    i = int(max(0, t0) * SR); n = min(len(sig), N - i)
    if n > 0: out[i:i + n] += sig[:n]
def env_adsr(n, a, r):
    e = np.ones(n); ai = min(n, int(a * SR)); ri = min(n, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai); e[n - ri:] *= np.linspace(1, 0, ri); return e

# ------------------------------------------------ music
BEAT = 60 / 70
PROG = {"Dm": [50, 57, 62, 65, 69], "Bb": [46, 53, 58, 62, 65], "F": [41, 48, 53, 57, 60], "C": [48, 55, 60, 64, 67],
        "Gm": [43, 50, 55, 58, 62], "A": [45, 52, 57, 61, 64]}
ORDER = ["Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A"]
CH = []; tt = 0.0; k = 0
while tt < DUR: CH.append((tt, PROG[ORDER[k % len(ORDER)]])); tt += 4 * BEAT; k += 1

def piano(f, dur=2.6, vel=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, a in ((1, 1), (2, 0.45), (3, 0.22), (4, 0.12), (5, 0.06)):
        s += a * np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * t) * np.exp(-t * (1.6 + 0.9 * h))
    return s * np.minimum(1, t / 0.004) * vel

def pad(notes, n, t0):
    t = np.arange(n) / SR; s = np.zeros(n)
    for kk, m in enumerate(notes):
        for det in (-0.005, 0, 0.004):
            ph = rng.random() * 6.28
            for h in range(1, 7): s += np.sin(2 * np.pi * hz(m) * (1 + det) * h * t + ph * h) / h ** 1.4 * (1.2 if kk == 0 else 0.7)
    return s * (0.8 + 0.2 * np.sin(2 * np.pi * 0.17 * (t + t0))) / 12

music = np.zeros(N); strings = np.zeros(N)
for i, (st, notes) in enumerate(CH):
    en = min(DUR, CH[i + 1][0] if i + 1 < len(CH) else DUR); b = st; kk = 0
    while b < en - 0.01:
        at(piano(hz(notes[[2, 3, 4, 3][kk % 4]] + 12), vel=0.42 if kk % 4 else 0.55), b, music)
        if kk % 4 == 2: at(piano(hz(notes[4] + 12), vel=0.25), b + BEAT / 2, music)
        b += BEAT; kk += 1
    at(piano(hz(notes[0]), 3.5, 0.5), st, music)
    a0 = max(0, st - 0.4); n = int((en - a0 + 1.0) * SR)
    at(pad(notes, n, st) * env_adsr(n, 1.2, 1.2), a0, strings)
bloom = shots[0]["end"] - 0.25 if shots[0]["type"] == "desk" else 1.5
strings = lp(strings, 1500) * np.clip((T - bloom) / 1.5, 0, 1)

tv = [s["start"] for s in shots if s.get("in") == "tvoff"]
music_end = (tv[0] - 0.45) if tv else DUR
epic = MUS.get("epic_from")
brass = np.zeros(N); drums = np.zeros(N); swell = np.ones(N)
if epic is not None:
    swell = 1 + 0.55 * np.clip((T - epic + 0.4) / 2.0, 0, 1)
    for st, notes in CH:
        if st < epic - 2 * BEAT or st > music_end: continue
        n = int((4 * BEAT + 0.8) * SR); t = np.arange(n) / SR; sg = np.zeros(n)
        for h in range(1, 12): sg += np.sin(2 * np.pi * hz(notes[0] + 12) * h * t) / h * (1 if h % 2 else 0.6)
        at(sg * env_adsr(n, 0.5, 0.6) * 0.12, st, brass)
    brass = lp(brass, 900) * np.clip((T - epic + 0.2) / 1.5, 0, 1)
    def taiko(amp):
        n = int(0.7 * SR); t = np.arange(n) / SR; f = 68 * (1 + 0.8 * np.exp(-t * 30))
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) + 0.3 * lp(rng.normal(0, 1, n), 600) * np.exp(-t * 25)) * amp
    b = epic + 0.15; kk = 0; span = max(1.0, music_end - 0.3 - b)
    while b < music_end - 0.3:
        at(taiko((1.0 if kk % 4 == 0 else 0.55) * (0.5 + 0.5 * (b - epic) / span)), b, drums)
        if kk % 4 == 3: at(taiko(0.35), b + BEAT / 2, drums)
        b += BEAT; kk += 1
music = music * 0.9 + strings * 0.55 * swell + brass * 0.75 + drums * 0.6
for a, b in MUS.get("silence", []):
    music *= 1 - np.clip((T - a) / 0.35, 0, 1) * (1 - np.clip((T - b) / 0.15, 0, 1))
music *= 1 - np.clip((T - music_end) / 0.3, 0, 1)

# ------------------------------------------------ SFX
sfx = np.zeros(N)
def boom(f0=55, dur=2.2, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.4 * np.exp(-t * 9))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) + 0.5 * lp(rng.normal(0, 1, n), 300) * np.exp(-t * 6)
    return (s + 0.25 * hp(rng.normal(0, 1, n), 2500) * np.exp(-t * 18)) * amp
def whoosh(dur=0.7, f0=300, f1=3500, amp=0.5, rev=False):
    n = int(dur * SR); x = rng.normal(0, 1, n); out = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        p = i / n; p = 1 - p if rev else p; lo = f0 + (f1 - f0) * p
        out[i:i + seg] = bp(x[i:i + seg], lo, lo * 1.8 + 200)[:len(out[i:i + seg])]
    return out * ((np.sin(np.pi * np.linspace(0, 1, n)) ** 2) if rev else np.linspace(0, 1, n) ** 2.5) * amp
def ambience(t0, t1, kind):
    n = int((t1 - t0) * SR)
    if n <= 0 or kind == "none": return np.zeros(1)
    if kind == "radio":
        x = bp(rng.normal(0, 1, n), 900, 3800); return x * (0.55 + 0.45 * (np.sin(2 * np.pi * 7.3 * np.arange(n) / SR) > 0.3)) * env_adsr(n, 0.3, 0.4) * 0.07
    s = lp(rng.normal(0, 1, n), 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * np.arange(n) / SR + rng.random() * 6))
    if kind == "fire":
        cr = np.zeros(n)
        for i in rng.integers(0, n, int(14 * (t1 - t0))):
            L = len(cr[i:i + 441]); cr[i:i + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / 60)
        s += bp(cr, 800, 6000) * 0.6
    return s * env_adsr(n, 0.35, 0.4) * 0.22
shimmer = np.sin(2 * np.pi * hz(86) * np.arange(int(1.6 * SR)) / SR) * np.exp(-np.arange(int(1.6 * SR)) / SR * 3) * 0.08

for i, s in enumerate(shots):
    st, kind = s["start"], s.get("in", "cut")
    if i > 0:
        prev = shots[i - 1]
        if kind == "cut":
            if prev["type"] == "desk": at(whoosh(0.55, 200, 2500, 0.35), st - 0.55, sfx); at(boom(48, 2.4, 1.0), st, sfx)
            else: at(boom(56, 1.8, 0.7), st, sfx)
        elif kind == "blurwash": at(whoosh(0.6, 400, 1800, 0.12, rev=True), st - 0.25, sfx)
        elif kind == "grid":
            at(whoosh(1.05, 200, 7000, 0.55), st - 1.05, sfx); at(boom(46, 2.4, 1.0), st, sfx)
            at(hp(rng.normal(0, 1, int(1.2 * SR)), 3000) * np.exp(-np.arange(int(1.2 * SR)) / SR * 4) * 0.25, st, sfx)
        elif kind == "bfly":
            at(whoosh(0.6, 250, 4000, 0.4), st - 0.55, sfx); at(boom(50 if s["type"] == "title" else 58, 1.8, 0.9 if s["type"] == "title" else 0.45), st + 0.03, sfx)
        elif kind == "tvoff":
            zn = int(0.45 * SR); zt = np.arange(zn) / SR
            at(np.sin(2 * np.pi * np.cumsum(2200 * np.exp(-zt * 9) + 60) / SR) * np.exp(-zt * 5) * 0.35, st - 0.45, sfx)
    amb = s.get("ambience", "wind" if s["type"] == "living" else "none")
    at(ambience(st, s["end"], amb if amb != "battle" else "wind"), st, sfx)
    if amb == "battle":
        for k2 in range(int((s["end"] - st) / 1.1)): at(lp(boom(38, 1.2, 0.18), 400), st + 0.8 + k2 * 1.1 + rng.uniform(-0.2, 0.2), sfx)
    if s["type"] == "title" and s.get("sub"): at(shimmer, s.get("sub_at", s.get("at", st) + 0.8) - 0.17, sfx)
    if s["type"] == "living" and s.get("title"): at(boom(44, 1.8, 0.7), s["title"]["at"], sfx)
    for p in s.get("plates", []):
        if p.get("ring_at"): at(shimmer * 0.9, p["ring_at"] + 0.05, sfx)
    if s["type"] == "endcard":
        pn = int(max(0.5, s["end"] - st + 0.2) * SR); pt = np.arange(pn) / SR
        at(sum(np.sin(2 * np.pi * hz(m) * pt) for m in (38, 45, 50)) * env_adsr(pn, 0.6, 0.7) * 0.18, st - 0.2, sfx)
cr = np.zeros(N)
for i in rng.integers(0, N, int(DUR * 9)): cr[i] += rng.choice([-1, 1]) * rng.uniform(0.2, 1)
sfx += hp(cr, 1500) * 0.05

def oa_reverb(sig, ir, blk=44100 * 30):
    out = np.zeros(len(sig), np.float32)
    ir_l = len(ir)
    for p in range(0, len(sig), blk):
        seg = sig[p:p + blk]
        conv = fftconvolve(seg, ir).astype(np.float32)
        end = min(len(sig), p + len(conv))
        out[p:end] += conv[:end - p]
    return out

ir_n = int(1.8 * SR); ir = (rng.normal(0, 1, ir_n) * np.exp(-np.arange(ir_n) / SR * 3.2)).astype(np.float32); ir /= np.sqrt(np.sum(ir ** 2))
music = music.astype(np.float32)
sfx = sfx.astype(np.float32)
music = 0.75 * music + 0.35 * oa_reverb(music, ir)
sfx = 0.8 * sfx + 0.25 * oa_reverb(sfx, ir)

# ------------------------------------------------ duck + mix
vo_path = os.path.join(PROJ, cfg.get("voiceover", "voiceover.mp3"))
vo = np.frombuffer(subprocess.run([FF, "-v", "error", "-i", vo_path, "-t", str(DUR), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                  capture_output=True, check=True).stdout, np.float32)
vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
e = np.sqrt(np.maximum(lp(vo.astype(np.float64) ** 2, 8), 0)).astype(np.float32)
e = np.clip(e / (np.percentile(e, 95) + 1e-9), 0, 1)
kk = int(0.12 * SR); e = np.convolve(e, np.ones(kk, np.float32) / kk, "same")
duck = (10 ** (-13 * np.clip(e * 1.6, 0, 1) / 20)).astype(np.float32)
def norm(x, peak): return x / (np.max(np.abs(x)) + 1e-9) * np.float32(peak)
mdb = np.float32(10 ** (cfg.get("music_db", 0) / 20))
mn = norm(music, 0.35)
bed = mn * mdb * duck + norm(sfx, 0.55) * (0.55 + 0.45 * duck)
fade_tail = np.clip((DUR - T) / 0.4, 0, 1).astype(np.float32)
mix = np.nan_to_num((vo + bed) * fade_tail)
w = mn * duck * np.float32(0.04)
st = np.empty((N, 2), np.float32)
st[:, 0] = mix + w; st[:, 1] = mix - w
wav = os.path.join(PROJ, "_mix.f32"); st.tofile(wav)
if sys.argv[2] == "--audio-only":
    subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
                    "-filter:a", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", sys.argv[3]], check=True)
else:
    subprocess.run([FF, "-v", "error", "-y", "-i", sys.argv[2], "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
                    "-filter:a", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", sys.argv[3]], check=True)
os.remove(wav); print("wrote", sys.argv[3])

