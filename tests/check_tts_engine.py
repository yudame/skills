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
# Gemini's reply since December 2026: mimeType audio/wav, a whole RIFF WAV with a C2PA provenance chunk
# after the data chunk (the 0.16 s of static at the end of every narration clip, 2026-12-09). Only the
# data chunk's samples are written: no header bytes, no C2PA bytes.
def riff(pcm, rate=24000, tail=b"C2PA" + (7751).to_bytes(4, "little") + bytes(range(251)) * 30 + bytes(221) + b"\0"):
    fmt = b"fmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") + (1).to_bytes(2, "little") \
        + rate.to_bytes(4, "little") + (rate * 2).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
    body = b"WAVE" + fmt + b"data" + len(pcm).to_bytes(4, "little") + pcm + tail
    return b"RIFF" + len(body).to_bytes(4, "little") + body


check("a WAV reply with a C2PA chunk: exactly its samples", speak([audio(riff(pcm), "audio/wav")])[2], (1, 2, 24000, pcm))
check("a WAV reply's rate from its header", speak([audio(riff(pcm, 16000), "audio/wav")])[2], (1, 2, 16000, pcm))
sent, waits, got = speak([limited("23s"), audio(pcm)])
check("a 429 waits its retryDelay, then speaks", (len(sent), waits, got[3]), (2, [23.0], pcm))
sent, waits, got = speak([audio(b"", "audio/L16"), Reply(b'{"candidates": []}'), audio(pcm)])
check("no audio is retried with backoff", (len(sent), waits, got[3]), (3, [2.0, 4.0], pcm))
sent, waits, got = speak([limited()] * tts.GEMINI_TRIES)
check("every try failing exits", (len(sent), "failed after" in got), (tts.GEMINI_TRIES, True))
# Yudame said YOO-dah-meh: respelled in the text Gemini is sent, nowhere else.
for said, sent_as in [
    ("This is Valor from Yudame.", "This is Valor from Yoodah May."),
    ("Yudame Tools and Yudame Research are ours.", "Yoodah May Tools and Yoodah May Research are ours."),
    ("YUDAME's plan, in yudame/skills.", "Yoodah May's plan, in Yoodah May/skills."),
    ("Engels at yuda.me, nothing else.", "Engels at yuda.me, nothing else."),
]:
    check(f"Gemini is sent {said!r} as {sent_as!r}", speak([audio(pcm)], text=said)[0][0][2]["contents"][0]["parts"][0]["text"], sent_as)
check("Kokoro's lexicon still says Yudame as listed", tts.splice("Yudame.", lambda t: t), "jˈuːdɑmeɪ.")
bad = urllib.error.HTTPError("u", 400, "Bad Request", {}, io.BytesIO(b'{"error": "API key not valid"}'))
sent, waits, got = speak([bad])
check("a refused key exits at once, saying why", (len(sent), "API key not valid" in got), (1, True))


# A key Google refuses: its spend cap, verbatim as Google sent it on 2026-11-30, or a 402.
CAP = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": (
    "Your project has exceeded its monthly spending cap. Please go to AI Studio at https://ai.studio/spend to "
    "manage your project spend cap. Learn more at https://ai.google.dev/gemini-api/docs/billing#project-spend-caps. ")}}
# Gemini's per-minute rate limit: "quota" and "billing" in its words, and a wait to retry after.
PER_MINUTE = {"error": {
    "code": 429, "status": "RESOURCE_EXHAUSTED",
    "message": "You exceeded your current quota, please check your plan and billing details. For more "
               "information on this error, head to: https://ai.google.dev/gemini-api/docs/rate-limits.",
    "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaMetric": "generativelanguage.googleapis.com/generate_content_paid_tier_input_token_count",
            "quotaId": "GenerateContentPaidTierInputTokensPerModelPerMinute", "quotaValue": "4000000"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "36s"}]}}
PER_DAY = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "You exceeded your current quota.",
                     "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                                  "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel"}]},
                                 {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "40s"}]}}


def http(code, body):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps(body).encode()))


DEPLETED = {"error": {"code": 402, "message": "Your prepayment credits are depleted."}}
check("the cap is refused", tts.refused(429, json.dumps(CAP)), True)
check("a 402 is refused", tts.refused(402, json.dumps(DEPLETED)), True)
check("a day's quota is refused, whatever wait it names", tts.refused(429, json.dumps(PER_DAY)), True)
check("a per-minute 429 is not refused", tts.refused(429, json.dumps(PER_MINUTE)), False)
sent, waits, got = speak([http(429, PER_MINUTE), audio(pcm)])
check("a per-minute 429 waits its retryDelay, then Gemini speaks", (len(sent), waits, got[3]), (2, [36.0], pcm))


def main_run(replies, args, engine_choice="auto", kokoro=True):
    """tts.main with a key and Gemini replying `replies`; Kokoro and say write silence. Its JSON, the requests,
    who spoke each clip, and the exit, if any."""
    sent, spoke = [], []
    main_run.sent = sent
    replies = list(replies)

    def urlopen(req, timeout):
        sent.append(req)
        got = replies.pop(0)
        if isinstance(got, Exception):
            raise got
        return got

    def silent(name):
        def wav(self, text, path):
            spoke.append((name, text))
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000), w.writeframes(b"\0\0" * 10)
        return wav

    tts.urllib.request.urlopen, tts.time.sleep = urlopen, lambda s: None
    tts.Kokoro.wav, tts.Say.wav = silent("kokoro"), silent("say")
    gemini_wav = tts.Gemini.wav

    def gemini(self, text, path):
        gemini_wav(self, text, path)
        spoke.append(("gemini", text))

    tts.Gemini.wav = gemini
    tts.to_format = lambda wav, out: out.write_bytes(wav.read_bytes())
    tts.duration = lambda path: 1.0
    setup(key="k", kokoro=kokoro)
    out, old_argv, old_stdout = io.StringIO(), sys.argv, sys.stdout
    sys.argv, sys.stdout = ["tts.py", "--engine", engine_choice, "--voice", "Alnilam", *args], out
    exited = None
    try:
        tts.main()
    except SystemExit as e:
        exited = str(e)
    finally:
        sys.argv, sys.stdout, tts.Gemini.wav = old_argv, old_stdout, gemini_wav
    lines = out.getvalue().strip().splitlines()
    return (json.loads(lines[-1]) if lines else None), len(sent), spoke, exited


with tempfile.TemporaryDirectory() as tmp:
    clip = ["--text", "Hi.", "--out", f"{tmp}/note.ogg"]
    got, asked, spoke, exited = main_run([http(429, CAP)], clip)
    check("auto, over the cap: one request, Kokoro speaks, the JSON says so",
          (asked, spoke, got["engine"], got["voice"], exited), (1, [("kokoro", "Hi.")], "kokoro", "am_michael", None))
    got, asked, spoke, _ = main_run([http(402, DEPLETED)], clip)
    check("auto, a 402: Kokoro speaks", (asked, got["engine"], got["voice"]), (1, "kokoro", "am_michael"))
    got, asked, spoke, _ = main_run([http(429, CAP)], clip, kokoro=False)
    check("auto, over the cap, no Kokoro: say speaks", (got["engine"], got["voice"]), ("say", "Daniel"))
    got, asked, spoke, _ = main_run([http(429, PER_MINUTE), audio(pcm)], clip)
    check("auto, a per-minute 429: retried, and Gemini speaks", (asked, got["engine"], got["voice"]),
          (2, "gemini", "Alnilam"))
    got, asked, spoke, exited = main_run([http(429, CAP)], clip, engine_choice="gemini")
    check("--engine gemini over the cap exits, saying why", (asked, got, "spending cap" in (exited or "")),
          (1, None, True))
    scenes = Path(tmp) / "scenes.json"
    scenes.write_text(json.dumps([{"id": "a", "text": "One."}, {"id": "b", "text": "Two."}]))
    got, asked, spoke, _ = main_run([audio(pcm), http(429, CAP)], ["--scenes", str(scenes), "--out-dir", f"{tmp}/vo"])
    check("scenes refused on the second: every scene spoken again by Kokoro, the manifest says so",
          (spoke, got["engine"], got["voice"], json.loads((Path(tmp) / "vo/manifest.json").read_text())["engine"]),
          ([("gemini", "One."), ("kokoro", "One."), ("kokoro", "Two.")], "kokoro", "am_michael", "kokoro"))
    scenes.write_text(json.dumps([{"id": "a", "text": "Valor from Yudame."}]))
    got, asked, spoke, _ = main_run([audio(pcm)], ["--scenes", str(scenes), "--out-dir", f"{tmp}/yo"])
    check("Gemini is sent Yoodah May; the JSON, the manifest and the clip's text keep Yudame",
          (json.loads(main_run.sent[0].data)["contents"][0]["parts"][0]["text"], got["scenes"][0]["text"],
           json.loads((Path(tmp) / "yo/manifest.json").read_text())["scenes"][0]["text"], spoke),
          ("Valor from Yoodah May.", "Valor from Yudame.", "Valor from Yudame.", [("gemini", "Valor from Yudame.")]))

print(f"{len(FAILED)} failing")
sys.exit(1 if FAILED else 0)
