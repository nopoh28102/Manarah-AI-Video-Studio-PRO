# Manarah AI Video Studio PRO — Electron rewrite (1.0.0-alpha.23)

Electron + React + TypeScript desktop app. Python headless media workers, SQLite project storage and FFmpeg. Replaces the old Tkinter application; Git history preserves it.

## Run
Install Node.js 22+, Python 3.12 and a full FFmpeg build (libass/libx264) on PATH. Then npm install and npm start. Windows CI packages a headless Python worker and creates an NSIS installer EXE. FFmpeg remains an external prerequisite. Optional third-party engines/models must be installed separately. No credentials in Git.

## Integrations
The production panel exposes local motion cards, timed overlays and audio, render/review, Claude/Codex planning, ElevenLabs official CLI OAuth login or key-based voice, installed HyperFrames/Remotion/Blender projects, local ComfyUI workflow, optional Ollama vision, external OpenMontage launch and WeftCut MCP tools. No claim that these external engines have passed end-to-end verification. Local speech transcription requires faster-whisper in source mode; the packaged worker excludes it. 
See ARCHITECTURE.md for boundaries.

Windows engine manager offers explicit winget installation for FFmpeg, Node, Blender, Ollama and Git. Real-ESRGAN/RIFE/DeepFilterNet adapters accept trusted installed executables and ingest their outputs. 4K preset available. These optional integrations still require actual hardware/provider validation.

## Editing workflow
Import sources, apply a template, approve automated cuts before adding timed layers, set overlay start/end coordinates, render a composite preview, then export a single MP4 or three aspect ratios. Preview is an actual rendered proxy, not live compositing. Tests cover animated overlay pixels and output timing.

## Script-to-video
The Production tab accepts an editable storyboard (1–12 scenes), optionally drafted by Claude/Codex. The local motion mode renders animated text scenes and composes them to a final MP4, with optional per-scene ElevenLabs narration. ComfyUI mode uses a user-supplied trusted API workflow with an exact `__MANARAH_PROMPT__` text placeholder per scene. Output is inserted in the timeline with a QC report. This does not bundle generative models, trained character rigs, or a verified third-party workflow.

Electron also records job history (interrupted jobs on restart are labeled), stores an optional ElevenLabs key with OS-provided encryption, and has a Windows renderer-startup smoke test in CI. This is a history, not a resumable queued scheduler. Credentials remain local; use official CLI login or environment if secure storage is unavailable.

## Character Studio
Save reusable local profiles with reference, aligned alternate expression and optional voice ID. Render an audio-reactive two-image character shot locally (RMS mouth gate, not phoneme lip-sync) or run a trusted image-conditioned ComfyUI graph with exact `__MANARAH_REFERENCE__` and `__MANARAH_PROMPT__` placeholders. The reference is uploaded only to the local server; the graph's custom nodes must be trusted. Neural character generation is not verified without installed models.

## Captions
Edit UTF-8 SRT timing and text in the Captions tab. Retime an original SRT through reordered cuts of one source. Multi-source timeline transcription extracts trimmed audio and offsets each cue to final edit; requires faster-whisper in source mode (packaged worker currently excludes it). The retime/roundtrip test is local and does not need a model.

## Measured mastering and hardware encoding
Quality tab measures integrated LUFS and true peak using FFmpeg. Two-pass normalization produces a separate MP4 while copying the video stream; verifies duration and reports before/after, not aesthetic repair. The encoder test actually encodes sample frames with CPU/NVENC/QSV/AMF. Select an available encoder for final transcode; filters/compositing remain CPU-based. No silent fallback or GPU guarantee.

## Packaged speech runtime
Settings offers Python 3.12 installation and explicit installation of faster-whisper 1.2.1 into a per-user virtual environment. The installer includes the isolated runner script but not Python/models. Once installed, the packaged worker dispatches transcription to that runtime. First use downloads the selected model. CPU mode; external setup/model inference still requires testing. CI also verifies the packaged worker SQLite protocol.

## Timeline editing
Live visual timeline monitor plays sequential trimmed sources and synchronizes timed image/video overlays with linear position animation. Source dialogue plays; independent audio, exact color/caption/mix preview uses rendered proxy. Click the time ruler to seek; split at the playhead preserves total duration and layer timing. Unit tests cover mapping, split and interpolation. Live monitor remains an approximate visual preview, not the final FFmpeg compositor.

## Shorts Studio
Import a long video and its matching SRT; review up to five non-overlapping transcript-based 15–45-second candidates and render selected vertical clips with retimed subtitles. Adjustable crop focus is manual, not face tracking. Heuristic ranking is not a virality prediction. Editor can choose contain/cover framing for general exports.

## Preview cache and packaged verification
Preview cache fingerprints source paths, file size and modification timestamps plus project configuration/version; bounded old entries are cleaned after renders. Cached media is probed before reuse. CI starts the actual packaged Electron executable with synthetic video/audio, calls the packaged backend through the application, checks decoded output and confirms the renderer can play its local-media protocol. Installer artifacts are uploaded only after this smoke test succeeds.

Alpha.12 measures the actual signal before normalization; silence is preserved instead of feeding infinite loudness values to AAC. Added silent-source and silent-music regression tests.

## Project safety
Versioned SQLite saves (up to 30 distinct snapshots per project), undo/redo, debounced recovery snapshot, JSON project manifest import/export and consent to reopen referenced local media. Manifest contains references, not copied footage. Recovery is a local snapshot, not cloud backup.

Local media is streamed through a MIME-allowlisted custom protocol with HTTP byte range and HEAD support. Only authorized paths registered by the main process can be opened. Range behavior is covered by Node tests; packaged playback smoke test is the acceptance gate.

## Dockable editing workspace and installer
Drag vertical separators to resize side panels and the horizontal separator to resize the timeline. Hide panels, swap left/right docks, drag one tool tab into a second dock, or use preview focus mode. Layout persists locally. The Windows setup asks to check/install missing FFmpeg, Python 3.12, Node.js and Git, with optional Blender/Ollama. Detect executable or registered WinGet package, skip existing installations, use --no-upgrade. Silent install does not initiate third-party downloads. Heavy models, ComfyUI workflows, custom engine projects and credentials remain optional separate configuration. No third-party software bundled in the installer; it includes a prerequisite bootstrapper. Actual clean-machine bootstrap must be verified.

The optional setup also detects and installs ComfyUI Desktop via its registered WinGet ID (models and GPU onboarding separate). Windows media registration verifies that the worker result refers to the same existing authorized output, including Windows path casing/short-name variations. UI smoke checks the default preview height and dock separators; real clean-machine installation remains unverified.

Optional CLI bootstrap checks existing Codex/Claude/ElevenLabs/HyperFrames commands or npm registrations before installing missing official npm packages. It creates a dedicated Remotion workspace and sample composition (does not overwrite existing projects). Managed Remotion install and render require external npm dependencies and are not yet verified end-to-end. Models, OpenMontage/WeftCut and neural VFX binaries are not automatically installed.

Import now checks FFmpeg/FFprobe availability before opening media and directs missing dependencies to Settings. Engine health cards distinguish discovered commands from missing commands; authentication and models are separately verified.

## Neural character tools
Hunyuan3D-2.1 local API at 127.0.0.1:8081 converts selected images to validated GLB mesh files. Blender 4.x renders a mesh turntable into MP4. MuseTalk v1.5 takes an authorized image/video and dialogue audio; select its installed checkout and environment's python.exe. The app stages sanitized relative input names and verifies output video/audio duration. GPU inference/model installs, rigging, full-body motion and actual neural results are not verified in CI. The mesh test uses a simulated local API, not model inference.

## AI production team
Preflight checks actual local server reachability, installed Ollama model list, CLI presence and isolated speech runtime. No authentication is inferred. Eight specialized roles use Claude/Codex or a local Ollama model. Optional Whisper transcript and sampled scene observations feed a validated plan. Review and apply the plan, then run render + measured repair in Quality. Only typed trim/title/audio/grade changes are executed; no arbitrary generated code. Tests use mock AI responses. Windows output registration now uses the user-approved destination instead of comparing Python and Node path canonicalizations.

## Bounded artistic review
Quality panel can use an installed local multimodal Ollama model to sample an actual render, propose only constrained color/audio/framing settings, render a second candidate and select based on the comparison. Content and duration are preserved; the final decision requires human review. Tests render actual media with mocked model responses. Real model quality and external engines are not certified.
