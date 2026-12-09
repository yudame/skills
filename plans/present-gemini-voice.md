# Present: a Google voice in tts.py

Tom, 2026-11-27: one voice for Valor across its Google Meet calls (Gemini's `Alnilam`) and the present skill's narration and voice notes, which `tts.py` spoke only with Kokoro or `say`.

## What is built

- `tts.py` gets a `Gemini` engine: one `generateContent` call to `gemini-3.8-flash-tts` per clip or scene, over the standard library (no new dependency), the voice as a prebuilt voice, the PCM in the reply (raw, or the samples of the WAV it now sends, without its C2PA chunk; see `present-gemini-wav-reply.md`) written as a WAV at the rate the reply names (24 kHz when it names none); the existing transcode makes `.ogg`, `.mp3` and `.m4a`.
- Engine choice: a voice name belongs to one engine (Kokoro's have an underscore, Gemini's are its listed names, any other is `say`'s). Under `auto`, a Gemini voice tries Gemini first, then Kokoro and `say` with their own defaults; any other voice, or none, behaves exactly as before. `--engine gemini` forces it.
- Key: `GEMINI_API_KEY`, else `GOOGLE_API_KEY`. A 429, a 5xx or a reply with no audio is retried up to three times (the `retryDelay` Google asks for, else 2, 4, 8 s); a refused request exits with Google's reason. No switch of engine mid-run.
- `--voice` defaults to `$YUDAME_TTS_VOICE`.
- SKILL.md, VIDEO.md and the README say so.

## Not changed

Kokoro and `say`, their voices and `LEXICON` (Kokoro phonemes; Gemini is sent the plain text); the output formats.

## Tests

`tests/check_tts_engine.py`, no network or key: each engine choice, the voice default, the request, the WAV and its rate, the retries and a refused key.
