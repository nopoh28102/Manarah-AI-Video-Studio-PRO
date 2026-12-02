# Release Notes — Manarah AI Video Studio PRO v2.1.0 (Viral Reels & After-Effects GSAP Engine)

**Release Date:** 2026-12-03  
**Platform:** Windows 10/11 x64 (`Manarah-AI-Video-Studio-PRO-Setup-x64.exe`)  
**Code Signing Status:** **Unsigned build** (SHA-256 checksum provided alongside the installer).

## What's New in v2.1.0 — Modern After-Effects-Grade Reels Upgrade
1. **Electron Offscreen Chromium GSAP + Canvas2D Motion Renderer (`src/motion-renderer.ts`)**:
   - Deterministic, sandboxed frame-by-frame Chromium renderer piping raw BGRA frames directly into FFmpeg.
   - Renders real **GSAP 3.15.1** kinetic timelines, **Lottie-web 5.13.0**, **Canvas2D animated bokeh/particles & dual cinema light-leaks**, **3D glassmorphic cards**, and **animated SVG progress rings & counters** with 100% WYSIWYG parity — 100% offline with ZERO external browser downloads.
2. **Bundled Official OFL Arabic Pro Fonts (`assets/fonts/`)**:
   - Ships with **Cairo (Variable)**, **Tajawal Bold & ExtraBold**, **IBM Plex Sans Arabic Bold**, and **Readex Pro** bundled offline for both Chromium `@font-face` and FFmpeg `libass` (`fontsdir=`).
3. **12-Asset Studio Sound Effects Library + Auto Sound Design Engine (`backend/sfx_engine.py`, `assets/sfx/`)**:
   - Bundled 48kHz stereo WAV SFX: `whoosh_fast`, `whoosh_deep`, `pop_bubble`, `pop_soft`, `riser_cinematic`, `impact_boom`, `glitch_digital`, `shutter_flash`, `ding_highlight`, `typing_click`, plus two loopable modern music beds (`ambient_reels_beat` 120 BPM & `ambient_edu_pad`).
   - Automatic event-synced sound design placing Whooshes on transitions, Pops on word/card appearances, and Sub-Bass Impact Hits on opening hooks, mastered to `-14 LUFS`.
4. **8 Viral Reels Transitions & Cinema FX (`backend/reels_engine.py`)**:
   - `zoom_punch`, `whip_pan_left`, `whip_pan_right`, `rgb_glitch` (real `rgbashift` chromatic aberration), `flash_burn`, `camera_shake`, `smooth_wipe`, `circle_reveal`, plus subtle animated film grain.
5. **Word-by-Word Arabic Reels Captions (Hormozi / CapCut Pro Style)**:
   - 4 modern caption presets (`hormozi-gold`, `manarah-teal`, `neon-cyber`, `minimal-edu`) with active-word color highlight & bounce pop using bundled Cairo/Tajawal/IBM Plex Arabic fonts.
6. **6 After-Effects-Grade Viral Reels Motion Templates**:
   - `reels-hook-punch`, `reels-big-stat`, `reels-3-secrets`, `reels-split-compare`, `reels-kinetic-arabic`, `reels-speech-pro`.
7. **Full Integration in Shorts & Reels Studio, Audio Studio & Motion Studio UI**.
