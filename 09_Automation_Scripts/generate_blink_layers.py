"""Generate pixel-exact Studio Ghibli 3-stage natural blink RGBA layers from
layer1_thakur_hero.png (1678x937):
  - layer1_thakur_hero_halfblink.png  (upper eyelid halfway down over iris)
  - layer1_thakur_hero_closed.png     (serene, calm closed eyes with gentle warm-sepia lash arc)
  - blink_frames_qc.png               (zoomed 3-panel visual QC: Open | Half | Closed)

Strictly preserves both eyebrows, nose, mouth, hair, and full alpha channel untouched!
"""

from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers"
SRC = LAYERS / "layer1_thakur_hero.png"
HALF_OUT = LAYERS / "layer1_thakur_hero_halfblink.png"
CLOSED_OUT = LAYERS / "layer1_thakur_hero_closed.png"
QC_OUT = LAYERS / "blink_frames_qc.png"


def _find_eye_centers(bgr):
    """Detect exact pupil/iris centers strictly below the eyebrows (y = 228..258)."""
    eyes = []
    for x0, x1 in ((768, 826), (866, 926)):
        y0, y1 = 228, 258
        roi = cv2.cvtColor(bgr[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        ys, xs = np.where(roi < 90)
        cx = x0 + int(np.mean(xs))
        cy = y0 + int(np.mean(ys))
        rx = max(21, int((xs.max() - xs.min()) * 0.58) + 4)
        ry = max(12, int((ys.max() - ys.min()) * 0.56) + 3)
        eyes.append((cx, cy, rx, ry))
    return eyes


def _paint_eyelid(bgr, cx, cy, rx, ry, mode="closed"):
    """Paint a smooth, matched-skin Ghibli eyelid + warm-sepia tapered lash arc."""
    out = bgr.copy().astype(np.float32)

    # Sample clean cheek skin just below each eye (avoids touching dark eyebrow pixels above!)
    lower_skin = np.median(bgr[cy + ry + 3 : cy + ry + 8, cx - rx // 2 : cx + rx // 2].reshape(-1, 3), axis=0)
    upper_skin = lower_skin * np.array([0.92, 0.95, 0.97], dtype=np.float32)

    # Build smooth eyelid coverage mask
    pad_x, pad_y = rx + 8, ry + 7
    y0, y1 = cy - pad_y, cy + pad_y
    x0, x1 = cx - pad_x, cx + pad_x
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)

    nx = (xx - cx) / float(rx + 2)
    ny = (yy - cy) / float(ry + 1)

    if mode == "half":
        # Upper eyelid descends to mid-eye (ny <= 0.15) with soft curved bottom lid edge
        lid_curve = 0.05 + 0.25 * (nx * nx)
        inside_x = np.clip((1.05 - np.abs(nx)) / 0.25, 0.0, 1.0)
        inside_top = np.clip((ny + 1.15) / 0.35, 0.0, 1.0)
        inside_bot = np.clip((lid_curve - ny) / 0.22, 0.0, 1.0)
        mask = inside_x * inside_top * inside_bot
    else:
        # Full closed eyelid covering entire eye opening softly
        r = np.sqrt((nx / 1.04) ** 2 + (ny / 1.08) ** 2)
        mask = np.clip((1.0 - r) / 0.28, 0.0, 1.0)

    mask = mask * mask * (3.0 - 2.0 * mask)
    mask = cv2.GaussianBlur(mask, (5, 5), 1.0)

    # Vertical skin gradient matching natural upper-to-lower eyelid shading
    vt = np.clip((yy - (cy - ry)) / float(max(1, 2 * ry)), 0.0, 1.0)[:, :, None]
    lid_color = upper_skin[None, None, :] * (1.0 - vt) + lower_skin[None, None, :] * vt
    # Subtle warm eyelid crease shading near upper-mid lid
    lid_color = lid_color * (1.0 - 0.04 * np.sin(vt * np.pi))

    roi = out[y0:y1, x0:x1]
    m3 = mask[:, :, None]
    out[y0:y1, x0:x1] = lid_color * m3 + roi * (1.0 - m3)
    res = np.clip(out, 0, 255).astype(np.uint8)

    # Draw crisp, hand-inked warm-sepia Studio Ghibli lash curve + subtle crease
    lash_bgr = (28, 42, 68)    # Warm dark sepia ink matching reference eyelashes
    crease_bgr = (78, 122, 168)

    pts = []
    n_pts = 24
    for i in range(n_pts):
        u = (i / float(n_pts - 1)) * 2.0 - 1.0  # -1..+1
        px = int(round(cx + u * (rx + 1)))
        if mode == "half":
            # Gently arched upper lash halfway down over iris
            py = int(round(cy + 1 - (1.0 - u * u) * (ry * 0.22)))
        else:
            # Serene, calm closed eyelash arc (gentle downward U-curve with soft outer lift)
            py = int(round(cy + ry * 0.28 - (u * u) * (ry * 0.26)))
        pts.append((px, py))

    # Tapered brush stroke (thicker in middle, fine at inner/outer corners)
    for i in range(len(pts) - 1):
        u = abs((i / float(len(pts) - 1)) * 2.0 - 1.0)
        thick = 3 if u < 0.55 else 2 if u < 0.82 else 1
        cv2.line(res, pts[i], pts[i + 1], lash_bgr, thick, lineType=cv2.LINE_AA)

    # Delicate upper eyelid fold crease above the closed lash
    if mode == "closed":
        c_pts = []
        for i in range(14):
            u = (i / 13.0) * 1.4 - 0.7
            c_pts.append((int(round(cx + u * rx)), int(round(cy - ry * 0.35 + (u * u) * 3.0))))
        for i in range(len(c_pts) - 1):
            cv2.line(res, c_pts[i], c_pts[i + 1], crease_bgr, 1, lineType=cv2.LINE_AA)

    return res


def main():
    rgba = cv2.imread(str(SRC), cv2.IMREAD_UNCHANGED)
    if rgba is None or rgba.shape[2] != 4:
        raise RuntimeError("Expected RGBA image at %s" % SRC)

    bgr = rgba[:, :, :3]
    alpha = rgba[:, :, 3]
    eyes = _find_eye_centers(bgr)
    print("Detected exact eye centers:", eyes)

    half_bgr = bgr.copy()
    closed_bgr = bgr.copy()
    for cx, cy, rx, ry in eyes:
        half_bgr = _paint_eyelid(half_bgr, cx, cy, rx, ry, mode="half")
        closed_bgr = _paint_eyelid(closed_bgr, cx, cy, rx, ry, mode="closed")

    for path, img_bgr in ((HALF_OUT, half_bgr), (CLOSED_OUT, closed_bgr)):
        out_rgba = np.dstack([img_bgr, alpha])
        cv2.imwrite(str(path), out_rgba)
        print("Saved:", path)

    # Save zoomed 3-panel face QC strip (Open | Half-Blink | Closed)
    y0, y1, x0, x1 = 150, 360, 710, 980
    strip = np.hstack([bgr[y0:y1, x0:x1], half_bgr[y0:y1, x0:x1], closed_bgr[y0:y1, x0:x1]])
    cv2.imwrite(str(QC_OUT), strip)
    print("Saved 3-stage blink QC strip:", QC_OUT)


if __name__ == "__main__":
    main()
