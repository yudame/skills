"""present/tts.py picks the engine a voice belongs to, and its Gemini engine
speaks through Google's API, with no network, key or model: the network, the
Kokoro models and `say` are stood in for.

    python3 tests/check_tts_engine.py
"""

import base64
import importlib.util
import io
import json
import os
import sys
import tempfile
import urllib.error
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("tts", ROOT / "plugins/yudame/skills/present/tts.py")
tts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tts)

FAILED = []


def check(name, got, want):
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}: got {got!r}, want {want!r}")


def setup(key=None, google=None, kokoro=True, say=True):
    """The environment: which keys are set, whether Kokoro's models and `say` are there."""
    for k, v in (("GEMINI_API_KEY", key), ("GOOGLE_API_KEY", google)):
        os.environ.pop(k, None)
        if v:
            os.environ[k] = v

    def kokoro_init(self, voice):
        if not kokoro:
            raise RuntimeError("Kokoro models missing")
        self.voice = voice or tts.DEFAULT_KOKORO_VOICE

    tts.Kokoro.__init__ = kokoro_init
    tts.shutil.which = lambda cmd: "/usr/bin/say" if say else None


def picked(choice, voice):
    e = tts.engine(choice, voice)
    return e.name, e.voice


# Engine choice under auto.
setup(key="k")
check("gemini voice with a key", picked("auto", "Alnilam"), ("gemini", "Alnilam"))
setup(google="g")
check("GOOGLE_API_KEY alone", picked("auto", "Alnilam"), ("gemini", "Alnilam"))
setup()
check("gemini voice, no key: Kokoro's default", picked("auto", "Alnilam"), ("kokoro", "am_michael"))
setup(kokoro=False)
check("gemini voice, no key, no Kokoro: say's default", picked("auto", "Alnilam"), ("say", "Daniel"))
setup(key="k")
check("a Kokoro voice never reaches Gemini", picked("auto", "bf_emma"), ("kokoro", "bf_emma"))
check("a say voice never reaches Gemini", picked("auto", "Daniel"), ("kokoro", "am_michael"))
check("no voice is Kokoro's default, as before", picked("auto", ""), ("kokoro", "am_michael"))
setup(key="k", kokoro=False)
check("a say voice, no Kokoro", picked("auto", "Daniel"), ("say", "Daniel"))
check("a Kokoro voice, no Kokoro: say's default", picked("auto", "bf_emma"), ("say", "Daniel"))
check("--engine gemini with no voice", picked("gemini", ""), ("gemini", "Alnilam"))
check("--engine gemini with a Kokoro voice", picked("gemini", "am_michael"), ("gemini", "Alnilam"))
setup()
try:
    tts.engine("gemini", "Alnilam")
    check("--engine gemini with no key exits", "returned", "exit")
except SystemExit as e:
    check("--engine gemini with no key exits", "no TTS engine" in str(e), True)


# The voice default comes from YUDAME_TTS_VOICE; --voice overrides it.
def run_main(argv, env_voice):
    seen = {}
    old_engine, old_argv = tts.engine, sys.argv
    def engine(choice, voice):
        seen["voice"] = voice
        sys.exit(0)

    tts.engine = engine
    os.environ.pop("YUDAME_TTS_VOICE", None)
    if env_voice:
        os.environ["YUDAME_TTS_VOICE"] = env_voice
    sys.argv = ["tts.py", "--text", "hi", "--out", "x.ogg", *argv]
    try:
        tts.main()
    except SystemExit:
        pass
    finally:
        tts.engine, sys.argv = old_engine, old_argv
        os.environ.pop("YUDAME_TTS_VOICE", None)
    return seen.get("voice")


check("YUDAME_TTS_VOICE is the default", run_main([], "Alnilam"), "Alnilam")
check("--voice overrides it", run_main(["--voice", "bf_emma"], "Alnilam"), "bf_emma")
check("neither: no voice", run_main([], None), "")


# The Gemini engine: the request, the WAV it writes, and retries.
class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def audio(pcm, mime="audio/L16;codec=pcm;rate=24000"):
    part = {"inlineData": {"mimeType": mime, "data": base64.b64encode(pcm).decode()}}
    return Reply(json.dumps({"candidates": [{"content": {"parts": [part]}}]}).encode())


def limited(delay=None):
    detail = {"error": {"code": 429, "details": [{"retryDelay": delay}] if delay else []}}
    return urllib.error.HTTPError("u", 429, "Too Many Requests", {}, io.BytesIO(json.dumps(detail).encode()))


def speak(replies, voice="Alnilam", text="Hi."):
    """Gemini speaks `text` with each reply in turn; returns the requests, the waits and the WAV."""
    sent, waits = [], []
    replies = list(replies)

    def urlopen(req, timeout):
        sent.append((req.full_url, {k.lower(): v for k, v in req.header_items()}, json.loads(req.data)))
        got = replies.pop(0)
        if isinstance(got, Exception):
            raise got
        return got

    tts.urllib.request.urlopen, tts.time.sleep = urlopen, waits.append
    setup(key="k")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "c.wav"
        try:
            tts.Gemini(voice).wav(text, path)
        except SystemExit as e:
            return sent, waits, str(e)
        with wave.open(str(path)) as w:
            return sent, waits, (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.readframes(10**6))


pcm = bytes(range(200)) * 4
sent, waits, got = speak([audio(pcm)])
url, headers, body = sent[0]
check("the model", url.endswith(f"/models/{tts.GEMINI_MODEL}:generateContent"), True)
check("the key in a header, not the URL", (headers.get("x-goog-api-key"), "k" in url.split("models")[1]), ("k", False))
check("the voice", body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"], "Alnilam")
check("the text", body["contents"][0]["parts"][0]["text"], "Hi.")
check("a 24 kHz mono 16-bit WAV of the PCM", got, (1, 2, 24000, pcm))
check("no wait", waits, [])
check("the rate from the reply", speak([audio(pcm, "audio/L16;codec=pcm;rate=16000")])[2][2], 16000)
check("24 kHz when the reply has none", speak([audio(pcm, "audio/L16")])[2][2], 24000)
sent, waits, got = speak([limited("23s"), audio(pcm)])
check("a 429 waits its retryDelay, then speaks", (len(sent), waits, got[3]), (2, [23.0], pcm))
sent, waits, got = speak([audio(b"", "audio/L16"), Reply(b'{"candidates": []}'), audio(pcm)])
check("no audio is retried with backoff", (len(sent), waits, got[3]), (3, [2.0, 4.0], pcm))
sent, waits, got = speak([limited()] * tts.GEMINI_TRIES)
check("every try failing exits", (len(sent), "failed after" in got), (tts.GEMINI_TRIES, True))
# Yudame said YOO-dah-meh: respelled in the text Gemini is sent, nowhere else.
for said, sent_as in [
    ("This is Valor from Yudame.", "This is Valor from Yoo-dah-may."),
    ("Yudame Tools and Yudame Research are ours.", "Yoo-dah-may Tools and Yoo-dah-may Research are ours."),
    ("YUDAME's plan, in yudame/skills.", "Yoo-dah-may's plan, in Yoo-dah-may/skills."),
    ("Engels at yuda.me, nothing else.", "Engels at yuda.me, nothing else."),
]:
    check(f"Gemini is sent {said!r} as {sent_as!r}", speak([audio(pcm)], text=said)[0][0][2]["contents"][0]["parts"][0]["text"], sent_as)
check("Kokoro's lexicon still says Yudame as listed", tts.splice("Yudame.", lambda t: t), "jˈuːdɑmeɪ.")
bad = urllib.error.HTTPError("u", 400, "Bad Request", {}, io.BytesIO(b'{"error": "API key not valid"}'))
sent, waits, got = speak([bad])
check("a refused key exits at once, saying why", (len(sent), "API key not valid" in got), (1, True))

print(f"{len(FAILED)} failing")
sys.exit(1 if FAILED else 0)
