"""GPU-Accelerated (h264_nvenc) Assembly of TV-Grade Step 2 True 3D Set Showcase:
`EP01_TV_STEP2_3D_SET_SHOWCASE.mp4` (12.0s @ 1080p 24 FPS, -16 LUFS broadcast loudnorm).

Combines the true 3D Bengal Courtyard Parallax render (zero flat backdrop plates, real
shadows, wet brick reflections, 3D Tulsi Mancha & brass lantern) with `03b_Pagol_Omen.wav`
+ `monsoon_rain_courtyard.wav` + `Sacred_Night_Ambient.wav`.
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_PAGOL = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
    / "03b_Pagol_Omen.wav"
)
REM_AUDIO = STUDIO / "remotion_studio" / "public" / "audio"
IN_MP4 = ROOT / "05_Scene_Compositions" / "EP01_TV_Step2_3DSet" / "ep01_tv_step2_3dset.mp4"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_TV_STEP2_3D_SET_SHOWCASE.mp4"


def main():
    a_rain = REM_AUDIO / "ambient" / "monsoon_rain_courtyard.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"
    for p in (IN_MP4, VO_PAGOL, a_rain, m_night):
        if not p.exists():
            raise FileNotFoundError(p)

    fc = (
        "[0:v]fps=24,fade=t=in:st=0:d=0.6,fade=t=out:st=11.0:d=1.0,format=yuv420p[vout];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=300|300,volume=1.18[vo];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:12.2,afade=t=in:st=0:d=0.6,afade=t=out:st=10.8:d=1.2,volume=0.20[rain];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:12.2,afade=t=in:st=0:d=0.8,afade=t=out:st=10.8:d=1.2,volume=0.16[mu];"
        "[vo][rain][mu]amix=inputs=3:duration=longest:dropout_transition=2:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:12.0[aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(IN_MP4),
        "-i", str(VO_PAGOL),
        "-i", str(a_rain),
        "-i", str(m_night),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled TV Step 2 True 3D Set Showcase (-16 LUFS, GPU NVENC): {OUT_MP4} ({OUT_MP4.stat().st_size / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
