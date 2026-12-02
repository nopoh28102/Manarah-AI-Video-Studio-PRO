# Security, License Compliance, Performance & Verification Report (v2.0.0)

## 1. Security Architecture & Verification
- **Electron Hardening (`tests/security.test.mjs` — PASS):**
  - `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`.
  - `setWindowOpenHandler` denies all popups; `will-navigate` prevents external navigation.
  - Strict CSP in `src/index.html` (`connect-src 'none'`, `object-src 'none'`, `base-uri 'none'`).
- **AI-Generated Motion Scene Sandbox (`backend/test_motion_studio.py` — PASS):**
  - Static validator blocks `require(`, `process.`, `child_process`, `ipcRenderer`, `window.studio`, `window.parent`, `fetch(`, `XMLHttpRequest`, `WebSocket`, `file://`, and remote `<script src="http...">`.
  - Live motion preview runs in `<iframe sandbox="allow-scripts">` WITHOUT `allow-same-origin` (opaque origin `null`).
- **File Access & Credential Protection:**
  - Every media file path passed via IPC must be authorized via Electron native file/save dialogs or reside inside Manarah's managed `motion-projects`/`proxies` folders.
  - Optional ElevenLabs API key is encrypted with OS `safeStorage` (`DPAPI` on Windows); never stored in Git or logged.
  - Local-Only Privacy Mode blocks cloud CLIs when processing sensitive child/therapy sessions.
  - Official CLI login sessions (`codex`, `claude`, `elevenlabs`) are invoked via official commands without extracting tokens or bypassing subscription limits.

## 2. Third-Party License Compliance Audit
| Component | License | Commercial Distribution Note |
|---|---|---|
| React 19 / React DOM | MIT | Fully compatible |
| Electron 44.7.0 | MIT | Fully compatible |
| Dockview 8.11.0 | MIT | Fully compatible |
| Lucide React 1.86.0 | ISC | Fully compatible |
| OpenTimelineIO Schema (`.otio`) | Apache-2.0 | JSON interchange format implemented natively |
| FFmpeg (External Prerequisite) | GPLv3 / LGPL | Not bundled inside installer; detected/installed separately via WinGet |
| Remotion (Optional Managed Engine) | Remotion Company License | Not bundled inside installer; explicit license notice displayed in UI (free for individuals / <=3 employees; commercial license required for larger orgs) |
| Blender / ComfyUI / RVM / Gyroflow | GPL-3.0 | Optional external user-installed engines invoked as separate processes |
| OpenMontage / WeftCut | External/MCP | Invoked as separate processes / stdio MCP bridge without code copying |

## 3. Performance & Hardware Profiling (Tested Machine)
- **Host:** Windows 11 x64, Intel Core i5-7200U (2C/4T), 7.6 GB RAM, Intel HD Graphics 620 (1 GB VRAM, no NVIDIA CUDA).
- **Verified Hardware Acceleration:** Intel Quick Sync (`h264_qsv`) probed live via actual frame encoding and verified in `render_v2` export test.
- **UI Responsiveness:** All FFmpeg renders, waveforms, thumbnails, and AI calls execute in isolated child processes with live stderr progress streaming and immediate `taskkill /T /F` cancellation — renderer stays responsive.
- **Proxy Mode & Caching:** Bounded 512 MB fingerprinted composite preview cache + managed 360p fast proxy generation.

## 4. Honest Verification Summary — What Was Tested vs. Not Tested Locally

### Verified End-to-End with Real Execution & Real Media
- Full Python regression suite (33 tests across 22 test modules — real FFmpeg multi-track render, transitions, speed, color grade, Arabic RTL text, waveforms, thumbnails, proxies, `.otio` roundtrip, 17 HyperFrames templates, 12-Agent Studio, One-Prompt 4-scene real MP4, Speech Therapy Safety Guard, Reference Style Profile, Brand Kit, Shorts 9:16 animated Arabic captions, real `libvmaf`, real two-pass `libvidstab`, real `chromakey`, configurable LUFS mastering, Character PRO 2D layered render, 1080p Full HD, Intel QSV hardware encode, 4K UHD 3840x2160, 20-clip stress render, SQLite crash recovery & asset relinking).
- Full Node test suite (9 tests: byte-range media streaming, NLE math/Bezier/ripple/roll/slip/snap/timecode, Electron security hardening, worker SQLite protocol, workspace layout).
- Live **OpenAI Codex CLI** (`codex-cli 0.172.0`) and **Anthropic Claude Code** (`2.1.334`) JSON roundtrip using official connected accounts.
- Real Electron 44.7.0 UI startup & Dockview 11-workspace smoke test (`npm run test:ui`).
- Real packaged Windows `worker.exe` UTF-8 Arabic JSON & 25-engine discovery test.
- Real packaged Electron (`Manarah AI Video Studio PRO.exe`) end-to-end media render & `studio-media://` playback smoke test (`npm run test:packaged`).
- Real Windows NSIS installer build (`Manarah-AI-Video-Studio-PRO-Setup-x64.exe`) + `setup-engines.ps1 -CoreOnly -DetectOnly` verification confirming existing tools are preserved and skipped.
- Real Arabic demo MP4 outputs generated in `demos/` (`1920x1080` and `1080x1920`).

### Explicitly NOT Verified End-to-End Locally (Hardware / External Dependencies Absent on This Machine)
The following optional external integrations have complete adapters, validation, and/or contract tests, **but were NOT executed against real remote/GPU models on this i5-7200U / 1 GB Intel HD 620 host**:
1. **NVIDIA NVENC (`h264_nvenc`) & AMD AMF (`h264_amf`)** — no NVIDIA/AMD GPU on host.
2. **ComfyUI Local Generative Video (Wan / LTX-Video / HunyuanVideo)** — requires >=8–12 GB CUDA VRAM & installed ComfyUI server.
3. **Hunyuan3D-2.1 Live Mesh Inference & Blender 4.x Live 3D Render** — Blender and Hunyuan3D API are not installed locally (protocol & GLB binary validation tested via simulated local HTTP).
4. **MuseTalk v1.5 Neural Lip-Sync Inference** — requires CUDA GPU & installed MuseTalk checkout.
5. **ElevenLabs Live Paid Voice Generation** — skipped during automated tests to avoid spending user account credits without explicit consent.
6. **Faster-Whisper Live Arabic ASR Model Inference & Ollama Qwen-VL Vision Inference** — isolated runtime/adapters verified, but Ollama and Whisper weights were not downloaded onto this host.
7. **Real-ESRGAN / RIFE / DeepFilterNet / SAM 2 / Robust Video Matting / Demucs / Gyroflow / External HyperFrames CLI / Remotion Chromium CLI / OpenMontage / WeftCut binaries** — not installed locally.
8. **Clean-Machine Windows Sandbox Install Run** — NSIS installer was built and unpacked app verified on the dev Windows 11 machine, but a fresh blank Windows VM installation pass should be run before public enterprise distribution.
9. **Digital Code Signing (Authenticode)** — installer is currently **unsigned** (no code-signing certificate present).
