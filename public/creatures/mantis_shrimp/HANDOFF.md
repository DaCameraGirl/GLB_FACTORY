# Project Bubble Punch — Handoff

**Status:** COMPLETE — Owner Creative Review PASSED  
**Branch:** `feat/animated-creature-collection`  
**Final Deliverables Commit:** `2ffce1e`  
**Development Checkpoint Commit:** `d06f630`

## Review Package
- **Review Folder:** `public/creatures/mantis_shrimp/review/`
- **Contact Sheet:** `public/creatures/mantis_shrimp/review/contact_sheet.png`
- **Alpha Compositing Proof:** `public/creatures/mantis_shrimp/review/alpha_composite_verify.png`
- **Portrait Render:** `public/creatures/mantis_shrimp/review/mantis_shrimp_render.png`
- **Animated GLB:** `public/creatures/mantis_shrimp/review/mantis_shrimp_animated.glb`
- **Horizontal Showcase (1920x1080):** `public/creatures/mantis_shrimp/review/showcase_horizontal_1920x1080.mp4`
- **Vertical Showcase (1080x1920):** `public/creatures/mantis_shrimp/review/showcase_vertical_1080x1920.mp4`

## Signature Transitions (`public/creatures/mantis_shrimp/transitions/`)
Each transition is delivered as both a composited underwater `.mp4` (H.264 + AAC) and a transparent-background `_alpha.webm` (VP9 RGBA + Opus), also copied into `public/creatures/mantis_shrimp/review/`:
1. `01_camera_punch.mp4` / `01_camera_punch_alpha.webm`
2. `02_side_punch.mp4` / `02_side_punch_alpha.webm`
3. `03_double_punch.mp4` / `03_double_punch_alpha.webm`
4. `04_bubble_entrance.mp4` / `04_bubble_entrance_alpha.webm`
5. `05_logo_reveal.mp4` / `05_logo_reveal_alpha.webm`

## Source Assets & Scripts
- **Blender Source:** `public/creatures/mantis_shrimp/mantis_shrimp.blend`
- **Textures:** `public/creatures/mantis_shrimp/skin_base.png`, `skin_normal.png`, `skin_roughness.png`
- **Original SFX WAVs:** `public/creatures/mantis_shrimp/transitions/sfx/sfx_01_camera_punch.wav` .. `sfx_05_logo_reveal.wav`
- **Build & Render Scripts:**
  - `tools/creatures/generate_textures.py`
  - `tools/creatures/build_mantis_shrimp.py`
  - `tools/creatures/generate_mantis_sfx.py`
  - `tools/creatures/render_transitions.py`
  - `tools/creatures/render_showcases.py`
  - `tools/creatures/build_review_package.py`
