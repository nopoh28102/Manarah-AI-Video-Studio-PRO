# Release Notes — Manarah AI Video Studio PRO v2.0.0

**Release Date:** 2026-12-02  
**Platform:** Windows 10/11 x64 (`Manarah-AI-Video-Studio-PRO-Setup-x64.exe`)  
**Code Signing Status:** **Unsigned build** (no commercial Authenticode certificate provided in this build environment; SHA-256 checksum provided alongside the installer).

## Highlights
1. **Universal Timeline Bridge v2 & OpenTimelineIO (`.otio`)**:
   - Upgraded project schema to v2 with lossless backward compatibility for v1 projects.
   - Added typed multi-track architecture (Video, Motion/Overlay, Character, Text, Subtitles, Adjustment/FX, Audio), cubic-bezier keyframe interpolation, `xfade` transitions, per-clip speed/reverse/freeze-frame/crop/fades, non-destructive color grading & `.cube` 3D LUTs, sidechain audio ducking, real PCM waveforms, clip thumbnail strips, proxy editing, and lossless `.otio` export/import.
2. **Professional Dockable NLE Workspace (Dockview MIT)**:
   - Replaced the monolithic alpha renderer with modular React 19 + TypeScript components and **Dockview 8.11** docking (tab drag/drop, horizontal/vertical splits, focus mode, persisted & resettable layouts).
   - Added custom frameless Electron title bar, **11 dedicated Workspace Modes**, Arabic RTL / English LTR switch, NLE keyboard shortcuts, Pro Preview Monitor (frame-by-frame stepping, Safe Zones, Aspect Ratio Guides, interactive Before/After wipe, dropped-frame telemetry, sandboxed HyperFrames live preview), and Pro Multi-Track Timeline with Bezier Graph Editor.
3. **HyperFrames Motion Studio, Remotion Browser & 17 Original Templates**:
   - Built managed versioned HyperFrames projects with live sandboxed preview, properties editor, Codex/Claude AI scene authoring, real MP4 rendering linked back to the timeline for re-editing, and **17 original Arabic RTL & English templates** (including Speech Therapy articulation with Tashkeel and ABA visual schedules).
   - Added Remotion composition discovery, dynamic JSON `--props` rendering, and explicit Remotion Company License notice.
4. **AI Production Orchestrator, 12-Role Multi-Agent Studio & One-Prompt Video**:
   - Unified Provider Abstraction Layer for connected **Codex CLI**, **Claude Code**, **Gemini CLI**, local **Ollama**, and zero-cost **Local Offline** mode with Local-Only Privacy Mode and zero silent paid fallbacks.
   - Expanded multi-agent production to **12 specialized roles** (adding Cinematographer, Storyboard, Character Animator, and Arabic Language Agent) with SQLite shared state and end-to-end **One-Prompt Video Production**.
5. **Semantic Intelligence, Speech Therapy Safety Guard, Style Profiles & Brand Kit**:
   - Added multi-level semantic video analysis protecting intentional speech-therapy pauses and repetition (`0.9–4.5s`), persistent Reference Style Profiles, customizable Manarah Brand Kit, and Shorts Studio v2 with animated Arabic ASS captions.
6. **Hardware Profiler, Smart Engine Manager, VFX Pro & Self-Improving Quality Loop**:
   - Real hardware profiler & model recommender; 25-engine Smart Manager across 6 categories; real `libvmaf` reference comparison; configurable platform LUFS/True Peak mastering; two-pass `libvidstab` stabilization; Chroma Key; Character Library PRO.
7. **Critical Windows Fixes**:
   - Fixed FFmpeg 8.0.1 audio filtergraph deadlock (`afftdn` + `apad`).
   - Fixed Windows `worker.exe` UTF-8 stdout encoding for Arabic JSON payloads.
   - Fixed Python version discovery to support Python 3.10–3.14 instead of hardcoding Python 3.12.
   - Fixed Electron smoke test harness stripping inherited `ELECTRON_RUN_AS_NODE`.
