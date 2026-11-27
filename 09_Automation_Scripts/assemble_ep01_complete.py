"""GPU-Accelerated (NVIDIA h264_nvenc) Assembly of:
  1. Episode 1 — Scene 3: Baidik Bari Monsoon & Pagol Mystic's Omen (`EP01_SC03_MONSOON_3D.mp4`, 50.2s)
  2. Episode 1 — Closing Sequential Outro (`EP01_OUTRO_3D.mp4`, 31.4s)
  3. Episode 1 — COMPLETE FULL 3D MASTER (`EP01_PARAM_BISMOY_FULL_3D_1080P.mp4`, ~3m 39s @ 1080p 24 FPS)
     Stitches: Intro+Scene1 (82.05s) + Scene2 (55.80s) + Scene3 (50.20s) + Outro (31.40s).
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

SC3_DIR = ROOT / "05_Scene_Compositions" / "EP01_Scene3_Monsoon"
OUTRO_DIR = ROOT / "05_Scene_Compositions" / "EP01_Outro"
OUT_DIR = ROOT / "06_Render_Outputs" / "1080p_MP4"

OUT_SC1 = OUT_DIR / "EP01_BLENDER_3D_REVIEW_CLIP.mp4"
OUT_SC2 = OUT_DIR / "EP01_SC02_KAULIPARA_3D.mp4"
OUT_SC3 = OUT_DIR / "EP01_SC03_MONSOON_3D.mp4"
OUT_OUTRO = OUT_DIR / "EP01_OUTRO_3D.mp4"
OUT_FULL = OUT_DIR / "EP01_PARAM_BISMOY_FULL_3D_1080P.mp4"

NVENC_FLAGS = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", "-pix_fmt", "yuv420p"]


def assemble_scene3():
    s3a = SC3_DIR / "ep01_sc03a_monsoon.mp4"
    s_wide = SC3_DIR / "ep01_sc03_wide.mp4"
    s_pagol = SC3_DIR / "ep01_sc03_pagol_cu.mp4"
    s_charu = SC3_DIR / "ep01_sc03_charu_cu.mp4"

    vo3a = VO_DIR / "03a_Narrator_Charu.wav"       # 24.52s
    vo3b = VO_DIR / "03b_Pagol_Omen.wav"           # 11.56s
    vo3c = VO_DIR / "03c_Charu_Wonder.wav"         # 12.48s
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    a_rain = REM_AUDIO / "ambient" / "monsoon_rain_courtyard.wav"
    s_shimmer = REM_AUDIO / "sfx" / "soft_magical_shimmer.wav"

    for p in (s3a, s_wide, s_pagol, s_charu, vo3a, vo3b, vo3c, m_night, a_rain, s_shimmer):
        if not p.exists():
            raise FileNotFoundError(p)

    fc = (
        "[0:v]fps=24,format=yuv420p[v0];"
        "[1:v]fps=24,trim=0:15.2,setpts=PTS-STARTPTS,format=yuv420p[vw];"
        "[2:v]fps=24,trim=0:12.6,setpts=PTS-STARTPTS,format=yuv420p[vp];"
        "[3:v]fps=24,trim=0:14.0,setpts=PTS-STARTPTS,format=yuv420p[vc];"
        "[v0][vw]xfade=transition=fade:duration=0.7:offset=10.3[va];"
        "[va][vp]xfade=transition=fade:duration=0.6:offset=24.8[vb];"
        "[vb][vc]xfade=transition=fade:duration=0.6:offset=36.8,fade=t=out:st=48.8:d=1.4,format=yuv420p[vout];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.18[a3a];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,adelay=25200|25200,volume=1.22[a3b];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,adelay=37100|37100,volume=1.20[a3c];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:50.5,afade=t=in:st=0:d=1.0,afade=t=out:st=48.0:d=2.2,volume=0.20[mu];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:50.5,afade=t=in:st=0:d=1.0,afade=t=out:st=48.0:d=2.2,volume=0.16[amb];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,adelay=36600|36600,volume=0.35[sfx];"
        "[a3a][a3b][a3c][mu][amb][sfx]amix=inputs=6:duration=longest:dropout_transition=2:normalize=0,alimiter=limit=0.95,atrim=0:50.2[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(s3a),
        "-stream_loop", "-1", "-i", str(s_wide),
        "-stream_loop", "-1", "-i", str(s_pagol),
        "-stream_loop", "-1", "-i", str(s_charu),
        "-i", str(vo3a),
        "-i", str(vo3b),
        "-i", str(vo3c),
        "-i", str(m_night),
        "-i", str(a_rain),
        "-i", str(s_shimmer),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC_FLAGS,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(OUT_SC3),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled Scene 3 (GPU NVENC): {OUT_SC3} ({OUT_SC3.stat().st_size / 1048576:.2f} MB)")


def assemble_outro():
    s_outro = OUTRO_DIR / "ep01_outro_sunrise.mp4"
    vo99 = VO_DIR / "99_Outro_Sequential.wav"      # 30.56s
    m_theme = REM_AUDIO / "music" / "Theme_Intro_Bansuri.wav"
    a_dawn = REM_AUDIO / "ambient" / "dawn_birds_temple.wav"
    s_bell = REM_AUDIO / "sfx" / "temple_bell_drop.wav"

    for p in (s_outro, vo99, m_theme, a_dawn, s_bell):
        if not p.exists():
            raise FileNotFoundError(p)

    fc = (
        "[0:v]fps=24,trim=0:31.4,setpts=PTS-STARTPTS,fade=t=in:st=0:d=1.0,fade=t=out:st=29.8:d=1.6,format=yuv420p[vout];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.18[a99];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:31.6,afade=t=in:st=0:d=1.2,afade=t=out:st=29.2:d=2.2,volume=0.22[mu];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:31.6,afade=t=in:st=0:d=1.0,afade=t=out:st=29.2:d=2.2,volume=0.14[amb];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=600|600,volume=0.32[bell];"
        "[a99][mu][amb][bell]amix=inputs=4:duration=longest:dropout_transition=2:normalize=0,alimiter=limit=0.95,atrim=0:31.4[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(s_outro),
        "-i", str(vo99),
        "-i", str(m_theme),
        "-i", str(a_dawn),
        "-i", str(s_bell),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC_FLAGS,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(OUT_OUTRO),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled Outro (GPU NVENC): {OUT_OUTRO} ({OUT_OUTRO.stat().st_size / 1048576:.2f} MB)")


def stitch_full_episode():
    for p in (OUT_SC1, OUT_SC2, OUT_SC3, OUT_OUTRO):
        if not p.exists():
            raise FileNotFoundError(p)

    fc = (
        "[0:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v0];"
        "[1:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v1];"
        "[2:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v2];"
        "[3:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v3];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[a2];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo[a3];"
        "[v0][a0][v1][a1][v2][a2][v3][a3]concat=n=4:v=1:a=1[vout][aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(OUT_SC1),
        "-i", str(OUT_SC2),
        "-i", str(OUT_SC3),
        "-i", str(OUT_OUTRO),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC_FLAGS,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(OUT_FULL),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled COMPLETE Episode 1 Full Master (GPU NVENC): {OUT_FULL} ({OUT_FULL.stat().st_size / 1048576:.2f} MB)")


def main():
    assemble_scene3()
    assemble_outro()
    stitch_full_episode()


if __name__ == "__main__":
    main()
