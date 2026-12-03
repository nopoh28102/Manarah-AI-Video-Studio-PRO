# Contributing to Manarah AI Video Studio PRO

Developers are welcome to fork the public repository and submit improvements through pull requests. Arabic and English contributions are welcome.

## What we want

- Better timeline, preview, performance, accessibility and Arabic RTL.
- Robust rendering, motion graphics, sound, and reproducible engine integrations.
- Standalone Claude Code/Codex MCP workflows, Skill quality and safe tool schemas.
- Bug fixes, tests, documentation and compatibility improvements.

## How to contribute

1. Fork the repository and branch from current main (for example, feature/your-improvement).
2. Read [README](README.md), [IDE integration](docs/IDE-MCP.md) and [agent guidance](AGENTS.md).
3. Keep each PR focused. Explain the problem, design, compatibility impact and reproduction steps. Include tests for changed behavior; attach only authorized, non-sensitive sample media.
4. Use Node.js 22, Python 3.12, FFmpeg/FFprobe. Run the commands below.
5. Open a pull request to main. Respond to review findings and keep the branch current.

```powershell
npm install
npm test
npm run build
python -m compileall -q backend
python -m unittest discover -s backend -v
npm run test:ui
```

Windows packaging changes also need npm run test:packaged after building the installer. CI is authoritative: Windows, Linux, Manim, Blender virtual stage, lightweight neural inference and production samples must pass on the reviewed revision. Do not disable checks to make a change pass. No paid account or private recordings should be needed for tests.

## Acceptance and automated maintenance

The contribution agent reviews scope, actual diff, tests, backward compatibility, value and risks. It can recommend acceptance, request changes, or automatically merge low-risk, fully reviewed documentation improvements when the exact revision has passing CI. Runtime code, dependencies, installers, workflows, agent instructions, MCP permissions, security boundaries, credentials, licenses and release changes require explicit maintainer approval of the reviewed revision before automated merge. A green build alone is not approval. See [review policy](docs/CONTRIBUTION-REVIEW.md).

No direct push access is granted to public contributors. Do not include secrets, unrelated refactors, obfuscated code, downloaded executable binaries, unlicensed assets or hidden external calls.

## Rights and attribution

By submitting a PR, you confirm you have the rights to submit the contribution and permit project maintainers to review, test, modify and incorporate it into this repository. Retain original attribution and disclose any third-party code or assets and their licenses. This policy is not a general open-source license for the entire repository. A repository-wide license has not yet been selected; do not assume redistribution or commercial reuse rights beyond applicable GitHub terms and individual component licenses.
