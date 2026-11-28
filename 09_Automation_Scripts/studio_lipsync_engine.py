"""Studio Audio-Driven Bengali Lip-Sync & Facial Acting Engine (Pure NumPy + Blender).

Analyzes any 16-bit/24-bit WAV voiceover at 24 FPS using RMS energy and FFT spectral
formant bands to generate broadcast-style animation curves:
  - jaw_open   : 0..1 syllable openness (smoothed with fast attack, natural release)
  - lips_wide  : 0..1 high-formant 'EE / I' spread (1.8 kHz - 4.2 kHz ratio)
  - lips_round : 0..1 low-formant 'OO / U' pucker (280 Hz - 720 Hz ratio)
  - brow_lift  : 0..1 phrase-accent eyebrow raise
  - blink      : 0..1 natural 3-frame eye blinks every 2.8 - 4.4s
  - head_pitch : radians, organic phrase-driven head nod
  - head_yaw   : radians, subtle living gaze shift

Usage inside Blender:
    import studio_lipsync_engine as ls
    track = ls.analyze_wav(wav_path, fps=24, max_seconds=10.0)
"""

import math
import random
import wave
from pathlib import Path

import numpy as np


def _read_wav_mono(wav_path):
    """Read PCM WAV (8/16/32-bit, mono/stereo) into float32 mono array [-1, 1] and sample rate."""
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)

    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        # 24-bit PCM unpack
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        signed = (
            arr[:, 0].astype(np.int32)
            | (arr[:, 1].astype(np.int32) << 8)
            | (arr[:, 2].astype(np.int32) << 16)
        )
        signed = np.where(signed >= 0x800000, signed - 0x1000000, signed)
        data = signed.astype(np.float32) / 8388608.0

    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def analyze_wav(wav_path, fps=24, start_sec=0.0, max_seconds=None, seed=42):
    """Return a dict of per-frame (1-indexed) facial & acting channels for the WAV clip."""
    samples, sr = _read_wav_mono(wav_path)
    i0 = int(start_sec * sr)
    if max_seconds is not None:
        i1 = min(len(samples), i0 + int(max_seconds * sr))
    else:
        i1 = len(samples)
    seg = samples[i0:i1]
    n_frames = max(1, int(round((len(seg) / float(sr)) * fps)))
    hop = max(1, int(sr / fps))
    win = max(hop * 2, 1024)
    hann = np.hanning(win)
    freqs = np.fft.rfftfreq(win, d=1.0 / sr)

    band_low = (freqs >= 260.0) & (freqs <= 740.0)     # OO / U / O formants
    band_mid = (freqs >= 740.0) & (freqs <= 1800.0)    # AA / A formants
    band_hi = (freqs >= 1800.0) & (freqs <= 4400.0)    # EE / I / S formants

    raw_rms = np.zeros(n_frames, dtype=np.float32)
    raw_wide = np.zeros(n_frames, dtype=np.float32)
    raw_round = np.zeros(n_frames, dtype=np.float32)

    for f in range(n_frames):
        c = f * hop
        chunk = seg[max(0, c - win // 2): c + win // 2]
        if len(chunk) < win:
            chunk = np.pad(chunk, (0, win - len(chunk)))
        rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))
        raw_rms[f] = rms

        spec = np.abs(np.fft.rfft(chunk * hann))
        e_low = float(np.sum(spec[band_low])) + 1e-9
        e_mid = float(np.sum(spec[band_mid])) + 1e-9
        e_hi = float(np.sum(spec[band_hi])) + 1e-9
        tot = e_low + e_mid + e_hi
        raw_wide[f] = e_hi / tot
        raw_round[f] = e_low / tot

    # Dynamic normalization (95th percentile as speech peak)
    peak = float(np.percentile(raw_rms, 95)) if np.any(raw_rms > 0) else 1.0
    floor = peak * 0.08
    norm = np.clip((raw_rms - floor) / max(peak - floor, 1e-5), 0.0, 1.0)
    # Non-linear speech curve so syllables pop cleanly
    norm = np.power(norm, 0.72)

    # Asymmetric smoothing (fast 0.55 attack, softer 0.35 release)
    jaw = np.zeros(n_frames, dtype=np.float32)
    wide = np.zeros(n_frames, dtype=np.float32)
    rnd = np.zeros(n_frames, dtype=np.float32)
    brow = np.zeros(n_frames, dtype=np.float32)

    prev_j = prev_w = prev_r = prev_b = 0.0
    for f in range(n_frames):
        v = float(norm[f])
        a = 0.62 if v > prev_j else 0.38
        prev_j = prev_j + a * (v - prev_j)
        jaw[f] = prev_j

        w_t = float(np.clip((raw_wide[f] - 0.22) * 3.0, 0.0, 1.0)) * min(1.0, prev_j * 1.4)
        r_t = float(np.clip((raw_round[f] - 0.34) * 3.2, 0.0, 1.0)) * min(1.0, prev_j * 1.4)
        prev_w = prev_w * 0.55 + w_t * 0.45
        prev_r = prev_r * 0.55 + r_t * 0.45
        wide[f] = prev_w
        rnd[f] = prev_r

        # Brow lifts gently on stronger spoken accents
        b_t = float(np.clip((prev_j - 0.35) * 1.5, 0.0, 1.0))
        prev_b = prev_b * 0.78 + b_t * 0.22
        brow[f] = prev_b

    # Natural organic eye blinks every 2.8 - 4.4s (3-frame closure)
    rng = random.Random(seed)
    blink = np.zeros(n_frames, dtype=np.float32)
    cursor = rng.randint(int(fps * 1.2), int(fps * 2.4))
    while cursor < n_frames - 4:
        blink[cursor] = 0.55
        blink[cursor + 1] = 1.0
        blink[cursor + 2] = 0.45
        cursor += rng.randint(int(fps * 2.7), int(fps * 4.3))

    # Organic phrase-driven head pitch & yaw
    head_pitch = np.zeros(n_frames, dtype=np.float32)
    head_yaw = np.zeros(n_frames, dtype=np.float32)
    for f in range(n_frames):
        t = f / float(fps)
        # Subtle breathing + accent nod when speaking strongly
        head_pitch[f] = math.radians(1.6 * math.sin(t * 1.15) - 3.2 * brow[f])
        head_yaw[f] = math.radians(2.8 * math.sin(t * 0.62 + 0.7) + 1.8 * math.sin(t * 1.45) * jaw[f])

    return {
        "fps": fps,
        "frames": n_frames,
        "jaw_open": jaw.tolist(),
        "lips_wide": wide.tolist(),
        "lips_round": rnd.tolist(),
        "brow_lift": brow.tolist(),
        "blink": blink.tolist(),
        "head_pitch": head_pitch.tolist(),
        "head_yaw": head_yaw.tolist(),
    }


def add_shape_key(obj, name, deform_fn):
    """Create Basis (if missing) + a named shape key on a mesh object using deform_fn(co) -> new_co."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name=name, from_mix=False)
    for i, v in enumerate(obj.data.vertices):
        sk.data[i].co = deform_fn(v.co)
    return sk


def keyframe_shape_key(obj, key_name, values, frame_offset=1, scale=1.0):
    """Insert per-frame keyframes for a mesh shape key."""
    if obj is None or obj.data.shape_keys is None:
        return
    kb = obj.data.shape_keys.key_blocks.get(key_name)
    if kb is None:
        return
    for idx, val in enumerate(values):
        kb.value = float(max(0.0, min(1.0, val * scale)))
        kb.keyframe_insert(data_path="value", frame=frame_offset + idx)
