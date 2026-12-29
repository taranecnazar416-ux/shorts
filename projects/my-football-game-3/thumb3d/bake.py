#!/usr/bin/env python3
"""bake.py <who> [pose] -> build/t3/<who>.npz: the posed character (meshes, hair strands, teeth) for Blender. who 0 = Ten, 1 = Seven."""
import os, sys
import numpy as np
from rig import *
OUT = os.path.join(ROOT, "build", "t3"); BL = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1).astype(np.float32)      # rig axes -> Blender axes
bones, G, EYES = load(); body = G["body"]; P0, F = body["p"], body["f"]; INS, LOW = mouth_map(P0, F)

LEG = dict(hL=[10, 0, 8], hR=[-6, 0, 8], kL=30, kR=30); FC = dict(brow=.72, lid=-.28, grin=1.25, sneer=.8, eye=.30, lift=1.0)
POSES = {
    0: dict(big=1.72, pose=dict(pr=[6, 12, 0], sp=[8, 8, 0], ch=[4, 4, 0], nk=[-7, -10, 0], hd=[-8, -12, 5], aR=[82, 0, 108], eR=98, aL=[34, 24, 26], eL=100, **LEG), hands=dict(L=(1, 1, 0), R=(1, 1, 0)), jaw=17, face=FC, gaze=(0, 0)),
    1: dict(big=1.66, pose=dict(pr=[6, -12, 0], sp=[8, -8, 0], ch=[4, -4, 0], nk=[-7, 10, 0], hd=[-8, 12, -5], aL=[58, 0, 88], eL=92, aR=[34, 24, 26], eR=100, **LEG), hands=dict(L=(1, 1, 0), R=(1, 1, 0)), jaw=17, face=FC, gaze=(0, 0)),
}


def teeth(low, jaw_deg):
    """Two rows of rounded teeth on a parabola."""
    V, Fc, n = [], [], 0; ws = [.0056, .0061, .0070, .0070, .0072, .0100, .0100] if low else [.0088, .0070, .0078, .0072, .0072, .0102, .0102]; hs = [.0100, .0100, .0108, .0095, .0092, .0085, .0080] if low else [.0128, .0118, .0128, .0112, .0106, .0098, .0090]
    z0, k = (.1385, 62) if low else (.1425, 54); s = 0; xs = np.linspace(0, .032, 600); arc = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(-k * xs ** 2)))]
    u, v = np.meshgrid(np.linspace(-np.pi, np.pi, 25)[:-1], np.linspace(-np.pi / 2, np.pi / 2, 13)); sp = lambda a, e: np.sign(a) * np.abs(a) ** e
    for w, h in zip(ws, hs):
        x = np.interp(s + w / 2, arc, xs); z = z0 - k * x * x; a = np.arctan(2 * k * x); s += w; X = sp(np.cos(v), .35) * sp(np.cos(u), .45) * w * .492; Z = sp(np.cos(v), .35) * sp(np.sin(u), .6) * .0032; Y = sp(np.sin(v), .5) * h / 2; X = X * (1 - .10 * (Y / h) * (1 if low else -1) * -1)
        yc = 1.5085 - h / 2 if low else 1.5118 + h / 2
        for g in (1, -1):
            q = np.stack([g * (x + X * np.cos(a) + Z * np.sin(a)), yc + Y, z - X * np.sin(a) + Z * np.cos(a)], -1).reshape(-1, 3); r, c = v.shape; f = []
            for i in range(r - 1):
                for j in range(c): A, B, C, E = i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j; f += [(A, B, C), (A, C, E)] if g > 0 else [(A, C, B), (A, E, C)]
            V.append(q); Fc.append(np.array(f) + n); n += len(q)
    V = np.vstack(V); return jaw(V, np.ones(len(V)), jaw_deg) if low else V, np.vstack(Fc)


def blob(c, r, jaw_deg):
    u, v = np.meshgrid(np.linspace(-np.pi, np.pi, 33)[:-1], np.linspace(-np.pi / 2, np.pi / 2, 17)); q = np.stack([np.cos(v) * np.cos(u) * r[0], np.sin(v) * r[1], np.cos(v) * np.sin(u) * r[2]], -1); q[..., 1] -= .0035 * np.exp(-(q[..., 0] / .004) ** 2) * (q[..., 1] > 0); q = q.reshape(-1, 3) + c; n, m = v.shape; f = []
    for i in range(n - 1):
        for j in range(m): A, B, C, E = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j; f += [(A, C, B), (A, E, C)]
    return jaw(q, np.ones(len(q)), jaw_deg), np.array(f)


def roots(rng, dens, n):
    """n random points on the body, density(p, normal) per triangle corner average -> triangle, barycentric weights, position, normal."""
    N = normals(P0, F); a = P0[F]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); d = dens(P0) * ~INS; w = ar * d[F].mean(1); t = rng.choice(len(F), n, p=w / w.sum()); u = rng.random((n, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); b = np.c_[1 - u.sum(1), u]
    p = (P0[F[t]] * b[..., None]).sum(1); k = dens(p) > rng.random(n) * .9; nn = (N[F[t]] * b[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); return t[k], b[k], p[k], nn[k]


def nz(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def ear(p): x, y, z = p.T; return (np.abs(x) > .072) & (y > 1.528) & (y < 1.609) & (z > -.016) & (z < .036)


def hair_mask(p): x, y, z = p.T; wob = .0022 * np.sin(x * 420 + 1) + .0016 * np.sin(z * 510 + x * 230); return ss(-.004, .008, y - hairline(z) + .0075 * ss(.05, .085, z) + wob) * (y > 1.45) * ~ear(p)


def strands(rng, p, n, length, flow, lift, k, clump, wave, S=9, droop=0., jit=.18):
    """Strand displacements (N, S, 3) seen from the root: a guide per clump, strands are pulled towards their guide."""
    from scipy.spatial import cKDTree
    t = np.linspace(0, 1, S)[None, :, None]; c = rng.choice(len(p), min(k, len(p)), replace=False); own = cKDTree(p[c]).query(p + rng.normal(0, .0025, p.shape))[1]; cr = rng.normal(0, 1, (len(c), 3)); cl = rng.uniform(.82, 1.18, len(c)); ph = rng.uniform(0, 6.3, len(c))
    d0 = nz(n * lift[:, None] + flow + cr[own] * jit + rng.normal(0, .06, p.shape)); L = (length * cl[own] * rng.uniform(.82, 1.05, len(p)))[:, None, None]; bend = nz(flow + cr[own] * jit * 1.4 + [0, -1e-3, 0]) - d0; q = L * (d0[:, None] * t + bend[:, None] * .55 * t ** 2 + np.array([0, -1, 0]) * droop * t ** 2)
    side = nz(np.cross(d0, n + 1e-4))[:, None]; q = q + side * L * wave * np.sin(t * 5.2 + ph[own][:, None, None]) * t; return q + (p[c][own] - p)[:, None] * clump * t ** 1.3


def head_hair(who, rng):
    if who == 0:
        t, b, p, n = roots(rng, hair_mask, 60000); x, y, z = p.T; top = ss(1.605, 1.665, y); fr = ss(.03, .085, z); sd = np.sign(x)
        L = .012 + .032 * top + .010 * top * fr; flow = top[:, None] * np.stack([.55 - .1 * fr, .30 + .75 * fr, -.55 + .55 * fr], 1) + (1 - top)[:, None] * np.stack([.12 * sd, -.35 + 0 * x, -.9 + 0 * x], 1); return t, b, strands(rng, p, n, L, flow, .28 + .50 * top, 300, .72, .10, droop=.10 * 1), .00030
    t, b, p, n = roots(rng, lambda p: hair_mask(p) * (.25 + .75 * ss(1.535, 1.60, p[:, 1])), 60000); x, y, z = p.T; top = ss(1.628, 1.672, y); fr = ss(.02, .085, z)
    L = .0035 + .006 * ss(1.55, 1.63, y) + .030 * top + .016 * top * fr; flow = top[:, None] * np.stack([-.32 + 0 * x, .85 + 0 * x, -.42 + .62 * fr], 1) + (1 - top)[:, None] * np.stack([0 * x, -.2 + 0 * x, -.6 + 0 * x], 1); return t, b, strands(rng, p, n, L, flow, .35 + .5 * top, 230, .80, .05), .00030


def beard_mask(p):
    x, y, z = p.T; ax = np.abs(x); up = 1.5165 + .0066 * (1 - (ax / .027) ** 2) + .0012; lo = 1.5165 - .0098 * (1 - (ax / .025) ** 2) - .0010; lip = (y < up) & (y > lo) & (ax < .027) & (z > .09); g = np.exp(-((ax - .032) / .019) ** 2 - ((y - 1.553) / .013) ** 2)
    jawl = ss(1.556, 1.538, y) * ss(-.004, .03, z) * ss(1.462, 1.480, y) * (1 - .95 * g); burn = ss(.012, .024, z) * ss(.050, .036, z) * (y > 1.53) * (y < 1.60) * (ax > .062); nose = np.exp(-((ax / .013) ** 2 + ((y - 1.543) / .006) ** 2)); return np.maximum(jawl, .8 * burn) * ~lip * (1 - nose) * (y > 1.45) * ~ear(p)


def beard(rng):
    t, b, p, n = roots(rng, beard_mask, 26000); x, y, z = p.T; m = (y > 1.52) & (np.abs(x) < .034) & (z > .1); flow = np.stack([np.where(m, np.sign(x) * .7, 0), np.where(m, -.35, -.75), np.where(m, .1, .12)], 1); return t, b, strands(rng, p, n, np.where(m, .0075, .0065 + .0065 * ss(1.53, 1.485, y)), flow, np.full(len(p), .55), 700, .45, .03, S=6, jit=.22), .00026


def brows(rng, th=.86):
    def dens(p): x, y, z = p.T; ax = np.abs(x); by = 1.6015 + .0045 * np.sin(np.clip((ax - .013) / .040, 0, 1) * 2.4); h = np.interp(ax, [.012, .018, .036, .054], [.0028, .0050, .0044, .0014]) * th; return ss(1.15, .55, np.abs(y - by) / h) * (ax > .011) * (ax < .056) * (z > .06)
    t, b, p, n = roots(rng, dens, 3600); x, y, z = p.T; ax = np.abs(x); k = ss(.012, .030, ax); flow = np.stack([np.sign(x) * (.25 + .75 * k), .75 - .72 * k, 0 * x], 1); return t, b, strands(rng, p, n, np.full(len(p), .0085), flow, np.full(len(p), .16), 260, .3, .02, S=5, jit=.10), .00026


def lashes(rng):
    def dens(p): x, y, z = p.T; ax = np.abs(x); return np.exp(-(((ax - .0327) / .0165) ** 2 + ((y - 1.5865) / .0062) ** 2 - 1) ** 2 * 30) * (y > 1.588) * (z > .08)
    t, b, p, n = roots(rng, dens, 900); x, y, z = p.T; ax = np.abs(x); flow = np.stack([np.sign(x) * (ax - .0327) * 26, .25 + 0 * x, .95 + 0 * x], 1); return t, b, strands(rng, p, n, np.full(len(p), .0065), flow, np.full(len(p), .1), 120, .5, 0, S=5, jit=.05), .00028


def lips(p):
    """0..1 = lip colour (rest pose)."""
    x, y, z = p.T; ax = np.abs(x); up = 1.5165 + .0074 * (1 - (ax / .0275) ** 2) - .0020 * np.exp(-(ax / .0042) ** 2); lo = 1.5165 - .0112 * (1 - (ax / .0265) ** 2); return ss(-.0011, .0011, up - y) * ss(-.0011, .0011, y - lo) * (ax < .0275) * ss(.115, .125, z)


def kit_uv(g):
    """Sleeve seam from the skin weights (smooth) + flat front/back projection for the torso part."""
    N = [b["name"] for b in bones]; a = np.isin(np.array(N)[g["si"]], ["shoL", "shoR", "elbL", "elbR", "wriL", "wriR"]); arm = (g["sw"] * a).sum(1); p, f = g["p"], g["f"]; luv = g["luv"].reshape(-1, 3, 2); atl = luv[:, :, 1].mean(1) <= .5; fz = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])[:, 2]; u = luv.copy(); q = p[f]
    fr = np.where(atl, fz > 0, luv[:, :, 0].mean(1) < .5)[:, None]; u[..., 0] = np.where(fr, .25 + .893 * q[..., 0], .75 - .893 * q[..., 0]); u[..., 1] = -.083 + .735 * q[..., 1]; 
    lo, hi = np.full((len(p), 2), 9.), np.full((len(p), 2), -9.); np.minimum.at(lo, f.ravel(), luv.reshape(-1, 2)); np.maximum.at(hi, f.ravel(), luv.reshape(-1, 2)); seam = (np.abs(hi - lo).max(1) > .02).astype(float); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
    for _ in range(3): q = np.zeros(len(p)); np.maximum.at(q, e[:, 0], seam[e[:, 1]]); seam = np.maximum(seam, q * .72)              # no fold shading across the cuts of the texture
    return arm, u.reshape(-1, 2), atl, 1 - seam


def bake(who, C, name=None):
    rng = np.random.default_rng(5 + who); W = fk(bones, C["pose"], C["big"], C.get("extra")); O = {}; p = face(P0, **C["face"]); p = jaw(p, LOW, C["jaw"])
    for S, s in (("L", 1), ("R", -1)):
        c, t, sp = C["hands"][S]; p = hand(p, body["hand"] & (P0[:, 0] * s > 0), c, t, sp, C.get("fist", 1.28))
    B = skin(body, W, bones, p); add = lambda k, v, f, uv=None: O.update({k + "_v": BL(v), k + "_f": f.astype(np.int32), **({k + "_uv": uv.astype(np.float32)} if uv is not None else {})})
    add("body", B, F, body["luv"]); O["body_mouth"] = INS.astype(np.float32); O["body_flat"] = (1 - ss(1.430, 1.478, P0[:, 1])).astype(np.float32); O["body_lip"] = lips(P0).astype(np.float32) * ~INS; O["body_beard"] = (beard_mask(P0) * (who == 0)).astype(np.float32); arm, ut, atl, fold = kit_uv(G["shirt"]); O["shirt_arm"] = arm.astype(np.float32); O["shirt_fold"] = fold.astype(np.float32); O["shirt_uvt"] = ut.astype(np.float32); O["shirt_atl"] = np.repeat(atl, 3).astype(np.float32); M, o, r = W["head"]; H = lambda v: (v - r) @ M.T + o
    for k in ("shirt", "collar", "shorts", "socks", "boots"): add(k, skin(G[k], W, bones), G[k]["f"], G[k]["luv"])
    e = G["eyes"]; v = e["p"].copy(); gz = C.get("gaze", (0, 0))
    k = C['face'].get('eye', 0)
    for s in (1, -1): m = v[:, 0] * s > 0; c = (v[m].min(0) + v[m].max(0)) / 2; rad = (v[m, 1].max() - v[m, 1].min()) / 2; R = rot([-gz[1], gz[0], 0]); v[m] = (v[m] - c) @ R.T * (1 + k) + c - [0, 0, rad * k * .85]
    add("eyes", H(v), e["f"], e["luv"]); tu, tl, tg = teeth(False, 0), teeth(True, C["jaw"]), blob(np.array([0, 1.5030, .104]), (.0185, .0085, .033), C["jaw"]); add("teeth", H(np.vstack([tu[0], tl[0]])), np.vstack([tu[1], tl[1] + len(tu[0])])); add("tongue", H(tg[0]), tg[1])
    for k, h in dict(hair=head_hair(who, rng), brow=brows(rng), lash=lashes(rng), **({"beard": beard(rng)} if who == 0 else {})).items():
        t, b, q, rad = h; root = (B[F[t]] * b[..., None]).sum(1); a = C["jaw"] * D * (LOW[F[t]] * b).sum(1); c, s = np.cos(a)[:, None], np.sin(a)[:, None]; q = np.stack([q[..., 0], q[..., 1] * c - q[..., 2] * s, q[..., 1] * s + q[..., 2] * c], -1); O[k] = BL(root[:, None] + q @ M.T); O[k + "_r"] = np.float32(rad * C["big"])
    O["head_o"] = BL(o); O["head_c"] = BL(H(np.array([[0, 1.60, .03]])))[0]; O["head_m"] = M; O.update({"fist" + S: BL(B[body["hand"] & (P0[:, 0] * s > 0) & (P0[:, 1] < .80)].mean(0)) for S, s in (("L", 1), ("R", -1))}); np.savez(os.path.join(OUT, f"{name or who}.npz"), **O); return O


if __name__ == "__main__":
    w = int(sys.argv[1]); o = bake(w, POSES[w]); print(w, {k: v.shape for k, v in o.items() if k.endswith("_v") or k in ("hair", "beard", "brow", "lash")}, "head", o["head_c"].round(3))
