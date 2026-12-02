# Manarah AI Video Studio PRO — v0.4.0 (functional preview)

Local-first desktop video editor. This is a working first version, not the complete PRO vision.

## Windows
Install Python 3.12 with Tkinter and FFmpeg (full build with libass and libx264):
```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```
Reopen PowerShell, clone/download this repository, then run `py -3.12 full_studio.py` or double-click Start.cmd. Check tools in the app. Use Add clips, Trim, reorder, select title/format and Render MP4. The source clips are not overwritten.

## Optional integrations
- Existing authenticated Codex and Claude CLI: use their respective editing-plan buttons; no credentials extracted. Only clip timing/audio presence and the user's brief are sent, not video bytes. AI suggestions require review. No automatic agent collaboration or semantic vision yet. Provider authentication and CLI versions must be tested locally.
- Local Arabic transcription: `py -3.12 -m pip install faster-whisper`. First use downloads the small model. Source SRT timing must be realigned after cuts.
- ElevenLabs direct TTS: set ELEVENLABS_API_KEY privately in your shell, then run the app from that shell and choose ElevenLabs voice. Requires a valid voice ID, API credits and approval in the UI. This is not OAuth.
- MP4 export: 1080p landscape/portrait/square or 640x360 draft, hard cuts, fade-in/out title, SRT burn-in, fixed color enhancement, audio cleanup, optional music bed and loudness normalization.

- Create motion video: generate 1–20 animated text scenes in Arabic or English, rendered entirely locally. This is a deterministic template, not generative AI footage.

## Verify
`python -m unittest -v` generates actual test media, exports and decodes MP4 and validates duration, audio and source preservation. UI launch and Linux FFmpeg tests passed in development; Windows execution and external providers have not been verified.

## Not implemented yet
Multitrack graphical timeline, visual preview in-app, generative video, ComfyUI, OpenMontage, WeftCut, HyperFrames, Remotion, Blender, style reference analysis, frame-level AI review, GPU acceleration, 4K, character studio and installer verification. No third-party repository code is bundled. Original media paths in project files are local and should not be published.

Do not upload client or child recordings to external services without authorization. Review exports before publication.

## Pro workspace and Windows installer
Run `Start.cmd` for the new editing workspace. For packaging install FFmpeg, Python 3.12 and Inno Setup 6, then run `powershell -ExecutionPolicy Bypass -File build-windows.ps1`. Expected output: `release/ManarahStudio-Setup.exe`. GitHub Actions also has a manual workflow. FFmpeg remains a separate prerequisite. Windows installer has not yet been verified. See ARCHITECTURE.md for exact status.

## Production menu (v0.4.0)
Render pre-existing trusted HyperFrames, Remotion and Blender projects, or submit an API-format workflow to running local ComfyUI. Outputs are imported into the timeline. Launch OpenMontage/WeftCut separately. Local enhancement and technical QC menus added. External engines are not bundled and have not been tested end-to-end. See ARCHITECTURE.md for limitations and exact status.

## Timed layers and MCP
Add independent visual overlays and audio layers via Tracks / Layers. Preview remains source-frame only; composite visible in the export. WeftCut MCP menu discovers its installed stdio bridge catalog and executes explicitly reviewed JSON tool calls. No live shared timeline. External tool calls have not been verified against a real WeftCut process.
