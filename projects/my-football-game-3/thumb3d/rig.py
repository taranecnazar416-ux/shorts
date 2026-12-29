"""Loads the footballer model and poses it with numpy (same angles as web/pose.js). Rig axes: x = the player's left, y = up, z = forward."""
import json, math, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
D = math.pi / 180
REST = dict(pr=[0, 0, 0], sp=[3, 0, 0], ch=[0, 0, 0], nk=[0, 0, 0], hd=[0, 0, 0], aL=[2, 0, 9], aR=[2, 0, 9], eL=14, eR=14, wL=0, wR=0, hL=[2, 0, 5], hR=[2, 0, 5], kL=5, kR=5, fL=0, fR=0)


def load(f="player1.bin"):
    b = open(os.path.join(ROOT, "web", "assets", f), "rb").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n; G = {}
    A = lambda t, v: np.frombuffer(b, t, v[1], o + v[0])
    for k, g in h["groups"].items():
        G[k] = dict(p=A("<f4", g["pos"]).reshape(-1, 3).astype(float), uv=A("<f4", g["uv"]).reshape(-1, 2).astype(float), si=A("<u2", g["si"]).reshape(-1, 4).astype(int), sw=A("<f4", g["sw"]).reshape(-1, 4).astype(float), f=A("<u4", g["idx"]).reshape(-1, 3).astype(int))
    G["shirt"]["uv"][:, 1] = (G["shirt"]["uv"][:, 1] + 1) / 2
    for g in G.values(): weld(g)
    a, c = G["skin"], G["hands"]; m = dict(p=np.vstack([a["p"], c["p"]]), si=np.vstack([a["si"], c["si"]]), sw=np.vstack([a["sw"], c["sw"]]), f=np.vstack([a["f"], c["f"] + len(a["p"])]), luv=np.vstack([a["luv"], c["luv"]]))
    m["hand"] = np.r_[np.zeros(len(a["p"]), bool), np.ones(len(c["p"]), bool)]; m["uv"] = np.zeros((len(m["p"]), 2)); G["body"] = weld(m, luv=False); return h["bones"], G, h["eyes"]


def weld(g, luv=True):
    """Merges the vertices that were doubled along uv seams; the uv is kept per triangle corner (luv)."""
    if luv: g["luv"] = g["uv"][g["f"].ravel()]
    _, i, inv = np.unique(np.round(g["p"], 5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); f = inv[g["f"]]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    g["f"] = f[ok]; g["luv"] = g["luv"].reshape(-1, 3, 2)[ok].reshape(-1, 2)
    for k in ("p", "si", "sw", "hand"):
        if k in g: g[k] = g[k][i]
    return g


def rot(a):
    x, y, z = (v * D for v in a); cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])


def fk(bones, pose, big=1.0, extra=None):
    """Bone name -> (matrix, origin, rest position)."""
    p = {**REST, **pose}; R = {"pelvis": rot(p["pr"]), "spine": rot([v * .6 for v in p["sp"]]), "chest": rot([a + b * .4 for a, b in zip(p["ch"], p["sp"])]), "neck": rot([v * .5 for v in p["nk"]]), "head": rot([a + b * .5 for a, b in zip(p["hd"], p["nk"])])}
    for S, g in (("L", 1), ("R", -1)):
        a = p["a" + S]; el = max(a[0], a[2]); cl = min(1, max(0, (el - 60) / 110)) * 24
        R["clav" + S] = rot([0, 0, g * cl]); R["sho" + S] = rot([-a[0], g * a[1], g * (a[2] - cl * (.1 if a[0] > a[2] else 1))]); R["elb" + S] = rot([-p["e" + S], 0, 0]); w = p["w" + S]; w = w if isinstance(w, (list, tuple)) else [w, 0, 0]; R["wri" + S] = rot([-w[0], g * w[1], g * w[2]])
        h = p["h" + S]; R["hip" + S] = rot([-h[0], g * h[1], g * h[2]]); R["knee" + S] = rot([p["k" + S], 0, 0]); R["ank" + S] = rot([-p["f" + S], 0, 0])
    for k, v in (extra or {}).items(): R[k] = R[k] @ rot(v)
    W = {}; P = {b["name"]: np.array(b["pos"]) for b in bones}
    for b in bones:
        n, q = b["name"], b["parent"]
        if q is None: W[n] = (R[n], P[n].copy(), P[n])
        else: M, t, r = W[q]; W[n] = (M @ R[n], t + M @ (P[n] - r), P[n])
    M, t, r = W["head"]; W["head"] = (M * big, t, r); return W


def skin(g, W, bones, p=None):
    N = [b["name"] for b in bones]; v = g["p"] if p is None else p; o = np.zeros_like(v)
    for k in range(4):
        for j, n in enumerate(N):
            m = (g["si"][:, k] == j) & (g["sw"][:, k] > 0)
            if m.any(): M, t, r = W[n]; o[m] += g["sw"][m, k][:, None] * ((v[m] - r) @ M.T + t)
    return o


def ss(a, b, v): t = np.clip((np.asarray(v) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


HL = np.array([[-.06, 1.525], [-.03, 1.535], [0, 1.565], [.022, 1.575], [.036, 1.572], [.05, 1.615], [.066, 1.640], [.085, 1.652], [.105, 1.664]])
def hairline(z): return np.interp(z, HL[:, 0], HL[:, 1])


EYE = np.array([.0329, 1.5867])
def face(p, brow=1.0, lid=1.0, grin=0.0, smirk=0.0, sneer=0.0, eye=0.0, lift=0.0):
    """Expression: moves the points of the head in the rest pose (metres). eye = how much bigger the eyes are, lift = upper lip up (shows the teeth)."""
    x, y, z = p.T; ax = np.abs(x); s = np.sign(x); front = ss(.045, .07, z) * (y > 1.47); B = lambda cx, cy, sx, sy: np.exp(-((ax - cx) / sx) ** 2 - ((y - cy) / sy) ** 2) * front; d = np.zeros_like(p)
    i, o = B(.013, 1.603, .012, .0095), B(.052, 1.606, .015, .012); d[:, 1] += brow * (-.0062 * i + .0042 * o); d[:, 0] -= brow * .0022 * s * i; d[:, 2] += brow * (.0022 * i)
    u, l = B(.0327, 1.5945, .017, .0042), B(.0327, 1.5785, .016, .0042); d[:, 1] += lid * (-.0022 * u + .0016 * l)
    side = 1 + smirk * s; c = B(.027, 1.5165, .010, .010) * side; d[:, 1] += grin * .0066 * c; d[:, 0] += grin * .0048 * s * c; d[:, 2] -= grin * .0042 * c; k = B(.043, 1.548, .015, .013) * side; d[:, 2] += grin * .0034 * k; d[:, 1] += grin * .0022 * k
    w = B(.017, 1.549, .009, .010); d[:, 1] += sneer * .0026 * w; d[:, 0] += sneer * .0014 * s * w
    d[:, 1] += lift * .0058 * B(0, 1.5265, .023, .0085); d[:, 2] += lift * .0010 * B(0, 1.5265, .020, .008); q = p + d
    if eye: f = (z > .05) & (y > 1.53) & (y < 1.66); e = np.stack([s * EYE[0], np.full(len(p), EYE[1])], 1); o = q[:, :2] - e; m = eye * ss(.001, .017, np.abs(p[:, 0])) * np.exp(-((o[:, 0] / .034) ** 2 + (o[:, 1] / .026) ** 2) ** 1.5); q[:, :2] = np.where(f[:, None], e + o * (1 + m[:, None]), q[:, :2])
    return q


def normals(p, f):
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); N = np.zeros_like(p)
    for k in range(3): np.add.at(N, f[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def mouth_map(p, f):
    """inside = points of the mouth cavity, low = 0..1 how much every point follows the jaw."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components, dijkstra
    n = normals(p, f); x, y, z = p.T; ax = np.abs(x); box = (ax < .06) & (y > 1.45) & (y < 1.575) & (z > .03); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    ok = box & ((z < .118) | (n[:, 2] < .22)) & (z < .152) & (ax < .045) & (y > 1.483) & (y < 1.562); k = ok[e].all(1); lab = connected_components(coo_matrix((np.ones(k.sum()), e[k].T), shape=(len(p),) * 2), directed=False)[1]
    seed = np.argmin(np.linalg.norm(p - [0, 1.4908, .089], axis=1)); inside = (lab == lab[seed]) & ok
    k = box[e].all(1); w = np.linalg.norm(p[e[k, 0]] - p[e[k, 1]], axis=1); C = coo_matrix((w, e[k].T), shape=(len(p),) * 2).tocsr()
    up, lo = (np.where(box & (np.linalg.norm(p - q, axis=1) < .0035))[0] for q in ([0, 1.5218, .1551], [0, 1.5104, .1530]))
    du, dl = (dijkstra(C, directed=False, indices=s, min_only=True) for s in (up, lo)); low = (dl < du).astype(float)
    out = 1 - ss(1.500, 1.536, y); c = ss(.013, .028, ax); w = low * (1 - c) + out * c; w = np.where((y < 1.50) & ~inside, np.maximum(w, out), w); w = np.where(y > 1.545, 0, w)
    w = np.where(inside, np.where(ax < .024, low, out) * ss(.05, .10, z), w * ss(.0, .06, z)); return inside, w * (y > 1.40) * ss(1.43, 1.475, y + .25 * np.maximum(0, z - .06))


JAW = np.array([0, 1.566, .022])
def jaw(p, w, deg, pivot=JAW):
    q = p.copy(); a = deg * D * w; c, s = np.cos(a), np.sin(a); d = p - pivot; q[:, 1] = pivot[1] + d[:, 1] * c - d[:, 2] * s; q[:, 2] = pivot[2] + d[:, 1] * s + d[:, 2] * c; return q


# ---- fingers: every finger is a strip that is bent along its length (left hand; the right one is mirrored). Palm looks to -x, fingers hang down (-y)
FING = [("index", .036, .047, .672), ("middle", .013, .018, .653), ("ring", -.0145, -.013, .6585), ("pinky", -.036, -.058, .680)]; KN = .752


def hand(p, m, curl, thumb=0.0, spread=0.0, big=1.0):
    """curl = {finger: 0..1} (0 = straight, 1 = closed fist), thumb 0..1 = across the fingers. m = vertices of one hand."""
    v = p[m].copy(); sg = 1 if v[:, 0].mean() > 0 else -1; v[:, 0] *= sg; o = v.copy(); x, y, z = o.T
    th = (y > .736) & (z > .040 + np.maximum(0, .778 - y) * .45); k = (y < KN + .012) & ~th
    ax = np.array([[zb + (zt - zb) * (KN - yy) / (KN - yt) for _, zb, zt, yt in FING] for yy in y]); own = np.argmin(np.abs(ax - z[:, None]), 1); own = np.where(y > .728, np.digitize(z, [-.026, 0, .025]), 9)
    far = np.argmin(np.abs(ax - z[:, None]), 1); own = np.where(own == 9, far, 3 - own)
    for i, (n, zb, zt, yt) in enumerate(FING):
        c = curl.get(n, 0) if isinstance(curl, dict) else curl; q = np.where(k & (own == i))[0]; L = KN - yt; s = KN + .012 - y[q]; xc = np.interp(y[q], [.655, .68, .70, .72, .74, .765], [.2015, .2020, .2075, .2095, .2090, .2070])
        t = np.linspace(0, L + .03, 400); J = [(.012, .009, 88), (.012 + L * .44, .007, 104), (.012 + L * .73, .006, 62)]; a = sum(ss(j - w, j + w, t) * d for j, w, d in J) * c * D; dt = t[1] - t[0]
        cy, cx = np.r_[0, np.cumsum(np.cos(a[:-1]) * dt)], np.r_[0, np.cumsum(np.sin(a[:-1]) * dt)]; A = np.interp(s, t, a); off = x[q] - xc; lat = z[q] - (zb + (zt - zb) * (KN - y[q]) / L)
        zz = zb * (1 - .05 * c * ss(0, .02, s)) + lat * (1 + .24 * c * ss(0, .02, s)) + ((zt - zb) * (KN - y[q]) / L) * (1 - c) + spread * (1.5 - i) * np.maximum(0, KN - y[q]); w = ss(-.002, .010, s)
        v[q, 0] = xc - np.interp(s, t, cx) + off * np.cos(A); v[q, 1] = KN + .012 - np.interp(s, t, cy) - off * np.sin(A) * 1.0; v[q, 2] = z[q] * (1 - w) + zz * w
    if thumb:
        A = np.array([[.183, .818, .018], [.176, .789, .045], [.170, .766, .061], [.167, .744, .075]]); L = np.linalg.norm(np.diff(A, axis=0), axis=1)
        def line(T):                                                     # smooth centre line through the thumb bones: points + directions
            t = np.linspace(0, L.sum() + .004, 240); T = T / np.linalg.norm(T, axis=1, keepdims=True); e1, e2 = L[0], L[0] + L[1]; w1, w2 = ss(e1 - .009, e1 + .009, t)[:, None], ss(e2 - .007, e2 + .007, t)[:, None]
            d = T[0] * (1 - w1) + T[1] * (w1 - w2) + T[2] * w2; d /= np.linalg.norm(d, axis=1, keepdims=True); return t, A[0] + np.r_[np.zeros((1, 3)), np.cumsum(d[:-1] * (t[1] - t[0]), 0)], d
        T0 = np.diff(A, axis=0) / L[:, None]; T1 = np.array([[-.018, -.026, .020], [-.012, -.020, -.010], [.000, -.014, -.024]]); T1 /= np.linalg.norm(T1, axis=1, keepdims=True); T1 = T0 * (1 - thumb) + T1 * thumb
        t, C0, D0 = line(T0); _, C1, D1 = line(T1); base = np.where(y < .778, np.where(th, z - .040 + (.778 - y) * 1.2, -1), z - (.012 + (.835 - y) * .55)); W0 = ss(-.006, .014, base) * ~k; q = np.where(W0 > 0)[0]
        i = np.argmin(((o[q][:, None] - C0[None]) ** 2).sum(2), 1); r = o[q] - C0[i]; u, w = D0[i], D1[i]; ax = np.cross(u, w); c = (u * w).sum(1, keepdims=True); rr = r * c + np.cross(ax, r) + ax * (ax * r).sum(1, keepdims=True) / (1 + c)
        g = (W0[q] * ss(-.002, .02, t[i]))[:, None]; v[q] = o[q] * (1 - g) + (C1[i] + rr) * g
    c = np.array([.199, .842, -.012]); v = c + (v - c) * (1 + (big - 1) * ss(.845, .800, o[:, 1]))[:, None]; v[:, 0] *= sg; r = p.copy(); r[m] = v; return r
