# Production playbook

## Creative treatment
Choose a single visual language and visual hierarchy. Prefer clear narrative beats, readable type, purposeful motion with anticipation/settle and rhythm suited to the content. For Arabic keep RTL-aware layout and adequate line length, don't reverse letters manually, and inspect actual Arabic rendering when possible. Preserve brand palette/logo rights; never invent claims. For reels use an immediate hook, clear central action, readable text within safe margins and a concise payoff. For ads include verified benefits and CTA. For educational video prioritize comprehension over flashy motion. Do not copy a reference frame-for-frame.

## Tools and routes
| Tool | Use |
|---|---|
| studio_status | Available engines, input/reference directories, paid audio flag; not proof of account login |
| analyze_reference | Local reference metrics (not full semantic vision) |
| import_video | Source ID, shot/silence evidence, duration, therapy flag |
| plan_video | Original storyboard, explicit target_seconds |
| plan_edit | Source ID, validated commands and timed overlays |
| list_voices | Real ElevenLabs IDs; consent and config opt-in |
| start_render | Approved plan, paid consent if needed |
| render_status | Actual progress, errors, MP4, project, QC and duration match |

Routes currently exposed: original-motion (declarative keyframes through FFmpeg, default), motion (HyperFrames templates), manim-2d/network/orbit (scientific/diagram animation if ready), opus-title (title engine if ready). Do not assume Remotion, Blender, stock search, generative image, arbitrary code or lip-sync are exposed just because desktop has them. Check live schema. Presets: draft, landscape, portrait, square, uhd. Use UHD only if requested/appropriate; it is slower on weak hardware.

## Timing and editing
For 60 s original, one possible beat map is 4 + 8 + 12 + 12 + 12 + 8 + 4 = 60 s; for 120 s use 8 x 15 s or more varied beats within the limits. Scene titles <=80 chars, narration <=600 chars, up to 3 items <=80 chars. Exact plan duration does not guarantee actual narration length. Check final result.
For edits, do all approved cuts first; subsequent timestamps are on the edited timeline. To retain a desired 60 s from a longer video, calculate total removed duration; don't infer timestamps from the desired runtime alone. Shot/silence evidence does not establish semantic importance. Keep original voice unless asked otherwise. Use grade warm/clean/cinematic/neutral, aspect, dialogue_cleanup, music_gain (0–1), split(time), remove_range(start,end), text(text,start,duration), layer_visibility(id,visible). Up to 12 commands and 12 overlays. Timing edits can be blocked by protection, locks, or synchronized assets; don't bypass these guards. Overlays use title/start/seconds/items/route/originalScene, fit fully inside the resulting timeline and are 2–15 s. Custom scene duration and preset must match.

## Motion design
Custom design: version 1, name, preset, duration, background color #RRGGBB, 1–24 elements; kind text/rect/circle/line, color, optional width/height/fontSize, text only for text, 2–8 keyframes each. Each keyframe has t,x,y,scale,opacity. Positions normalized 0–1, scale .1–3, opacity 0–1, times ordered at least .05 s apart within duration. FontSize .015–.18; use readable size, generous margin and contrast. No arbitrary JavaScript. Keep exact user text. Use layered shape, text and purposeful movement; avoid relying on a single centered title for an entire film. See motion-example.json for a valid starting pattern.

## Sound and acceptance
Narration without voice_id becomes captions. Local music/SFX are not AI-composed ElevenLabs audio. For paid audio, select voice ID and sound_mode local/compose/video, provide sound_prompt, enable music/sfx as applicable, and disclose max 4 generated effects per job. Paid voice can change duration; never cut speech solely to meet runtime. No unsupported audio claims.
Technical QC can include decoding, actual dimensions, duration, audio presence, black/freeze/silence observations; local repair is bounded. For a high-quality deliverable also review framing, readable typography, continuity, colors, motion pacing and audio intelligibility using real evidence. If actual visual/audio playback is unavailable, say so. Report duration drift as draft; do not present it as exact. Keep prior versions and source files.
