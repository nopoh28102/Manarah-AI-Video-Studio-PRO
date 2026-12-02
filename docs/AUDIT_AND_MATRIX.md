# Manarah AI Video Studio PRO — Initial Repository Audit & Requirements Matrix

**Baseline Commit:** `e4c0a74` (`1.0.0-alpha.23`)  
**Backup Reference Branch:** `backup/alpha-23-baseline`  
**Audit Date:** 2026-12-02  
**Target OS:** Windows 10/11 x64  

## 1. Host Environment & Hardware Audit (Actual Machine)
- **OS:** Microsoft Windows 11 IoT Enterprise LTSC (10.0.26100)
- **CPU:** Intel Core i5-7200U @ 2.50 GHz (2 cores / 4 logical processors)
- **RAM:** 7.6 GB
- **Free Disk (C:):** 31.1 GB
- **GPU:** Intel HD Graphics 620 (1 GB VRAM, Intel Quick Sync `h264_qsv` verified working via actual FFmpeg frame encode; no NVIDIA CUDA GPU present)
- **Installed Runtimes Verified:**
  - `node` v24.14.0 / `npm`
  - `python` 3.14.7 (+ `py` launcher: 3.11.15, 3.13, 3.14, 3.15; **note: Python 3.12 not installed**)
  - `ffmpeg` 8.0.1-full_build (includes `libx264`, `libx265`, `libass`, `libvidstab`, `libvmaf`, `h264_qsv`, `h264_nvenc`, `h264_amf`, `whisper`)
  - `git` 2.56.0
  - `codex` (`codex-cli 0.172.0`, authenticated)
  - `claude` (`2.1.334 Claude Code`, authenticated)
  - `winget`
- **Not Installed Locally:** `gemini`, `ollama`, `blender`, `hyperframes`, `elevenlabs`, `nvidia-smi`, `ComfyUI`, `Hunyuan3D`, `MuseTalk`, `Real-ESRGAN`, `RIFE`, `DeepFilterNet`, `SAM2`.

## 2. Critical Bugs Discovered in Alpha.23 Baseline
1. **FFmpeg 8.0.1 Audio Filter Deadlock (`backend/engine.py:120-121`):** Combining `afftdn=nf=-25` with `apad` on audio-bearing clips deadlocks `libavfilter` permanently at frame 0 on FFmpeg 8.0.1. **Fixed:** use `aresample=48000:async=1:first_pts=0` for audio-bearing clips and reserve `apad` for synthetic silent `anullsrc` tracks.
2. **Rigid Python 3.12 Invocation (`src/main.ts:25`, `build/setup-engines.ps1:14`, `backend/manarah_stt.py:27`):** Hardcoded `py -3.12` fails on systems with Python 3.11/3.13/3.14 installed. **Fix planned:** dynamic compatible Python 3.10+ discovery with `py` fallback to `python`.
3. **Monolithic Renderer (`src/renderer.tsx`, 51 KB minified-style single component):** Unmaintainable UI structure, lacks real multi-split docking (Dockview), custom title bar, keyboard shortcuts, NLE timeline tools, waveforms, clip thumbnails, keyframe curves, safe zones, and 11 dedicated workspaces.
4. **Installer Filename Mismatch (`package.json:48`):** Outputs `ManarahStudio-Electron-Setup-${version}.exe` instead of required `Manarah-AI-Video-Studio-PRO-Setup-x64.exe`.
5. **Shallow Motion Graphics & Timeline Model:** Timeline only supports flat `clips[]` + `layers[]` (`overlay` | `audio`); no Universal Timeline Bridge v2, no OpenTimelineIO (`.otio`), no keyframe Bezier curves, no speed/reverse/freeze, no transitions, no color/LUT/mask controls, no editable HyperFrames project studio or original motion template library.

## 3. Requirements & Acceptance Matrix

| # | Capability / Layer | Alpha.23 Status | PRO Target Implementation | Acceptance Verification |
|---|---|---|---|---|
| 1 | Universal Timeline Bridge v2 + OTIO | Partial (v1 flat clips/layers) | Schema v2 (video/audio/text/subtitle/motion/image/character/adjustment/effects/nested), transforms, Bezier keyframes, speed/reverse/freeze, transitions, masks, color/LUT, audio DSP, `.otio` import/export | Unit + real FFmpeg multi-track render + OTIO roundtrip tests |
| 2 | Professional Electron UI + Dockview + 11 Workspaces | Basic 3-pane custom split | Modular React/TS, frameless Custom Title Bar, Dockview (MIT) docking/splits/tabs/floating/layouts, 11 Workspace Modes, RTL/LTR toggle, shortcuts, context menus | Electron UI smoke + layout verification + Playwright/renderer tests |
| 3 | Pro Preview Monitor | Basic `<video>` + linear overlay | Frame stepping, J/K/L, zoom/fit/fill, Safe Zones, Aspect Guides, Before/After wipe, live text/subtitle/color/transform preview, sandboxed live Motion preview, dropped-frame telemetry | Renderer + live monitor tests |
| 4 | Non-Destructive NLE Video Editor | Trim, split, reorder | Multi-track timeline, zoom, snap, Razor, Ripple/Roll/Slip/Slide, Speed/Reverse/Freeze, Transitions, Compound Clips, Clip Thumbnails, Real Audio Waveforms, Track Mute/Solo/Lock/Hide, Keyframe + Bezier Graph Editor, Proxy Mode | Timeline unit tests + real FFmpeg waveform/thumbnail/proxy/render tests |
| 5 | HyperFrames Primary Motion Engine | External folder CLI call only | Managed project scaffolding, HTML/CSS/JS editor, sandboxed iframe live preview, Properties Editor, AI scene generator (Codex/Claude), built-in offscreen Chromium+FFmpeg renderer + HyperFrames CLI adapter, editable timeline roundtrip | Real MP4 render + timeline roundtrip + sandbox security tests |
| 6 | Remotion Engine | Managed setup script + CLI call | Composition browser, dynamic Props editor, Arabic RTL starter templates, license notice (Remotion Company License) | Managed workspace + composition/props unit & render tests |
| 7 | Original Motion Graphics Library | 1 basic ASS text card | 16+ original Arabic RTL & English animated templates (Educational, Speech Therapy, ABA, Scientific/Medical, Statistics, Infographics, Commercial, Social Ads, Logo Reveal, Intro/Outro, Titles, Lower Thirds, Kinetic Typography, Backgrounds, Character Explainers) | Real MP4 render verification across templates |
| 8 | AI Production Orchestrator | Direct CLI/Ollama calls | Typed Provider Abstraction Layer (Codex, Claude, Gemini, Ollama, ElevenLabs, MCP), real auth/capability detection, quota/cost/privacy guard, retry/timeout/cancel, no silent paid fallback | Provider unit tests + live Codex & Claude CLI verification |
| 9 | 12-Role Multi-Agent Studio + One-Prompt Video | 8-role text plan only | 12 specialized agents (Creative Director, Scriptwriter, Storyboard, Cinematographer, Senior Editor, Motion Designer, Character Agent, VFX, Audio Engineer, Colorist, Arabic Language Agent, Quality Director), Shared State in SQLite, stage approvals, One-Prompt end-to-end production with per-scene regeneration | End-to-end One-Prompt real MP4 test + agent contract tests |
| 10 | Semantic Video Intelligence & Reference Style | Scene detect + silence | Multi-level analysis (scene/silence/speech/motion/brightness/framing), Speech Therapy & Special Education Safety Guard, Reference Style Engine with color palette/rhythm/audio dynamics saved Style Profiles | Real video analysis & Style Profile persistence tests |
| 11 | Character Studio PRO | 2-image RMS puppet + adapters | Full Character Library PRO (multi-expression, proportions, colors, voice, version history), layered animated 2D puppet (blink/bob/multi-mouth), Hunyuan3D/Blender/MuseTalk/ComfyUI hardware-aware model recommender | Real animated character MP4 + profile/GLB validation tests |
| 12 | Professional Audio Studio | Fixed -16 LUFS normalize | Platform LUFS/True Peak presets + custom targets, 3-band EQ, de-esser, compressor, limiter, noise/echo reduction, sidechain ducking, fades, waveform visualization, ElevenLabs + DeepFilterNet/Demucs adapters | Real audio DSP + configurable LUFS verification tests |
| 13 | VFX & Color Grading Engine | 6 static clip filters | Non-destructive Color Grading (brightness/contrast/saturation/gamma/temp/tint/vignette), `.cube` LUTs (`lut3d`), Chroma Key, Video Masks, `vidstab` stabilization, Real-ESRGAN/RIFE/SAM2/RVM/Gyroflow/OCIO adapters | Real FFmpeg grading/chromakey/stabilize/mask render tests |
| 14 | Self-Improving Quality Engine | 1 loudness repair + mock review | Full Generate→Render→Analyze→Critique→Repair→Re-render→Compare→Approve loop, black/freeze/decode/LUFS/subtitle overlap checks, real VMAF reference comparison (`libvmaf`), bounded budget, rollback, human approval | Real media QC + VMAF + rollback tests |
| 15 | Shorts & Reels Studio + Manarah Brand Kit | Basic SRT clip cut | Semantic highlight & hook extraction, Arabic animated captions, 9:16/1:1/4:5 presets, reframing + smart zoom, batch export, customizable Manarah Brand Kit (logo/watermark/fonts/colors/intro/outro) | Real portrait/square export with animated captions & brand kit tests |
| 16 | GPU Engine & Smart Engine Manager | Basic `which` check + WinGet | Full Hardware Profiler (CPU/RAM/GPU/VRAM/Disk/NVENC/QSV/AMF/CUDA/Vulkan), Hardware-aware Model Recommender, categorized Engine Manager (Core/AI&Motion/Audio/VideoGen/Character/VFX), custom path override, non-PATH discovery, disk size preview | Real hardware & QSV encode test + engine discovery tests |
| 17 | Security, Recovery & Windows NSIS Installer | Good Electron sandbox + alpha setup | Strict sandbox/CSP/IPC/path-auth + AI-code sandboxed iframe isolation, crash recovery, portable project packages, asset relinking, `Manarah-AI-Video-Studio-PRO-Setup-x64.exe` + SHA-256 checksums | Security tests + crash recovery test + packaged Electron media smoke + NSIS build verification |
