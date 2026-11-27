"""Assemble the Episode 1 Multi-Scene Broadcast Preview Reel:
  - Shot 1 (0.0s - 6.0s): Official Bengali Logo Intro + Scene 1 (Garden Meditation, natural blinks)
  - Crossfade (5.2s - 6.0s): 0.8s smooth golden dissolve
  - Shot 2 (5.2s - 11.2s): Scene 2 (Village Courtyard Morning Path, Abhaya Mudra, natural blinks)
  - Audio: Continuous 11.2s 48kHz stereo morning tanpura drone + soft temple chimes

Output:
  06_Render_Outputs/1080p_MP4/EP01_BALAK_THAKUR_FULL_PREVIEW_1080P.mp4
"""

import math
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SC01_INTRO = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BALAK_THAKUR_INTRO_1080P.mp4"
SC02_VIDEO = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_SC02_25D_GHIBLI.mp4"
AUDIO_WAV = ROOT / "05_Scene_Compositions" / "Episode_Intros" / "morning_ambience_11s.wav"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BALAK_THAKUR_FULL_PREVIEW_1080P.mp4"


def _synthesize_ambience(path, duration=11.2, sr=48000):
    t = np.linspace(0.0, duration, int(sr * duration), endpoint=False)
    # Warm devotional tanpura drone (Sa=130.81Hz C3, Pa=196.0Hz G3, upper Sa=261.63Hz C4)
    drone = (
        0.22 * np.sin(2 * np.pi * 130.81 * t)
        + 0.14 * np.sin(2 * np.pi * 196.00 * t + 0.4)
        + 0.10 * np.sin(2 * np.pi * 261.63 * t + 1.1)
        + 0.05 * np.sin(2 * np.pi * 392.00 * t)
    ) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t))

    # Gentle morning temple chimes across both scenes
    chimes = np.zeros_like(t)
    for onset, freq, amp in (
        (0.6, 523.25, 0.14),
        (2.4, 659.25, 0.11),
        (5.4, 783.99, 0.13),  # transition bell into Scene 2
        (7.6, 659.25, 0.10),
        (9.2, 523.25, 0.11),
    ):
        dt = np.maximum(0.0, t - onset)
        env = np.where(t >= onset, np.exp(-dt * 1.45), 0.0)
        chimes += amp * env * (np.sin(2 * np.pi * freq * dt) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * dt))

    sig = drone + chimes
    # Smooth fade in/out
    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, (duration - t) / 1.2)
    sig = sig * fade_in * fade_out
    sig = np.clip(sig * 0.65, -0.95, 0.95)

    # Subtle stereo width
    left = sig * (0.96 + 0.04 * np.sin(2 * np.pi * 0.18 * t))
    right = sig * (0.96 - 0.04 * np.sin(2 * np.pi * 0.18 * t))
    stereo = np.stack([left, right], axis=1)
    pcm = (stereo * 32767.0).astype(np.int16)

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print("Synthesized 11.2s stereo ambience:", path)


def main():
    if not SC01_INTRO.exists():
        raise FileNotFoundError(SC01_INTRO)
    if not SC02_VIDEO.exists():
        raise FileNotFoundError(SC02_VIDEO)

    _synthesize_ambience(AUDIO_WAV, duration=11.2)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(SC01_INTRO),
        "-i", str(SC02_VIDEO),
        "-i", str(AUDIO_WAV),
        "-filter_complex",
        "[0:v]fps=24,format=yuv420p[v0];"
        "[1:v]fps=24,format=yuv420p[v1];"
        "[v0][v1]xfade=transition=fade:duration=0.8:offset=5.2,format=yuv420p[vout]",
        "-map", "[vout]",
        "-map", "2:a",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(OUT_MP4),
    ]
    subprocess.run(cmd, check=True)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"Assembled Episode 1 Full Preview Reel: {OUT_MP4} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
