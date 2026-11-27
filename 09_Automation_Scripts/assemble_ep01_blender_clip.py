"""Assemble Episode 1 Blender 3D Review Clip (1920x1080 @ 24 FPS, 48kHz Stereo AAC):
  - Shot 1 (0.0s - 10.1s): 3D Balak Thakur Intro + Official Bengali Logo overlay + 00_Intro.wav + Theme_Intro_Bansuri.wav + chime_pop.wav
  - Smooth 0.8s dissolve at 9.3s
  - Shot 2 (9.3s - 35.5s): 1919 Baradi Ashram Sacred Night (Baba Lokenath & Jogesh Gerua Bastra handover)
    + 01a_Narrator_1919.wav + Sacred_Night_Ambient.wav + bengal_night_crickets.wav + soft_magical_shimmer.wav

Output:
  06_Render_Outputs/1080p_MP4/EP01_BLENDER_3D_REVIEW_CLIP.mp4
"""

import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_DIR = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
)
REM_AUDIO = STUDIO / "remotion_studio" / "public" / "audio"

CLIP_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
SHOT1 = CLIP_DIR / "shot1_intro_raw.mp4"
SHOT2 = CLIP_DIR / "shot2_ashram_raw.mp4"
LOGO_SRC = ROOT / "পরম বিস্ময় বালক ঠাকুর Logo (1).png"
LOGO_CARD = CLIP_DIR / "ep01_logo_overlay.png"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BLENDER_3D_REVIEW_CLIP.mp4"


def _build_logo_overlay():
    """Create a 1920x1080 transparent RGBA card with official Bengali logo + Ep01 subtitle."""
    canvas = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    if LOGO_SRC.exists():
        logo = Image.open(LOGO_SRC).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        target_w = 700
        target_h = int(logo.height * (target_w / logo.width))
        logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)

        # Soft golden aura & warm sepia drop shadow behind official logo
        lx = 90
        ly = 62
        alpha = logo.split()[3]
        aura = Image.new("RGBA", logo.size, (255, 224, 130, 0))
        aura.putalpha(alpha)
        aura = aura.filter(ImageFilter.GaussianBlur(18))
        shadow = Image.new("RGBA", logo.size, (42, 22, 8, 0))
        shadow.putalpha(alpha.point(lambda p: int(p * 0.65)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(8))

        canvas.alpha_composite(aura, (lx, ly))
        canvas.alpha_composite(shadow, (lx + 4, ly + 5))
        canvas.alpha_composite(logo, (lx, ly))

        # Episode 1 subtitle pill below logo
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\Nirmala.ttc", 30)
        except Exception:
            font = ImageFont.load_default()
        sub = "Season 1 • Episode 1 : The Prophecies & Ancestral Home"
        sx, sy = lx + 18, ly + target_h + 16
        draw.text((sx + 2, sy + 2), sub, font=font, fill=(32, 18, 6, 210))
        draw.text((sx, sy), sub, font=font, fill=(255, 245, 214, 255))

    LOGO_CARD.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(LOGO_CARD)
    print("Saved Episode 1 Logo Overlay:", LOGO_CARD)


def main():
    _build_logo_overlay()

    v_intro = VO_DIR / "00_Intro.wav"
    v_sc1 = VO_DIR / "01a_Narrator_1919.wav"
    m_intro = REM_AUDIO / "music" / "Theme_Intro_Bansuri.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    a_crick = REM_AUDIO / "ambient" / "bengal_night_crickets.wav"
    s_chime = REM_AUDIO / "sfx" / "chime_pop.wav"
    s_shim = REM_AUDIO / "sfx" / "soft_magical_shimmer.wav"

    for p in (SHOT1, SHOT2, v_intro, v_sc1, m_intro, m_night, a_crick, s_chime, s_shim):
        if not p.exists():
            raise FileNotFoundError(p)

    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    # Video: Shot1 (10.08s) + Logo fade (0.6s..8.8s) -> 0.8s smooth fade into Shot2 (26.25s) -> total ~35.5s
    # Audio: Exact Episode 1 Bengali voiceovers (00_Intro at 0.4s, 01a_Narrator_1919 at 10.2s)
    #        + music ducked gently + night crickets + chime + shimmer on Gerua Bastra handover (26.0s)
    fc = (
        "[0:v]fps=24,format=yuv420p[v0raw];"
        "[2:v]format=rgba,fade=t=in:st=0.5:d=0.8:alpha=1,fade=t=out:st=8.2:d=0.9:alpha=1[logo];"
        "[v0raw][logo]overlay=0:0:shortest=1[v0];"
        "[1:v]fps=24,format=yuv420p[v1];"
        "[v0][v1]xfade=transition=fade:duration=0.8:offset=9.28,fade=t=out:st=34.2:d=1.2,format=yuv420p[vout];"
        # Audio mix (48kHz stereo)
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.15[vo0];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=10200|10200,volume=1.15[vo1];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:11.0,afade=t=in:st=0:d=0.6,afade=t=out:st=9.0:d=2.0,volume=0.18[mu0];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:27.5,afade=t=in:st=0:d=1.5,afade=t=out:st=25.5:d=2.0,adelay=8800|8800,volume=0.20[mu1];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:27.0,afade=t=in:st=0:d=1.5,afade=t=out:st=25.0:d=2.0,adelay=9000|9000,volume=0.12[amb];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,adelay=500|500,volume=0.35[sfx0];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,adelay=26500|26500,volume=0.45[sfx1];"
        "[vo0][vo1][mu0][mu1][amb][sfx0][sfx1]amix=inputs=7:duration=longest:dropout_transition=2:normalize=0,"
        "alimiter=limit=0.95,atrim=0:35.53[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(SHOT1),
        "-i", str(SHOT2),
        "-loop", "1", "-t", "10.08", "-i", str(LOGO_CARD),
        "-i", str(v_intro),
        "-i", str(v_sc1),
        "-i", str(m_intro),
        "-i", str(m_night),
        "-i", str(a_crick),
        "-i", str(s_chime),
        "-i", str(s_shim),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(OUT_MP4),
    ]
    subprocess.run(cmd, check=True)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"Assembled Episode 1 Blender 3D Review Clip: {OUT_MP4} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
