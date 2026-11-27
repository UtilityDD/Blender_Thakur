"""Assemble the Complete Episode 1 Opening + Scene 1 Prophecy (81.5s @ 24 FPS, 1080p H.264 + 48kHz Stereo AAC):

Timeline:
  - 0.0s  - 10.2s : 3D Balak Thakur Intro + Official Bengali Logo  [00_Intro.wav]
  - 9.4s  - 19.4s : Baradi Ashram Banyan Gate push-in              [01a_Narrator_1919.wav part 1]
  - 18.6s - 36.2s : Wide Two-Shot (Baba Lokenath & Jogesh)         [01a_Narrator_1919.wav part 2]
  - 36.2s - 60.4s : Baba Lokenath Medium Close-Up                  [01b_Lokenath_Prophecy.wav]
  - 60.4s - 72.1s : Jogesh Chowdhury Awe Close-Up (Gerua Bastra)   [01c_Jogesh_Awe.wav]
  - 72.1s - 81.8s : Baba Lokenath Warm Reassuring Close-Up         [01d_Lokenath_Smile.wav]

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
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_BLENDER_3D_REVIEW_CLIP.mp4"


def main():
    s1 = CLIP_DIR / "cin_shot1.mp4"
    s2a = CLIP_DIR / "cin_shot2a.mp4"
    s_wide = CLIP_DIR / "ep01_sc1_wide.mp4"
    s_lok = CLIP_DIR / "ep01_sc1_lokenath_cu.mp4"
    s_jog = CLIP_DIR / "ep01_sc1_jogesh_cu.mp4"
    logo = CLIP_DIR / "ep01_logo_overlay.png"

    vo0 = VO_DIR / "00_Intro.wav"
    vo1a = VO_DIR / "01a_Narrator_1919.wav"
    vo1b = VO_DIR / "01b_Lokenath_Prophecy.wav"
    vo1c = VO_DIR / "01c_Jogesh_Awe.wav"
    vo1d = VO_DIR / "01d_Lokenath_Smile.wav"
    m_intro = REM_AUDIO / "music" / "Theme_Intro_Bansuri.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    a_crick = REM_AUDIO / "ambient" / "bengal_night_crickets.wav"
    s_chime = REM_AUDIO / "sfx" / "chime_pop.wav"
    s_shim = REM_AUDIO / "sfx" / "soft_magical_shimmer.wav"

    for p in (s1, s2a, s_wide, s_lok, s_jog, logo, vo0, vo1a, vo1b, vo1c, vo1d, m_intro, m_night, a_crick, s_chime, s_shim):
        if not p.exists():
            raise FileNotFoundError(p)

    # Loop the smooth 10s animated 3D camera plates seamlessly to exact dialogue durations
    fc = (
        "[0:v]fps=24,format=yuv420p[v0raw];"
        "[5:v]format=rgba,fade=t=in:st=0.5:d=0.8:alpha=1,fade=t=out:st=8.2:d=0.9:alpha=1[logo];"
        "[v0raw][logo]overlay=0:0:shortest=1[v0];"
        "[1:v]fps=24,format=yuv420p[v1];"
        "[2:v]fps=24,trim=0:18.2,setpts=PTS-STARTPTS,format=yuv420p[vw];"
        "[3:v]fps=24,trim=0:24.8,setpts=PTS-STARTPTS,format=yuv420p[vl1];"
        "[4:v]fps=24,trim=0:12.4,setpts=PTS-STARTPTS,format=yuv420p[vj];"
        "[3:v]fps=24,trim=0:10.5,setpts=PTS-STARTPTS,format=yuv420p[vl2];"
        "[v0][v1]xfade=transition=fade:duration=0.8:offset=9.35[va];"
        "[va][vw]xfade=transition=fade:duration=0.8:offset=18.55[vb];"
        "[vb][vl1]xfade=transition=fade:duration=0.6:offset=35.95[vc];"
        "[vc][vj]xfade=transition=fade:duration=0.5:offset=60.15[vd];"
        "[vd][vl2]xfade=transition=fade:duration=0.5:offset=72.05,fade=t=out:st=80.6:d=1.4,format=yuv420p[vout];"
        # Audio mix (all 5 real Episode 1 Bengali voiceovers + music + night crickets + SFX)
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.18[a_vo0];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,adelay=10200|10200,volume=1.18[a_vo1a];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,adelay=36600|36600,volume=1.20[a_vo1b];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,adelay=60700|60700,volume=1.20[a_vo1c];"
        "[10:a]aresample=48000,aformat=channel_layouts=stereo,adelay=72400|72400,volume=1.20[a_vo1d];"
        "[11:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:11.0,afade=t=in:st=0:d=0.6,afade=t=out:st=9.0:d=2.0,volume=0.18[mu0];"
        "[12:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:74.0,afade=t=in:st=0:d=1.5,afade=t=out:st=71.5:d=2.5,adelay=8800|8800,volume=0.19[mu1];"
        "[13:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:74.0,afade=t=in:st=0:d=1.5,afade=t=out:st=71.5:d=2.5,adelay=9000|9000,volume=0.11[amb];"
        "[14:a]aresample=48000,aformat=channel_layouts=stereo,adelay=500|500,volume=0.35[sfx0];"
        "[15:a]aresample=48000,aformat=channel_layouts=stereo,adelay=36200|36200,volume=0.40[sfx1];"
        "[a_vo0][a_vo1a][a_vo1b][a_vo1c][a_vo1d][mu0][mu1][amb][sfx0][sfx1]"
        "amix=inputs=10:duration=longest:dropout_transition=2:normalize=0,alimiter=limit=0.95,atrim=0:82.05[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(s1),
        "-i", str(s2a),
        "-stream_loop", "-1", "-i", str(s_wide),
        "-stream_loop", "-1", "-i", str(s_lok),
        "-stream_loop", "-1", "-i", str(s_jog),
        "-loop", "1", "-t", "10.20", "-i", str(logo),
        "-i", str(vo0),
        "-i", str(vo1a),
        "-i", str(vo1b),
        "-i", str(vo1c),
        "-i", str(vo1d),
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
    print(f"Assembled Full Episode 1 Scene 1 Prophecy Clip: {OUT_MP4} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
