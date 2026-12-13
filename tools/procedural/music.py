"""Générateur gratuit de musique chiptune à partir d'une partition JSON.

  python tools/procedural/music.py --score partition.json --out game/assets/audio/music/theme.wav [--loops 2] [--force]
  python tools/procedural/music.py --demo --out logs/runtime/demo.wav     (écrit aussi demo_partition.json à côté)

Format de partition :
{
  "bpm": 120,
  "tracks": [
    {"wave": "square",   "volume": 0.25, "notes": "C5:1 E5:1 G5:1 C6:1 R:2 G5:2"},
    {"wave": "triangle", "volume": 0.35, "notes": "C3:4 A2:4 F2:4 G2:4"},
    {"wave": "noise",    "volume": 0.12, "notes": "D:0.5 R:0.5 S:0.5 R:0.5"}
  ]
}
Notes : <Nom><Octave>[:durée en temps]  (C D E F G A B, dièse avec #, ex. F#4:0.5) ; R = silence.
Piste "noise" : D = grosse caisse, S = caisse claire, H = charleston.
Toutes les pistes sont bouclées sur la longueur de la plus longue : la musique boucle proprement.
"""
import argparse, json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import StudioError, log_generation, out_path, rel, result, run_main
from _audio import RATE, osc, write_wav

SEMI = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
DEMO = {
    "bpm": 132,
    "tracks": [
        {"wave": "square", "volume": 0.22,
         "notes": "E5:0.5 G5:0.5 A5:1 G5:0.5 E5:0.5 D5:1 C5:0.5 D5:0.5 E5:1 D5:2 "
                  "E5:0.5 G5:0.5 A5:1 C6:0.5 B5:0.5 A5:1 G5:0.5 E5:0.5 D5:1 C5:2"},
        {"wave": "triangle", "volume": 0.35, "notes": "C3:2 C3:2 A2:2 A2:2 F2:2 F2:2 G2:2 G2:2"},
        {"wave": "noise", "volume": 0.12, "notes": "D:0.5 H:0.5 S:0.5 H:0.5 " * 8},
    ],
}


def freq(tok: str) -> float:
    name = tok[0].upper()
    if name not in SEMI:
        raise StudioError(f"Note inconnue : {tok}")
    i, acc = 1, 0
    while i < len(tok) and tok[i] in "#b":
        acc += 1 if tok[i] == "#" else -1
        i += 1
    octave = int(tok[i:] or 4)
    n = SEMI[name] + acc + (octave - 4) * 12
    return 440.0 * 2 ** (n / 12)


def parse(notes: str):
    seq = []
    for tok in notes.split():
        name, _, d = tok.partition(":")
        seq.append((name, float(d or 1)))
    return seq


def render_track(tr, bpm, total_beats, rng):
    beat = 60.0 / bpm
    seq = parse(tr["notes"])
    length = sum(d for _, d in seq)
    if length <= 0:
        return []
    out = [0.0] * int(total_beats * beat * RATE)
    vol = float(tr.get("volume", 0.3))
    wave_t = tr.get("wave", "square")
    t_beats = 0.0
    while t_beats < total_beats - 1e-9:
        for name, d in seq:
            if t_beats >= total_beats - 1e-9:
                break
            start = int(t_beats * beat * RATE)
            n = int(d * beat * RATE)
            if name.upper() != "R":
                if wave_t == "noise":
                    kind = name.upper()
                    dur = {"D": 0.18, "S": 0.14, "H": 0.05}.get(kind, 0.1)
                    lp = 0.0
                    for i in range(min(n, int(dur * RATE))):
                        if start + i >= len(out):
                            break
                        t = i / RATE
                        env = max(0.0, 1 - t / dur)
                        if kind == "D":
                            s = math.sin(2 * math.pi * (110 - 70 * t / dur) * t) * 1.4
                        else:
                            s = rng.uniform(-1, 1)
                            if kind == "S":
                                lp += 0.5 * (s - lp)
                                s = lp * 1.6
                        out[start + i] += s * env * env * vol
                else:
                    f = freq(name)
                    phase = 0.0
                    rel_t = min(0.05, d * beat * 0.3)
                    for i in range(n):
                        if start + i >= len(out):
                            break
                        t = i / RATE
                        phase += f / RATE
                        env = min(1.0, t / 0.005) * (1.0 if t < d * beat - rel_t else max(0.0, (d * beat - t) / rel_t))
                        out[start + i] += osc(wave_t, phase, rng) * env * vol
            t_beats += d
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--score")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--loops", type=int, default=1)
    ap.add_argument("--agent", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    dest = out_path(a.out, a.force)
    if a.demo:
        score = DEMO
        (dest.parent / "demo_partition.json").write_text(json.dumps(DEMO, indent=2), encoding="utf-8")
    elif a.score:
        score = json.loads(Path(a.score).read_text(encoding="utf-8"))
    else:
        ap.error("--score ou --demo obligatoire")
    bpm = float(score.get("bpm", 120))
    total = max(sum(d for _, d in parse(t["notes"])) for t in score["tracks"]) * a.loops
    rng = random.Random(7)
    tracks = [render_track(t, bpm, total, rng) for t in score["tracks"]]
    n = max(len(t) for t in tracks)
    mix = [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]
    write_wav(dest, mix)
    secs = n / RATE
    print(f"Musique : {rel(dest)}  ({secs:.1f} s, {bpm:.0f} BPM)")
    if a.agent:
        log_generation("procedural", a.agent, "music", a.score or "demo", [dest], {})
    result({"ok": True, "files": [rel(dest)], "seconds": round(secs, 2)})


if __name__ == "__main__":
    run_main(main)
