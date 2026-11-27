"""Assemble Episode 1 — Scene 2 (Kaulipara Dawn & Padma River Warning, 55.2s @ 24 FPS, 1080p H.264 + 48kHz Stereo AAC)
and stitch the continuous Episode 1 Master (Intro + Scene 1 + Scene 2 = ~2m 17s!).

Scene 2 Audio Timeline:
  - 0.0s  - 13.0s : Kaulipara Village & Padma Dawn Pan    [02a_Narrator_Lineage.wav part 1]
  - 12.2s - 27.4s : Wide Courtyard (Wife & Villager)      [02a_Narrator_Lineage.wav part 2]
  - 27.4s - 39.2s : Harnath's Wife Urgent Warning CU      [02b_Harnath_Wife.wav]
  - 39.2s - 46.9s : Villager Elder Shock CU               [02c_Villager_Shock.wav]
  - 46.9s - 55.8s : Harnath's Wife Leadership CU          [02d_Harnath_Wife_Lead.wav]

Outputs:
  - 06_Render_Outputs/1080p_MP4/EP01_SC02_KAULIPARA_3D.mp4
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
SC2_DIR = ROOT / "05_Scene_Compositions" / "EP01_Scene2_Kaulipara"
OUT_SC2 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_SC02_KAULIPARA_3D.mp4"


def main():
    s2a = SC2_DIR / "ep01_sc02a_village.mp4"
    s_wide = SC2_DIR / "ep01_sc02_wide.mp4"
    s_wife = SC2_DIR / "ep01_sc02_wife_cu.mp4"
    s_vil = SC2_DIR / "ep01_sc02_villager_cu.mp4"

    vo2a = VO_DIR / "02a_Narrator_Lineage.wav"
    vo2b = VO_DIR / "02b_Harnath_Wife.wav"
    vo2c = VO_DIR / "02c_Villager_Shock.wav"
    vo2d = VO_DIR / "02d_Harnath_Wife_Lead.wav"
    m_vil = REM_AUDIO / "music" / "Village_Peace_Loop.wav"
    a_riv = REM_AUDIO / "ambient" / "padma_river_day.wav"
    s_riv = REM_AUDIO / "sfx" / "river_water.wav"

    for p in (s2a, s_wide, s_wife, s_vil, vo2a, vo2b, vo2c, vo2d, m_vil, a_riv, s_riv):
        if not p.exists():
            raise FileNotFoundError(p)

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
        # Audio mix (all 4 real Scene 2 Bengali voiceovers + village peace flute + Padma river ambience)
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,volume=1.18[a2a];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,adelay=27600|27600,volume=1.20[a2b];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,adelay=39400|39400,volume=1.20[a2c];"
        "[7:a]aresample=48000,aformat=channel_layouts=stereo,adelay=47100|47100,volume=1.20[a2d];"
        "[8:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:56.0,afade=t=in:st=0:d=1.0,afade=t=out:st=53.5:d=2.2,volume=0.18[mu];"
        "[9:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:56.0,afade=t=in:st=0:d=1.0,afade=t=out:st=53.5:d=2.2,volume=0.14[amb];"
        "[10:a]aresample=48000,aformat=channel_layouts=stereo,adelay=29500|29500,volume=0.35[sfx];"
        "[a2a][a2b][a2c][a2d][mu][amb][sfx]amix=inputs=7:duration=longest:dropout_transition=2:normalize=0,alimiter=limit=0.95,atrim=0:55.8[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(s2a),
        "-stream_loop", "-1", "-i", str(s_wide),
        "-stream_loop", "-1", "-i", str(s_wife),
        "-stream_loop", "-1", "-i", str(s_vil),
        "-i", str(vo2a),
        "-i", str(vo2b),
        "-i", str(vo2c),
        "-i", str(vo2d),
        "-i", str(m_vil),
        "-i", str(a_riv),
        "-i", str(s_riv),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(OUT_SC2),
    ]
    subprocess.run(cmd, check=True)
    size_mb = OUT_SC2.stat().st_size / (1024 * 1024)
    print(f"Assembled Episode 1 Scene 2 Kaulipara 3D: {OUT_SC2} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
