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
LOGO_PNG = ROOT / "পরম বিস্ময় বালক ঠাকুর Logo (1).png"
TITLE_PNG = INTRO_DIR / "EP01_INTRO_TITLE_OVERLAY.png"
AUDIO_WAV = INTRO_DIR / "morning_ambience_6s.wav"
HERO_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_25D_GHIBLI_HERO.mp4"
FINAL_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BALAK_THAKUR_INTRO_1080P.mp4"
PREVIEW_FRAME = ROOT / "06_Render_Outputs" / "Previews" / "ep01_intro_logo_frame.png"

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
    """Compose the official ornate Bengali RGBA logo gracefully into a 1920x1080
    transparent Studio Ghibli broadcast title overlay with warm golden aura glow,
    soft sepia drop shadow, and subtle episode subtitle.
    """
    INTRO_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 1920, 1080

    # Gentle warm vignette scrim along the bottom 30% so the ornate logo pops cleanly
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(int(h * 0.70), h):
        t = max(0.0, (y - h * 0.70) / (h * 0.30))
        alpha = int(135 * (t ** 1.7))
        sd.line([(0, y), (w, y)], fill=(28, 16, 8, alpha))
    base = Image.alpha_composite(base, scrim)

    if LOGO_PNG.exists():
        logo = Image.open(LOGO_PNG).convert("RGBA")
        # Trim any transparent margin and scale gracefully to 740px wide
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        target_w = 740
        target_h = int(round(logo.height * (target_w / float(logo.width))))
        logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)

        lx = (w - target_w) // 2
        ly = int(h * 0.935) - target_h - 34  # Graceful lower-center above subtitle

        # 1. Soft warm golden divine aura behind the logo silhouette
        alpha_ch = logo.split()[3]
        glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gold_fill = Image.new("RGBA", (target_w, target_h), (255, 220, 115, 195))
        glow_layer.paste(gold_fill, (lx, ly), alpha_ch)
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=18))
        base = Image.alpha_composite(base, glow_layer)

        # 2. Delicate warm-sepia drop shadow for crisp broadcast legibility
        shadow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dark_fill = Image.new("RGBA", (target_w, target_h), (28, 14, 6, 170))
        shadow_layer.paste(dark_fill, (lx + 2, ly + 6), alpha_ch)
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=8))
        base = Image.alpha_composite(base, shadow_layer)

        # 3. Crisp official logo on top
        logo_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        logo_layer.paste(logo, (lx, ly), logo)
        base = Image.alpha_composite(base, logo_layer)

    # Subtle refined subtitle underneath the lotus emblem
    font_sub = _find_font(["georgiai.ttf", "georgia.ttf", "segoeuii.ttf", "ariali.ttf"], 24)
    subtitle = "Episode 1  •  Divine Morning in Ujanchar"
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    td.text((w // 2 + 1, int(h * 0.955) + 2), subtitle, font=font_sub, fill=(32, 16, 8, 210), anchor="mm")
    td.text((w // 2, int(h * 0.955)), subtitle, font=font_sub, fill=(255, 240, 198, 240), anchor="mm")

    final = Image.alpha_composite(base, txt)
    final.save(TITLE_PNG)
    print("Saved graceful official logo overlay:", TITLE_PNG)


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
    # Video: gentle 0.7s sunrise fade-in; official logo floats gently upward (+18px -> 0) as it fades in (0.7s..1.7s) and fades out (4.7s..5.6s)
    fc = (
        "[0:v]fade=t=in:st=0:d=0.7[bg];"
        "[1:v]format=rgba,fade=t=in:st=0.7:d=1.0:alpha=1,fade=t=out:st=4.7:d=0.9:alpha=1[ttl];"
        "[bg][ttl]overlay=x=0:y='if(lt(t,1.7),18*(1-min(1,max(0,(t-0.7)/1.0))),0)':shortest=1[vout]"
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

    # Extract a crisp verification frame at t=2.5s showing the official logo composited over the hero shot
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "2.5", "-i", str(FINAL_MP4), "-frames:v", "1", str(PREVIEW_FRAME)],
        capture_output=True, text=True, check=True,
    )
    print("Saved verification frame:", PREVIEW_FRAME)


def main():
    build_title_overlay()
    build_morning_audio()
    compose_episode_intro()


if __name__ == "__main__":
    main()
