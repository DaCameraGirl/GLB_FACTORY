"""Synthesize original underwater punch, cavitation, whoosh, and bubble SFX for RepoRoulette Studio."""
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SFX_DIR = ROOT / 'public' / 'creatures' / 'mantis_shrimp' / 'transitions' / 'sfx'
SFX_DIR.mkdir(parents=True, exist_ok=True)

SR = 48000


def lowpass(sig, cutoff_hz):
    """Simple single-pole IIR lowpass filter."""
    rc = 1.0 / (2.0 * np.pi * cutoff_hz)
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    out = np.zeros_like(sig)
    prev = 0.0
    for i in range(len(sig)):
        prev = prev + alpha * (sig[i] - prev)
        out[i] = prev
    return out


def add_stereo(buf, start_s, mono, gain=1.0, pan=0.0):
    """Mix a mono signal into stereo buffer with pan in [-1, 1]."""
    i0 = int(start_s * SR)
    if i0 >= len(buf):
        return
    n = min(len(mono), len(buf) - i0)
    if n <= 0:
        return
    l_gain = gain * np.sqrt(0.5 * (1.0 - np.clip(pan, -1.0, 1.0)))
    r_gain = gain * np.sqrt(0.5 * (1.0 + np.clip(pan, -1.0, 1.0)))
    buf[i0:i0 + n, 0] += mono[:n] * l_gain
    buf[i0:i0 + n, 1] += mono[:n] * r_gain


def make_underwater_bed(dur_s, rng):
    n = int(dur_s * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    bed = lowpass(noise, 140.0) * 0.25
    t = np.linspace(0, dur_s, n, endpoint=False)
    bed += np.sin(2 * np.pi * 42.0 * t) * 0.03 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t))
    return bed.astype(np.float32)


def make_whoosh(dur_s, rng, f_start=180.0, f_end=950.0):
    n = int(dur_s * SR)
    t = np.linspace(0, dur_s, n, endpoint=False)
    env = np.sin(np.pi * t / dur_s) ** 1.6
    noise = rng.normal(0, 1, n).astype(np.float32)
    # Modulate with swept bandpass-like resonance
    sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(f_start, f_end, n)) / SR)
    sig = lowpass(noise, 700.0) * env * 0.65 + sweep * env * 0.12
    return sig.astype(np.float32)


def make_cavitation_punch(rng):
    """Sharp mantis-shrimp cavitation crack + deep underwater sub-bass shockwave."""
    dur_s = 0.75
    n = int(dur_s * SR)
    t = np.linspace(0, dur_s, n, endpoint=False)
    # 1. Sub-bass shockwave (160Hz -> 34Hz pitch drop)
    freq = 34.0 + 135.0 * np.exp(-t * 28.0)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-t * 7.5) * 0.95
    # 2. Cavitation snap crack (2ms micro-impulse + secondary bubble collapse at 18ms)
    crack = rng.normal(0, 1, n) * np.exp(-t * 180.0) * 0.85
    collapse = rng.normal(0, 1, n) * np.exp(-np.maximum(t - 0.022, 0.0) * 140.0) * (t >= 0.022) * 0.55
    # 3. Filtered water surge
    surge = lowpass(rng.normal(0, 1, n), 520.0) * np.exp(-t * 4.5) * 0.45
    return (sub + crack + collapse + surge).astype(np.float32)


def make_bubble_pop(rng, f0=380.0, dur_s=0.09):
    n = int(dur_s * SR)
    t = np.linspace(0, dur_s, n, endpoint=False)
    # Classic Minnaert rising-pitch water bubble chirp
    freq = f0 * (1.0 + 1.45 * (t / dur_s))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 42.0) * (1.0 - np.exp(-t * 400.0))
    return (np.sin(phase) * env).astype(np.float32)


def add_bubble_cascade(buf, start_s, dur_s, count, rng, pan_center=0.0, pan_spread=0.85):
    for _ in range(count):
        dt = rng.uniform(0.0, dur_s)
        f0 = rng.uniform(260.0, 1150.0)
        bdur = rng.uniform(0.045, 0.11)
        pop = make_bubble_pop(rng, f0=f0, dur_s=bdur)
        pan = np.clip(pan_center + rng.uniform(-pan_spread, pan_spread), -0.95, 0.95)
        gain = rng.uniform(0.08, 0.24)
        add_stereo(buf, start_s + dt, pop, gain=gain, pan=pan)


def make_logo_chord(dur_s=1.8):
    n = int(dur_s * SR)
    t = np.linspace(0, dur_s, n, endpoint=False)
    env = (1.0 - np.exp(-t * 14.0)) * np.exp(-t * 1.9)
    # Warm shimmering Cmaj9 underwater pad (C4, G4, D5, E5, B5)
    freqs = [261.63, 392.00, 587.33, 659.25, 987.77]
    sig = np.zeros(n, dtype=np.float32)
    for idx, f in enumerate(freqs):
        sig += np.sin(2 * np.pi * f * t) * (0.22 / (1.0 + idx * 0.25))
    return (sig * env).astype(np.float32)


def save_wav(path, stereo):
    peak = np.max(np.abs(stereo))
    if peak > 0.92:
        stereo = stereo * (0.92 / peak)
    pcm = np.int16(np.clip(stereo, -1.0, 1.0) * 32767)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print('WROTE', path)


rng = np.random.default_rng(4242)

# 1. Camera Punch (3.0s @ 30fps = 90 frames; strike at ~1.35s)
b1 = np.zeros((int(3.0 * SR), 2), dtype=np.float32)
bed1 = make_underwater_bed(3.0, rng)
add_stereo(b1, 0.0, bed1, 0.65, 0.0)
add_stereo(b1, 0.85, make_whoosh(0.50, rng, 160, 1100), 0.70, 0.0)
add_stereo(b1, 1.32, make_cavitation_punch(rng), 1.05, 0.0)
add_bubble_cascade(b1, 1.35, 1.40, 75, rng, 0.0, 0.95)
save_wav(SFX_DIR / 'sfx_01_camera_punch.wav', b1)

# 2. Side Punch (3.0s; swim in L->center, punch at ~1.25s)
b2 = np.zeros((int(3.0 * SR), 2), dtype=np.float32)
add_stereo(b2, 0.0, make_underwater_bed(3.0, rng), 0.60, 0.0)
add_stereo(b2, 0.35, make_whoosh(0.70, rng, 140, 620), 0.55, -0.55)
add_stereo(b2, 1.05, make_whoosh(0.32, rng, 240, 1300), 0.75, 0.15)
add_stereo(b2, 1.25, make_cavitation_punch(rng), 1.00, 0.25)
add_bubble_cascade(b2, 1.28, 1.35, 65, rng, 0.25, 0.80)
save_wav(SFX_DIR / 'sfx_02_side_punch.wav', b2)

# 3. Double Punch (3.2s; strike 1 at 1.05s, strike 2 at 1.65s)
b3 = np.zeros((int(3.2 * SR), 2), dtype=np.float32)
add_stereo(b3, 0.0, make_underwater_bed(3.2, rng), 0.60, 0.0)
add_stereo(b3, 0.72, make_whoosh(0.32, rng, 200, 1150), 0.65, -0.35)
add_stereo(b3, 1.05, make_cavitation_punch(rng), 0.95, -0.45)
add_bubble_cascade(b3, 1.08, 0.85, 45, rng, -0.40, 0.65)
add_stereo(b3, 1.35, make_whoosh(0.30, rng, 220, 1280), 0.70, 0.35)
add_stereo(b3, 1.65, make_cavitation_punch(rng), 1.05, 0.45)
add_bubble_cascade(b3, 1.68, 1.30, 80, rng, 0.20, 0.90)
save_wav(SFX_DIR / 'sfx_03_double_punch.wav', b3)

# 4. Bubble Entrance (3.5s; emerges through bubbles, presents, swims away)
b4 = np.zeros((int(3.5 * SR), 2), dtype=np.float32)
add_stereo(b4, 0.0, make_underwater_bed(3.5, rng), 0.65, 0.0)
add_bubble_cascade(b4, 0.10, 1.60, 70, rng, 0.0, 0.85)
add_stereo(b4, 0.55, make_whoosh(0.80, rng, 150, 540), 0.45, -0.20)
add_stereo(b4, 1.35, make_logo_chord(1.4), 0.40, 0.0)
add_stereo(b4, 2.30, make_whoosh(0.90, rng, 180, 700), 0.60, 0.45)
add_bubble_cascade(b4, 2.35, 0.95, 35, rng, 0.45, 0.60)
save_wav(SFX_DIR / 'sfx_04_bubble_entrance.wav', b4)

# 5. Logo Reveal (3.5s; punch at 1.20s -> rainbow bubble bloom + RepoRoulette Studio chime)
b5 = np.zeros((int(3.5 * SR), 2), dtype=np.float32)
add_stereo(b5, 0.0, make_underwater_bed(3.5, rng), 0.60, 0.0)
add_stereo(b5, 0.80, make_whoosh(0.38, rng, 180, 1250), 0.72, 0.0)
add_stereo(b5, 1.20, make_cavitation_punch(rng), 1.05, 0.0)
add_bubble_cascade(b5, 1.24, 1.80, 95, rng, 0.0, 0.95)
add_stereo(b5, 1.42, make_logo_chord(1.9), 0.68, 0.0)
save_wav(SFX_DIR / 'sfx_05_logo_reveal.wav', b5)
