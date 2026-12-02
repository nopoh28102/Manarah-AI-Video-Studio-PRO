# Architecture and delivery status (0.2.0 preview)
- UI: ProStudio desktop workspace, sequential visual timeline, source frame scrubbing, inspector, project files, render log, AI tab. Audio lane reflects linked clip audio; it is not independently editable.
- Engine: FFmpeg non-destructive hard cuts, title motion, burn-in SRT, audio cleanup, mix and normalization, fixed color grade, format presets, full decode verification.
- AI: Codex and Claude timing-only plans, sequential collaboration, user approval and range validation. External authentication and actual inference are unverified. No media analysis.
- Motion: deterministic local text cards, not generative video.
- Optional providers: ElevenLabs API key (not OAuth), local faster-whisper when running Python source; packaged executable excludes faster-whisper.
- Build: Windows PyInstaller and Inno Setup recipes. FFmpeg installed separately. No verified installer binary yet.
- Planned, not integrated: WeftCut/OpenMontage, HyperFrames/Remotion, Blender, ComfyUI, SAM2, optical flow, advanced VFX, independent multitrack editing, real-time composite preview, GPU pipeline, AI vision, reference style extraction, semantic cutting, Arabic full UI, complete automated quality review.
- No paid provider calls without user confirmation. Keep original media and secrets outside Git.
