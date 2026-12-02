# Manarah AI Video Studio PRO — Architecture (v2.0.0)

**Hybrid AI Video Production Engine** built on Electron 44, React 19, TypeScript, Dockview 8.11 (MIT), Python 3.13 headless media workers, SQLite, and FFmpeg 8 (`libx264`, `h264_qsv`/`nvenc`/`amf`, `libass`, `libvidstab`, `libvmaf`).

## Architectural Layers

```
+-------------------------------------------------------------------------+
|                  ELECTRON APPLICATION SHELL (src/main.ts)               |
|  Frameless Custom Title Bar | Sandboxed Preload | Strict CSP            |
|  Native File Authorization | studio-media:// Byte-Range Protocol        |
|  OS-Encrypted Credential Vault (safeStorage) | Crash Autosave           |
+-------------------------------------------------------------------------+
                                   | Typed IPC
+-------------------------------------------------------------------------+
|            PROFESSIONAL NLE UI & DOCKVIEW WORKSPACE (src/)              |
|  11 Workspace Modes: Editing | AI | Motion | Audio | Color | VFX |      |
|                      Character | Captions | Shorts | Render | Engines   |
|  ProMonitor (Frame Step, Safe Zones, Before/After, Sandboxed Motion)    |
|  ProTimeline (Multi-Track, Waveforms, Thumbs, Snap, Bezier Graph)       |
+-------------------------------------------------------------------------+
                                   | JSON-over-stdio Worker Protocol
+-------------------------------------------------------------------------+
|             UNIVERSAL TIMELINE BRIDGE v2 (backend/timeline_bridge.py)   |
|  Schema v2 (Backward-compat v1) | Video/Audio/Text/Sub/Motion/Char/FX   |
|  Cubic-Bezier Keyframes | xfade Transitions | Speed/Reverse/Freeze      |
|  Non-Destructive Color Grade & 3D LUT | Audio DSP & Sidechain Ducking   |
|  OpenTimelineIO (.otio) Lossless Export & Import                        |
+-------------------------------------------------------------------------+
|  MOTION STUDIO (motion_studio.py)   |  AI ORCHESTRATOR (orchestrator.py)|
|  - HyperFrames Project Studio       |  - Provider Abstraction Layer     |
|  - 17 Original Arabic/EN Templates  |    (Codex/Claude/Gemini/Ollama)   |
|  - Sandboxed Live Preview & AI Gen  |  - 12-Role Multi-Agent Studio     |
|  - Remotion Browser + Dynamic Props |  - One-Prompt Full Video Pipeline |
+-------------------------------------------------------------------------+
|  INTELLIGENCE & BRAND (intelligence_pro.py) | PRO ENGINES (pro_engines) |
|  - Semantic Video Analysis + Therapy Guard  | - Hardware Profiler & Recs|
|  - Reference Style Engine (SQLite Profiles) | - 25-Engine Smart Manager |
|  - Manarah Brand Kit (Customizable)         | - Self-Improving QC + VMAF|
|  - Shorts v2 (Animated Arabic Captions)     | - VidStab/ChromaKey/Char  |
+-------------------------------------------------------------------------+
```

## Security & Isolation Boundaries
- `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `setWindowOpenHandler -> deny`, `will-navigate` blocked.
- Strict CSP (`connect-src 'none'`, `object-src 'none'`, `base-uri 'none'`).
- AI-generated HyperFrames motion scenes are validated against forbidden API patterns (`require`, `process`, `child_process`, `window.studio`, `fetch`, `file://`, remote scripts) and previewed inside an opaque-origin `<iframe sandbox="allow-scripts">` (NO `allow-same-origin`).
- Every media file path passed over IPC must be authorized via Electron native dialogs or reside inside Manarah's managed `motion-projects`/`proxies` directories.
- Local-Only Privacy Mode blocks all cloud AI CLIs when editing sensitive therapy/child recordings.
- No automatic fallback to paid cloud APIs; ElevenLabs requires explicit user confirmation.

## Data Persistence (SQLite + Local Files)
- Projects + 30-snapshot version history (`projects`, `project_versions`).
- 12-Agent Studio sessions & decision logs (`agent_sessions`).
- Saved Reference Style Profiles (`style_profiles`).
- Customizable Brand Kits (`brand_kits`).
- Character Library PRO versioned profiles (`characters_pro`).
- Custom engine path overrides (`engine_paths`).
- Debounced crash-recovery snapshot (`recovery.json`) and persistent job history (`jobs.json`).
