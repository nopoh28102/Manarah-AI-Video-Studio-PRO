# Electron architecture
- Renderer: React/TypeScript studio, preview, inspector, timeline, production tools and job log.
- Main: sandboxed preload, native file dialog authorization, custom local-media protocol, one active worker, cancellation, explicit provider consent in renderer.
- Worker: headless Python JSON protocol; SQLite project persistence; existing media modules, no Tkinter.
- Render: base sequential edit and independently timed visual/audio overlays via FFmpeg; source preview, not live composite; final MP4 technical QA.
- Integrations: optional third-party installed engines via explicit adapters; OpenMontage launched externally; WeftCut MCP manually invoked. External credentials and model setup are user-managed.
- Installer: Electron Builder NSIS + packaged worker on Windows; separate FFmpeg installation.
- Not complete: full interactive composite timeline/keyframes, semantic speech analysis, built-in dependency/model downloader, fully automated generation from a prompt, native character rig and lip sync, neural VFX, GPU scheduler, OAuth, automatic artistic review and repair. No external engine has been certified end-to-end. Alpha is not the complete original production vision.

Optional adapters added for Real-ESRGAN NCNN, RIFE NCNN and DeepFilterNet, 4K export preset, fixed winget package installs, GPU inventory and official ElevenLabs CLI login/TTS. They require user-installed compatible engines and are not externally verified. SAM2 and character/lip sync are not built in; use manually prepared ComfyUI workflows. No model downloads or remote costs without approval.

Alpha.2 adds rendered full composite proxy preview preserving aspect ratio, two-position linear overlay animation, local style preset library, sequential batch exports, and a safety check for automatic cuts when timed overlays exist. These are not real-time full keyframes or a full job scheduler. External engines remain unverified; FFmpeg separately installed.

Storyboard pipeline: validated editable scene JSON, optional authenticated agent draft, deterministic motion or user-reviewed local ComfyUI template per shot, optional paid narration, final composition and technical QA. Local motion path has a synthetic MP4 test. External calls remain unverified. No native SAM2/character rig or automatic aesthetic repair.

Alpha.4: OS-encrypted optional credential storage, job history with interrupted/cancelled/failed states, and real Electron renderer startup smoke test (pending CI). No persisted raw prompts or media in job history. No automatic resume or parallel job scheduler yet.

Alpha.5: fixes PyInstaller name collision. Character library in SQLite, deterministic 2D audio-reactive expression renderer and local reference-conditioned ComfyUI adapter. Test validates active/quiet rendered pixels. No 3D rig editor, phoneme lip-sync or bundled neural character model; references require user consent on reopen.

Alpha.7: measured audio QC, bounded two-pass loudness correction to -16 LUFS, before/after verification, and hardware encoder runtime probes/explicit final transcode. No artistic self-repair or complete GPU compositing pipeline.

Alpha.8: packaged worker can invoke an optional isolated faster-whisper runtime installed explicitly through settings; models kept local. Packaged worker smoke-test added. No model download performed in CI.

Alpha.9: interactive visual timeline seek/playback, overlay synchronization and linear interpolation in browser preview, split tool, JS timeline unit tests. The rendered proxy remains authoritative for independent audio, caption and effect fidelity. No claim of frame-exact live audio mixing.

Alpha.10: transcript-aware short candidate selection, caption retiming and real portrait export; manual horizontal framing. Heuristic local ranking, no automatic face tracking or social publishing. Source-mode speech runtime dispatch fixed.

Alpha.11: fingerprinted bounded rendered preview cache and end-to-end packaged Electron media smoke test. Does not substitute for real Windows installation, long-project stress testing, or actual provider/hardware tests.

Alpha.13 adds versioned project saves, local recovery and manifest interchange. Tests verify history de-duplication, roundtrip and no overwrite. Recovery is not a guarantee against disk failure; source files remain separate.

Alpha.14: bounded local media stream using file byte ranges, content types and authorization registry. Node tests cover partial content, invalid range, HEAD and unsupported file type. No network media access.

Alpha.20: evidence-based 8-role team uses local Ollama or authenticated CLI; scene-aware periodic samples and optional timestamped ASR on all selected ranges; typed, validated final editing decisions only. Technical render/measure/repair/compare loop retains the better candidate. Mocked agent tests verify orchestration; real CLI and vision/ASR inference remain unverified. No autonomous artistic repair.

Alpha.21: Hunyuan3D GLB generation over local API, Blender mesh turntable render, MuseTalk v1.5 neural lip-sync adapter. Tests exercise simulated HTTP response and GLB validation; actual model inference and Blender rendering require installed hardware/runtime. No automatic skeletal rig or full-body movement.

Alpha.22: real local service preflight and model inventory, explicit selection of providers, no automatic cloud fallback. Windows output registration uses the exact authorized requested output after successful trusted worker completion. Full autonomous engine scheduling, real neural inference, rigging and artistic repair still unverified/not complete.

Alpha.23: local sampled-frame artistic review loop, bounded candidate adjustments, real second render and model-based comparison. Human review required; no autonomous semantic recutting, arbitrary VFX, or certified aesthetic metric. Actual neural inference still needs device testing.
