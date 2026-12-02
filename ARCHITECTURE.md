# Production architecture v0.5.0 — integration preview

Actual local editor: sequential source timeline, frame scrubbing, trim/reorder/undo, animated titles, SRT overlay, music, cleanup and MP4 export. Independent timed visual and audio overlays are composed in a second FFmpeg render; no live composite playback.

Production menu:
- HyperFrames: render a trusted already-installed project using its local npm CLI. No automatic install.
- Remotion: render a trusted installed project, explicitly selected entry and composition. Observe its license.
- Blender: background-render trusted .blend animation to PNG frames, then encode MP4 at user-selected FPS.
- ComfyUI: submit trusted API-format graph to local running server, poll history, download video output (300 MB cap) and normalize to MP4. Custom nodes are user-managed. No bundled models or workflow templates.
- OpenMontage: interactive launch of the authenticated agent in user-selected installed checkout. Not embedded production orchestration; manual media import.
- WeftCut: launch installed editor; its own MCP connection panel is used. A manual stdio MCP bridge now discovers tools and sends user-confirmed JSON calls. Not a shared timeline; actual WeftCut server untested.
- Produced MP4s are validated and appended to Manarah timeline for the first four adapters.
- Local effects: deterministic FFmpeg deshake, denoise, sharpen, frame interpolation, proxy copy, warm grade; no neural processing.
- QC: full decode, metadata, black/freeze/silence and audio-volume observations. No aesthetic scoring or self-repair.
- AI: Codex and Claude timing-only plan/review; user approval. Optional local sampled-frame descriptions via Ollama and deterministic shot/silence analysis feed reviewable plans. No continuous vision or speech-semantic understanding.
- ElevenLabs direct TTS key-based; no OAuth; optional local transcription in source mode, excluded from packaged executable.
- Build Windows using GitHub Actions / Inno Setup. FFmpeg required on PATH. External engines and credentials require separate setup. No models bundled. 
- Tests validate local effects, QC and media engine; actual third-party engines and paid accounts require separate end-to-end testing. No claims of full integration.

Remaining: advanced drag/edit multitrack timeline; real-time composite preview; native engine installs and dependency manager; direct OpenMontage orchestration and automated WeftCut control; HyperFrames/Remotion composition authoring; GPU scheduling; continuous video and transcript semantic understanding; neural VFX (SAM2/ESRGAN/RIFE/DeepFilterNet); automatic style replication; character rig/lip sync; automatic QC repair; full RTL UI; secure provider credentials and OAuth; cancellation/resume job queue. Keep raw sensitive recordings local and approve paid/remote processing.

Tests: timed video overlay and independent audio mix with pixel verification; CI required to confirm success. Source preview does not include layers; layer timing must be reviewed after base cuts. Audio and visual layers are independent but fixed-position; no keyframes yet.

Smart production: local shot/silence analysis, optional Ollama vision sample descriptions, Claude-to-Codex reviewable plan, final technical QC. Reference profile extracts cut timing and technical metadata only. No aesthetic automatic repair. Tests cover synthetic two-shot detection; real local model and provider calls unverified.
