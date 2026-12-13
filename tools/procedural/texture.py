"""Générateur gratuit de textures tileables (raccord parfait sur les bords), sans dépendance.

  python tools/procedural/texture.py --type stone --size 512 --colors "#5a5a60,#9a9aa2" --seed 3 --out game/assets/textures/materiaux/pierre.png [--force]

Types : noise, stone, grass, wood, bricks, checker, gradient
--colors : 2 couleurs (sombre, claire) ; bricks accepte une 3e couleur pour le joint.
--scale : taille des motifs (défaut 8 = nombre de cellules de bruit sur la largeur).
"""
import argparse, math, random, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.studio import StudioError, log_generation, out_path, rel, result, run_main


def hexrgb(h):
    h = h.strip().lstrip("#")
    if len(h) != 6:
        raise StudioError(f"Couleur invalide : {h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def write_png(path, w, h, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    Path(path).write_bytes(png)


class TileNoise:
    """Bruit de valeur périodique (période = nombre de cellules) -> tileable."""
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.cache = {}

    def grid(self, period):
        if period not in self.cache:
            self.cache[period] = [[self.rng.random() for _ in range(period)] for _ in range(period)]
        return self.cache[period]

    def value(self, u, v, period):
        g = self.grid(period)
        x, y = u * period, v * period
        x0, y0 = int(math.floor(x)), int(math.floor(y))
        fx, fy = x - x0, y - y0
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = g[y0 % period][x0 % period]; b = g[y0 % period][(x0 + 1) % period]
        c = g[(y0 + 1) % period][x0 % period]; d = g[(y0 + 1) % period][(x0 + 1) % period]
        return (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy

    def fbm(self, u, v, base, octaves=4):
        s, amp, tot, p = 0.0, 1.0, 0.0, base
        for _ in range(octaves):
            s += amp * self.value(u, v, p)
            tot += amp
            amp *= 0.5
            p *= 2
        return s / tot


def lerp(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--type", required=True, choices=["noise", "stone", "grass", "wood", "bricks", "checker", "gradient"])
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--colors", default="#404040,#c0c0c0")
    ap.add_argument("--scale", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--agent", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cols = [hexrgb(c) for c in a.colors.split(",")]
    if len(cols) < 2:
        raise StudioError("--colors attend au moins 2 couleurs")
    c1, c2 = cols[0], cols[1]
    mortar = cols[2] if len(cols) > 2 else lerp(c1, (20, 20, 20), 0.5)
    n = TileNoise(a.seed)
    S, sc = a.size, max(1, a.scale)
    rows = []
    for y in range(S):
        row = bytearray()
        v = y / S
        for x in range(S):
            u = x / S
            if a.type == "noise":
                col = lerp(c1, c2, n.fbm(u, v, sc))
            elif a.type == "stone":
                t = n.fbm(u, v, sc, 5)
                cr = abs(n.value(u, v, sc * 2) - 0.5) < 0.03
                col = lerp(c1, c2, t * 1.3 - 0.15)
                if cr:
                    col = lerp(col, (0, 0, 0), 0.45)
            elif a.type == "grass":
                t = n.fbm(u, v, sc * 2, 5)
                blade = n.value(u, v * 0.25, sc * 8)
                col = lerp(c1, c2, 0.6 * t + 0.4 * blade)
            elif a.type == "wood":
                w = n.fbm(u, v, sc // 2 or 1, 3)
                ring = 0.5 + 0.5 * math.sin((v * sc * 2 + w * 4) * 2 * math.pi)
                col = lerp(c1, c2, 0.7 * ring + 0.3 * n.value(u, v, sc * 8))
            elif a.type == "bricks":
                rows_n = sc
                bh = 1.0 / rows_n
                r = int(v / bh)
                off = 0.5 / (sc // 2 or 1) if r % 2 else 0.0
                bw = 1.0 / (sc // 2 or 1)
                uu = (u + off) % 1.0
                lx, ly = (uu % bw) / bw, (v % bh) / bh
                if lx < 0.04 or ly < 0.08:
                    col = mortar
                else:
                    bid = int(uu / bw) + r * 31
                    shade = (bid * 9301 + 49297) % 233280 / 233280.0
                    col = lerp(c1, c2, 0.35 * shade + 0.65 * n.fbm(u, v, sc * 2, 3))
            elif a.type == "checker":
                cx, cy = int(u * sc), int(v * sc)
                col = c1 if (cx + cy) % 2 == 0 else c2
            else:  # gradient (vertical, non tileable verticalement)
                col = lerp(c1, c2, v)
            row += bytes(col)
        rows.append(row)
    dest = out_path(a.out, a.force)
    write_png(dest, S, S, rows)
    print(f"Texture : {rel(dest)}  ({S}x{S}, {a.type})")
    if a.agent:
        log_generation("procedural", a.agent, "texture", f"type={a.type} colors={a.colors} seed={a.seed}", [dest], {})
    result({"ok": True, "files": [rel(dest)]})


if __name__ == "__main__":
    run_main(main)
