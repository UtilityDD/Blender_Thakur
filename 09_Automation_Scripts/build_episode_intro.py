"""Broadcast Episode 1 Pre-Roll & Title Composition for Param Bismoy Balak Thakur.

Generates:
  1. 05_Scene_Compositions/Episode_Intros/EP01_INTRO_TITLE_OVERLAY.png
     (1920x1080 transparent golden Bengali + English Studio Ghibli title card)
  2. 05_Scene_Compositions/Episode_Intros/morning_ambience_6s.wav
     (48kHz stereo serene morning tanpura drone + warm bansuri harmonic chimes)
  3. 06_Render_Outputs/1080p_MP4/EP01_BALAK_THAKUR_INTRO_1080P.mp4
     (1080p 24 FPS H.264 + AAC broadcast Episode 1 intro with golden sunrise
      fade-in, title fade-in/out, and serene morning soundscape)

Usage:
  python 09_Automation_Scripts/build_episode_intro.py
"""

import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
INTRO_DIR = ROOT / "05_Scene_Compositions" / "Episode_Intros"
TITLE_PNG = INTRO_DIR / "EP01_INTRO_TITLE_OVERLAY.png"
AUDIO_WAV = INTRO_DIR / "morning_ambience_6s.wav"
HERO_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_25D_GHIBLI_HERO.mp4"
FINAL_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BALAK_THAKUR_INTRO_1080P.mp4"

FONTS_DIR = Path(r"C:\Windows\Fonts")


def _find_font(candidates, size):
    for item in candidates:
        name, idx = item if isinstance(item, tuple) else (item, 0)
        p = FONTS_DIR / name
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except Exception:
                pass
    return ImageFont.load_default()


def build_title_overlay():
    """Render a crisp 1920x1080 transparent Studio Ghibli golden title overlay."""
    INTRO_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 1920, 1080

    # Bottom gradient scrim so golden title reads effortlessly over the woven cane mat
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(int(h * 0.72), h):
        t = max(0.0, (y - h * 0.72) / (h * 0.28))
        alpha = int(145 * (t ** 1.6))
        sd.line([(0, y), (w, y)], fill=(28, 16, 8, alpha))
    base = Image.alpha_composite(base, scrim)

    font_bn = _find_font([("Nirmala.ttc", 1), ("Nirmala.ttc", 0), "NirmalaB.ttf", "Nirmala.ttf", "vrindab.ttf", "vrinda.ttf"], 62)
    font_en = _find_font(["georgiab.ttf", "georgia.ttf", "segoeuib.ttf", "arialbd.ttf"], 34)
    font_sub = _find_font(["georgiai.ttf", "georgia.ttf", "segoeuii.ttf", "ariali.ttf"], 22)

    title_bn = "পরম বিস্ময় বালক ঠাকুর"
    title_en = "PARAM BISMOY BALAK THAKUR"
    subtitle = "Episode 1  •  Divine Morning in Ujanchar"

    # Soft golden glow layer behind typography
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text((w // 2, int(h * 0.815)), title_bn, font=font_bn, fill=(255, 205, 90, 210), anchor="mm")
    gd.text((w // 2, int(h * 0.885)), title_en, font=font_en, fill=(255, 220, 130, 180), anchor="mm")
    glow = glow.filter(ImageFilter.GaussianBlur(radius=10))
    base = Image.alpha_composite(base, glow)

    # Crisp dark-sepia drop shadow + warm ivory-gold foreground lettering
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)

    # Subtle decorative golden divider line
    td.line([(w // 2 - 220, int(h * 0.855)), (w // 2 + 220, int(h * 0.855))], fill=(255, 224, 140, 200), width=2)

    for dx, dy in ((2, 3), (0, 2)):
        td.text((w // 2 + dx, int(h * 0.815) + dy), title_bn, font=font_bn, fill=(42, 22, 10, 210), anchor="mm")
        td.text((w // 2 + dx, int(h * 0.885) + dy), title_en, font=font_en, fill=(42, 22, 10, 200), anchor="mm")
        td.text((w // 2 + dx, int(h * 0.925) + dy), subtitle, font=font_sub, fill=(42, 22, 10, 190), anchor="mm")

    td.text((w // 2, int(h * 0.815)), title_bn, font=font_bn, fill=(255, 246, 214, 255), anchor="mm")
    td.text((w // 2, int(h * 0.885)), title_en, font=font_en, fill=(255, 232, 168, 245), anchor="mm")
    td.text((w // 2, int(h * 0.925)), subtitle, font=font_sub, fill=(245, 230, 196, 230), anchor="mm")

    final = Image.alpha_composite(base, txt)
    final.save(TITLE_PNG)
    print("Saved Episode 1 title overlay:", TITLE_PNG)


def build_morning_audio(duration=6.0, sr=48000):
    """Synthesize a warm 48kHz stereo morning tanpura drone (Sa-Pa-Sa in C#) +
    soft pentatonic bansuri-like harmonic chimes for the 6-second Episode 1 intro.
    """
    n = int(duration * sr)
    t = np.linspace(0.0, duration, n, endpoint=False)

    # Warm tanpura drone: C#3 (138.59 Hz), G#3 (207.65 Hz), C#4 (277.18 Hz)
    drone = (
        0.22 * np.sin(2 * np.pi * 138.59 * t)
        + 0.14 * np.sin(2 * np.pi * 207.65 * t + 0.4)
        + 0.10 * np.sin(2 * np.pi * 277.18 * t + 0.9)
        + 0.04 * np.sin(2 * np.pi * 415.30 * t)
    )
    # Slow breathing shimmer on the drone
    drone *= 0.78 + 0.22 * np.sin(2 * np.pi * 0.25 * t)

    # Soft morning pentatonic chimes (C#5, D#5, F5, G#5) — peaceful sunrise mood
    melody = np.zeros_like(t)
    notes = (
        (0.6, 554.37, 2.2, 0.14),   # C#5
        (1.8, 622.25, 2.0, 0.12),   # D#5
        (3.0, 698.46, 2.2, 0.12),   # F5
        (4.1, 830.61, 2.0, 0.10),   # G#5
    )
    for start, freq, decay, amp in notes:
        dt = np.maximum(0.0, t - start)
        env = np.where(t >= start, (1.0 - np.exp(-dt * 12.0)) * np.exp(-dt * (2.4 / decay)), 0.0)
        # Soft breathy flute/bell timbre (fundamental + gentle 2nd harmonic)
        melody += amp * env * (np.sin(2 * np.pi * freq * dt) + 0.25 * np.sin(2 * np.pi * freq * 2.0 * dt))

    mix = drone + melody
    # Smooth 0.6s fade-in and 0.9s fade-out
    fade_in = np.clip(t / 0.6, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 0.9, 0.0, 1.0)
    mix = mix * fade_in * fade_out

    # Gentle stereo width
    left = mix * (0.96 + 0.04 * np.sin(2 * np.pi * 0.35 * t))
    right = mix * (0.96 - 0.04 * np.sin(2 * np.pi * 0.35 * t))
    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0 * 0.78, -32767, 32767).astype(np.int16)

    with wave.open(str(AUDIO_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print("Saved serene morning audio bed:", AUDIO_WAV)


def compose_episode_intro():
    """Composite sunrise fade-in + title fade-in/out + serene audio onto THAKUR_25D_GHIBLI_HERO.mp4."""
    if not HERO_MP4.exists():
        raise FileNotFoundError(HERO_MP4)

    FINAL_MP4.parent.mkdir(parents=True, exist_ok=True)
    # Video: gentle 0.7s fade-in from warm gold/black; title fades in at 0.8s..1.6s, holds, fades out 4.8s..5.6s
    fc = (
        "[0:v]fade=t=in:st=0:d=0.7[bg];"
        "[1:v]format=rgba,fade=t=in:st=0.8:d=0.8:alpha=1,fade=t=out:st=4.8:d=0.8:alpha=1[ttl];"
        "[bg][ttl]overlay=0:0:shortest=1[vout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(HERO_MP4),
        "-loop", "1", "-framerate", "24", "-t", "6", "-i", str(TITLE_PNG),
        "-i", str(AUDIO_WAV),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "2:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    print("Saved broadcast Episode 1 Intro MP4:", FINAL_MP4, round(FINAL_MP4.stat().st_size / 1e6, 2), "MB")


def main():
    build_title_overlay()
    build_morning_audio()
    compose_episode_intro()


if __name__ == "__main__":
    main()
