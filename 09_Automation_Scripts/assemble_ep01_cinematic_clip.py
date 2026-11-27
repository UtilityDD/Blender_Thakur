"""Assemble the Upgraded Cinematic 3D-Character-in-Ghibli-Views Episode 1 Review Clip:
  - Shot 1  (0.0s - 10.2s): 3D Balak Thakur in Sunlit Village Garden + Official Bengali Logo + 00_Intro.wav
  - Dissolve (9.4s) -> Shot 2A (9.4s - 19.4s): Cinematic Baradi Ashram Banyan Gate + 3D Fireflies
  - Dissolve (18.6s) -> Shot 2B (18.6s - 35.7s): 3D Balak Thakur beside flickering Dhuni Fire inside Baradi Veranda
  - Real Episode 1 Audio: 00_Intro.wav + 01a_Narrator_1919.wav + Theme_Intro_Bansuri.wav
                          + Sacred_Night_Ambient.wav + bengal_night_crickets.wav + chime_pop.wav + soft_magical_shimmer.wav

Output:
  06_Render_Outputs/1080p_MP4/EP01_BLENDER_3D_REVIEW_CLIP.mp4
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_DIR = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
)
REM_AUDIO = STUDIO / "remotion_studio" / "public" / "audio"

CLIP_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
SHOT1 = CLIP_DIR / "cin_shot1.mp4"
SHOT2A = CLIP_DIR / "cin_shot2a.mp4"
SHOT2B_P1 = CLIP_DIR / "cin_shot2b_p1.mp4"
SHOT2B_P2 = CLIP_DIR / "cin_shot2b_p2.mp4"
SHOT2B = CLIP_DIR / "cin_shot2b.mp4"
LOGO_CARD = CLIP_DIR / "ep01_logo_overlay.png"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BLENDER_3D_REVIEW_CLIP.mp4"


def main():
    # Concatenate Shot 2B chunks cleanly
    concat_txt = CLIP_DIR / "cin_s2b_concat.txt"
    concat_txt.write_text("file 'cin_shot2b_p1.mp4'\nfile 'cin_shot2b_p2.mp4'\n", encoding="ascii")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(SHOT2B)],
        check=True,
    )

    v_intro = VO_DIR / "00_Intro.wav"
    v_sc1 = VO_DIR / "01a_Narrator_1919.wav"
    m_intro = REM_AUDIO / "music" / "Theme_Intro_Bansuri.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    a_crick = REM_AUDIO / "ambient" / "bengal_night_crickets.wav"
    s_chime = REM_AUDIO / "sfx" / "chime_pop.wav"
    s_shim = REM_AUDIO / "sfx" / "soft_magical_shimmer.wav"

    fc = (
        "[0:v]fps=24,format=yuv420p[v0raw];"
        "[3:v]format=rgba,fade=t=in:st=0.5:d=0.8:alpha=1,fade=t=out:st=8.2:d=0.9:alpha=1[logo];"
        "[v0raw][logo]overlay=0:0:shortest=1[v0];"
        "[1:v]fps=24,format=yuv420p[v1];"
        "[2:v]fps=24,format=yuv420p[v2];"
        "[v0][v1]xfade=transition=fade:duration=0.8:offset=9.35[v01];"
        "[v01][v2]xfade=transition=fade:duration=0.9:offset=18.50,fade=t=out:st=34.3:d=1.2,format=yuv420p[vout];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.15[vo0];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,adelay=10200|10200,volume=1.15[vo1];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:11.0,afade=t=in:st=0:d=0.6,afade=t=out:st=9.0:d=2.0,volume=0.18[mu0];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:27.5,afade=t=in:st=0:d=1.5,afade=t=out:st=25.5:d=2.0,adelay=8800|8800,volume=0.20[mu1];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:27.0,afade=t=in:st=0:d=1.5,afade=t=out:st=25.0:d=2.0,adelay=9000|9000,volume=0.12[amb];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,adelay=500|500,volume=0.35[sfx0];"
        "[10:a]aresample=48000,aformat=channel_layouts=stereo,adelay=19200|19200,volume=0.45[sfx1];"
        "[vo0][vo1][mu0][mu1][amb][sfx0][sfx1]amix=inputs=7:duration=longest:dropout_transition=2:normalize=0,"
        "alimiter=limit=0.95,atrim=0:35.60[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(SHOT1),
        "-i", str(SHOT2A),
        "-i", str(SHOT2B),
        "-loop", "1", "-t", "10.20", "-i", str(LOGO_CARD),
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
    print(f"Assembled Cinematic 3D-in-Ghibli-Views Ep01 Clip: {OUT_MP4} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
