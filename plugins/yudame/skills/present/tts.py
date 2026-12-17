# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["kokoro-onnx>=0.4", "soundfile"]
# ///
"""Text to speech for the present skill: Kokoro (local neural) first, macOS `say` as fallback.
A Gemini voice name (Alnilam, Kore, ...) speaks with Google's Gemini TTS when
GEMINI_API_KEY or GOOGLE_API_KEY is set, else falls back to Kokoro's default;
under --engine auto, so does a key Google refuses (its spend cap, a 402, a
day's or month's quota), every clip spoken again by the engine it falls to.
--voice defaults to $YUDAME_TTS_VOICE.

One clip:   uv run tts.py --text "Hello." --out brief.m4a
Scenes:     uv run tts.py --scenes scenes.json --out-dir public/vo
            scenes.json is [{"id": "intro", "text": "..."}, ...]; writes
            <id>.wav per scene plus manifest.json with each duration in seconds.

Prints a JSON result on stdout. Exits non-zero, with the reason on stderr, when
no engine can synthesize.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

MODELS = Path(os.environ.get("KOKORO_MODELS_DIR", Path.home() / ".cache/kokoro-onnx"))
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
DEFAULT_KOKORO_VOICE = "am_michael"
DEFAULT_SAY_VOICE = "Daniel"
GEMINI_MODEL = "gemini-3.8-flash-tts"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Gemini TTS's prebuilt voices (https://ai.google.dev/gemini-api/docs/speech-generation#voices).
GEMINI_VOICES = {
    "Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe", "Callirrhoe",
    "Charon", "Despina", "Enceladus", "Erinome", "Fenrir", "Gacrux", "Iapetus", "Kore",
    "Laomedeia", "Leda", "Orus", "Puck", "Pulcherrima", "Rasalgethi", "Sadachbia",
    "Sadaltager", "Schedar", "Sulafat", "Umbriel", "Vindemiatrix", "Zephyr", "Zubenelgenubi",
}  # fmt: skip
DEFAULT_GEMINI_VOICE = "Alnilam"
GEMINI_TRIES = 4  # the first and up to 3 retries, for a rate limit on a long video
# Google refusing the key rather than asking to wait: a 402, its spend cap ("Your project has exceeded
# its monthly spending cap", 2026-11-30), or a day's or month's quota, which no wait it names clears. A
# per-minute 429 says "quota" and "billing" too: that one is retried.
LONG_QUOTA = re.compile(r"Per(?:Day|Month)")

# Words espeak says wrong, as Kokoro phonemes. The text, captions and manifest
# keep the real spelling; only the sound changes. Engels as in Friedrich Engels
# (ENG-gulz), Yudame as in Spanish "ayudame" without the a, stressed first (YOO-dah-meh).
# The read phrases are always present tense ("reed"), but espeak says "red" after
# is, was or get; past tense elsewhere is left to the engine.
LEXICON = {
    "engels": "ˈɛŋɡəlz",
    "yudame": "jˈuːdɑmeɪ",
    "yuda.me": "jˈuːdɑmeɪ",
    "read-only": "ɹˈiːdˈoʊnli",
    "read only": "ɹˈiːd ˈoʊnli",
    "read-write": "ɹˈiːdɹˈaɪt",
    "read-heavy": "ɹˈiːdhˈɛvi",
    "read access": "ɹˈiːd ˈæksɛs",
    "read permission": "ɹˈiːd pɚmˈɪʃən",
    "read permissions": "ɹˈiːd pɚmˈɪʃənz",
}
READ = {k for k in LEXICON if k.startswith("read")}  # whole words; names may sit inside a word, as in valorengels
NAMES = re.compile(
    r"\b(?P<read>"
    + "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in sorted(READ - {"read only"}, key=len, reverse=True))
    + r")\b"
    # spaced "read only" only after a form of be: "I read only the summary" is past tense
    r"|(?P<be>\b(?:is|are|was|were|be|been|being)\s+|(?<=\w)['’](?:s|re)\s+)(?P<readonly>read\s+only)\b"
    r"|(?P<name>" + "|".join(re.escape(k) for k in sorted(set(LEXICON) - READ, key=len, reverse=True)) + r")(?P<pos>['’]s)?"
    r"|(?<=\w)\.(?=\w)",  # a dot inside a domain, said "dot"
    re.IGNORECASE,
)
# Words Gemini's voice says wrong (Yudame came out "Udemy", 2026-11-30; "Yoo-dah-may"
# still did in 4 of 9 mentions in Alnilam, where "Yoodah May" never did in 18, 2026-12-17), respelled
# in the text sent to it only: the model takes no phonemes and refuses a system
# instruction. Matched anywhere, as LEXICON's names are. Valor's calls
# (core/call.py in Valor's repo) speak through the same table.
GEMINI_SAYS = {"yudame": "Yoodah May"}
GEMINI_NAMES = re.compile("|".join(map(re.escape, GEMINI_SAYS)), re.IGNORECASE)


def respell(text: str) -> str:
    """`text` as sent to Gemini's voice: each GEMINI_SAYS word in its spelling."""
    return GEMINI_NAMES.sub(lambda m: GEMINI_SAYS[m.group().lower()], text)


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return round(float(out.stdout.strip()), 3)


def to_format(wav: Path, out: Path) -> None:
    """Transcode a WAV to whatever the output extension asks for."""
    if out.suffix.lower() == ".wav":
        shutil.move(wav, out)
        return
    codec = {
        ".m4a": ["-c:a", "aac", "-b:a", "128k"],
        ".mp3": ["-c:a", "libmp3lame", "-q:a", "3"],
        ".ogg": ["-c:a", "libopus", "-b:a", "48k"],
    }.get(out.suffix.lower())
    if codec is None:
        sys.exit(f"Error: unsupported output extension {out.suffix} (use .wav, .m4a, .mp3 or .ogg)")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), *codec, str(out)], check=True)
    wav.unlink()


def splice(text: str, phonemize) -> str | None:
    """Phonemes for `text` with each LEXICON word said as listed, or None when
    no word occurs. `phonemize` strips its input, as kokoro's does, so the
    spaces around each piece are put back here."""
    out, plain, found = [], [], False

    def flush() -> None:
        piece = "".join(plain)
        plain.clear()
        if not piece.strip():
            out.append(" " if piece else "")
            return
        core = piece.strip()
        sound = core if re.fullmatch(r"[^\w\s]+", core) else phonemize(core)
        out.append((" " if piece[0].isspace() else "") + sound + (" " if piece[-1].isspace() else ""))

    at = 0
    for m in NAMES.finditer(text):
        plain.append(text[at : m.start()])
        at = m.end()
        if m.group("be"):
            plain.append(m.group("be"))
        word = m.group("name") or m.group("read") or m.group("readonly")
        if not word:
            plain.append(" dot ")
            continue
        found = True
        flush()
        sound = LEXICON[" ".join(word.lower().split())]
        if m.group("pos"):
            sound += "ᵻz" if sound.endswith(("s", "z")) else "z"
        if out and out[-1] and not out[-1].endswith(" "):
            out.append(" ")  # a name glued to the word before it, as in valorengels
        out.append(sound)
        if text[at : at + 1].isalnum():
            out.append(" ")
    plain.append(text[at:])
    flush()
    return re.sub(" +", " ", "".join(out)).strip() if found else None


class Kokoro:
    name = "kokoro"

    def __init__(self, voice: str):
        model, voices = MODELS / "kokoro-v1.0.onnx", MODELS / "voices-v1.0.bin"
        if not (model.exists() and voices.exists()):
            raise RuntimeError(
                f"Kokoro models missing in {MODELS}; download kokoro-v1.0.onnx and voices-v1.0.bin from {MODEL_URL}"
            )
        from kokoro_onnx import Kokoro as K  # imported late so `say` still works if this fails

        self.k, self.voice = K(str(model), str(voices)), voice or DEFAULT_KOKORO_VOICE
        self.lang = "en-gb" if self.voice.startswith("b") else "en-us"

    def wav(self, text: str, path: Path) -> None:
        import soundfile as sf

        phonemes = splice(text, lambda t: self.k.tokenizer.phonemize(t, self.lang))
        if phonemes is None:
            samples, rate = self.k.create(text, voice=self.voice, speed=1.0, lang=self.lang)
        else:
            samples, rate = self.k.create(phonemes, voice=self.voice, speed=1.0, lang=self.lang, is_phonemes=True)
        sf.write(str(path), samples, rate)


class Refused(Exception):
    """Google refused the key (`refused`): no retry helps until whoever owns it acts."""


def refused(code: int, detail: str) -> bool:
    if code == 402 or "spending cap" in detail.lower():
        return True
    return "RESOURCE_EXHAUSTED" in detail and bool(LONG_QUOTA.search(detail))


class Gemini:
    name = "gemini"

    def __init__(self, voice: str):
        self.key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not self.key:
            raise RuntimeError("no GEMINI_API_KEY or GOOGLE_API_KEY")
        self.voice = voice or DEFAULT_GEMINI_VOICE

    def wav(self, text: str, path: Path) -> None:
        body = json.dumps({
            "contents": [{"parts": [{"text": respell(text)}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voice}}},
            },
        }).encode()  # fmt: skip
        why = ""
        for attempt in range(GEMINI_TRIES):
            if attempt:
                print(f"tts: gemini {why}, retry {attempt} in {wait:g}s", file=sys.stderr)
                time.sleep(wait)
            req = urllib.request.Request(
                GEMINI_URL.format(model=GEMINI_MODEL),
                data=body,
                headers={"Content-Type": "application/json", "x-goog-api-key": self.key},
            )
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    got = json.load(r)
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")
                if refused(e.code, detail):
                    raise Refused(f"HTTP {e.code}: {detail[:500]}")
                if e.code != 429 and e.code < 500:
                    sys.exit(f"Error: gemini TTS refused ({e.code}): {detail[:500]}")
                why, wait = f"HTTP {e.code}", retry_delay(detail, attempt)
                continue
            parts = (got.get("candidates") or [{}])[0].get("content", {}).get("parts") or []
            audio = next((p["inlineData"] for p in parts if p.get("inlineData", {}).get("data")), None)
            if audio is None:
                why, wait = "returned no audio", retry_delay("", attempt)
                continue
            data = base64.b64decode(audio["data"])
            if data[:4] == b"RIFF":
                # A whole WAV (mimeType audio/wav), with a C2PA provenance chunk after its samples
                # that played as static when written as samples: keep only its data chunk.
                with wave.open(io.BytesIO(data)) as r:
                    channels, width, hz = r.getnchannels(), r.getsampwidth(), r.getframerate()
                    data = r.readframes(r.getnframes())
            else:  # raw 16-bit mono PCM, at the rate the mimeType names
                rate = re.search(r"rate=(\d+)", audio.get("mimeType", ""))
                channels, width, hz = 1, 2, int(rate.group(1)) if rate else 24000
            with wave.open(str(path), "wb") as w:
                w.setnchannels(channels)
                w.setsampwidth(width)
                w.setframerate(hz)
                w.writeframes(data)
            return
        sys.exit(f"Error: gemini TTS failed after {GEMINI_TRIES} tries ({why})")


def retry_delay(detail: str, attempt: int) -> float:
    """The wait a rate-limit error asks for (its RetryInfo `retryDelay`), else 2, 4, 8 s."""
    m = re.search(r'"retryDelay":\s*"([\d.]+)s"', detail)
    return float(m.group(1)) if m else float(2 ** (attempt + 1))


class Say:
    name = "say"

    def __init__(self, voice: str):
        if not shutil.which("say"):
            raise RuntimeError("macOS `say` not found")
        self.voice = voice or DEFAULT_SAY_VOICE

    def wav(self, text: str, path: Path) -> None:
        subprocess.run(["say", "-v", self.voice, "-o", str(path), "--data-format=LEI16@24000", text], check=True)


def owner(voice: str):
    """The engine a voice name belongs to: Kokoro's have an underscore, Gemini's
    are its listed names, any other is a `say` voice; no name is anyone's."""
    if not voice:
        return None
    return Gemini if voice in GEMINI_VOICES else Kokoro if "_" in voice else Say


def engine(choice: str, voice: str):
    errors = []
    auto = [Gemini, Kokoro, Say] if owner(voice) is Gemini else [Kokoro, Say]
    for cls in {"gemini": [Gemini], "kokoro": [Kokoro], "say": [Say], "auto": auto}[choice]:
        try:
            # A voice name belongs to one engine; the others use their own default.
            return cls(voice if owner(voice) in (cls, None) else "")
        except Exception as e:  # noqa: BLE001 - any failure means try the next engine
            errors.append(f"{cls.name}: {e}")
            print(f"tts: {cls.name} unavailable ({e}), trying next engine", file=sys.stderr)
    sys.exit("Error: no TTS engine available. " + "; ".join(errors))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="text for a single clip")
    src.add_argument("--scenes", type=Path, help='JSON list of {"id", "text"}')
    p.add_argument("--out", type=Path, help="single-clip output (.wav, .m4a, .mp3, .ogg)")
    p.add_argument("--out-dir", type=Path, help="scene mode output directory")
    p.add_argument("--engine", choices=["auto", "gemini", "kokoro", "say"], default="auto")
    p.add_argument(
        "--voice",
        default=os.environ.get("YUDAME_TTS_VOICE", ""),
        help=f"Kokoro voice (default {DEFAULT_KOKORO_VOICE}), Gemini voice ({DEFAULT_GEMINI_VOICE}, ...) "
        f"or `say` voice (default {DEFAULT_SAY_VOICE}); default $YUDAME_TTS_VOICE",
    )
    a = p.parse_args()

    if a.text is not None and not a.out:
        p.error("--out is required with --text")
    if a.scenes is not None and not a.out_dir:
        p.error("--out-dir is required with --scenes")
    tts = engine(a.engine, a.voice)
    try:
        print(json.dumps(render(tts, a)))
    except Refused as e:
        if a.engine != "auto":
            sys.exit(f"Error: Google refused the Gemini key ({e})")
        print(f"tts: gemini refused the key ({str(e)[:300]}), falling back", file=sys.stderr)
        # Every clip again, by the engine with no Gemini voice, so one video keeps one voice.
        print(json.dumps(render(engine("auto", ""), a)))


def render(tts, a) -> dict:
    """The clip or every scene by `tts`; the JSON result, naming the engine and voice."""
    if a.text is not None:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "clip.wav"
            tts.wav(a.text, wav)
            to_format(wav, a.out)
        return {"path": str(a.out), "seconds": duration(a.out), "engine": tts.name, "voice": tts.voice}
    a.out_dir.mkdir(parents=True, exist_ok=True)
    scenes = json.loads(a.scenes.read_text())
    manifest = {"engine": tts.name, "voice": tts.voice, "scenes": []}
    for s in scenes:
        path = a.out_dir / f"{s['id']}.wav"
        tts.wav(s["text"], path)
        manifest["scenes"].append({"id": s["id"], "file": path.name, "seconds": duration(path), "text": s["text"]})
    (a.out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    main()
