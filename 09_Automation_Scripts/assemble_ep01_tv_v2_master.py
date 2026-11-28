"""GPU-Accelerated (h264_nvenc) Assembly of COMPLETE Episode 1 TV v2 Master (`-16 LUFS` Broadcast Audio):
`06_Render_Outputs/1080p_MP4/EP01_PARAM_BISMOY_TV_V2_1080P.mp4` (~3m 40s @ 1080p 24 FPS).

Upgrades ALL 4 chapters with our TV-Grade Step 1 (Lip-Sync, Blinks, 5-Finger Hands, f/2.8 DoF)
and Step 2 (True 3D Bengal Courtyard Set, Real Cast Shadows, Wet Puddles, Compositor Bloom):
  1. Intro + Scene 1 v2 (`EP01_SC01_TV_V2.mp4`, 82.05s): Upgrades Baba Lokenath CU with `lokenath_tv_lipsync.mp4`
  2. Scene 2 v2 (`EP01_SC02_TV_V2.mp4`, 55.80s): True 3D Dawn Courtyard + TV-Rigged Lip-Sync Wife & Elder
  3. Scene 3 v2 (`EP01_SC03_TV_V2.mp4`, 50.20s): True 3D Monsoon Courtyard Parallax + TV-Rigged Pagol & Charu
  4. Outro v2 (`EP01_OUTRO_TV_V2.mp4`, 31.40s): 3D Sacred Sunrise Lotus + Broadcast `-16 LUFS` Audio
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

SC1_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
SC2_OLD = ROOT / "05_Scene_Compositions" / "EP01_Scene2_Kaulipara"
SC2_V2 = ROOT / "05_Scene_Compositions" / "EP01_TV_V2_Sc02"
SC3_OLD = ROOT / "05_Scene_Compositions" / "EP01_Scene3_Monsoon"
TV1_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Upgrade"
TV2_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Step2_3DSet"
OUT_DIR = ROOT / "06_Render_Outputs" / "1080p_MP4"

TMP_SC1 = SC2_V2 / "tmp_sc01_v2.mp4"
TMP_SC2 = SC2_V2 / "tmp_sc02_v2.mp4"
TMP_SC3 = SC2_V2 / "tmp_sc03_v2.mp4"
OUT_V2 = OUT_DIR / "EP01_PARAM_BISMOY_TV_V2_1080P.mp4"

NVENC = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-pix_fmt", "yuv420p"]


def _build_sc01_v2():
    """Replace Baba Lokenath's speaking prophecy window inside Scene 1 with our TV-Grade Lip-Sync CU!"""
    base_sc1 = OUT_DIR / "EP01_BLENDER_3D_REVIEW_CLIP.mp4"
    lok_tv = TV1_DIR / "lokenath_tv_lipsync.mp4"
    for p in (base_sc1, lok_tv):
        if not p.exists():
            raise FileNotFoundError(p)

    # Overlay Baba Lokenath's TV Lip-Sync CU during his prophecy speech (37.5s -> 60.5s) and final smile (73.0s -> 80.5s)
    fc = (
        "[0:v]fps=24,scale=1920:1080,format=yuv420p[base];"
        "[1:v]fps=24,scale=1920:1080,format=yuv420p[lok];"
        "[base][lok]overlay=0:0:enable='between(t,37.5,60.5)+between(t,73.0,80.5)'[vout];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(base_sc1),
        "-stream_loop", "-1", "-i", str(lok_tv),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", str(TMP_SC1),
    ]
    subprocess.run(cmd, check=True)
    print("Built Scene 1 TV v2:", TMP_SC1)


def _build_sc02_v2():
    """Assemble Scene 2 TV v2: Dawn Village Pan + True 3D Dawn Courtyard + TV Lip-Sync Wife & Elder."""
    s2a = SC2_OLD / "ep01_sc02a_village.mp4"
    s_wide = SC2_V2 / "sc02v2_wide.mp4"
    s_wife = SC2_V2 / "sc02v2_wife_cu.mp4"
    s_eld = SC2_V2 / "sc02v2_elder_cu.mp4"

    vo2a = VO_DIR / "02a_Narrator_Lineage.wav"
    vo2b = VO_DIR / "02b_Harnath_Wife.wav"
    vo2c = VO_DIR / "02c_Villager_Shock.wav"
    vo2d = VO_DIR / "02d_Harnath_Wife_Lead.wav"
    m_vil = REM_AUDIO / "music" / "Village_Peace_Loop.wav"
    a_riv = REM_AUDIO / "ambient" / "padma_river_day.wav"
    s_riv = REM_AUDIO / "sfx" / "river_water.wav"

    fc = (
        "[0:v]fps=24,format=yuv420p[v0];"
        "[1:v]fps=24,trim=0:16.0,setpts=PTS-STARTPTS,format=yuv420p[vw];"
        "[2:v]fps=24,trim=0:12.4,setpts=PTS-STARTPTS,format=yuv420p[vwf1];"
        "[3:v]fps=24,trim=0:8.2,setpts=PTS-STARTPTS,format=yuv420p[vvl];"
        "[2:v]fps=24,trim=0:9.8,setpts=PTS-STARTPTS,format=yuv420p[vwf2];"
        "[v0][vw]xfade=transition=fade:duration=0.8:offset=12.2[va];"
        "[va][vwf1]xfade=transition=fade:duration=0.6:offset=27.2[vb];"
        "[vb][vvl]xfade=transition=fade:duration=0.5:offset=38.9[vc];"
        "[vc][vwf2]xfade=transition=fade:duration=0.5:offset=46.5,fade=t=out:st=54.4:d=1.3,format=yuv420p[vout];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.18[a2a];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,adelay=27600|27600,volume=1.20[a2b];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,adelay=39400|39400,volume=1.20[a2c];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,adelay=47100|47100,volume=1.20[a2d];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:56.0,afade=t=in:st=0:d=1.0,afade=t=out:st=53.5:d=2.2,volume=0.16[mu];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:56.0,afade=t=in:st=0:d=1.0,afade=t=out:st=53.5:d=2.2,volume=0.14[amb];"
        "[10:a]aresample=48000,aformat=channel_layouts=stereo,adelay=29500|29500,volume=0.35[sfx];"
        "[a2a][a2b][a2c][a2d][mu][amb][sfx]amix=inputs=7:duration=longest:dropout_transition=2:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:55.8[aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(s2a),
        "-stream_loop", "-1", "-i", str(s_wide),
        "-stream_loop", "-1", "-i", str(s_wife),
        "-stream_loop", "-1", "-i", str(s_eld),
        "-i", str(vo2a), "-i", str(vo2b), "-i", str(vo2c), "-i", str(vo2d),
        "-i", str(m_vil), "-i", str(a_riv), "-i", str(s_riv),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", str(TMP_SC2),
    ]
    subprocess.run(cmd, check=True)
    print("Built Scene 2 TV v2:", TMP_SC2)


def _build_sc03_v2():
    """Assemble Scene 3 TV v2: True 3D Monsoon Courtyard Parallax + TV Lip-Sync Pagol & Charu."""
    s3a = SC3_OLD / "ep01_sc03a_monsoon.mp4"
    s_wide3d = TV2_DIR / "ep01_tv_step2_3dset.mp4"
    s_pagol = TV1_DIR / "pagol_tv_lipsync.mp4"
    s_charu = TV1_DIR / "charu_tv_lipsync.mp4"

    vo3a = VO_DIR / "03a_Narrator_Charu.wav"
    vo3b = VO_DIR / "03b_Pagol_Omen.wav"
    vo3c = VO_DIR / "03c_Charu_Wonder.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    a_rain = REM_AUDIO / "ambient" / "monsoon_rain_courtyard.wav"
    s_shim = REM_AUDIO / "sfx" / "soft_magical_shimmer.wav"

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
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:50.5,afade=t=in:st=0:d=1.0,afade=t=out:st=48.0:d=2.2,volume=0.18[mu];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:50.5,afade=t=in:st=0:d=1.0,afade=t=out:st=48.0:d=2.2,volume=0.16[amb];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,adelay=36600|36600,volume=0.35[sfx];"
        "[a3a][a3b][a3c][mu][amb][sfx]amix=inputs=6:duration=longest:dropout_transition=2:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:50.2[aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(s3a),
        "-stream_loop", "-1", "-i", str(s_wide3d),
        "-stream_loop", "-1", "-i", str(s_pagol),
        "-stream_loop", "-1", "-i", str(s_charu),
        "-i", str(vo3a), "-i", str(vo3b), "-i", str(vo3c),
        "-i", str(m_night), "-i", str(a_rain), "-i", str(s_shim),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", str(TMP_SC3),
    ]
    subprocess.run(cmd, check=True)
    print("Built Scene 3 TV v2:", TMP_SC3)


def _stitch_v2_master():
    outro = OUT_DIR / "EP01_OUTRO_3D.mp4"
    fc = (
        "[0:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v0];"
        "[1:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v1];"
        "[2:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v2];"
        "[3:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p[v3];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[a2];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11[a3];"
        "[v0][a0][v1][a1][v2][a2][v3][a3]concat=n=4:v=1:a=1[vout][aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(TMP_SC1),
        "-i", str(TMP_SC2),
        "-i", str(TMP_SC3),
        "-i", str(outro),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        *NVENC, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(OUT_V2),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled COMPLETE Episode 1 TV v2 Master (-16 LUFS, GPU NVENC): {OUT_V2} ({OUT_V2.stat().st_size / 1048576:.2f} MB)")


def main():
    _build_sc01_v2()
    _build_sc02_v2()
    _build_sc03_v2()
    _stitch_v2_master()


if __name__ == "__main__":
    main()
