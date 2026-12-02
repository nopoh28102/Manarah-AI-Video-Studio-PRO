# Production architecture v0.3.0 — integration preview

Actual local editor: sequential source timeline, frame scrubbing, trim/reorder/undo, animated titles, SRT overlay, music, cleanup and MP4 export. No independent multitrack compositing or live composite playback.

Production menu:
- HyperFrames: render a trusted already-installed project using its local npm CLI. No automatic install.
- Remotion: render a trusted installed project, explicitly selected entry and composition. Observe its license.
- Blender: background-render trusted .blend animation to PNG frames, then encode MP4 at user-selected FPS.
- ComfyUI: submit trusted API-format graph to local running server, poll history, download video output (300 MB cap) and normalize to MP4. Custom nodes are user-managed. No bundled models or workflow templates.
- OpenMontage: interactive launch of the authenticated agent in user-selected installed checkout. Not embedded production orchestration; manual media import.
- WeftCut: launch installed editor; its own MCP connection panel is used. Not a shared timeline or direct MCP bridge.
- Produced MP4s are validated and appended to Manarah timeline for the first four adapters.
- Local effects: deterministic FFmpeg deshake, denoise, sharpen, frame interpolation, proxy copy, warm grade; no neural processing.
- QC: full decode, metadata, black/freeze/silence and audio-volume observations. No aesthetic scoring or self-repair.
- AI: Codex and Claude timing-only plan/review; user approval. No visual semantic analysis.
- ElevenLabs direct TTS key-based; no OAuth; optional local transcription in source mode, excluded from packaged executable.
- Build Windows using GitHub Actions / Inno Setup. FFmpeg required on PATH. External engines and credentials require separate setup. No models bundled. 
- Tests validate local effects, QC and media engine; actual third-party engines and paid accounts require separate end-to-end testing. No claims of full integration.

Remaining: unified independent multitrack timeline; real-time composite preview; native engine installs and dependency manager; direct OpenMontage/WeftCut control; HyperFrames/Remotion composition authoring; GPU scheduling; semantic vision; neural VFX (SAM2/ESRGAN/RIFE/DeepFilterNet); reference style engine; character rig/lip sync; automatic QC repair; full RTL UI; secure provider credentials and OAuth; cancellation/resume job queue. Keep raw sensitive recordings local and approve paid/remote processing.
