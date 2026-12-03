# Manarah Studio — local IDE integration

Use your existing signed-in IDE assistant as the creative director. Manarah is the local rendering backend, not a second chatbot. No Ollama, remote MCP endpoint, new LLM API key or recursive CLI delegation is required.

## Setup
Install the V4 build. Open AI or Motion workspace > Workflow, AI engines and settings > Connect IDE chat via MCP > Generate connection config. Copy the generated manarah entry into your existing MCP config; preserve other servers. Restart/reload the MCP client and check studio_status.
- Antigravity: Settings > MCP configuration; merge the generated mcpServers entry.
- Claude Code: merge the generated object into the project's .mcp.json, or configure the same command/args/env with Claude's local MCP setup.
- Codex: put the equivalent command, args and environment in [mcp_servers.manarah] and [mcp_servers.manarah.env] in config.toml. Enable only the local server you trust. The generated JSON shows the exact paths; do not paste JSON directly into TOML.
- From source, run python backend/worker.py --mcp. For a packaged installation use worker.exe --mcp in resources/backend. Preserve the generated environment so editable projects appear in Studio's saved projects list.

## Workflow
1. Ask the IDE to use studio_status and design a storyboard based on your brief. For reference evidence, place your public/authorized video in the displayed references directory and call analyze_reference with its filename. Reference data stays local until the host model sees the returned measurements.
2. Ask it to write actual original text and motion designs, using plan_video (up to 12 scenes, 2.5–15 seconds each, 24 elements per custom motion scene). Choose landscape, portrait, square, draft or uhd. Default original-motion route works with FFmpeg; other routes require installed engines. Use actual claims supplied or verified by the user.
3. Inspect returned scene list and preflight. Approve only then call start_render. The IDE should poll render_status, not claim success before state=completed. One active render per server; keep the IDE connected. Render jobs are not resumed automatically after disconnect.
4. On completion, open the MP4 or the saved project named MCP <id> in Manarah. The result includes an editable project.json. To revise, ask the IDE to submit a revised plan and render a new version; existing video is never overwritten.

Paid audio is OFF by default. To enable it, manually set MANARAH_MCP_ALLOW_PAID=1 in the generated MCP environment, sign in to the official ElevenLabs CLI, and reconnect. Ask the IDE to list_voices with approval, select voice_id, and select sound_mode compose or video (video-to-music uploads generated video to ElevenLabs). Before rendering, approve the separate credit-consuming request; maximum four generated effects per job. Do not submit private or therapy content to these services. Without voice_id, narration remains captions. Raw-video edits are now supported via import_video and plan_edit, with exact approved cuts, grade, aspect, dialogue cleanup, timed titles and motion overlays; place the source in inputs. Therapy mode is on by default. It blocks cutting and no media is sent to a second model. Source remains unchanged. Cross-session retakes and remote web-Claude connections are not exposed. UHD costs more CPU time. No guarantee of artistic quality; local QC checks rendering and bounded layout repair. The MCP server does not grant arbitrary shell or output-path access. Only place authorized references in the reference folder. The IDE's own model may process the returned scene text and metrics under its normal account terms.

Example: "Use Manarah MCP. Create a cinematic 30-second Arabic portrait reel about a supplied educational topic, six five-second scenes, original editable motion designs, synchronized local sound effects, strong hook and readable Arabic. Ask me to approve the storyboard; render and return verified MP4 and editable project."

## Single-assistant operation
Claude Code alone OR Codex CLI alone is sufficient. Neither has to call the other. Use `target_seconds` (2.5–180 seconds for new productions, up to 900 seconds per raw source section). Plan durations must sum to the requested target. Generated voice can lengthen a scene, so inspect `durationMatches`; a mismatched result is a draft, not a final duration-verified video. Longer original productions must be divided into sections for now.

## Install the production skill
Project-scoped skill is already included in .agents/skills (Codex) and .claude/skills (Claude Code). For any folder on Windows, run `powershell -NoProfile -File .\skills\install-manarah-skill.ps1 -Client Codex` (or Claude or Both) from the repository. The packaged application includes the same script under resources/skills. Existing different files are preserved unless you explicitly use -Force; updates are backed up. Restart the chosen client; configure MCP separately. Invoke manarah-video-director, or ask for a video naturally. No second model needed.
