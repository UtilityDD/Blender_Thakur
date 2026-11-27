"""Separate 'Divine Glow in a Village Garden.png' (1678x937) into clean, feathered
2.5D multiplane RGBA layers + an inpainted background + a clean 2D face crop
for both Option 1 (2.5D Multiplane + GPv3) and Option 2 (Hybrid 3D Projected Face).

Outputs (05_Scene_Compositions/SC01_25D_Multiplane/Layers/):
  - layer0_bg_garden_inpainted.png   (Full village garden with Thakur inpainted behind)
  - layer1_thakur_hero.png           (Feathered RGBA cutout of seated Balak Thakur)
  - layer2_fg_bamboo_L.png           (Left foreground bamboo pillar RGBA cutout)
  - layer2_fg_bamboo_R.png           (Right foreground bamboo pillar RGBA cutout)
  - face_calm_smiling.png            (Clean cropped high-res calm face for Option 2 UV)
  - layers_qc_preview.png            (Quick visual check of all masks)
"""

from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "Divine Glow in a Village Garden.png"
OUT = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers"


def _extract_thakur_mask(bgr):
    """Use GrabCut guided by tight anatomical seeds for seated Balak Thakur."""
    h, w = bgr.shape[:2]
    mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)

    # Definite background outside character bounding region
    mask[:, : int(w * 0.22)] = cv2.GC_BGD
    mask[:, int(w * 0.77) :] = cv2.GC_BGD
    mask[: int(h * 0.06), :] = cv2.GC_BGD
    mask[int(h * 0.985) :, :] = cv2.GC_BGD
    # Background corners above shoulders
    mask[: int(h * 0.36), : int(w * 0.39)] = cv2.GC_BGD
    mask[: int(h * 0.36), int(w * 0.60) :] = cv2.GC_BGD

    # Definite foreground seeds inside head (centered at 0.495 to include both ears & full hair), torso, knees, foot
    cv2.ellipse(mask, (int(w * 0.495), int(h * 0.24)), (int(w * 0.064), int(h * 0.125)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.ellipse(mask, (int(w * 0.490), int(h * 0.56)), (int(w * 0.095), int(h * 0.17)), 0, 0, 360, cv2.GC_FGD, -1)
    cv2.ellipse(mask, (int(w * 0.490), int(h * 0.84)), (int(w * 0.145), int(h * 0.075)), 0, 0, 360, cv2.GC_FGD, -1)

    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bgd_model, fgd_model, 6, cv2.GC_INIT_WITH_MASK)

    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    # Keep only the largest connected component (Balak Thakur)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if num > 1:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = np.where(labels == largest, 255, 0).astype(np.uint8)

    # Close tiny interior holes and apply soft 2px Studio Ghibli anti-aliased edge feather
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    alpha = cv2.GaussianBlur(fg, (5, 5), 1.2)
    return alpha


def _extract_bamboo_mask(bgr, x0_frac, x1_frac, y1_frac):
    """Clean vertical cutout for a foreground bamboo pillar."""
    h, w = bgr.shape[:2]
    mask = np.full((h, w), cv2.GC_BGD, dtype=np.uint8)
    x0, x1 = int(w * x0_frac), int(w * x1_frac)
    y1 = int(h * y1_frac)
    cx = (x0 + x1) // 2
    half = max(6, int((x1 - x0) * 0.28))

    mask[:y1, x0:x1] = cv2.GC_PR_BGD
    mask[: int(y1 * 0.96), cx - half : cx + half] = cv2.GC_FGD

    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_MASK)

    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    alpha = cv2.GaussianBlur(fg, (5, 5), 1.0)
    return alpha


def _save_rgba(path, bgr, alpha):
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    cv2.imwrite(str(path), rgba)
    print("saved:", path)


def main():
    if not REF.exists():
        raise FileNotFoundError(REF)
    OUT.mkdir(parents=True, exist_ok=True)

    bgr = cv2.imread(str(REF), cv2.IMREAD_COLOR)
    h, w = bgr.shape[:2]
    print("Loaded reference:", w, "x", h)

    # 1. Balak Thakur hero cutout
    thakur_alpha = _extract_thakur_mask(bgr)
    _save_rgba(OUT / "layer1_thakur_hero.png", bgr, thakur_alpha)

    # 2. Foreground bamboo pillars (left pillar ~ x=8%..14.5%, right pillar ~ x=87%..94%)
    bam_l_alpha = _extract_bamboo_mask(bgr, 0.070, 0.155, 0.79)
    bam_r_alpha = _extract_bamboo_mask(bgr, 0.865, 0.945, 0.81)
    _save_rgba(OUT / "layer2_fg_bamboo_L.png", bgr, bam_l_alpha)
    _save_rgba(OUT / "layer2_fg_bamboo_R.png", bgr, bam_r_alpha)

    # 3. Inpainted background (fill softly behind Thakur & bamboo edges so parallax never shows seams)
    inpaint_mask = np.where(thakur_alpha > 20, 255, 0).astype(np.uint8)
    dil_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    inpaint_mask = cv2.dilate(inpaint_mask, dil_k, iterations=1)
    bg_inpainted = cv2.inpaint(bgr, inpaint_mask, 12, cv2.INPAINT_TELEA)
    cv2.imwrite(str(OUT / "layer0_bg_garden_inpainted.png"), bg_inpainted)
    print("saved:", OUT / "layer0_bg_garden_inpainted.png")

    # 4. Clean high-res face crop for Option 2 Hybrid 3D UV projection
    # Centered tightly on calm face (nose bridge at ~49.5%, excluding outer glow & ear edge)
    fx0, fx1 = int(w * 0.440), int(w * 0.548)
    fy0, fy1 = int(h * 0.142), int(h * 0.392)
    face_crop = bgr[fy0:fy1, fx0:fx1]
    cv2.imwrite(str(OUT / "face_calm_smiling.png"), face_crop)
    print("saved:", OUT / "face_calm_smiling.png", face_crop.shape)

    # 5. Quick 2x2 QC sheet to visually verify layer separation
    thumb_w, thumb_h = 640, 360
    t_bg = cv2.resize(bg_inpainted, (thumb_w, thumb_h))
    checker = np.full_like(bgr, (40, 48, 36))
    a_f = (thakur_alpha[:, :, None].astype(np.float32) / 255.0)
    t_hero = cv2.resize((bgr * a_f + checker * (1.0 - a_f)).astype(np.uint8), (thumb_w, thumb_h))
    b_a = np.maximum(bam_l_alpha, bam_r_alpha)[:, :, None].astype(np.float32) / 255.0
    t_bam = cv2.resize((bgr * b_a + checker * (1.0 - b_a)).astype(np.uint8), (thumb_w, thumb_h))
    t_face = cv2.resize(face_crop, (thumb_w, thumb_h))
    qc = np.vstack([np.hstack([t_bg, t_hero]), np.hstack([t_bam, t_face])])
    cv2.imwrite(str(OUT / "layers_qc_preview.png"), qc)
    print("saved QC sheet:", OUT / "layers_qc_preview.png")


if __name__ == "__main__":
    main()
