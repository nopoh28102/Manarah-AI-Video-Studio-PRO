# Manarah AI Video Studio PRO — Developer Guide

## Project Structure
- `src/main.ts` — Electron main process, security sandbox, custom `studio-media://` byte-range protocol, worker lifecycle, native path authorization, frameless titlebar IPC.
- `src/preload.ts` — Minimal `contextBridge` typed API (`window.studio`).
- `src/App.tsx` — Root studio coordinator, global shortcuts, autosave, Dockview orchestration.
- `src/components/` — Modular UI components:
  - `TitleBar.tsx` — Frameless custom Electron title bar + 11 workspace mode tabs + RTL/LTR switch.
  - `DockShell.tsx` — Dockview 8.11 (`createDockview` + React 19 Portals) docking, splits, focus mode, persisted JSON layouts.
  - `ProMonitor.tsx` — Live multi-layer preview, frame stepping, safe zones, aspect guides, before/after wipe, sandboxed HyperFrames iframe.
  - `ProTimeline.tsx` — Multi-track timeline, real waveforms, clip thumbnails, snapping, razor/ripple tools, Bezier Graph Editor.
  - `MediaBin.tsx` — Asset bin, proxy generator, waveform/thumbnail loader, OTIO import/export, missing media check.
  - `WorkspacePanels.tsx` — Specialized studios for all 11 workspace modes.
- `src/core/nle.mjs` — Pure ES module for Bezier curves, keyframe interpolation, split, ripple delete, roll/slip edit, snapping, timecode.
- `src/core/i18n.ts` — Arabic RTL & English LTR strings.
- `src/types/studio.ts` — TypeScript definitions for Universal Timeline Bridge Schema v2.
- `backend/` — Headless Python worker & engines:
  - `worker.py` — UTF-8 stdio JSON dispatcher (packaged via PyInstaller into `backend-bin/worker.exe`).
  - `timeline_bridge.py` — Universal Timeline Bridge v2, FFmpeg v2 compositor, waveforms, thumbnails, proxies, OpenTimelineIO `.otio` export/import.
  - `motion_studio.py` — HyperFrames project studio, 17 original Arabic/English motion templates, sandbox validator, Remotion inspector/renderer.
  - `orchestrator.py` — Provider Abstraction Layer (Codex/Claude/Gemini/Ollama/Local), 12-Role Multi-Agent Studio, One-Prompt Video pipeline.
  - `intelligence_pro.py` — Semantic Video Intelligence + Speech Therapy Safety Guard, Reference Style Engine, Manarah Brand Kit, Shorts v2.
  - `pro_engines.py` — Hardware Profiler, 25-Engine Smart Manager, `libvmaf` quality comparison, configurable LUFS mastering, Self-Improving QC loop, VidStab/ChromaKey/LUT VFX, Character Library PRO.
- `build/` — NSIS installer include (`installer.nsh`) and smart prerequisite script (`setup-engines.ps1`).
- `tests/` & `backend/test_*.py` — Node & Python unit, security, real-media, stress, and packaged smoke tests.

## Adding a New Backend Operation
1. Implement a clean, pure-input-validated function in the relevant `backend/*.py` module.
2. Add a dispatch branch in `backend/worker.py`.
3. Add the operation name to the `operations` allowlist in `src/main.ts` (and verify any path fields are listed in `mediaKeys` for native dialog authorization).
4. Add real-media unit tests in `backend/test_*.py` and run `py -3.13 -m unittest discover -s backend -v`.
5. Rebuild `backend-bin/worker.exe` before running `npm run dist:win` and `npm run test:packaged`.
