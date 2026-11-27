"""Bake a 1024x1024 seamless 3D head texture ('head_baked_seamless.png') directly
from IMAGE_B_MASTER_REF.jpg so the 3D face matches IMAGE B's exact eyes, eyebrows,
nose, gentle smile, and luminous ivory-peach skin tone with zero washout!
"""

from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "05_Scene_Compositions" / "SC01_Refinement" / "IMAGE_B_MASTER_REF.jpg"
OUT = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "head_baked_seamless.png"


def main():
    bgr = cv2.imread(str(REF), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(REF)
    h, w = bgr.shape[:2]

    # Sample clean smooth forehead skin from IMAGE B (x: 0.42..0.52, y: 0.16..0.19)
    sample_patch = bgr[int(h * 0.155) : int(h * 0.188), int(w * 0.41) : int(w * 0.51)]
    skin_bgr = np.median(sample_patch.reshape(-1, 3), axis=0).astype(np.float32)
    print("IMAGE B sampled exact sRGB BGR skin:", skin_bgr.round(1))

    # Tight inner face crop capturing 100% of both full eyebrows, large dark brown eyes,
    # subtle nose, and serene gentle smile, strictly inside cheek outline
    x0, x1 = int(w * 0.342), int(w * 0.570)
    y0, y1 = int(h * 0.180), int(h * 0.358)
    face_crop = bgr[y0:y1, x0:x1]

    size = 1024
    canvas = np.zeros((size, size, 3), dtype=np.uint8)
    canvas[:, :] = np.clip(skin_bgr, 0, 255).astype(np.uint8)

    fw, fh = 720, 620
    face_u8 = cv2.resize(face_crop, (fw, fh), interpolation=cv2.INTER_CUBIC)

    # Smooth generous binary mask covering both full brows, both eyes, nose & gentle smile
    mask = np.zeros((fh, fw), dtype=np.uint8)
    cv2.ellipse(mask, (int(fw * 0.25), int(fh * 0.31)), (int(fw * 0.22), int(fh * 0.22)), 0, 0, 360, 255, -1)
    cv2.ellipse(mask, (int(fw * 0.75), int(fh * 0.31)), (int(fw * 0.22), int(fh * 0.22)), 0, 0, 360, 255, -1)
    cv2.ellipse(mask, (int(fw * 0.50), int(fh * 0.54)), (int(fw * 0.16), int(fh * 0.22)), 0, 0, 360, 255, -1)
    cv2.ellipse(mask, (int(fw * 0.50), int(fh * 0.79)), (int(fw * 0.24), int(fh * 0.14)), 0, 0, 360, 255, -1)

    result = cv2.seamlessClone(face_u8, canvas, mask, (size // 2, size // 2 + 12), cv2.NORMAL_CLONE)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT), result)
    print("Saved IMAGE B seamless head texture:", OUT)


if __name__ == "__main__":
    main()
