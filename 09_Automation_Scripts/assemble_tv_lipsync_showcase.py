"""GPU-Accelerated (h264_nvenc) Assembly of TV-Grade Upgrade 1 Showcase:
`EP01_TV_UPGRADE_LIPSYNC_SHOWCASE.mp4` (30.0s @ 1080p 24 FPS, -16 LUFS broadcast loudnorm).

Stitches all 3 TV-grade lip-sync & facial acting close-ups with their exact real Bengali voiceovers:
  - 00.0s - 10.0s : Baba Lokenath TV Rig + Jaw/Beard/Blink Lip-Sync (`01b_Lokenath_Prophecy.wav`)
  - 10.0s - 20.0s : Pagol Mystic Sculpted TV Rig + 5-Finger Hands + Lip-Sync (`03b_Pagol_Omen.wav`)
  - 20.0s - 30.0s : Charubala Devi Sculpted TV Rig + 5-Finger Hands + Lip-Sync (`03c_Charu_Wonder.wav`)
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
TV_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Upgrade"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "EP01_TV_UPGRADE_LIPSYNC_SHOWCASE.mp4"


def main():
    v_lok = TV_DIR / "lokenath_tv_lipsync.mp4"
    v_pag = TV_DIR / "pagol_tv_lipsync.mp4"
    v_cha = TV_DIR / "charu_tv_lipsync.mp4"
    vo_lok = VO_DIR / "01b_Lokenath_Prophecy.wav"
    vo_pag = VO_DIR / "03b_Pagol_Omen.wav"
    vo_cha = VO_DIR / "03c_Charu_Wonder.wav"
    m_night = REM_AUDIO / "music" / "Sacred_Night_Ambient.wav"

    for p in (v_lok, v_pag, v_cha, vo_lok, vo_pag, vo_cha, m_night):
        if not p.exists():
            raise FileNotFoundError(p)

    fc = (
        "[0:v]fps=24,trim=0:10.0,setpts=PTS-STARTPTS,format=yuv420p[v0];"
        "[1:v]fps=24,trim=0:10.0,setpts=PTS-STARTPTS,format=yuv420p[v1];"
        "[2:v]fps=24,trim=0:10.0,setpts=PTS-STARTPTS,format=yuv420p[v2];"
        "[v0][v1]xfade=transition=fade:duration=0.4:offset=9.6[va];"
        "[va][v2]xfade=transition=fade:duration=0.4:offset=19.2,fade=t=out:st=28.0:d=1.2,format=yuv420p[vout];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:9.8,afade=t=out:st=9.4:d=0.4[a0];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:9.8,afade=t=out:st=9.4:d=0.4,adelay=9600|9600[a1];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:10.0,afade=t=out:st=9.4:d=0.6,adelay=19200|19200[a2];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e+09,atrim=0:29.4,afade=t=in:st=0:d=0.8,afade=t=out:st=27.8:d=1.4,volume=0.14[mu];"
        "[a0][a1][a2][mu]amix=inputs=4:duration=longest:dropout_transition=2:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,atrim=0:29.2[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(v_lok),
        "-i", str(v_pag),
        "-i", str(v_cha),
        "-i", str(vo_lok),
        "-i", str(vo_pag),
        "-i", str(vo_cha),
        "-i", str(m_night),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    subprocess.run(cmd, check=True)
    print(f"Assembled TV Lip-Sync Showcase (-16 LUFS, GPU NVENC): {OUT_MP4} ({OUT_MP4.stat().st_size / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
