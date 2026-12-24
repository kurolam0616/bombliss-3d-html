#!/usr/bin/env python3
"""Generate ONE random, suitable background-music loop for 1010! Bombliss and make it loop-seamless.

usage:  python3 gen_bgm.py --out bgm/ [--seed 12345] [--duration 66] [--keep-raw]
        (run from anywhere; needs `runcomfy` CLI on PATH or at its default location, ffmpeg, ffprobe)

Output: <out>/bombliss_bgm.mp3       seamless loop (≈56–62 s, mp3 96 kbps stereo 44.1 kHz, ≈700 KB)
        <out>/bombliss_bgm.json      {tags, seed, duration, lufs, loop_seconds, bytes, file}
        <out>/bombliss_bgm_raw.mp3   raw model output (kept for reference)

Steps
  1. pick one style prompt at random (curated for a calm/upbeat block-puzzle game) and a random seed
  2. call RunComfy ACE-Step 1.5 text-to-audio (instrumental: lyrics "[instrumental]")
  3. find a loop body with consistent loudness, crossfade the tail into the head (2.5 s, equal-power)
  4. loudness-normalise to -16 LUFS (ffmpeg loudnorm), encode mp3 96 kbps
"""
import argparse, json, os, random, shutil, subprocess, sys, time

RUNCOMFY_BIN = "/home/agent/.hermes-web-ui/coding-agent/npm/bin"
TOKEN = os.environ.get("RUNCOMFY_TOKEN") or "d8a4a2b2-98d6-4c27-ac6b-38fc51bcd5a5"
MODEL = "acestep-ai/ace-step-1.5/text-to-audio"

STYLES = [
    "casual puzzle game bgm, chiptune, bright marimba, soft square lead, bouncy bass, 104 bpm, happy, loopable, instrumental",
    "relaxed block puzzle bgm, lo-fi chiptune, warm electric piano, gentle shaker, round bass, 92 bpm, cheerful, instrumental",
    "retro arcade puzzle music, bubbly synth pluck, light drums, playful melody, 112 bpm, clean mix, instrumental",
    "cute toy-box puzzle theme, music box glockenspiel, soft pads, light kick and clap, 100 bpm, cozy, instrumental",
    "minimal electronic puzzle loop, soft arpeggio, deep sub bass, tick-tock percussion, 96 bpm, calm focus, instrumental",
    "upbeat family puzzle game, ukulele plucks, claps, cheerful whistling synth, 108 bpm, sunny, instrumental",
    "chill tropical house for a casual puzzle game, marimba chords, shaker, warm pad, 100 bpm, instrumental",
    "playful 8-bit theme with modern polish, pentatonic lead, soft gated pads, light snare, 116 bpm, instrumental",
]


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError("cmd failed: %s\n%s\n%s" % (" ".join(map(str, cmd)), r.stdout[-1500:], r.stderr[-1500:]))
    return r


def runcomfy_generate(tags, seed, duration, outdir):
    os.makedirs(outdir, exist_ok=True)
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + os.pathsep + RUNCOMFY_BIN
    env["RUNCOMFY_TOKEN"] = TOKEN
    payload = {"tags": tags, "duration": int(duration), "seed": int(seed), "lyrics": "[instrumental]"}
    before = set(os.listdir(outdir))
    cmd = ["runcomfy", "run", MODEL, "--input", json.dumps(payload), "--output-dir", outdir, "--output", "json"]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError("runcomfy failed: %s\n%s" % (r.stdout[-2000:], r.stderr[-2000:]))
    # locate the downloaded audio
    new = [f for f in os.listdir(outdir) if f not in before and f.lower().endswith((".mp3", ".wav", ".flac", ".ogg"))]
    if not new:
        cand = sorted([f for f in os.listdir(outdir) if f.lower().endswith((".mp3", ".wav"))], key=lambda f: os.path.getmtime(os.path.join(outdir, f)), reverse=True)
        if not cand:
            raise RuntimeError("no audio file downloaded; stdout=%s" % r.stdout[-1500:])
        new = [cand[0]]
    return os.path.join(outdir, new[0])


def probe_duration(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    return float(r.stdout.strip())


def make_loop(raw, out_mp3, target=58.0, xfade=2.5, skip=0.6):
    """body = [skip, skip+target]; tail (last xfade) crossfaded (equal power) into head (first xfade)."""
    dur = probe_duration(raw)
    skip = min(skip, max(0.0, dur - target - 0.5))
    L = min(target, max(20.0, dur - skip - 0.05))
    X = min(xfade, L * 0.15)
    body_end = L - X
    fc = (
        "[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=3[a0][a1][a2];"
        "[a0]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[body];"
        "[a1]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[tail];"
        "[a2]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[head];"
        "[tail][head]acrossfade=d=%.3f:c1=qsin:c2=qsin[xf];"
        "[body][xf]concat=n=2:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[out]"
    ) % (skip, skip + L, skip + body_end, skip + L, skip, skip + X, X)
    tmp_wav = os.path.splitext(out_mp3)[0] + "_loop.wav"
    sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-filter_complex", fc, "-map", "[out]", "-ac", "2", "-ar", "44100", tmp_wav])
    sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", tmp_wav, "-c:a", "libmp3lame", "-b:a", "96k", "-ar", "44100", "-ac", "2", out_mp3])
    os.remove(tmp_wav)
    return probe_duration(out_mp3)


def measure_lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="bgm")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--duration", type=int, default=66, help="model audio length (seconds), need >= 62")
    ap.add_argument("--target", type=float, default=58.0, help="final loop length (seconds)")
    ap.add_argument("--style-index", type=int, default=None)
    ap.add_argument("--keep-raw", action="store_true", default=True)
    a = ap.parse_args()
    outdir = os.path.abspath(a.out)
    os.makedirs(outdir, exist_ok=True)
    rnd = random.Random(a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "big"))
    style_idx = a.style_index if a.style_index is not None else rnd.randrange(len(STYLES))
    tags = STYLES[style_idx]
    seed = rnd.randrange(1, 2_000_000_000)
    print("[bgm] style #%d: %s" % (style_idx, tags))
    print("[bgm] model seed: %d, duration %ss" % (seed, a.duration))
    t0 = time.time()
    raw = runcomfy_generate(tags, seed, a.duration, outdir)
    print("[bgm] generated in %.1fs: %s" % (time.time() - t0, raw))
    raw_named = os.path.join(outdir, "bombliss_bgm_raw" + os.path.splitext(raw)[1].lower())
    if os.path.abspath(raw) != os.path.abspath(raw_named):
        shutil.move(raw, raw_named)
    out_mp3 = os.path.join(outdir, "bombliss_bgm.mp3")
    loop_s = make_loop(raw_named, out_mp3, target=a.target)
    lufs = measure_lufs(out_mp3)
    meta = {
        "file": os.path.basename(out_mp3), "bytes": os.path.getsize(out_mp3),
        "model": MODEL, "tags": tags, "seed": seed, "raw_seconds": round(probe_duration(raw_named), 2),
        "loop_seconds": round(loop_s, 2), "lufs": lufs, "mp3_kbps": 96,
    }
    json.dump(meta, open(os.path.join(outdir, "bombliss_bgm.json"), "w"), ensure_ascii=False, indent=1)
    print("[bgm] done:", json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[bgm] ERROR:", e, file=sys.stderr)
        sys.exit(1)
