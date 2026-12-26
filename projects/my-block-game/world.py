"""BLOCKLANDS worlds: voxel terrain, cave and boss arena, generated in numpy.

The renderer (web/scene.js) draws only what is written by World.save(): the exposed blocks.
Scenes edit a copy of the world (mine / place) and send the edits with every frame.
"""
import json, math, os
import numpy as np

AIR, GRASS, DIRT, STONE, SAND, LOG, LEAVES, PLANKS, SNOW, CRYSTAL, LAVA, DARK, COBBLE, GLASS, BRICK, GOLD, TORCH, FLOWER_R, FLOWER_Y, TABLE = range(20)
SOLID_EXCEPT = {AIR, TORCH, FLOWER_R, FLOWER_Y}
HERE = os.path.dirname(os.path.abspath(__file__))
WDIR = os.path.join(HERE, "web", "worlds")


def value_noise(n, cells, rng):
    g = rng.random((cells + 2, cells + 2))
    x = np.linspace(0, cells, n, endpoint=False)
    i = x.astype(int); f = x - i
    f = f * f * (3 - 2 * f)
    a = g[i][:, i]; b = g[i + 1][:, i]; c = g[i][:, i + 1]; d = g[i + 1][:, i + 1]
    fx, fz = f[:, None], f[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def fbm(n, seed, octaves=((3, 1.0), (6, 0.5), (12, 0.25), (24, 0.1))):
    rng = np.random.default_rng(seed)
    out = sum(value_noise(n, c, rng) * a for c, a in octaves)
    return out / sum(a for _, a in octaves)


class World:
    def __init__(self, name, N, Y, water=-1):
        self.name, self.N, self.Y, self.water = name, N, Y, water
        self.v = np.zeros((N, Y, N), np.uint8)
        self.edits = []          # [x, y, z, type]  (type 0 = removed)
        self.sky = "day"

    # ------------------------------------------------------------ queries
    def solid(self, x, y, z):
        if not (0 <= x < self.N and 0 <= z < self.N) or y < 0:
            return True
        if y >= self.Y:
            return False
        return self.v[x, y, z] not in SOLID_EXCEPT

    def ground(self, x, z):
        """Height of the walkable surface at a (float) position."""
        xi, zi = int(math.floor(x)), int(math.floor(z))
        xi = min(self.N - 1, max(0, xi)); zi = min(self.N - 1, max(0, zi))
        col = self.v[xi, :, zi]
        ys = [y for y in range(self.Y) if col[y] not in SOLID_EXCEPT and col[y] != LEAVES]
        return (max(ys) + 1) if ys else 0

    def top(self, x, z):
        return self.ground(x, z)

    # ------------------------------------------------------------ edits
    def set(self, x, y, z, t):
        self.v[x, y, z] = t
        self.edits.append([int(x), int(y), int(z), int(t)])

    def mine(self, x, y, z):
        """Remove a block. Edits include the hidden neighbours it uncovers, so the renderer can show them."""
        t = int(self.v[x, y, z])
        self.set(x, y, z, AIR)
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            a, b, c = x + dx, y + dy, z + dz
            if 0 <= a < self.N and 0 <= b < self.Y and 0 <= c < self.N and self.v[a, b, c] != AIR and not self._was_exposed(a, b, c):
                self.edits.append([a, b, c, int(self.v[a, b, c])])
        return t

    def _was_exposed(self, x, y, z):
        return (x, y, z) in self._exp

    # ------------------------------------------------------------ export
    def exposed(self):
        v = self.v
        s = ~np.isin(v, list(SOLID_EXCEPT)) & (v != LEAVES) & (v != GLASS)
        pad = np.pad(s, 1, constant_values=False)
        pad[:, 0, :] = True                       # floor of the world never shows
        cov = (pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1] &
               pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2])
        show = (v != AIR) & ~cov
        if self.water > 0:   # blocks under water count as covered when deep
            pass
        return np.argwhere(show)

    def save(self):
        os.makedirs(WDIR, exist_ok=True)
        pts = self.exposed()
        self._exp = set(map(tuple, pts.tolist()))
        types = self.v[pts[:, 0], pts[:, 1], pts[:, 2]]
        flat = np.concatenate([pts, types[:, None]], 1).astype(int).ravel().tolist()
        data = {"N": self.N, "Y": self.Y, "water": self.water, "b": flat}
        s = json.dumps(data, separators=(",", ":"))
        p = os.path.join(WDIR, self.name + ".json")
        if not os.path.exists(p) or open(p).read() != s:
            open(p, "w").write(s)
        self.edits = []
        return "worlds/" + self.name + ".json"


# ====================================================================== generators
HOUSE = (54, 60)          # corner of the 5x5 house plot (x, z)


def tree(w, x, z, rng, h=None):
    g = w.ground(x, z)
    h = h or int(rng.integers(4, 7))
    for y in range(g, g + h):
        w.v[x, y, z] = LOG
    cy = g + h - 1
    r = 2.4 if h > 4 else 2.0
    for dx in range(-3, 4):
        for dy in range(-2, 3):
            for dz in range(-3, 4):
                d = math.sqrt(dx * dx + (dy * 1.3) ** 2 + dz * dz)
                if d <= r + rng.random() * 0.5 - 0.2 and 0 <= x + dx < w.N and 0 <= z + dz < w.N and cy + dy < w.Y:
                    if w.v[x + dx, cy + dy, z + dz] == AIR:
                        w.v[x + dx, cy + dy, z + dz] = LEAVES
    w.v[x, cy + 2, z] = LEAVES


def main_world(seed=3):
    N, Y = 112, 44
    w = World("main", N, Y, water=10)
    hmap = fbm(N, seed)
    mount = fbm(N, seed + 1, ((2, 1.0), (5, 0.4)))
    xx, zz = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    # mountain range to the north (low z), a lake to the south-east
    m = np.clip(1 - zz / 46, 0, 1) ** 1.6 * mount * 26
    lake = np.exp(-((xx - 84) ** 2 + (zz - 86) ** 2) / 260) * 9
    h = 9 + hmap * 9 + m - lake
    # flat plot for the house around HOUSE, with a soft blend
    hx, hz = HOUSE[0] + 2, HOUSE[1] + 2
    d = np.sqrt((xx - hx) ** 2 + (zz - hz) ** 2)
    k = np.clip((d - 6) / 7, 0, 1)
    h = h * k + 14 * (1 - k)
    h = np.clip(np.round(h).astype(int), 3, Y - 6)
    rng = np.random.default_rng(seed)
    for x in range(N):
        for z in range(N):
            hh = h[x, z]
            w.v[x, :max(0, hh - 4), z] = STONE
            w.v[x, max(0, hh - 4):hh, z] = DIRT
            if hh <= w.water + 1:
                w.v[x, hh - 1, z] = SAND
                w.v[x, max(0, hh - 3):hh - 1, z] = SAND
            elif hh >= 30:
                w.v[x, hh - 1, z] = SNOW
            elif hh >= 26 and rng.random() < 0.7:
                w.v[x, hh - 1, z] = STONE
            else:
                w.v[x, hh - 1, z] = GRASS
    # trees and flowers on grass, away from the house plot
    for _ in range(260):
        x, z = int(rng.integers(3, N - 3)), int(rng.integers(3, N - 3))
        g = w.ground(x, z)
        if w.v[x, g - 1, z] != GRASS or math.hypot(x - hx, z - hz) < 9:
            continue
        if any(w.v[x + a, g:g + 6, z + b].any() for a in (-2, 0, 2) for b in (-2, 0, 2)):
            continue
        tree(w, x, z, rng)
    for _ in range(500):
        x, z = int(rng.integers(1, N - 1)), int(rng.integers(1, N - 1))
        g = w.ground(x, z)
        if w.v[x, g - 1, z] == GRASS and w.v[x, g, z] == AIR and g < Y - 1:
            w.v[x, g, z] = FLOWER_R if rng.random() < 0.5 else FLOWER_Y
    return w


def cave_world(seed=5):
    """A long cave tunnel along +x with side chambers, crystal veins and a lava pool."""
    N, Y = 64, 30
    w = World("cave", N, Y)
    w.sky = "cave"
    w.v[:, :, :] = STONE
    rng = np.random.default_rng(seed)
    n3 = np.stack([fbm(N, seed + k, ((4, 1.0), (9, 0.5))) for k in range(Y)], 1)       # (N, Y, N) rough noise
    xx, yy, zz = np.meshgrid(np.arange(N), np.arange(Y), np.arange(N), indexing="ij")
    cz = 32 + 6 * np.sin(xx / 9.0)
    cy = 12 + 2 * np.sin(xx / 7.0 + 1)
    r = 5.5 + 2.5 * np.sin(xx / 5.3) ** 2 + (n3 - 0.5) * 4
    tunnel = ((zz - cz) / 1.3) ** 2 + ((yy - cy) / 1.0) ** 2 < r ** 2
    room = ((xx - 40) / 11.0) ** 2 + ((yy - 13) / 7.0) ** 2 + ((zz - 34) / 10.0) ** 2 < 1 + (n3 - 0.5) * 0.5
    air = tunnel | room
    air &= yy >= 7
    w.v[air] = AIR
    # flat-ish floor: fill below cy-3
    floor = (yy < (cy - 3).astype(int)) & air
    w.v[floor] = STONE
    w.v[(w.v == STONE) & (n3 < 0.38)] = DARK
    # crystals on walls next to air
    s = w.v != AIR
    pad = np.pad(~s, 1)
    near_air = (pad[2:, 1:-1, 1:-1] | pad[:-2, 1:-1, 1:-1] | pad[1:-1, 2:, 1:-1] | pad[1:-1, :-2, 1:-1] | pad[1:-1, 1:-1, 2:] | pad[1:-1, 1:-1, :-2])
    cr = s & near_air & (rng.random(s.shape) < 0.035) & (yy > 9)
    w.v[cr] = CRYSTAL
    gold = s & near_air & (rng.random(s.shape) < 0.012)
    w.v[gold] = GOLD
    # a crystal vein in the wall next to the path (shown being mined)
    for x in (19, 20, 21):
        cy_ = 12 + 2 * math.sin(x / 7.0 + 1)
        z = int(32 + 6 * math.sin(x / 9.0))
        fl = w.floor(x + 0.5, z + 0.5, cy_)
        while z < N - 1 and w.v[x, fl, z] == AIR:
            z += 1
        for y in (fl, fl + 1):
            w.v[x, y, z] = CRYSTAL
    # lava pool in the big room
    for x in range(34, 47):
        for z in range(30, 39):
            if ((x - 40) / 6.5) ** 2 + ((z - 34) / 4.5) ** 2 < 1:
                g = w.floor(x + 0.5, z + 0.5, 13)
                w.v[x, g - 1, z] = LAVA
                if g - 2 > 0:
                    w.v[x, g - 2, z] = LAVA
    return w


def arena_world(seed=9):
    """Round stone arena on a plateau, lava moat, broken pillars."""
    N, Y = 72, 36
    w = World("arena", N, Y)
    w.sky = "dusk"
    rng = np.random.default_rng(seed)
    hmap = fbm(N, seed)
    c = N / 2
    for x in range(N):
        for z in range(N):
            d = math.hypot(x - c, z - c)
            if d < 17:
                hh = 12
            elif d < 20:
                hh = 9
            else:
                hh = int(12 + hmap[x, z] * 10 + (d - 20) * 0.5)
            hh = min(hh, Y - 4)
            w.v[x, :hh - 3, z] = STONE
            w.v[x, hh - 3:hh, z] = DIRT if d >= 20 else STONE
            if d < 17:
                w.v[x, hh - 1, z] = COBBLE if (x + z) % 2 == 0 or rng.random() < 0.3 else STONE
            elif d < 20:
                w.v[x, hh - 1, z] = LAVA
            else:
                w.v[x, hh - 1, z] = GRASS if hh < 24 else STONE
    for k in range(8):
        a = k / 8 * 2 * math.pi + 0.2
        x, z = int(c + math.cos(a) * 14.5), int(c + math.sin(a) * 14.5)
        hgt = int(rng.integers(3, 8))
        for y in range(12, 12 + hgt):
            w.v[x, y, z] = COBBLE if y % 3 else DARK
            w.v[x + 1, y, z] = COBBLE if (y + 1) % 3 else STONE
        if hgt > 5:
            w.v[x, 12 + hgt, z] = CRYSTAL
    for _ in range(60):
        x, z = int(rng.integers(2, N - 2)), int(rng.integers(2, N - 2))
        if math.hypot(x - c, z - c) > 23 and w.v[x, w.ground(x, z) - 1, z] == GRASS:
            g = w.ground(x, z)
            if not w.v[x - 2:x + 3, g:g + 5, z - 2:z + 3].any():
                tree(w, x, z, rng, int(rng.integers(4, 6)))
    return w


if __name__ == "__main__":
    for f in (main_world, cave_world, arena_world):
        w = f()
        p = w.save()
        print(p, len(w._exp), os.path.getsize(os.path.join(HERE, "web", p)) // 1024, "KB")


def _floor(self, x, z, yh):
    """Walkable floor below (or around) height yh at a float position (for caves with a ceiling)."""
    xi, zi = int(math.floor(x)), int(math.floor(z))
    y = int(yh)
    while y < self.Y - 1 and self.solid(xi, y, zi):
        y += 1
    while y > 0 and not self.solid(xi, y - 1, zi):
        y -= 1
    return y


World.floor = _floor
