#!/usr/bin/env python3
"""Build every sound (music, sfx, voice, air) of Tusk & Tide from manifest.json.

Sources, per manifest entry ("source"):
  music   ElevenLabs POST /v1/music
  sfx     ElevenLabs POST /v1/sound-generation
  synth   made here with numpy, free (see SYNTHS)
  recorded  a real recording kept in tools/audio/recordings, free ("credit" says whose)

Raw API downloads are cached in tools/audio/raw (git-ignored), so changing only the
post-processing costs nothing. Existing outputs are skipped.

  python3 tools/audio/generate.py                    # make what is missing
  python3 tools/audio/generate.py --only boss,coin   # just these ids
  python3 tools/audio/generate.py --force            # redo post-processing from cached raw
  python3 tools/audio/generate.py --reroll --only x  # pay for a new take of x
  python3 tools/audio/generate.py --dry-run          # show the plan and estimated credits
  python3 tools/audio/generate.py --check            # verify the outputs only

Needs python3, numpy, and ffmpeg with libvorbis. ELEVENLABS_API_KEY is optional: leave it
unset where a proxy adds the key.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
VOICE_LUFS = -17
RECORDINGS = HERE / "recordings"
OUT = HERE.parent.parent / "godot" / "assets" / "audio"
API = "https://api.elevenlabs.io/v1"
SR = 44100
# Credits per second of audio, measured in December 2026.
COST = {"music": 30, "sfx": 40}
# Vorbis quality of each kind. Background sounds are quiet noise: a low one is enough.
KINDS = {"music": 4, "sfx": 5, "voice": 5, "air": 1}


# ---------------------------------------------------------------- API

def request(path, body=None, kind="application/json"):
    headers = {"content-type": kind}
    if os.environ.get("ELEVENLABS_API_KEY"):
        headers["xi-api-key"] = os.environ["ELEVENLABS_API_KEY"]
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    req = urllib.request.Request(f"{API}/{path}", data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def subscription():
    """(credits left, plan limit) according to the API. This can lag minutes behind what was really spent."""
    for attempt in range(6):
        try:
            s = json.loads(request("user/subscription"))
            return s["character_limit"] - s["character_count"], s["character_limit"]
        except urllib.error.HTTPError as err:
            if err.code != 429 or attempt == 5:
                raise
            time.sleep(10 * (attempt + 1))


def ledger(limit):
    """Our own record of the last day's paid requests: [time, credits reported before it, estimate, plan limit].

    Rows from before a change of plan say nothing about the present balance, so they are left out.
    """
    path = RAW / "ledger.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    return [r for r in rows if r[0] > time.time() - 86400 and r[3:] == [limit]]


def remaining():
    """The most pessimistic reading of the reported figure and our own ledger."""
    (left, limit), spent = subscription(), 0
    for _, before, cost, _ in reversed(ledger(limit)):
        spent += cost
        left = min(left, before - spent)
    return left


def record(cost):
    RAW.mkdir(exist_ok=True)
    left, limit = subscription()
    rows = ledger(limit) + [[time.time(), left, cost, limit]]
    (RAW / "ledger.json").write_text(json.dumps(rows))


def estimate(e):
    return int(np.ceil(COST.get(e["source"], 0) * e.get("seconds", 0)))


def download(e, style, floor):
    """Fetch the raw take, refusing if it could take the account below `floor` credits."""
    left = remaining()
    if left - estimate(e) < floor:
        sys.exit(f"STOP: {left} credits left, {e['id']} needs ~{estimate(e)}, floor is {floor}")
    if e["source"] == "music":
        path = "music?output_format=mp3_44100_128"
        body = {"prompt": f"{e['prompt']} {style['music']}", "music_length_ms": int(e["seconds"] * 1000),
                "force_instrumental": True}
        if "model" in e:
            body["model_id"] = e["model"]
    else:
        path = "sound-generation?output_format=mp3_44100_128"
        body = {"text": f"{e['prompt']}, {style[e.get('style', e['kind'])]}", "duration_seconds": e["seconds"],
                "prompt_influence": e.get("prompt_influence", 0.5)}
        if e["kind"] == "air":
            body |= {"loop": True, "model_id": "eleven_text_to_sound_v2"}
    for attempt in range(4):
        try:
            # Recorded first, so a failed request counts too: it may still have been charged.
            record(estimate(e))
            audio = request(path, body)
            break
        except urllib.error.HTTPError as err:
            print(f"  {e['id']}: HTTP {err.code} {err.read()[:300]!r}")
            if err.code != 429 or attempt == 3:
                raise
            time.sleep(15 * (attempt + 1))
            if remaining() - estimate(e) < floor:
                sys.exit("STOP: credit floor reached while retrying")
    RAW.mkdir(exist_ok=True)
    (RAW / f"{e['id']}.mp3").write_bytes(audio)


def free(e):
    return e["source"] in ("synth", "recorded")


def take(e):
    """The file a sound is made from."""
    return (RECORDINGS if e["source"] == "recorded" else RAW) / f"{e['id']}.mp3"


# ---------------------------------------------------------------- audio helpers

def decode(path, channels):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels),
                        "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, channels).astype(np.float64)


def encode(x, path, quality):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]),
                    "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                    "-c:a", "libvorbis", "-q:a", str(quality), str(path)],
                   input=x.astype(np.float32).tobytes(), check=True)


def lufs(x):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]),
                        "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", r.stderr.decode())[-1])


def lufs_short(x):
    """Loudness of a sound that may be shorter than the 400 ms the meter needs."""
    return lufs(np.concatenate([x, np.zeros((max(0, SR // 2 - len(x)), x.shape[1]))]))


def db(v):
    return 20 * np.log10(max(v, 1e-9))


def rms_frames(x, size):
    m = x.mean(axis=1)
    n = len(m) // size
    return np.sqrt((m[:n * size].reshape(n, size) ** 2).mean(axis=1) + 1e-12)


def trim(x, threshold_db):
    """Cut leading and trailing audio below threshold (relative to the peak), then de-click the ends."""
    size = SR // 200
    env = np.abs(x).max(axis=1)
    env = env[:len(env) // size * size].reshape(-1, size).max(axis=1)
    loud = np.nonzero(env > env.max() * 10 ** (threshold_db / 20))[0]
    return x[max(0, loud[0] - 1) * size:(loud[-1] + 2) * size].copy()


def fade(x, seconds_in, seconds_out):
    a, b = max(1, int(SR * seconds_in)), min(len(x), max(1, int(SR * seconds_out)))
    x[:a] *= np.linspace(0, 1, a)[:, None]
    x[-b:] *= (np.cos(np.linspace(0, np.pi, b)) * 0.5 + 0.5)[:, None]
    return x


def highpass(x, hz):
    """Remove rumble nobody can hear but which would use up the peak level (manifest "highpass", in Hz)."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    gain = 1 / np.sqrt(1 + (hz / np.maximum(f, 1e-3)) ** 8)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * gain[:, None], len(x), axis=0)


def soft_limit(x, ceiling=0.84, knee=0.6):
    """Memoryless limiter: it cannot disturb a loop seam."""
    a = np.abs(x)
    over = knee + (ceiling - knee) * np.tanh((a - knee) / (ceiling - knee))
    return np.sign(x) * np.where(a > knee, over, a)


def tame(x, crest_db=18):
    """Limit lone spikes until peak/rms is at most crest_db, so crackles and taps are not too quiet."""
    for _ in range(12):
        x = x / np.abs(x).max()
        if -db(np.sqrt((x ** 2).mean())) <= crest_db:
            break
        x = soft_limit(x * 1.35, 0.99, 0.5)
    return x


def to_loudness(x, target):
    x = x * 10 ** ((target - lufs(x)) / 20)
    x = soft_limit(x)
    return soft_limit(x * 10 ** ((target - lufs(x)) / 20))


# ---------------------------------------------------------------- loops

HOP = 512
LENGTH_BONUS = 0.01  # similarity given up per second of music kept


def features(x):
    """Log spectra in ~48 log-spaced bands every HOP samples: captures both beat and harmony."""
    m, n = x.mean(axis=1), 4096
    count = (len(m) - n) // HOP
    edges = np.unique(np.geomspace(4, n // 2, 49).astype(int))
    out = np.empty((count, len(edges) - 1))
    win = np.hanning(n)
    for i in range(count):
        s = np.abs(np.fft.rfft(m[i * HOP:i * HOP + n] * win))
        out[i] = np.log(np.add.reduceat(s, edges)[:len(edges) - 1] + 1e-2)
    return out - out.mean(axis=0)


def find_loop(x):
    """The two most alike moments (in samples) near the head and tail."""
    # Drop a quiet intro and a final fade or ring-out.
    size = SR // 4
    env = np.convolve(rms_frames(x, size), np.ones(4) / 4, "same")
    solid = np.nonzero(env > np.median(env) * 0.5)[0]
    start = max(0, solid[0] - 1) * size
    x = x[start:(solid[-1] + 1) * size]
    f = features(x)
    w = int(2.0 * SR / HOP)
    head = range(0, int(8 * SR / HOP), 2)
    last = len(f) - w - 1
    best = (-9, 0, 0)
    for s in head:
        a = f[s:s + w]
        a = a / np.linalg.norm(a)
        for e in range(max(s + w, last - int(10 * SR / HOP)), last):
            b = f[e:e + w]
            score = (a * b).sum() / np.linalg.norm(b)
            score += LENGTH_BONUS * (e - s) * HOP / SR  # mild preference for keeping more music
            if score > best[0]:
                best = (score, s * HOP, e * HOP)
    return start + best[1], start + best[2]


def make_loop(x, xfade=1.0, at=None):
    """Find the two most alike moments near the head and tail, and crossfade the tail into the head there.

    The file ends on the samples that lead into its own first sample, so the wrap is continuous.
    `at` (manifest "loop": [start, end], seconds in the raw take) names the two moments instead: for a piece that
    swells and settles, or one whose best match is not a whole number of phrases.
    """
    xf = int(SR * xfade)
    s, e = (int(SR * t) for t in at) if at else find_loop(x)
    # Refine to the sample: align waveforms within +-25 ms.
    m = x.mean(axis=1)
    r = SR // 40
    a, b = m[s:s + xf], m[max(0, e - r):e + xf + r]
    size = 1 << (len(b) + len(a)).bit_length()
    corr = np.fft.irfft(np.fft.rfft(b, size) * np.conj(np.fft.rfft(a, size)), size)[:len(b) - len(a) + 1]
    e = max(0, e - r) + int(np.argmax(corr))
    body = x[s + xf:e + xf].copy()
    t = np.linspace(0, 1, xf, endpoint=False)[:, None]
    a, b = x[s:s + xf], body[-xf:]
    c = float(np.clip((a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-12), 0, 1))
    # Equal power for unrelated audio, equal gain for identical audio.
    gain = 1 / np.sqrt(t ** 2 + (1 - t) ** 2 + 2 * c * t * (1 - t))
    body[-xf:] = (b * (1 - t) + a * t) * gain
    print(f"  loop {s / SR:.2f}s -> {e / SR:.2f}s, wave corr {c:.2f}")
    return body


def seam(x):
    """(sample step at the wrap / the 99.9th percentile step, level change in dB over 250 ms each side)."""
    step = np.abs(np.diff(x, axis=0)).max(axis=1)
    k = SR // 4
    level = db(np.sqrt((x[:k] ** 2).mean())) - db(np.sqrt((x[-k:] ** 2).mean()))
    return float(np.abs(x[0] - x[-1]).max() / (np.percentile(step, 99.9) + 1e-9)), float(level)


def lift_seam(x, gain_db, seconds=0.6):
    """Raise a dip just before the loop point (manifest "seam_lift", in dB), so the restart does not jump out.

    A smooth bump centred on the last 250 ms; it wraps round the end, so the gain is continuous there.
    """
    n = int(SR * seconds)
    at = (np.arange(n) - n // 2 - SR // 8) % len(x)
    x = x.copy()
    x[at] *= 10 ** (gain_db * np.hanning(n) / 20)[:, None]
    return x


# ---------------------------------------------------------------- longer pieces: a loop (A), then new parts

LONG_MODEL = "music_v2_5"
LONG_STYLES = ["seamless continuation of the same piece",
               "same instruments, same players, same room and same loudness as before",
               "clean retro video game mix", "instrumental"]
LONG_NOT = ["vocals", "lyrics", "fade out", "ending", "silence", "stops and breaks", "tempo change", "key change",
            "final chord", "drum fill solo"]


def long_take(e):
    return RAW / f"{e['id']}_long.mp3"


def long_estimate(e):
    """Uploading a loop is charged like making it, and so is the whole piece that comes back."""
    a = e.get("seconds", 0)
    return int(np.ceil(COST["music"] * a * (2 + (sum(p["beats"] for p in e["long"]["parts"]) + 8) / e["long"]["beats"])))


def download_long(e, a, floor):
    """Have the loop `a` continued: it is uploaded, kept, and followed by the new parts and its own first 8 beats."""
    if remaining() - long_estimate(e) < floor:
        sys.exit(f"STOP: {e['id']} needs ~{long_estimate(e)} for its new parts, floor is {floor}")
    record(long_estimate(e))
    wav = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-f", "wav", "-"],
                         input=a.astype("<f4").tobytes(), capture_output=True, check=True).stdout
    edge = "tusk-and-tide-loop"
    form = (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="loop.wav"\r\n'
            "Content-Type: audio/wav\r\n\r\n").encode() + wav + f"\r\n--{edge}--\r\n".encode()
    song = json.loads(request("music/upload", form, f"multipart/form-data; boundary={edge}"))["song_id"]
    ms = 1000 * len(a) / SR / e["long"]["beats"]
    chunks = [{"song_id": song, "range": {"start_ms": 0, "end_ms": round(1000 * len(a) / SR)}}]
    chunks += [{"text": "[Instrumental]", "duration_ms": round(p["beats"] * ms), "positive_styles": p["styles"] + LONG_STYLES,
                "negative_styles": LONG_NOT, "context_adherence": p.get("adherence", "high")} for p in e["long"]["parts"]]
    chunks.append({"song_id": song, "range": {"start_ms": 0, "end_ms": round(8 * ms)}})
    long_take(e).write_bytes(request("music?output_format=mp3_44100_192",
                                     {"composition_plan": {"chunks": chunks}, "model_id": LONG_MODEL}))


def onsets(m, hop=44):
    """What begins when, in 24 bands, every millisecond."""
    n, m = 1024, np.concatenate([np.zeros(512), m, np.zeros(512)])
    frames = np.lib.stride_tricks.sliding_window_view(m, n)[::hop]
    s = np.concatenate([np.abs(np.fft.rfft(frames[i:i + 2000] * np.hanning(n), axis=1)) for i in range(0, len(frames), 2000)])
    s, f = np.log1p(s), np.fft.rfftfreq(n, 1 / SR)
    edges = np.geomspace(60, 9000, 25)
    b = np.array([s[:, (f >= lo) & (f < hi + 44)].mean(axis=1) for lo, hi in zip(edges, edges[1:])])
    d = np.zeros_like(b)
    d[:, 16:-16] = np.maximum(b[:, 32:] - b[:, :-32], 0)
    return d - d.mean(axis=1, keepdims=True)


def locate(part, x, near, within=0.07):
    """The sample of `x` near `near` where `part` begins. The generator re-encodes what it keeps, so the waves
    themselves do not match: the onsets do."""
    lo = near - int(within * SR)
    p, q = onsets(part), onsets(x[lo:near + int(within * SR) + len(part)])
    n = p.shape[1] + q.shape[1]
    c = np.fft.irfft((np.fft.rfft(q, n) * np.conj(np.fft.rfft(p, n))).sum(axis=0), n)[:q.shape[1] - p.shape[1] + 1]
    c /= np.sqrt(np.convolve((q ** 2).sum(axis=0), np.ones(p.shape[1]), "valid")[:len(c)] * (p ** 2).sum() + 1e-9)
    return lo + int(np.argmax(c)) * 44, float(c.max())


def blend(a, b):
    """Crossfade from a to b with a steady level, however alike they are."""
    t = np.linspace(0, 1, len(a), endpoint=False)[:, None]
    c = float(np.clip((a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-12), 0, 1))
    return (a * (1 - t) + b * t) / np.sqrt(t ** 2 + (1 - t) ** 2 + 2 * c * t * (1 - t))


def lengthen(a, x, e, xfade=0.2):
    """A as it always was, then the new parts of the take `x`, which end where A comes again.

    Both joins lie where the take plays A as well, so each crossfade is between two copies of the same bar. The second
    one is at the head of the file: the end runs straight on into it.
    """
    long, beat = e["long"], len(a) / e["long"]["beats"]
    bars, am, xm = int(8 * beat), a.mean(axis=1), x.mean(axis=1)
    delay = int(0.025 * SR)
    end, sure = locate(am[-bars:], xm, len(a) - bars + delay)
    end += bars
    again, sure2 = locate(am[:int(7 * beat)], xm, len(a) + round(sum(p["beats"] for p in long["parts"]) * beat) + delay)
    if min(sure, sure2) < 0.25:
        sys.exit(f"{e['id']}: A is not where it should be in the long take")
    x = x * 10 ** ((lufs(a) - lufs(x[max(0, end - len(a)):end])) / 20)
    # "hold": seconds that A goes on into its own beginning, where the new part starts with a hole.
    hold, xf = int(long.get("hold", 0) * SR), int(xfade * SR)
    out = np.concatenate([a, a[:hold], x[end + hold:again]])
    j = len(a) + hold
    out[j - xf:j] = blend(out[j - xf:j], x[end + hold - xf:end + hold])
    out[:xf] = blend(x[again:again + xf], a[:xf])
    if "levels" in long:  # [[second, dB], ...] of the finished piece
        at, gain = zip(*long["levels"])
        out *= 10 ** (np.interp(np.arange(len(out)) / SR, at, gain) / 20)[:, None]
    print(f"  A {len(a) / SR:.2f}s, whole {len(out) / SR:.2f}s, onsets alike {sure:.2f} and {sure2:.2f}")
    return out


# ---------------------------------------------------------------- background sounds

def wrap(x, xfade=2.0):
    """A loop out of steady noise: the tail fades into the head, with equal power."""
    x = x[int(0.15 * SR):-int(0.15 * SR)]
    n = int(xfade * SR)
    t = np.linspace(0, np.pi / 2, n, endpoint=False)[:, None]
    body = x[n:].copy()
    body[-n:] = body[-n:] * np.cos(t) + x[:n] * np.sin(t)
    return body


def dehum(x):
    """Take the generator's faint steady tones at multiples of 200 Hz down to the level around them. `x` is a loop."""
    f = np.fft.rfft(x, axis=0)
    a, per_hz = np.abs(f).mean(axis=1), len(x) / SR
    for hz in range(200, 16001, 200):
        def band(w):
            return slice(int((hz - w) * per_hz), int((hz + w) * per_hz) + 1)
        gain = np.minimum(1, 1.2 * np.median(a[band(30)]) / np.maximum(a[band(3)], 1e-12))
        f[band(3)] *= gain[:, None]
    return np.fft.irfft(f, len(x), axis=0)


def even_out(x, amount, seconds=2.5):
    """Flatten slow swells of a loop, wrapping round its end."""
    power, n = (x ** 2).mean(axis=1), int(seconds * SR)
    window = np.zeros(len(x))
    window[:n] = np.hanning(n) / np.hanning(n).sum()
    window = np.roll(window, -n // 2)
    env = np.sqrt(np.maximum(np.fft.irfft(np.fft.rfft(power) * np.fft.rfft(window), len(x)), 1e-10))
    return x * np.clip((np.median(env) / env) ** amount, 0.2, 4)[:, None]


# ---------------------------------------------------------------- synth (free sounds)

def note(name):
    """'A4', 'F#5' -> Hz"""
    k = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[name[0]] + ("#" in name)
    return 440 * 2 ** (int(name[-1]) - 4 + k / 12)


def tone(freq, seconds, wave="pulse", decay=8.0, to=None, duty=0.25):
    t = np.arange(int(SR * seconds)) / SR
    f = np.geomspace(freq, to or freq, len(t))
    phase = np.cumsum(f) / SR
    y = np.zeros(len(t))
    # Additive, so nothing aliases.
    for h in range(1, 24):
        amp = {"pulse": 2 / (np.pi * h) * np.sin(np.pi * h * duty),
               "tri": 8 / np.pi ** 2 / h ** 2 * (1 if h % 4 == 1 else -1) if h % 2 else 0,
               "sine": float(h == 1),
               "marimba": {1: 1.0, 4: 0.35, 10: 0.08}.get(h, 0)}[wave]
        if amp:
            y += np.where(f * h < 16000, amp, 0) * np.sin(2 * np.pi * h * phase) \
                * (np.exp(-t * h * 3) if wave == "marimba" else 1)
    return y * np.exp(-t * decay) * np.minimum(1, t / 0.002)


def tune(notes, step, seconds, wave="pulse", decay=8.0, echo=0.0, duty=0.25):
    y = np.zeros(int(SR * (step * len(notes) + seconds + (0.3 if echo else 0))))
    for i, n in enumerate(notes):
        for c in n.split("+"):
            v = tone(note(c), seconds, wave, decay, duty=duty)
            y[int(i * step * SR):][:len(v)] += v
    if echo:
        d = int(0.11 * SR)
        y[d:] += echo * y[:-d]
    return y


SYNTHS = {
    # Tiny wood-and-chip interface ticks.
    "ui_click": lambda: tone(note("D5"), 0.09, "marimba", 35) + 0.25 * tone(note("D6"), 0.09, "pulse", 70),
    "ui_hover": lambda: tone(note("A5"), 0.05, "marimba", 60),
    "ui_back": lambda: tune(["A4", "D4"], 0.055, 0.1, "marimba", 30),
    "ui_error": lambda: tune(["D#3", "D3"], 0.09, 0.14, "pulse", 14, duty=0.5),
    "card_hover": lambda: tone(note("D6"), 0.06, "tri", 55, to=note("E6")),
    "vote": lambda: tune(["D5", "A5"], 0.07, 0.22, "marimba", 14, 0.2),
    "ping": lambda: tune(["A5", "D6"], 0.08, 0.35, "tri", 9, 0.35),
    "emote": lambda: tone(note("G4"), 0.16, "pulse", 10, to=note("D5"), duty=0.5),
    # The game's motif is D F# A G A. These quote it.
    "player_join": lambda: tune(["D5", "F#5", "A5", "G5", "A5"], 0.085, 0.4, "pulse", 9, 0.3),
    "player_leave": lambda: tune(["A5", "G5", "D5"], 0.11, 0.35, "pulse", 9, 0.3),
    "turn_start": lambda: tune(["D5", "F#5", "A5+D6"], 0.075, 0.5, "marimba", 7, 0.25),
    "turn_end": lambda: tune(["A4", "D4+A3"], 0.09, 0.4, "marimba", 9, 0.2),
    "energy": lambda: tune(["D5", "A5", "D6", "F#6"], 0.04, 0.25, "pulse", 13, 0.3, duty=0.125),
}


# ---------------------------------------------------------------- build and check

def build(e, short=False):
    """The finished sound. `short`: of a longer piece only the loop it began as."""
    if e["kind"] == "music":
        x = decode(take(e), 2)
        if e.get("loop"):
            x = make_loop(x, at=e["loop"] if isinstance(e["loop"], list) else None)
            if e.get("seam_lift"):
                x = lift_seam(x, e["seam_lift"])
        else:
            x = fade(trim(x, -48), 0.003, e.get("fade", 1.0))
        x = to_loudness(x, -18)
        if "long" in e and not short:
            x = to_loudness(lengthen(x, decode(long_take(e), 2), e), -18)
        return x
    if e["kind"] == "air":
        x = wrap(highpass(decode(take(e), 2), e.get("highpass", 30)))
        # A loop may start anywhere: "roll" (seconds) moves the start to a calm moment.
        x = np.roll(even_out(dehum(x), e.get("even", 0.7)), -int(e.get("roll", 0) * SR), axis=0)
        return soft_limit(to_loudness(x, -24), 0.6, 0.25)
    if e["kind"] == "voice":
        x = decode(take(e), 1)[int(e.get("start", 0) * SR):]
        x -= x.mean(axis=0)
        # Padded, or the filter would carry the first note round to the end.
        x = highpass(np.concatenate([x, np.zeros((SR, 1))]), e.get("highpass", 40))[:len(x)]
        # Clicks and wails are to be about equally loud, as far as the peak allows.
        x = finish(x, e)
        return x * min(1, 10 ** ((VOICE_LUFS - lufs_short(x)) / 20))
    x = SYNTHS[e["id"]]()[:, None] if e["source"] == "synth" else decode(take(e), 1)[int(e.get("start", 0) * SR):]
    x -= x.mean(axis=0)
    if e.get("highpass"):
        x = highpass(x, e["highpass"])
    x = finish(x, e)
    if "like" in e:  # another take of a sound: as loud as that one, as far as the peak allows
        x = x * 10 ** ((lufs_short(decode(out_path(dict(e, id=e["like"])), 1)) - lufs_short(x)) / 20)
        x = soft_limit(x, 0.68, 0.45)
    return x


def finish(x, e):
    """Trim, tame and fade a short sound, and bring its peak to -3 dB."""
    x = tame(trim(x, -46))
    x = trim(x, e.get("trim", -40))[:int(SR * e.get("max_seconds", 9))]
    x = fade(x, 0.002, min(0.25, len(x) / SR * 0.3))
    return x / np.abs(x).max() * 10 ** (-3 / 20)


def out_path(e):
    return OUT / e["kind"] / f"{e['id']}.ogg"


def check(e):
    """Objective checks of the encoded file. Returns a list of problems."""
    path, bad = out_path(e), []
    if not path.exists():
        return ["missing"]
    music = e["kind"] in ("music", "air")
    x = decode(path, 2 if music else 1)
    sec, peak = len(x) / SR, db(np.abs(x).max())
    line = f"{e['kind']}/{e['id']:<13} {sec:6.2f}s peak {peak:6.1f} dB"
    if peak > -0.1:
        bad.append("clipped")
    if music:
        loud = lufs(x)
        line += f"  {loud:6.1f} LUFS"
        if abs(loud - (-24 if e["kind"] == "air" else -18)) > 1.2:
            bad.append("loudness")
        if e.get("loop") or e["kind"] == "air":
            step, level = seam(x)
            gap = db(rms_frames(x, SR // 2).min())
            line += f"  seam step x{step:.2f} level {level:+.1f} dB  quietest 0.5s {gap:.0f} dB"
            if step > 1.5:
                bad.append("seam click")
            if abs(level) > 9:
                bad.append("seam level jump")
            if gap < -50:
                bad.append("silent gap")
            if sec < 20:
                bad.append("short loop")
    else:
        head = np.argmax(np.abs(x[:, 0]) > 0.05) / SR
        rms = db(np.sqrt((x ** 2).mean()))
        line += f"  rms {rms:6.1f} dB  onset {head * 1000:4.0f} ms"
        if e["kind"] == "voice":
            loud = lufs_short(x)
            line += f"  {loud:6.1f} LUFS"
            if peak > -1.5 or loud > VOICE_LUFS + 1 or (loud < VOICE_LUFS - 1 and peak < -4.2):
                bad.append("level")
        elif "like" in e:
            off = lufs_short(x) - lufs_short(decode(out_path(dict(e, id=e["like"])), 1))
            line += f"  {off:+.1f} LU beside {e['like']}"
            if abs(off) > 3 or peak > -1.2:
                bad.append("level")
        elif abs(peak + 3) > 1.2:
            bad.append("peak level")
        if head > 0.25:
            bad.append("late onset")
        if not 0.02 < sec < 5:
            bad.append("duration")
        if rms < -40:
            bad.append("nearly silent")
    print(line + ("   <-- " + ", ".join(bad) if bad else ""))
    return bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", help="comma-separated ids")
    p.add_argument("--force", action="store_true", help="rebuild outputs (cached raw takes are reused)")
    p.add_argument("--reroll", action="store_true", help="download new takes (needs --only)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--floor", type=int, default=2000, help="never go below this many credits (default 2000)")
    a = p.parse_args()
    if a.reroll and not a.only:
        p.error("--reroll needs --only")
    manifest = json.loads((HERE / "manifest.json").read_text())
    entries = [dict(e, kind=kind, id=i) for kind in KINDS for i, e in manifest[kind].items()]
    if a.only:
        want = set(a.only.split(","))
        if want - {e["id"] for e in entries}:
            p.error(f"unknown ids: {', '.join(sorted(want - {e['id'] for e in entries}))}")
        entries = [e for e in entries if e["id"] in want]
    if not a.check:
        total = 0
        for e in entries:
            if out_path(e).exists() and not (a.force or a.reroll):
                continue
            # A reroll of a longer piece pays for new parts only: what it began as stays.
            paid = not free(e) and ((a.reroll and "long" not in e) or not take(e).exists())
            more = "long" in e and (a.reroll or not long_take(e).exists())
            cost = (estimate(e) if paid else 0) + (long_estimate(e) if more else 0)
            total += cost
            print(f"{e['kind']}/{e['id']}: {e['source']}" + (f", ~{cost} credits" if cost else ", no credits"))
            if a.dry_run:
                continue
            if paid:
                download(e, manifest["style"], a.floor)
            if more:
                download_long(e, build(e, short=True), a.floor)
            x = build(e)
            encode(x, out_path(e), KINDS[e["kind"]])
            if e["kind"] == "sfx" and "like" not in e:  # Vorbis moves the peak of short sounds: measure it and correct
                for _ in range(2):
                    x *= 10 ** (-3 / 20) / np.abs(decode(out_path(e), 1)).max()
                    encode(x, out_path(e), KINDS[e["kind"]])
        print(f"estimated credits: {total}")
        if a.dry_run:
            return
    if sum(bool(check(e)) for e in entries):
        sys.exit("some checks failed")


if __name__ == "__main__":
    main()
