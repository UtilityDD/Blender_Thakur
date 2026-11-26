# 🌸 Param Bismoy Balak Thakur — 3D Ghibli NPR Anime Production

Welcome to the **Broadcast-Grade 3D Hybrid Animation Workspace** for *Param Bismoy Balak Thakur (পরম বিস্ময় বালক ঠাকুর)*.

This workspace houses the **3D Stylized NPR (Non-Photorealistic Rendering) character rig and animation pipeline** designed for Blender 5.3 and optimized for your machine (Intel Core i5-12400, 16 GB RAM).

---

## 📖 Key Documentation

* 👉 **[WORK_PIPELINE.md](file:///E:/Codes/AI%20Video/WORK_PIPELINE.md)**: The comprehensive, step-by-step technical master specification covering modeling, rigging, Ghibli watercolor shading, LineArt inking, keyframe animation, and headless batch rendering.

---

## 📁 Directory Structure

| Directory | Purpose |
| :--- | :--- |
| `00_Architecture/` | Technical specifications, character proportion bible, and master palette guides. |
| `01_3D_Models/` | Base character meshes, clothing (*uttoriyo* chadar, dhoti), and courtyard props. |
| `02_Rigs_And_Armatures/` | Master skeletal rig (IK/FK limbs, cloth bone chains, facial morph shape keys). |
| `03_Shaders_And_Materials/` | Studio Ghibli NPR cel-shading graphs, watercolor textures, and LineArt inking profiles. |
| `04_Animation_Actions/` | Modular 3D action sequences (Sit, Stand Up, Turnaround, Walk Cycle, Mudras). |
| `05_Scene_Compositions/` | Complete staged episode shots and multiplane environment camera setups. |
| `06_Render_Outputs/` | Broadcast delivery formats (1080p MP4, transparent WebM, 24 FPS PNG frames, GIFs). |
| `09_Automation_Scripts/` | Headless rendering CLI scripts and automated 8-point QC validators. |

---

## ⚡ Quickstart

To render the master scene in headless mode via Blender 5.3:

```bash
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" \
  -b "05_Scene_Compositions\SC01_Courtyard_Departure\THAKUR_SCENE_DEPARTURE_V001.blend" \
  -P "09_Automation_Scripts\render_animation_headless.py" \
  -s 1 -e 288 -a
```
Render time: **~2.5 minutes total** for 288 frames (12.0s @ 24 FPS Full HD).
