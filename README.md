# Manarah AI Video Studio PRO — v0.5.0 integration preview
A Windows local-first desktop video production workspace. Not a finished replacement for a professional NLE.

## Start
Install Python 3.12 (including Tkinter) and FFmpeg (full build with libass/libx264). Use Start.cmd or py -3.12 studio_app.py. GitHub Actions builds a Windows setup EXE using PyInstaller/Inno Setup; FFmpeg remains an external prerequisite. Build locally with build-windows.ps1 after installing Inno Setup 6.

## What is implemented
- Sequential base edit, trim, undo, frame scrub, timed video/image overlays and independently timed audio, subtitles, title animation, music mix, color/audio filters, MP4 export with technical review.
- Local motion cards, scene-change and silence analysis, reviewable local edit suggestions, reference technical profile.
- Optional installed Ollama vision model receives two local frames per clip. Optional authenticated Claude/Codex plan and review uses only the approved observations/brief.
- Installed HyperFrames/Remotion project rendering, Blender animation rendering and local ComfyUI API workflow submission; results are ingested into the timeline. OpenMontage interactive launch, WeftCut launch and manual MCP tool bridge.
- Optional ElevenLabs API-key TTS, requires explicit paid-use confirmation; faster-whisper source-mode transcription (not packaged).
- Quality report: black/freeze/silence, volume, stream metadata, decode.
- Local enhancement: stabilization, denoise, sharpen, interpolation, proxy, warm grade.

## External prerequisites
Install the engines independently according to upstream docs and licenses. No bundled AI models, prebuilt third-party motion projects or automatic external billing. Existing Codex/Claude accounts must be authenticated. Optional local vision: install Ollama with a local vision-capable model. ElevenLabs requires a key in ELEVENLABS_API_KEY (not OAuth). Do not send sensitive recordings or descriptions without consent.

## Verify
python -m unittest -v
The tests generate actual sample media and verify decoding, timing, overlay pixel, source preservation and shot detection. CI results determine the exact verified version. External provider and model integration remains unverified end-to-end. See ARCHITECTURE.md.
