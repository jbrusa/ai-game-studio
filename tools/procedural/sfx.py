"""Générateur gratuit d'effets sonores rétro (façon sfxr), sans dépendance.

  python tools/procedural/sfx.py --preset coin --out game/assets/audio/sfx/piece.wav [--seed 3] [--force]
  python tools/procedural/sfx.py --preset jump --variants 4 --out game/assets/audio/sfx/saut.wav   (-> saut_01.wav ... saut_04.wav)

Presets : jump, coin, hit, explosion, laser, powerup, blip, step
"""
import argparse, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import log_generation, out_path, rel, result, run_main
from _audio import RATE, osc, write_wav

PRESETS = {
    #            wave       f0    f1    dur   attack decay vib  arp(step,mult) noise_mix
    "jump":     ("square",  260,  620,  0.22, 0.005, 0.15, 0.0, None,         0.0),
    "coin":     ("square",  900,  900,  0.28, 0.002, 0.22, 0.0, (0.07, 1.5),  0.0),
    "hit":      ("noise",   400,  120,  0.16, 0.001, 0.14, 0.0, None,         1.0),
    "explosion":("noise",   180,  40,   0.9,  0.002, 0.85, 0.0, None,         1.0),
    "laser":    ("saw",     1400, 200,  0.25, 0.002, 0.2,  0.0, None,         0.0),
    "powerup":  ("triangle",300,  900,  0.6,  0.01,  0.3,  6.0, (0.1, 1.26),  0.0),
    "blip":     ("square",  700,  700,  0.07, 0.002, 0.05, 0.0, None,         0.0),
    "step":     ("noise",   250,  150,  0.09, 0.001, 0.08, 0.0, None,         1.0),
}


def render(preset: str, rng: random.Random):
    wave_t, f0, f1, dur, att, dec, vib, arp, noise = PRESETS[preset]
    j = lambda v, amt=0.12: v * (1 + rng.uniform(-amt, amt))
    f0, f1, dur = j(f0), j(f1), j(dur, 0.08)
    n = int(dur * RATE)
    out, phase, lp = [], 0.0, 0.0
    for i in range(n):
        t = i / RATE
        k = i / max(1, n - 1)
        f = f0 + (f1 - f0) * k
        if arp and t >= arp[0]:
            f *= arp[1]
        if vib:
            f *= 1 + 0.03 * math.sin(2 * math.pi * vib * t)
        phase += f / RATE
        s = osc(wave_t, phase, rng)
        if noise:  # bruit filtré passe-bas dont la coupure suit la fréquence
            alpha = min(1.0, f / 3000.0)
            lp += alpha * (s - lp)
            s = lp * 2.5
        env = min(1.0, t / att) if t < att else max(0.0, 1.0 - (t - att) / max(1e-4, dec if dur <= att + dec else dur - att))
        out.append(s * env * 0.6)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", required=True, choices=sorted(PRESETS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--variants", type=int, default=1)
    ap.add_argument("--agent", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    base = Path(a.out)
    files = []
    for v in range(a.variants):
        p = base if a.variants == 1 else base.with_name(f"{base.stem}_{v + 1:02d}{base.suffix}")
        dest = out_path(str(p), a.force)
        write_wav(dest, render(a.preset, random.Random(a.seed + v)))
        files.append(dest)
        print(f"SFX : {rel(dest)}")
    if a.agent:
        log_generation("procedural", a.agent, "sfx", f"preset={a.preset} seed={a.seed}", files, {})
    result({"ok": True, "files": [rel(f) for f in files]})


if __name__ == "__main__":
    run_main(main)
