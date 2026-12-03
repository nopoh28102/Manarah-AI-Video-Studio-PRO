<div align="center">

# Manarah AI Video Studio PRO

### Your AI assistant directs. Manarah renders.

**Local-first video production · Professional timeline editing · Original motion graphics · AI-powered sound · MCP**

[![Windows x64](https://img.shields.io/badge/Platform-Windows%20x64-0078D4)](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/releases)
[![Stable release](https://img.shields.io/badge/Stable-v3.1.0-16803C)](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/releases/tag/v3.1.0)
[![V4 development](https://img.shields.io/badge/Development-v4.0.0--rc.1-D97706)](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/pull/7)
[![CI](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/actions/workflows/ci.yml/badge.svg)](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/actions/workflows/ci.yml)

[Download stable installer](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/releases) · [V4 development](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/pull/7) · [IDE integration](docs/IDE-MCP.md) · [العربية](README.ar.md)

</div>

> **Release status:** v3.1.0 is the latest published stable release at the time of writing. V4.0.0-rc.1 is in development on the V4 branch. MCP server, single-agent production and the bundled Skill described below belong to V4; do not expect them in the stable installer. See the [V4 acceptance checklist](docs/V4-RELEASE-ACCEPTANCE.md) and the [current CI runs](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/actions).

## One studio. Two ways to create.

Manarah is a Windows desktop non-linear editor and a headless production engine. It bridges creative reasoning and actual media processing: editable scenes, compositing, audio, rendering and technical quality checks.

- **Desktop studio:** edit a multi-track timeline, preview your work, build motion graphics, use specialized production engines, and export an MP4.
- **Chat-driven production (V4):** use Claude Code **or** Codex CLI independently as your creative director. The Manarah MCP server executes the approved production without requiring the desktop interface to remain open. No second language model, Ollama installation or separate LLM API key is required. An Antigravity IDE MCP setup is also documented; live compatibility depends on the installed client.

The result is not just a storyboard or generated code. The production engine creates real media and retains the editable project.

~~~mermaid
flowchart TD
    A["Claude Code OR Codex CLI OR compatible MCP client"] --> S["Manarah Video Director Skill"]
    S --> M["Local stdio MCP server"]
    D["Desktop editor and conversational workspace"] --> P["Production director and timeline engine"]
    M --> P
    P --> E["Motion / compositing / sound engines"]
    E --> Q["Render and technical quality checks"]
    Q --> V["MP4 video"]
    Q --> J["Editable project and assets"]
    J --> D
~~~

## What you can create

| Workflow | Example |
|---|---|
| Video from a brief | A 90-second Arabic educational film with original motion graphics |
| Raw footage editing | A 60-second social edit with approved cuts, color treatment and dialogue cleanup |
| Motion graphics | Animated titles, diagrams, kinetic typography and original editable keyframes |
| Reels and shorts | Vertical composition, captions, rhythm and sound cues |
| Commercial video | Product explainers, service introductions and branded promotions |
| Educational and therapy media | Arabic/English content, protected therapy timing and factual review |

## Core capabilities

| Area | Desktop capabilities |
|---|---|
| Timeline | Non-destructive multi-track editing, keyframes, transitions, trim, reverse, speed, freeze, waveforms, thumbnails and proxies; OpenTimelineIO interchange |
| Workspace | Dockable panels, Arabic RTL / English LTR, focus mode, preview controls, safe zones and before/after comparison |
| Motion | Original declarative motion, HyperFrames, Remotion adapters, GSAP, Lottie and built-in Arabic/English templates |
| Creative intelligence | Conversational V4 workspace, Executive Director, optional multi-agent planning, reference style measurements, scene-level retakes and bounded quality repair |
| Audio | Local music/SFX, optional ElevenLabs narration and sound design, loudness mastering, ducking and independent audio tracks |
| Visual effects | Color grading, LUTs, stabilization, chroma key and supported character/neural adapters |
| Hardware | Engine discovery, custom paths, adaptive CPU policy, hardware encoder detection and optional engine installation |

Some integrations require separate installed software, credentials, approved assets or suitable hardware. The desktop inventory is broader than the current MCP tool surface.

## Install on Windows

1. Open [GitHub Releases](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/releases).
2. Choose a published version and download **Manarah-AI-Video-Studio-PRO-Setup-x64.exe**.
3. If SHA256SUMS.txt is provided, verify the installer against it before running it.
4. Follow the installer. It offers to detect and install missing prerequisites; optional engines and official CLI sign-in are separate. Existing installations are retained where detected.
5. Open Manarah and check the Engine Manager. Test account connections separately from installation checks.

~~~powershell
Get-FileHash .\Manarah-AI-Video-Studio-PRO-Setup-x64.exe -Algorithm SHA256
~~~

The installer is unsigned; a checksum verifies file integrity, not publisher identity. The final V4 release is gated on successful exact-main-commit CI and the release-ready marker.

## V4: Claude Code or Codex CLI as your production director

### 1. Connect the local MCP server

In the V4 desktop application:

**AI or Motion → Workflow, AI engines and settings → Connect IDE chat via MCP → Generate connection config**

Copy the generated configuration, preserving actual executable paths and environment values. No cloud MCP URL is required.

| Client | Setup |
|---|---|
| Claude Code | Merge the generated server into your project's .mcp.json or configure the corresponding local stdio server |
| Codex CLI | Transfer the generated command, args and env to mcp_servers.manarah and mcp_servers.manarah.env in config.toml |
| Antigravity IDE | Merge the Manarah server into its MCP configuration, if supported by your installed version |

Restart/reload the client and call studio_status. See the [complete configuration guide](docs/IDE-MCP.md). Do not paste JSON directly into TOML.

### 2. Install the creative Skill

The repository and V4 installer include **manarah-video-director**, a production workflow that directs the assistant to use real tools, verify engine availability, design purposeful motion, obtain approvals, check runtime and deliver actual files.

~~~powershell
powershell -NoProfile -File .\skills\install-manarah-skill.ps1 -Client Both
~~~

Use -Client Claude or -Client Codex to install just one. Run from the repository root, or use the corresponding script in the installed application's resources/skills directory. Existing different files are preserved unless you explicitly opt into -Force; previous versions are backed up.

| Skill package | Location |
|---|---|
| Canonical | [skills/manarah-video-director](skills/manarah-video-director/SKILL.md) |
| Codex project skill | [.agents/skills/manarah-video-director](.agents/skills/manarah-video-director/SKILL.md) |
| Claude project skill | [.claude/skills/manarah-video-director](.claude/skills/manarah-video-director/SKILL.md) |
| Creative playbook | [Production playbook](skills/manarah-video-director/references/production-playbook.md) |
| Keyframe design | [Motion example](skills/manarah-video-director/references/motion-example.json) |

### 3. Start creating in your own chat

**Generate an original video:**

> Use Manarah and the manarah-video-director skill to produce a 90-second Arabic portrait educational video. Design original motion, clear typography, a coherent story and synchronized sound. Show me the plan, get approval, then render and deliver the MP4 plus editable project. Verify the actual duration.

**Edit source footage:**

> Use Manarah to edit my supplied video to 60 seconds. Analyze the source, propose exact cuts for my approval, improve color and dialogue clarity, add motion graphics and retain the original recording. Render a new version and deliver the editable project and quality report.

Place authorized source videos in the inputs folder and reference videos in references. The server reports the actual directories with studio_status. The default workspace is ~/Videos/Manarah-MCP; MANARAH_MCP_ROOT can customize it.

### 4. The current MCP tool catalog

| Tool | Purpose |
|---|---|
| studio_status | Discover engines and workspace paths; installation is not authentication |
| analyze_reference | Measure reference style locally, without uploading the video |
| import_video | Read source duration and shot/silence evidence |
| plan_video | Author an original storyboard with exact target runtime, optional custom motion and audio |
| plan_edit | Validate approved cuts, grade, aspect, cleanup, titles and timed motion overlays |
| list_voices | Access actual ElevenLabs voice IDs with opt-in and consent |
| start_render | Start one approved production job |
| render_status | Return progress, output paths, technical QC and duration verification |

The assistant authors the creative plan itself. The server does not secretly delegate creative reasoning to another model.

### 5. Resolution, runtime and routing

| Preset | Resolution |
|---|---:|
| draft | 640 × 360 |
| landscape | 1920 × 1080 |
| portrait | 1080 × 1920 |
| square | 1080 × 1080 |
| uhd | 3840 × 2160 |

Current original-video MCP jobs accept 1–12 scenes of 2.5–15 seconds, totaling up to 180 seconds. Raw source sections may be up to 900 seconds. A longer original film needs multiple sections; automatic final assembly is not yet exposed through MCP.

Exposed scene routes: original-motion, motion, manim-2d, manim-network, manim-orbit and opus-title. Other desktop adapters are not automatically available through MCP.

A completed job is duration-verified only when durationMatches is true (current tolerance: 0.2 s). Generated narration may extend scenes. A mismatched export is a draft, not a final exact-duration delivery.

### 6. Optional ElevenLabs

By default, paid audio is disabled. To opt in, explicitly set MANARAH_MCP_ALLOW_PAID=1 in the server environment and sign in through the official ElevenLabs CLI. Approve voice-library access and credit-consuming generation separately.

Use voice_id for generated narration, sound_mode compose for prompt-based music/effects, or video for video-to-music on eligible generated productions. Video mode may upload a picture reference. MCP bounds generated effects to four per job. Raw-video MCP editing currently exposes local music/effects only. Never upload private or therapy content. Without a voice ID, narration is represented as captions.

### 7. Deliverables

The server creates a new job folder rather than overwriting prior media:

~~~text
Manarah-MCP/
├── inputs/
├── references/
└── video-<job-id>/
    ├── video.mp4
    ├── project.json
    └── render.log
~~~

The result also reports the Studio project name when saved successfully in the shared database. Keep the managed media assets alongside the project; project.json is not a self-contained media archive. The IDE session must stay connected until the job finishes. Automatic cross-session recovery is not yet exposed.

## Development and verification

**Stack:** Electron, React, TypeScript, Dockview, Python 3.12 worker, SQLite, FFmpeg. The CI build uses Node.js 22 and Python 3.12; optional engines have their own requirements.

~~~powershell
git clone https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO.git
cd Manarah-AI-Video-Studio-PRO
# For V4 development only:
git switch feature/v4-chat-first-studio

npm install
npm run build
npm test
python -m unittest discover -s backend -v
npm run test:ui
npm start
~~~

Install FFmpeg and FFprobe on PATH first, and use the supported Node/Python versions. The source MCP endpoint can be started by an MCP client with python backend/worker.py --mcp.

### Build the Windows installer

From a clean checkout, with FFmpeg available:

~~~powershell
python -m pip install pyinstaller==6.11.1
python -m PyInstaller --noconfirm --onedir --console --name worker --distpath backend-bin-temp --paths backend --exclude-module faster_whisper backend/worker.py
Move-Item backend-bin-temp/worker backend-bin
Copy-Item backend/stt_runner.py backend-bin/stt_runner.py
$env:CSC_IDENTITY_AUTO_DISCOVERY='false'
npm run dist:win
npm run test:packaged
~~~

Use a fresh staging directory; do not move a new worker into an existing backend-bin folder. The installer is produced under release/. The [CI workflow](.github/workflows/ci.yml) is the authoritative build recipe.

CI covers Windows packaging and UI/media smoke tests, Linux backend tests, actual Manim rendering, Blender CPU virtual stage, lightweight neural inference and production fixture exports. V4 adds MCP protocol, rendering, editing, timing and Skill distribution tests. Tests with mocked external services are not proof of live account access. Successful technical QC is not a guarantee of artistic quality.

## Privacy, reliability and honest limits

- Local-first processing, bounded file access in MCP, source preservation and approval before rendering or paid services.
- Therapy protection is on by default for raw MCP sources. It blocks timing removal; local shot/silence evidence is not a semantic transcript or full-video understanding.
- External models and audio services retain their own account, quota, privacy and licensing terms. The host assistant may receive returned text/measurements. Do not submit unauthorized media.
- Technical checks verify actual media decoding, timing and available metrics. Layout repair is bounded; visual assessment of actual frames remains important.
- 4K can be slow on low-spec hardware. Optional neural/3D engines may require substantial resources; CPU virtual-stage rendering is stylized, not photorealistic.
- V4 is a release candidate. Live Claude Code/Codex/Antigravity account testing and physical-device installation remain acceptance tasks.

## Documentation

| Guide | Contents |
|---|---|
| [IDE and MCP integration](docs/IDE-MCP.md) | Local server and single-assistant workflows |
| [Video Director Skill](skills/manarah-video-director/SKILL.md) | Agent instructions and quality gates |
| [V4 release acceptance](docs/V4-RELEASE-ACCEPTANCE.md) | Final release criteria |
| [User guide](docs/USER_GUIDE.md) | Desktop workflows |
| [Developer guide](docs/DEVELOPER_GUIDE.md) | Development and extension |
| [Studio 3.1 foundation](docs/STUDIO_31_EXECUTION.md) | Production internals and limits |
| [Executive Director](docs/EXECUTIVE_DIRECTOR.md) | Historical production details; V4 provider support is described here and in IDE-MCP |
| [Antigravity CLI](docs/ANTIGRAVITY.md) | Optional desktop delegation and official sign-in |
| [Architecture](ARCHITECTURE.md) | Earlier desktop architecture; some historical provider names are obsolete |
| [Security and performance](docs/SECURITY_AND_PERFORMANCE_REPORT.md) | Historical audit and verification |

## Contribute to Manarah

Developers are welcome to fork the repository and propose focused improvements through pull requests. Read [CONTRIBUTING.md](CONTRIBUTING.md), [agent guidelines](AGENTS.md), and the [contribution review policy](docs/CONTRIBUTION-REVIEW.md). CI and review gates protect the project; low-risk documentation changes may be accepted automatically, while code and sensitive changes need maintainer approval.

## Feedback and licensing

Report reproducible issues with your version, Windows specifications, engine readiness, steps, expected behavior and relevant redacted logs in [GitHub Issues](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/issues). Never attach secrets or identifiable patient footage.

The repository currently has no top-level license declaration. Do not assume redistribution rights for the source, bundled assets or third-party engines. Each external component retains its own terms.

<div align="center">

**Manarah — from creative intent to a real, editable video.**

[Releases](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/releases) · [Issues](https://github.com/nopoh28102/Manarah-AI-Video-Studio-PRO/issues) · [منارة](https://mnaraty.com)

</div>
