# -*- coding: utf-8 -*-
"""make_audio.py — original, procedurally synthesised soundtrack for MORNROAST (18.0 s, 48 kHz stereo).

No samples, no recordings, no third-party assets: every sound is generated from sine/noise synthesis with numpy.
Run inside Blender's Python:  blender-launcher.exe --background --factory-startup --python 06_audio/make_audio.py
"""
import numpy as np
import wave
import os
import math

SR = 48000
DUR = 18.0
N = int(SR * DUR)
rng = np.random.default_rng(20261228)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "mornroast_coffee_ad_audio.wav")
FPS = 24.0


def tf(frame):
    """frame (1-based, as in the .blend) -> seconds"""
    return (frame - 1.0) / FPS


def stereo(n=N):
    return np.zeros(n, dtype=np.float64), np.zeros(n, dtype=np.float64)


def add(buf, sig, start, gain=1.0, pan=0.0):
    """mix mono sig into stereo buf (L, R) at start seconds; pan -1..1 (constant power)."""
    L, R = buf
    i0 = int(round(start * SR))
    if i0 >= len(L):
        return
    i1 = min(len(L), i0 + len(sig))
    s = sig[: i1 - i0] * gain
    a = (pan + 1.0) * 0.25 * math.pi
    L[i0:i1] += s * math.cos(a) * 1.4142
    R[i0:i1] += s * math.sin(a) * 1.4142


def env_ad(n, attack, decay, hold=0.0, power=1.0):
    """attack-decay envelope in seconds."""
    t = np.arange(n) / SR
    e = np.zeros(n)
    na = max(1, int(attack * SR))
    nd = max(1, int(decay * SR))
    nh = max(0, int(hold * SR))
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na, endpoint=False) ** power
    if na < n:
        k = np.arange(n - na) / SR
        e[na:] = np.exp(-k / max(decay, 1e-4))
    return e


def band_noise(n, lo, hi, order=4, seed=None):
    """white noise shaped to a smooth band [lo, hi] via FFT mask, unit RMS."""
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30))
    x = r.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f = np.maximum(f, 1e-3)
    hp = 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order))
    lp = 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    X *= hp * lp
    y = np.fft.irfft(X, n)
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-12)


def lowpass(x, cutoff, order=2):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    X *= 1.0 / np.sqrt(1.0 + (f / cutoff) ** (2 * order))
    return np.fft.irfft(X, n)


def highpass(x, cutoff, order=2):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1e-3)
    X *= 1.0 / np.sqrt(1.0 + (cutoff / f) ** (2 * order))
    return np.fft.irfft(X, n)


def smooth_curve(t, pts):
    """piecewise smooth (cosine) interpolation of (time, value) points."""
    out = np.zeros_like(t)
    pts = sorted(pts)
    for i in range(len(pts) - 1):
        t0, v0 = pts[i]
        t1, v1 = pts[i + 1]
        m = (t >= t0) & (t <= t1)
        u = (t[m] - t0) / max(t1 - t0, 1e-9)
        u = 0.5 - 0.5 * np.cos(np.pi * u)
        out[m] = v0 + (v1 - v0) * u
    out[t < pts[0][0]] = pts[0][1]
    out[t > pts[-1][0]] = pts[-1][1]
    return out


# ============================================================================================= layers
def layer_room_tone():
    buf = stereo()
    for ch in range(2):
        n = band_noise(N, 90, 520, order=2, seed=101 + ch)
        n2 = band_noise(N, 900, 2800, order=2, seed=111 + ch)
        t = np.arange(N) / SR
        lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.09 * t + ch * 1.3)
        buf[ch][:] += (n * 0.9 + n2 * 0.12) * lfo * 0.030
    return buf


def layer_pad():
    buf = stereo()
    t = np.arange(N) / SR

    def note(freq, t0, t1, amp, attack=1.6, release=2.4, detune=0.0025, bright=0.35):
        n = int((t1 - t0) * SR)
        if n <= 0:
            return
        tt = np.arange(n) / SR
        sigL = np.zeros(n)
        sigR = np.zeros(n)
        # three slightly detuned voices per channel
        for dt, g, pan in ((-detune, 0.9, -0.55), (0.0, 1.0, 0.0), (detune * 1.7, 0.75, 0.55)):
            f = freq * (1.0 + dt)
            ph = rng.uniform(0, 2 * np.pi)
            vib = 1.0 + 0.0015 * np.sin(2 * np.pi * 4.4 * tt + ph)
            phase = 2 * np.pi * f * np.cumsum(vib) / SR + ph
            v = np.sin(phase) + bright * 0.5 * np.sin(2 * phase) + bright * 0.22 * np.sin(3 * phase) + bright * 0.08 * np.sin(4 * phase)
            a = (pan + 1.0) * 0.25 * np.pi
            sigL += v * g * np.cos(a)
            sigR += v * g * np.sin(a)
        e = np.ones(n)
        na = min(n, int(attack * SR))
        nr = min(n, int(release * SR))
        e[:na] = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, na))
        e[n - nr:] = 0.5 + 0.5 * np.cos(np.pi * np.linspace(0, 1, nr))
        i0 = int(t0 * SR)
        i1 = min(N, i0 + n)
        buf[0][i0:i1] += sigL[: i1 - i0] * e[: i1 - i0] * amp
        buf[1][i0:i1] += sigR[: i1 - i0] * e[: i1 - i0] * amp

    # Chord 1: Fmaj9 (warm, open)  — from 0.2 s, blooms during the opening shot
    ch1 = [(87.31, 0.9), (130.81, 0.55), (164.81, 0.5), (196.00, 0.42), (220.00, 0.38), (329.63, 0.22)]
    for f, a in ch1:
        note(f, 0.15, 7.9, 0.055 * a)
    # Chord 2: Bbmaj9 — lifts as extraction ends / end card
    ch2 = [(116.54, 0.85), (174.61, 0.5), (220.00, 0.5), (261.63, 0.42), (293.66, 0.4), (349.23, 0.3), (440.0, 0.16)]
    for f, a in ch2:
        note(f, 10.6, 18.0, 0.058 * a, attack=2.0, release=2.6)
    # soft bass heartbeat under S02
    for t0, f, a in ((5.2, 58.27, 0.11), (7.4, 58.27, 0.10), (9.5, 58.27, 0.10), (11.6, 58.27, 0.11)):
        n = int(1.9 * SR)
        tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) + 0.12 * np.sin(2 * np.pi * 3 * f * tt)
        e = np.sin(np.pi * np.clip(tt / 1.9, 0, 1)) ** 1.6
        add(buf, s * e, t0, a * 0.5, 0.0)
    return buf


def layer_machine_power_on():
    buf = stereo()
    # soft relay blip when the power LED wakes (frame 6 = 0.208 s) + machine hum settles
    n = int(0.42 * SR)
    tt = np.arange(n) / SR
    f = 720 + 520 * np.exp(-tt * 14)
    blip = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 11)
    add(buf, blip, tf(6), 0.045, -0.15)
    # faint low hum that stays under S01 (fridge/transformer hum)
    tt2 = np.arange(N) / SR
    hum = (np.sin(2 * np.pi * 50 * tt2) + 0.4 * np.sin(2 * np.pi * 100 * tt2) + 0.15 * np.sin(2 * np.pi * 150 * tt2))
    e = smooth_curve(tt2, [(0, 0), (0.35, 0), (0.8, 1), (4.7, 1), (5.6, 0.4), (17.5, 0.35), (18, 0)])
    add(buf, hum * e, 0.0, 0.010, 0.0)
    return buf


def layer_foley_portafilter():
    buf = stereo()
    # (1) gentle metal scrape while turning the handle into the group (frames 122-144 -> 5.04-5.96 s)
    n = int(0.9 * SR)
    sc = band_noise(n, 500, 2600, order=3, seed=51)
    tt = np.arange(n) / SR
    e = smooth_curve(tt, [(0, 0), (0.08, 1), (0.62, 0.8), (0.86, 0.25), (0.9, 0)])
    sc = sc * e * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * tt))
    add(buf, sc, tf(122), 0.030, 0.25)
    # (2) metal "clunk" as the lugs seat at frame ~146 (6.04 s): thud + metallic ring
    n = int(0.55 * SR)
    tt = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (92 * tt + 18 * (1 - np.exp(-tt * 30)) / 30)) * np.exp(-tt * 22)
    ring1 = np.sin(2 * np.pi * 432 * tt + 0.4 * np.sin(2 * np.pi * 6 * tt)) * np.exp(-tt * 16)
    ring2 = np.sin(2 * np.pi * 1130 * tt) * np.exp(-tt * 24) * 0.55
    ring3 = np.sin(2 * np.pi * 1870 * tt) * np.exp(-tt * 30) * 0.28
    nz = band_noise(n, 900, 5000, order=2, seed=52) * np.exp(-tt * 55)
    clunk = thud * 0.55 + ring1 * 0.22 + ring2 * 0.16 + ring3 * 0.08 + nz * 0.30
    add(buf, clunk, tf(146), 0.11, 0.18)
    # tiny secondary tick a moment later (settle)
    n = int(0.14 * SR)
    tt = np.arange(n) / SR
    tick = np.sin(2 * np.pi * 620 * tt) * np.exp(-tt * 60) + band_noise(n, 1500, 6000, seed=53) * np.exp(-tt * 90) * 0.4
    add(buf, tick, tf(153), 0.035, 0.2)
    return buf


def layer_button_and_pump():
    buf = stereo()
    # button click at frame 157.5 (6.52 s) - two-part mechanical click
    n = int(0.10 * SR)
    tt = np.arange(n) / SR
    ck = band_noise(n, 1200, 7000, order=2, seed=61) * np.exp(-tt * 160) + np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 68) * 0.8
    add(buf, ck, tf(157.5), 0.09, 0.22)
    n = int(0.08 * SR)
    tt = np.arange(n) / SR
    ck2 = band_noise(n, 900, 5000, seed=62) * np.exp(-tt * 220) + np.sin(2 * np.pi * 150 * tt) * np.exp(-tt * 90) * 0.6
    add(buf, ck2, tf(158.2) + 0.085, 0.055, 0.22)

    # pump: from 6.88 s to 11.74 s
    t0, t1 = 6.86, 11.78
    n = int((t1 - t0) * SR)
    tt = np.arange(n) / SR
    f0 = 49.0
    # slight spin-up of the vibration pump
    freq = f0 * (1.0 + 0.10 * np.exp(-tt * 7.0)) + 0.6 * np.sin(2 * np.pi * 1.7 * tt)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    pump = np.zeros(n)
    for h, g in ((1, 1.0), (2, 0.55), (3, 0.34), (4, 0.22), (5, 0.14), (6, 0.09), (8, 0.05)):
        pump += g * np.sin(h * ph + h * 0.3)
    # pulsation (vibration pump pulses ~ at 48 Hz) + mechanical rattle noise
    rattle = band_noise(n, 180, 1400, order=2, seed=63)
    am = 0.55 + 0.45 * np.abs(np.sin(0.5 * ph)) ** 0.6
    pump = pump * 0.55 + rattle * 0.42
    pump = pump * am
    # resonant piping body
    pump += 0.35 * band_noise(n, 480, 640, order=6, seed=64) * am
    # high whine (very quiet)
    whine = np.sin(2 * np.pi * 2380 * tt + 0.8 * np.sin(2 * np.pi * 48 * tt)) * 0.05
    pump = pump + whine
    # envelope: spin-up 0.3s, hold, spin-down 0.28s
    e = smooth_curve(tt, [(0, 0), (0.05, 0.5), (0.42, 1.0), (1.5, 0.92), (3.6, 0.90), (4.55, 0.78), (4.72, 0.5), (4.92, 0.0)])
    # overall pressure-follow shape: stronger at 9 bar
    pres = smooth_curve(tt + t0, [(6.86, 0.75), (7.3, 0.95), (8.2, 0.82), (9.4, 1.0), (11.2, 1.0), (11.6, 0.85), (11.78, 0.8)])
    pump = lowpass(pump * e * pres, 520, order=2)
    add(buf, pump, t0, 0.052, 0.0)
    # pump felt through the counter as sub thump
    sub = np.sin(2 * np.pi * 49 * tt) * e * 0.5
    add(buf, sub, t0, 0.045, 0.0)
    return buf


def drip_sound(strength=1.0, pitch=1.0, seed=71):
    """close-mic'd single drop 'plip' (water drop into liquid)."""
    n = int(0.16 * SR)
    tt = np.arange(n) / SR
    f = (980 - 480 * (1 - np.exp(-tt * 42))) * pitch
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 34)
    body2 = np.sin(2 * np.pi * np.cumsum(f * 1.52) / SR) * np.exp(-tt * 55) * 0.35
    nz = band_noise(n, 1800, 6500, order=2, seed=seed) * np.exp(-tt * 95) * 0.28
    return (body + body2 + nz) * strength


def layer_drips_and_pour():
    buf = stereo()
    # pre-infusion drips (frames 165,169,171,176,180,182): quiet, soft
    for k, (fr, g, p) in enumerate(((165, 0.50, 0.92), (169, 0.62, 0.96), (171, 0.40, 1.0), (176, 0.68, 1.04), (180, 0.58, 1.06), (182, 0.42, 1.0))):
        add(buf, drip_sound(1.0, p, 70 + k), tf(fr), 0.055 * g, 0.02 * (k % 2 * 2 - 1))

    # ---- espresso pour 7.34 s -> 11.86 s ----
    t0, t1 = 7.32, 11.86
    n = int((t1 - t0) * SR)
    tt = np.arange(n) / SR
    # A: broadband trickle with bubbling AM
    nA = band_noise(n, 750, 4200, order=2, seed=81)
    am_l = lowpass(band_noise(n, 4, 22, order=2, seed=82), 26, 2)
    am = 0.62 + 0.38 * (am_l / (np.max(np.abs(am_l)) + 1e-9))
    A = nA * am
    # B: narrow resonances (two tiny streams hitting porcelain)
    B1 = band_noise(n, 880, 1020, order=5, seed=83) * (0.7 + 0.3 * np.sin(2 * np.pi * 6.1 * tt + 0.4))
    B2 = band_noise(n, 1420, 1620, order=5, seed=84) * (0.7 + 0.3 * np.sin(2 * np.pi * 7.7 * tt + 1.9))
    # C: low gurgle growing with fill level
    C = band_noise(n, 150, 330, order=3, seed=85) * (0.55 + 0.45 * np.sin(2 * np.pi * 8.4 * tt))
    C *= smooth_curve(tt, [(0, 0.25), (1.0, 0.55), (2.5, 0.9), (3.8, 1.0), (4.3, 0.8), (4.54, 0.5)])
    env = smooth_curve(tt, [(0, 0), (0.06, 0.35), (0.30, 0.9), (0.55, 1.0), (3.55, 1.0), (4.05, 0.78), (4.30, 0.42), (4.48, 0.12), (4.54, 0.0)])
    pour = (A * 0.62 + B1 * 0.30 + B2 * 0.22 + C * 0.55) * env
    add(buf, pour, t0, 0.170, 0.0)
    # stereo width: decorrelated side layer
    side = band_noise(n, 900, 3800, order=2, seed=86) * am * env
    buf[0][int(t0 * SR):int(t0 * SR) + n] += side * 0.030
    buf[1][int(t0 * SR):int(t0 * SR) + n] -= side * 0.030

    # splashes / droplets hitting the crema surface (frames 188-274)
    r2 = np.random.default_rng(88)
    for k in range(26):
        fr = r2.uniform(190, 272)
        g = r2.uniform(0.25, 0.6)
        p = r2.uniform(1.15, 1.65)
        add(buf, drip_sound(0.7, p, 90 + k), tf(fr), 0.038 * g, r2.uniform(-0.25, 0.25))

    # S03 drips from the spouts (frames 289.5, 297, 306, 318, 334, 356) — closer, clearer, with a little room
    s03 = ((289.5, 1.0, 0.98), (297, 0.72, 1.04), (306, 0.85, 0.95), (318, 0.62, 1.08), (334, 0.70, 1.0), (356, 0.52, 1.06))
    for k, (fr, g, p) in enumerate(s03):
        d = drip_sound(1.0, p, 120 + k)
        pn = 0.10 * (k % 2 * 2 - 1)
        add(buf, d, tf(fr), 0.115 * g, pn)
        # tiny early-reflection echo
        add(buf, d, tf(fr) + 0.085, 0.030 * g, -pn)
        add(buf, d, tf(fr) + 0.17, 0.014 * g, pn)
    return buf


def layer_steam_air():
    buf = stereo()
    t = np.arange(N) / SR
    e = smooth_curve(t, [(0, 0), (11.7, 0), (12.4, 0.5), (13.8, 1.0), (15.5, 0.85), (17.2, 0.55), (18.0, 0.0)])
    for ch, seed in ((0, 131), (1, 132)):
        n = band_noise(N, 2600, 8500, order=2, seed=seed)
        mod = 0.8 + 0.2 * np.sin(2 * np.pi * 0.55 * t + ch)
        buf[ch][:] += n * e * mod * 0.018
    return buf


def layer_chime():
    buf = stereo()
    # end-card glass chime (Fmaj9 arpeggio) starting 15.92 s
    notes = ((15.92, 698.46, 0.85, -0.35), (16.08, 880.00, 0.72, 0.25), (16.24, 1046.50, 0.66, -0.15),
             (16.40, 1318.51, 0.50, 0.35), (16.58, 1567.98, 0.34, -0.25), (16.86, 2093.00, 0.20, 0.15))
    for i, (t0, f, g, pan) in enumerate(notes):
        n = int(2.1 * SR)
        tt = np.arange(n) / SR
        env = (1 - np.exp(-tt * 160)) * np.exp(-tt * 2.4)
        s = np.sin(2 * np.pi * f * tt) + 0.32 * np.sin(2 * np.pi * 2.0 * f * tt + 0.4) * np.exp(-tt * 3.5) \
            + 0.12 * np.sin(2 * np.pi * 3.01 * f * tt) * np.exp(-tt * 5.0) + 0.06 * np.sin(2 * np.pi * 4.02 * f * tt) * np.exp(-tt * 8.0)
        # bell-like shimmer
        s *= (1.0 + 0.06 * np.sin(2 * np.pi * 5.1 * tt + i))
        add(buf, s * env, t0, 0.040 * g, pan)
    # airy swell into the card
    t = np.arange(N) / SR
    sw = band_noise(N, 3000, 9000, order=2, seed=141) * smooth_curve(t, [(0, 0), (15.2, 0), (16.1, 1.0), (16.9, 0.3), (17.7, 0.0), (18, 0)])
    add(buf, sw, 0.0, 0.014, 0.0)
    return buf


# ============================================================================================= master
def soft_limit(x, drive=1.0):
    return np.tanh(x * drive) / np.tanh(drive)


def main():
    layers = [layer_room_tone(), layer_pad(), layer_machine_power_on(), layer_foley_portafilter(),
              layer_button_and_pump(), layer_drips_and_pour(), layer_steam_air(), layer_chime()]
    mix = stereo()
    for L, R in layers:
        mix[0][:] += L
        mix[1][:] += R
    # gentle master EQ: remove sub-rumble & harsh top
    for ch in range(2):
        mix[ch][:] = highpass(mix[ch], 28, 2)
        mix[ch][:] = lowpass(mix[ch], 15500, 2)
    # global fades
    t = np.arange(N) / SR
    fade = smooth_curve(t, [(0, 0), (0.18, 1.0), (17.55, 1.0), (18.0, 0.0)])
    mix[0][:] *= fade
    mix[1][:] *= fade
    # loudness: peak normalise to -1 dBFS with gentle soft limiting
    peak = max(np.max(np.abs(mix[0])), np.max(np.abs(mix[1])))
    gain = 0.89 / peak
    for ch in range(2):
        mix[ch][:] = soft_limit(mix[ch] * gain, 1.15)
    peak2 = max(np.max(np.abs(mix[0])), np.max(np.abs(mix[1])))
    if peak2 > 0.89:
        for ch in range(2):
            mix[ch][:] *= 0.89 / peak2
    pcm = np.empty((N, 2), dtype=np.int16)
    pcm[:, 0] = np.clip(mix[0] * 32767.0, -32768, 32767).astype(np.int16)
    pcm[:, 1] = np.clip(mix[1] * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean(mix[0] ** 2 + mix[1] ** 2) / 2))
    print("AUDIO OK:", OUT, "samples", N, "peak", round(float(peak2), 3), "rms_dBFS", round(20 * math.log10(rms + 1e-12), 1))


if __name__ == "__main__":
    main()