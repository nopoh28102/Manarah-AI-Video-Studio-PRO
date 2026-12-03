# Manarah AI Video Studio PRO (v3.1.0)

**استوديو منارة الاحترافي للمونتاج وإنتاج فيديوهات الريلز العصرية والذكاء الاصطناعي والموشن جرافيك (Windows x64)**

Manarah AI Video Studio PRO is a local-first, privacy-respecting desktop NLE, Motion Graphics Studio, Character Animation Studio, and Multi-Agent AI Video Production suite built on Electron, React, TypeScript, Dockview, Python headless workers, SQLite, and FFmpeg.

## Key Capabilities
- **Universal Timeline Bridge v2 + OpenTimelineIO (`.otio`)**: Non-destructive multi-track editing (Video, Motion/Overlay, Character, Text, Subtitles, Adjustment/FX, Audio), cubic-bezier keyframes, `xfade` transitions, speed/reverse/freeze-frame, non-destructive color grading & `.cube` 3D LUTs, real PCM audio waveforms, clip thumbnail strips, proxy mode, and lossless `.otio` interchange.
- **Professional Dockable NLE Workspace (Dockview MIT)**: Custom frameless Electron title bar, drag-and-drop split panels, Focus Mode, layout persistence/reset, Arabic RTL & English LTR switch, 11 specialized workspace modes, and NLE keyboard shortcuts (`Space`, `←`/`→`, `C`/`Ctrl+B`, `Ctrl+Z`/`Y`, `Ctrl+S`, `F`).
- **Pro Preview Monitor**: Live composite playback, frame-by-frame stepping, shuttle speed, Fit/Fill/Zoom, Safe Zones (90%/80%), Aspect Ratio Guides (9:16, 1:1, 4:5), interactive Before/After split comparison wipe, sandboxed live HyperFrames motion preview, and dropped-frame telemetry.
- **Viral Reels & After-Effects GSAP Engine (v2.1.0)**: Sandboxed **Electron Offscreen Chromium GSAP 3.15 + Lottie + Canvas2D Bokeh + SVG** motion renderer (100% WYSIWYG offline), bundled OFL Arabic pro fonts (**Cairo**, **Tajawal**, **IBM Plex Sans Arabic**, **Readex Pro**), **8 Viral Transitions** (`zoom_punch`, `whip_pan_left/right`, `rgb_glitch`, `flash_burn`, `camera_shake`, `smooth_wipe`, `circle_reveal`), **12-asset Studio WAV SFX & Music Beds** with **Auto Sound Design** (`whoosh`, `pop`, `riser`, `impact_boom`, `glitch`, `shutter`, `reels_beat`), and **Word-by-Word Hormozi/CapCut Arabic Captions**.
- **HyperFrames Primary Motion Studio + Remotion + 17 Original Arabic/English Templates**: Built-in editable Arabic RTL templates (including Speech Therapy articulation with Tashkeel, ABA Visual Schedules, Educational Explainers, Animated Statistics, Medical/Scientific Diagrams, Infographics, Lower Thirds, Logo Reveals, Kinetic Typography), AI scene authoring via Codex/Claude, sandboxed live preview, and real MP4 rendering linked back to the timeline.
- **AI Production Orchestrator & 12-Role Multi-Agent Studio**: Uses your official signed-in **Codex CLI**, **Claude Code**, **Antigravity CLI (agy)**, or deterministic **Local Offline** mode (zero silent paid fallbacks). Includes **One-Prompt Video Production** generating editable HyperFrames scenes, Arabic SRT captions, timeline assembly, render, and QC.
- **Semantic Video Intelligence & Therapy Safety Guard**: Multi-level analysis protecting intentional speech-therapy repetition and therapeutic wait pauses (`0.9–4.5s`), plus **Reference Style Engine** (saved SQLite Style Profiles) and customizable **Manarah Brand Kit**.
- **Character Studio PRO, Audio Studio PRO, VFX & Self-Improving Quality Loop**: Layered 2D breathing/talking characters + Hunyuan3D/Blender/MuseTalk/ComfyUI adapters; configurable platform LUFS/True Peak mastering (YouTube -14, Broadcast -16, Therapy -18, Cinema -23) + 3-band EQ, De-Esser, Sidechain Ducking; two-pass `libvidstab` stabilization, Chroma Key, 3D LUTs; and `Render → Analyze → Repair → VMAF Compare → Approve` loop.
- **Hardware Profiler & Categorized Smart Engine Manager**: Real CPU/RAM/GPU/VRAM/Disk & live hardware encoder detection (`h264_qsv`, `h264_nvenc`, `h264_amf`, `libx264`), hardware-aware AI model recommendations, 25-engine inventory across 6 categories, custom paths, and smart non-destructive Windows NSIS installer (`Manarah-AI-Video-Studio-PRO-Setup-x64.exe`).

## Quick Start (Development)
```powershell
npm install
npm run build
npm test
py -3.13 -m unittest discover -s backend -v
npm run test:ui
npm start
```

## Build Windows Installer (`Manarah-AI-Video-Studio-PRO-Setup-x64.exe`)
```powershell
py -3.13 -m PyInstaller --noconfirm --onedir --console --name worker --distpath backend-bin-temp --paths backend --exclude-module faster_whisper backend/worker.py
Move-Item backend-bin-temp/worker backend-bin
Copy-Item backend/stt_runner.py backend-bin/stt_runner.py
$env:CSC_IDENTITY_AUTO_DISCOVERY='false'
npm run dist:win
npm run test:packaged
```

## Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [User Guide (Arabic & English)](docs/USER_GUIDE.md)
- [Developer Guide](docs/DEVELOPER_GUIDE.md)
- [Release Notes v2.0.0](docs/RELEASE_NOTES_v2.0.0.md)
- [Security, Performance & Verification Report](docs/SECURITY_AND_PERFORMANCE_REPORT.md)
- [Audit & Requirements Matrix](docs/AUDIT_AND_MATRIX.md)

- [Studio 3 foundation: conversational editing and temporal index](docs/STUDIO_3_FOUNDATION.md)


## Studio 3.1 production workflow
Unified Executive Director plan, selected scene engines, independent recorded narration or ElevenLabs, explicit preflight, bounded collaborative design/quality calls, adaptive CPU policy and editable timeline. Optional Blender CPU virtual stage supports short stylized 3D shots (not lip sync or photorealistic generation). No Ollama. See [Studio 3.1 scope and limitations](docs/STUDIO_31_EXECUTION.md). A release is prepared only from a passing main-branch installer build; installer is unsigned.

## Local IDE MCP integration (V4)
See [IDE MCP setup and creative workflow](docs/IDE-MCP.md). Use the IDE's signed-in model to author the storyboard; Manarah performs real local rendering. No Ollama or separate LLM API key is required.
