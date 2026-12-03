# V4.0.0-rc.1 — release candidate acceptance

This is a release candidate, not the final V4 publication. Do not add the final release-ready marker until final acceptance.

Verified baseline: commit 97d5b12faf76525e074b228cc3f5c074b5c5681a, CI run 47025532303, all six jobs successful. Candidate changes require a fresh successful CI run.

Candidate acceptance:
- Windows package starts; chat-first AI and Motion tabs are usable.
- Packaged UI submits a real local brief, receives a storyboard and passes preflight through the actual worker.
- Existing production sample and FFmpeg render tests pass, including Manim, Blender and neural integration.
- On the user's Windows computer, verify signed-in Codex, Claude and Antigravity from the connection doctor. Verify ElevenLabs account library and an approved small audio generation.
- Review actual visual outputs with a representative reference and perform one non-destructive scene replacement; verify independent audio and undo.
- Confirm no unexpected charges or private media transfers. Local rules are not a generative model.

Known limits: reference motion/transition signals are sampled indicators, not complete camera recognition; preferences are limited; motion variants are currently palette variants; retakes are limited to supported generated visuals; external account access and installation on physical hardware remain unverified.

Final publication: set package and lock root versions to 4.0.0, add .github/v4-release-ready only after acceptance, merge and require exact main-commit CI success. The existing workflow publishes the verified installer and SHA256SUMS.txt.
