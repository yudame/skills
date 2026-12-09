# Present: no static at the end of Gemini narration clips

Tom, 2026-12-09: a narrated video made with the present skill has static at the end of each voice clip. Find it, fix it in the skill with a test that would have caught it, prove it on a re-rendered sample, and review the video for other production improvements (reported, not built).

## Cause (observed, 2026-12-09)

Gemini TTS (`gemini-3.8-flash-tts`) now replies with `mimeType: "audio/wav"`: a whole RIFF WAV, a 44-byte header, the `data` chunk, then a `C2PA` chunk of about 7.7 KB (JUMBF/CBOR provenance: "Created by Google Generative AI", "Applied imperceptible SynthID watermark"). `Gemini.wav` in `tts.py` was written for the older raw `audio/L16;codec=pcm;rate=24000` reply. It writes every decoded byte as samples inside a new header. So the old header plays as a 22-sample click at the start, and the C2PA chunk plays as about 0.16 s of full-scale noise after the last word (7,760 bytes, or 3,880 samples at 24 kHz, about 5 video frames). The noise is about 9 dB louder than the speech and sits in every scene, and the clip's measured length (and so the scene's length) includes it. A live reply to a made-up sentence was 131,120 bytes: a 123,360-byte data chunk plus 7,760 bytes of header and C2PA. The video's measured bursts are 0.17 s at 0 dBFS, one per scene.

Kokoro and `say` clips are not affected. The same fix covers single clips (`--text`, voice notes) and scenes.

## What is built

- `Gemini.wav` reads the reply by what it is. A payload that starts with `RIFF` is opened with the standard library's `wave` reader. Only its data-chunk frames are written, at the channels, sample width and rate its header gives. Any other payload is raw L16 as before, at the rate the mimeType names (24 kHz when none).
- No new dependency and no change to the request, retries, fallback or other engines.
- The plan (`plans/present-gemini-voice.md`) and README line on the Gemini engine say "the PCM in the reply, raw or inside a WAV", not "raw PCM".

## Tests (`tests/check_tts_engine.py`, no network or key)

- A reply that is a WAV with a trailing `C2PA` chunk (made-up bytes standing in for the provenance) writes exactly the PCM samples. That means no header bytes, no C2PA bytes, and a frame count equal to the PCM's. This fails on the current code.
- The rate comes from the WAV's header (a 16 kHz WAV under a mimeType of `audio/wav`, which names no rate).
- The existing raw-L16 cases still pass: the rate from the mimeType, 24 kHz when it names none, retries, and no audio retried.
- Run the whole suite (`tests/check_*.py`, `check_install.sh`).

## Proof on a sample (not committed)

- Write a made-up 3-scene `scenes.json` (none of the client's text) in `$TMPDIR`, outside the repo.
- Speak it with Gemini (`Alnilam`) before and after the fix, render both with the template (`npx remotion render`), and measure.
  - Before: the per-10 ms RMS profile shows the 0.17 s, about 0 dBFS burst after each scene's speech.
  - After: each clip's last 200 ms sits below -50 dBFS RMS with no high zero-crossing burst, and nothing in the render's inter-scene gaps rises above -50 dB.
  - Also after: the clip lengths drop by about 0.16 s, and the true peak sits below 0 dBTP.
- Keep the numbers for the report. Delete the work directory and `node_modules` afterwards.

## Review (report only, not built)

Measure the client video in place, under `~/Desktop/Valor/projects/psyoptimal/demo-video-2026-12-08/`, and keep the notes there (`review-notes.md`, already started), never in this repo.
- Loudness: integrated, true peak and LRA against -16 to -14 LUFS and -1 dBTP.
- Gaps and pacing: dead air of 3 to 16 s, and the scene rhythm.
- Transitions, title and end cards, and text legibility: frames at each scene's start and middle, looked at.
- Resolution, frame rate, bitrate and file size.

Rank each finding by lift for effort, with timestamps, and name what would change in the skill (`Explainer.tsx`, `VIDEO.md`, the render command, or `tts.py`). Nothing from it is built in this job.

## Out of scope

- The review's improvements, which wait for Tom to pick.
- Re-rendering or re-sending the client video.
- Valor's own call voice (`core/call.py` in Valor's repo) may read Gemini replies the same way. It is named in the report, not changed here.
- No check, gate or guard is added: this is a parsing fix with a test.
