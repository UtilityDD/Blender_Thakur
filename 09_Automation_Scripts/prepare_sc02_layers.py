"""Prepare Episode 1 — Scene 2 (Village Courtyard Morning Path) 2.5D Multiplane
and 3-stage natural Studio Ghibli blink RGBA layers (1920x1080).

Outputs (05_Scene_Compositions/SC02_Village_Path/):
  - SC02_Village_Path_Master.png                 (Canonical 1920x1080 PNG master)
  - Layers/layer0_bg_courtyard_inpainted.png     (Inpainted courtyard background)
  - Layers/layer1_thakur_standing.png            (Standing Balak Thakur + Abhaya Mudra RGBA)
  - Layers/layer1_thakur_standing_halfblink.png  (Half-blink RGBA)
  - Layers/layer1_thakur_standing_closed.png     (Serene closed-eye RGBA)
  - Layers/layer2_fg_jasmine_L.png               (Bottom-left jasmine bush RGBA)
  - Layers/layer2_fg_banana_R.png                (Right banana tree & marigolds RGBA)
  - Layers/layers_qc_preview.png                 (2x2 visual layer QC)
  - Layers/blink_frames_qc.png                   (3-panel Open | Half | Closed face QC)
"""

from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
GEN_SRC = Path(
    r"C:\Users\rouma\.gemini\antigravity\brain\3f096799-420b-4773-95c1-08bf656697a9"
    r"\sc02_village_path_master_v3_1795749241290.jpg"
)
SC02_DIR = ROOT / "05_Scene_Compositions" / "SC02_Village_Path"
MASTER_PNG = SC02_DIR / "SC02_Village_Path_Master.png"
OUT = SC02_DIR / "Layers"


def _extract_standing_thakur(bgr):
    """GrabCut guided by tight anatomical seeds for standing Balak Thakur + Abhaya Mudra hand."""
    h, w = bgr.shape[:2]
    mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)

    # Definite background outside character bounding box
    mask[:, : int(w * 0.385)] = cv2.GC_BGD
    mask[:, int(w * 0.630) :] = cv2.GC_BGD
    mask[: int(h * 0.105), :] = cv2.GC_BGD
    mask[int(h * 0.992) :, :] = cv2.GC_BGD
    # Corners above shoulders & around raised hand
    mask[: int(h * 0.30), : int(w * 0.445)] = cv2.GC_BGD
    mask[: int(h * 0.30), int(w * 0.565) :] = cv2.GC_BGD
    # Background gaps beside ankles
    mask[int(h * 0.80) :, : int(w * 0.435)] = cv2.GC_BGD
    mask[int(h * 0.80) :, int(w * 0.585) :] = cv2.GC_BGD

    # Definite foreground seeds: head, torso/uttoriyo, raised right hand, dhoti, legs/feet
    cv2.ellipse(mask, (int(w * 0.510), int(h * 0.225)), (int(w * 0.036), int(h * 0.075)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.ellipse(mask, (int(w * 0.515), int(h * 0.480)), (int(w * 0.055), int(h * 0.165)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.ellipse(mask, (int(w * 0.515), int(h * 0.725)), (int(w * 0.048), int(h * 0.115)), 0, 0, 360, cv2.GC_FGD, -1)
    # Raised right hand (Abhaya Mudra) + forearm
    cv2.ellipse(mask, (int(w * 0.424), int(h * 0.395)), (int(w * 0.012), int(h * 0.045)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.line(mask, (int(w * 0.425), int(h * 0.435)), (int(w * 0.460), int(h * 0.505)), cv2.GC_FGD, int(w * 0.018))
    # Left & right ankles + bare feet
    cv2.line(mask, (int(w * 0.493), int(h * 0.855)), (int(w * 0.482), int(h * 0.955)), cv2.GC_FGD, int(w * 0.018))
    cv2.line(mask, (int(w * 0.541), int(h * 0.855)), (int(w * 0.543), int(h * 0.965)), cv2.GC_FGD, int(w * 0.018))

    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bgd_model, fgd_model, 7, cv2.GC_INIT_WITH_MASK)

    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if num > 1:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = np.where(labels == largest, 255, 0).astype(np.uint8)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    alpha = cv2.GaussianBlur(fg, (5, 5), 1.1)
    return alpha


def _extract_fg_patch(bgr, x0_f, y0_f, x1_f, y1_f, seed_polys):
    """GrabCut extraction for foreground botanical clusters (jasmine bush / banana+marigolds)."""
    h, w = bgr.shape[:2]
    mask = np.full((h, w), cv2.GC_BGD, dtype=np.uint8)
    x0, y0, x1, y1 = int(w * x0_f), int(h * y0_f), int(w * x1_f), int(h * y1_f)
    mask[y0:y1, x0:x1] = cv2.GC_PR_BGD
    for cx_f, cy_f, rx_f, ry_f in seed_polys:
        cv2.ellipse(
            mask,
            (int(w * cx_f), int(h * cy_f)),
            (int(w * rx_f), int(h * ry_f)),
            0, 0, 360, cv2.GC_FGD, -1,
        )
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_MASK)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    return cv2.GaussianBlur(fg, (5, 5), 1.0)


def _find_sc02_eyes(bgr):
    """Locate exact left & right iris centers strictly below eyebrows on 1920x1080 Scene 2."""
    y0, y1 = 240, 262
    eyes = []
    for x0, x1 in ((918, 956), (986, 1024)):
        roi = cv2.cvtColor(bgr[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        ys, xs = np.where(roi < 105)
        if len(xs) == 0:
            raise RuntimeError(f"Could not detect eye dark pixels in x={x0}..{x1}, y={y0}..{y1}")
        cx = x0 + int(np.mean(xs))
        cy = y0 + int(np.mean(ys))
        rx = min(20, max(16, int((xs.max() - xs.min()) * 0.56) + 3))
        ry = min(11, max(9, int((ys.max() - ys.min()) * 0.52) + 2))
        eyes.append((cx, cy, rx, ry))
    return eyes


def _paint_eyelid(bgr, cx, cy, rx, ry, mode="closed"):
    """Paint smooth matched-skin Ghibli eyelid + warm-sepia tapered lash arc."""
    out = bgr.copy().astype(np.float32)

    lower_skin = np.median(bgr[cy + ry + 3 : cy + ry + 8, cx - rx // 2 : cx + rx // 2].reshape(-1, 3), axis=0)
    upper_skin = lower_skin * np.array([0.92, 0.95, 0.97], dtype=np.float32)

    pad_x, pad_y = rx + 4, ry + 3
    y0, y1 = cy - pad_y, cy + pad_y
    x0, x1 = cx - pad_x, cx + pad_x
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)

    nx = (xx - cx) / float(rx + 2)
    ny = (yy - cy) / float(ry + 1)

    if mode == "half":
        lid_curve = 0.05 + 0.24 * (nx * nx)
        inside_x = np.clip((1.05 - np.abs(nx)) / 0.25, 0.0, 1.0)
        inside_top = np.clip((ny + 1.15) / 0.35, 0.0, 1.0)
        inside_bot = np.clip((lid_curve - ny) / 0.22, 0.0, 1.0)
        mask = inside_x * inside_top * inside_bot
    else:
        r = np.sqrt((nx / 1.04) ** 2 + (ny / 1.08) ** 2)
        mask = np.clip((1.0 - r) / 0.28, 0.0, 1.0)

    mask = mask * mask * (3.0 - 2.0 * mask)
    mask = cv2.GaussianBlur(mask, (5, 5), 1.0)

    vt = np.clip((yy - (cy - ry)) / float(max(1, 2 * ry)), 0.0, 1.0)[:, :, None]
    lid_color = upper_skin[None, None, :] * (1.0 - vt) + lower_skin[None, None, :] * vt
    lid_color = lid_color * (1.0 - 0.04 * np.sin(vt * np.pi))

    roi = out[y0:y1, x0:x1]
    m3 = mask[:, :, None]
    out[y0:y1, x0:x1] = lid_color * m3 + roi * (1.0 - m3)
    res = np.clip(out, 0, 255).astype(np.uint8)

    lash_bgr = (30, 46, 74)
    crease_bgr = (84, 126, 172)

    pts = []
    n_pts = 20
    for i in range(n_pts):
        u = (i / float(n_pts - 1)) * 2.0 - 1.0
        px = int(round(cx + u * (rx + 1)))
        if mode == "half":
            py = int(round(cy + 1 - (1.0 - u * u) * (ry * 0.22)))
        else:
            py = int(round(cy + ry * 0.28 - (u * u) * (ry * 0.24)))
        pts.append((px, py))

    for i in range(len(pts) - 1):
        u = abs((i / float(len(pts) - 1)) * 2.0 - 1.0)
        thick = 2 if u < 0.78 else 1
        cv2.line(res, pts[i], pts[i + 1], lash_bgr, thick, lineType=cv2.LINE_AA)

    if mode == "closed":
        c_pts = []
        for i in range(12):
            u = (i / 11.0) * 1.4 - 0.7
            c_pts.append((int(round(cx + u * rx)), int(round(cy - ry * 0.38 + (u * u) * 2.5))))
        for i in range(len(c_pts) - 1):
            cv2.line(res, c_pts[i], c_pts[i + 1], crease_bgr, 1, lineType=cv2.LINE_AA)

    return res


def _save_rgba(path, bgr, alpha):
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    cv2.imwrite(str(path), rgba)
    print("Saved:", path)


def main():
    SC02_DIR.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    src_path = MASTER_PNG if MASTER_PNG.exists() else GEN_SRC
    bgr_raw = cv2.imread(str(src_path), cv2.IMREAD_COLOR)
    if bgr_raw is None:
        raise FileNotFoundError(src_path)

    bgr = cv2.resize(bgr_raw, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(str(MASTER_PNG), bgr)
    print("Saved canonical 1920x1080 master:", MASTER_PNG)

    # 1. Extract standing Balak Thakur + Abhaya Mudra RGBA
    thakur_alpha = _extract_standing_thakur(bgr)
    _save_rgba(OUT / "layer1_thakur_standing.png", bgr, thakur_alpha)

    # 2. Foreground botanical parallax layers (bottom-left jasmine, right banana+marigolds)
    fg_l_alpha = _extract_fg_patch(
        bgr, 0.0, 0.66, 0.21, 1.0,
        [(0.06, 0.88, 0.055, 0.11), (0.12, 0.94, 0.05, 0.05)],
    )
    fg_r_alpha = _extract_fg_patch(
        bgr, 0.72, 0.01, 1.0, 1.0,
        [(0.93, 0.42, 0.06, 0.34), (0.86, 0.22, 0.07, 0.07), (0.90, 0.86, 0.08, 0.12)],
    )
    _save_rgba(OUT / "layer2_fg_jasmine_L.png", bgr, fg_l_alpha)
    _save_rgba(OUT / "layer2_fg_banana_R.png", bgr, fg_r_alpha)

    # 3. Inpainted courtyard background behind Thakur
    inpaint_mask = np.where(thakur_alpha > 20, 255, 0).astype(np.uint8)
    dil_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
    inpaint_mask = cv2.dilate(inpaint_mask, dil_k, iterations=1)
    bg_inpainted = cv2.inpaint(bgr, inpaint_mask, 14, cv2.INPAINT_TELEA)
    cv2.imwrite(str(OUT / "layer0_bg_courtyard_inpainted.png"), bg_inpainted)
    print("Saved:", OUT / "layer0_bg_courtyard_inpainted.png")

    # 4. 3-stage pixel-locked Studio Ghibli blink textures
    eyes = _find_sc02_eyes(bgr)
    print("Detected Scene 2 eye centers:", eyes)
    half_bgr = bgr.copy()
    closed_bgr = bgr.copy()
    for cx, cy, rx, ry in eyes:
        half_bgr = _paint_eyelid(half_bgr, cx, cy, rx, ry, mode="half")
        closed_bgr = _paint_eyelid(closed_bgr, cx, cy, rx, ry, mode="closed")

    _save_rgba(OUT / "layer1_thakur_standing_halfblink.png", half_bgr, thakur_alpha)
    _save_rgba(OUT / "layer1_thakur_standing_closed.png", closed_bgr, thakur_alpha)

    # 5. Visual QC sheets
    thumb_w, thumb_h = 640, 360
    checker = np.full_like(bgr, (38, 46, 34))
    a_f = thakur_alpha[:, :, None].astype(np.float32) / 255.0
    fg_a = np.maximum(fg_l_alpha, fg_r_alpha)[:, :, None].astype(np.float32) / 255.0
    t_bg = cv2.resize(bg_inpainted, (thumb_w, thumb_h))
    t_hero = cv2.resize((bgr * a_f + checker * (1.0 - a_f)).astype(np.uint8), (thumb_w, thumb_h))
    t_fg = cv2.resize((bgr * fg_a + checker * (1.0 - fg_a)).astype(np.uint8), (thumb_w, thumb_h))
    t_master = cv2.resize(bgr, (thumb_w, thumb_h))
    qc = np.vstack([np.hstack([t_master, t_bg]), np.hstack([t_hero, t_fg])])
    cv2.imwrite(str(OUT / "layers_qc_preview.png"), qc)

    # Face blink 3-panel QC strip
    y0, y1, x0, x1 = 150, 330, 880, 1080
    strip = np.hstack([bgr[y0:y1, x0:x1], half_bgr[y0:y1, x0:x1], closed_bgr[y0:y1, x0:x1]])
    cv2.imwrite(str(OUT / "blink_frames_qc.png"), strip)
    print("Saved QC sheets:", OUT / "layers_qc_preview.png", OUT / "blink_frames_qc.png")


if __name__ == "__main__":
    main()
