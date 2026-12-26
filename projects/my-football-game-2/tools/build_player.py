"""Builds the footballer model (skinned mesh + kit) from Blender Studio's CC0 "Human Base Meshes" bundle.
Usage: <python with bpy> build_player.py human_base_meshes_bundle.blend LEVEL out.bin
Rest pose = standing, arms straight down. Axes in the output: x = the player's left, y = up, z = forward."""
import bpy, bmesh, json, struct, sys
import numpy as np
from mathutils import Vector
SRC, LEVEL, OUT = sys.argv[-3], int(sys.argv[-2]), sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=SRC)
src = bpy.data.objects['GEO-body_male_realistic']
for m in src.modifiers:
    if m.type == 'MULTIRES': m.levels = LEVEL; m.show_viewport = True
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(src.evaluated_get(dg))
CX = -2.2643


def arr(me):
    n = len(me.vertices); V = np.empty(n * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    F = np.array([list(p.vertices) + [-1] * (4 - len(p.vertices)) for p in me.polygons]); return V, F


V, F = arr(me)
uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
ls = np.array([p.loop_start for p in me.polygons])
fs = np.zeros(len(F), int); me.attributes['.sculpt_face_set'].data.foreach_get('value', fs)
print('mesh', V.shape, F.shape, len(np.unique(fs)))
V[:, 0] -= 0  # object space is already centred
# ---- parts from the bundle's face sets
P = dict(chest=[1], belly=[19], pelvis=[18], head=[17, 2, 3, 4, 5, 7, 8, 22], uaL=[21], uaR=[20], faL=[12], faR=[11], thL=[24], thR=[23], shL=[15], shR=[16])
P['haL'] = [9] + list(range(64, 84)); P['haR'] = [10] + list(range(84, 104))
P['ftR'] = [13, 26, 27, 28, 29, 30] + list(range(31, 46)); P['ftL'] = [14, 25] + list(range(46, 64))
part = np.array([''] * len(F), dtype=object)
for k, v in P.items(): part[np.isin(fs, v)] = k
# feet sets can be on either side: fix by position
cen = np.array([V[f[f >= 0]].mean(0) for f in F])
for a in ('ft', 'ha', 'ua', 'fa', 'th', 'sh'):
    m = np.array([p.startswith(a) and len(p) == 3 for p in part]); part[m & (cen[:, 0] > 0)] = a + 'L'; part[m & (cen[:, 0] <= 0)] = a + 'R'
vs = lambda *ps: np.unique(np.concatenate([F[part == p].ravel() for p in ps]))
ring = lambda a, b: V[[i for i in np.intersect1d(vs(a), vs(b)) if i >= 0]].mean(0)
J = {'pelvis': np.array([0, .0, .92]), 'spine': np.array([0, .005, 1.02]), 'chest': np.array([0, .015, 1.17]), 'neck': np.array([0, .015, 1.43]), 'head': np.array([0, -.015, 1.52]), 'top': np.array([0, -.03, 1.70])}
for s, sg in (('L', 1), ('R', -1)):
    J['clav' + s] = np.array([sg * .03, .0, 1.395]); J['sho' + s] = np.array([sg * .168, .012, 1.352])
    J['elb' + s] = ring('ua' + s, 'fa' + s); J['wri' + s] = ring('fa' + s, 'ha' + s)
    J['hand' + s] = J['wri' + s] + (J['wri' + s] - J['elb' + s]) * .55
    J['hip' + s] = np.array([sg * .088, .0, .865]); J['knee' + s] = ring('th' + s, 'sh' + s); J['ank' + s] = ring('sh' + s, 'ft' + s) + [0, .0, .02]
    J['toe' + s] = J['ank' + s] + np.array([sg * .05, -.14, -.05])
print({k: v.round(3).tolist() for k, v in J.items()})
BONES = [('pelvis', None, 'pelvis', 'spine'), ('spine', 'pelvis', 'spine', 'chest'), ('chest', 'spine', 'chest', 'neck'), ('neck', 'chest', 'neck', 'head'), ('head', 'neck', 'head', 'top')]
for s in 'LR':
    BONES += [('clav' + s, 'chest', 'clav' + s, 'sho' + s), ('sho' + s, 'clav' + s, 'sho' + s, 'elb' + s), ('elb' + s, 'sho' + s, 'elb' + s, 'wri' + s), ('wri' + s, 'elb' + s, 'wri' + s, 'hand' + s),
              ('hip' + s, 'pelvis', 'hip' + s, 'knee' + s), ('knee' + s, 'hip' + s, 'knee' + s, 'ank' + s), ('ank' + s, 'knee' + s, 'ank' + s, 'toe' + s)]
names = [b[0] for b in BONES]; NB = len(names)
# ---- automatic (heat) weights
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
ob = bpy.data.objects.new('body', me); bpy.context.scene.collection.objects.link(ob)
ad = bpy.data.armatures.new('rig'); ao = bpy.data.objects.new('rig', ad); bpy.context.scene.collection.objects.link(ao)
bpy.context.view_layer.objects.active = ao; ao.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n, p, a, b in BONES:
    e = ad.edit_bones.new(n); e.head = Vector(J[a]); e.tail = Vector(J[b])
    if p: e.parent = ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ao
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
Wt = np.zeros((len(V), NB)); gi = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
for v in me.vertices:
    for g in v.groups:
        if g.group in gi: Wt[v.index, gi[g.group]] = g.weight
print('unweighted', (Wt.sum(1) < .01).sum())
bad = Wt.sum(1) < .01
if bad.any():
    good = np.where(~bad)[0]
    for i in np.where(bad)[0]: Wt[i] = Wt[good[((V[good] - V[i]) ** 2).sum(1).argmin()]]
Wt /= Wt.sum(1, keepdims=True)
# head is rigid above the jaw
hz = np.zeros(len(V), bool); hv = vs('head'); hv = hv[hv >= 0]; hz[hv] = True
k = np.clip((V[:, 2] - 1.45) / .05 + (-V[:, 1] - .05) / .08, 0, 1) * hz
one = np.zeros(NB); one[names.index('head')] = 1; Wt = Wt * (1 - k[:, None]) + one * k[:, None]


def rot_between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


# ---- re-pose: arms and legs straight down
T = {n: (np.eye(3), np.zeros(3)) for n in names}; NJ = dict(J)
for s, sg in (('L', 1), ('R', -1)):
    down = np.array([sg * .06, .0, -1.0])
    for (ch, base) in ((('sho', 'elb', 'wri', 'hand'), None), (('hip', 'knee', 'ank'), None)):
        at = NJ[ch[0] + s].copy()
        for a, b in zip(ch, ch[1:]):
            d = J[b + s] - J[a + s]; tgt = down if ch[0] == 'sho' else np.array([sg * .012, .0, -1.0])
            R = rot_between(d, tgt); T[a + s] = (R, at - R @ J[a + s]); at = at + R @ d; NJ[b + s] = at.copy()
        if ch[0] == 'hip':
            f = np.array([sg * .05, -.14, 0]); R = rot_between(np.array([f[0], f[1], 0]), np.array([sg * .02, -.15, 0])); T['ank' + s] = (R, at - R @ J['ank' + s])
Rb = np.array([T[n][0] for n in names]); tb = np.array([T[n][1] for n in names])
V = np.einsum('vb,bij,vj->vi', Wt, Rb, V) + Wt @ tb
J = NJ
ZOFF = -V[:, 2].min(); V[:, 2] += ZOFF; print('height', V[:, 2].max(), 'lift', ZOFF)
for k_ in J: J[k_] = J[k_] + np.array([0, 0, ZOFF])
cen = np.array([V[f[f >= 0]].mean(0) for f in F]); HB = lambda z: z + ZOFF


# ---- helpers on sub-meshes
def tri(fc):
    out = []
    for f in fc:
        out.append((f[0], f[1], f[2]))
        if f[3] >= 0: out.append((f[0], f[2], f[3]))
    return np.array(out)


def normals(V, F):
    t = tri(F); n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, t[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def sub(mask):
    f = F[mask]; ids = np.unique(f[f >= 0]); mp = np.full(len(V) + 1, -1); mp[ids] = np.arange(len(ids)); return ids, mp[f]


def edges(fc):
    e = []
    for f in fc:
        q = [x for x in f if x >= 0]; e += [(min(a, b), max(a, b)) for a, b in zip(q, q[1:] + q[:1])]
    return np.array(e)


def smooth(X, fc, it, lam=.5, pin=None):
    e = edges(fc); eu, c = np.unique(e, axis=0, return_counts=True); bd = eu[c == 1]; bv = np.zeros(len(X), bool); bv[bd.ravel()] = True
    def lap(X, ed, m):
        S = np.zeros_like(X); n = np.zeros(len(X)); np.add.at(S, ed[:, 0], X[ed[:, 1]]); np.add.at(S, ed[:, 1], X[ed[:, 0]]); np.add.at(n, ed[:, 0], 1); np.add.at(n, ed[:, 1], 1)
        r = X.copy(); ok = m & (n > 0); r[ok] = X[ok] + lam * (S[ok] / n[ok, None] - X[ok]); return r
    for _ in range(it):
        Xi = lap(X, eu, ~bv); Xi[bv] = lap(X, bd, bv)[bv] if len(bd) else Xi[bv]
        X = Xi
    return X, bv


N = normals(V, F)
G = {}                                          # name -> dict(V, F(tri), uv, W)
IT = 1 if LEVEL == 0 else 3


def radial(X, a, b, k):
    """scale away from the axis a->b by k(t)"""
    d = b - a; t = np.clip((X - a) @ d / (d @ d), 0, 1); c = a + t[:, None] * d; return c + (X - c) * k(t)[:, None]


def tpos(a, b, X): d = b - a; return (X - a) @ d / (d @ d)


sides = {s: 1 if s == 'L' else -1 for s in 'LR'}
up_t = np.zeros(len(F)); th_t = np.zeros(len(F)); sh_t = np.zeros(len(F))
for s in 'LR':
    m = part == 'ua' + s; up_t[m] = tpos(J['sho' + s], J['elb' + s], cen[m])
    m = part == 'th' + s; th_t[m] = tpos(J['hip' + s], J['knee' + s], cen[m])
    m = part == 'sh' + s; sh_t[m] = tpos(J['knee' + s], J['ank' + s], cen[m])
isp = lambda *a: np.isin(part, a)
SL, SH, SK, NK = .74, .80, .10, HB(1.436)
neckcut = cen[:, 2] - .28 * cen[:, 1]            # tilted neck line: lower at the front
M_shirt = (isp('chest') & (neckcut < NK)) | isp('belly') | (isp('pelvis') & (cen[:, 2] > HB(.815))) | (isp('uaL', 'uaR') & (up_t < SL))
M_shorts = isp('pelvis') | (isp('belly') & (cen[:, 2] < HB(1.0))) | (isp('thL', 'thR') & (th_t < SH))
M_sock = isp('shL', 'shR') & (sh_t > SK) | (isp('ftL', 'ftR') & (cen[:, 2] > .055))


def weights(ids, fc, it=0):
    w = Wt[ids]
    if it: w, _ = smooth(w, fc, it)
    return w / w.sum(1, keepdims=True)


def relax(ids, fc, off, it, minoff):
    """offset along the normals, smooth like cloth, then push back outside the body"""
    B, n = V[ids], N[ids]; X = B + n * (off[:, None] if np.ndim(off) else off)
    X, bv = smooth(X, fc, it * (1 if LEVEL == 0 else 4)); d = ((X - B) * n).sum(1); X += n * np.maximum(0, minoff - d)[:, None]
    X, _ = smooth(X, fc, 2); return X, bv


# ---- shirt
ids, fc = sub(M_shirt); X, bv = relax(ids, fc, .016, 14, .010)
arm = np.zeros(len(ids)); ta = np.zeros(len(ids)); an = np.zeros(len(ids))
for s in 'LR':
    iv = np.isin(ids, vs('ua' + s)); t = tpos(J['sho' + s], J['elb' + s], X); k = iv & (t > .15)
    X[k] = radial(X[k], J['sho' + s], J['elb' + s], lambda t: 1 + .30 * np.clip((t - .15) / .5, 0, 1)); d_ = J['elb' + s] - J['sho' + s]; r_ = X - J['sho' + s] - np.outer(t, d_); sg = 1 if d_[0] + J['sho' + s][0] > 0 else -1; arm[iv & (t > .30) & (np.linalg.norm(r_, axis=1) < .125)] = 1; ta[iv] = t[iv]; an[iv] = np.abs(np.arctan2(r_[iv][:, 0] * sg, -r_[iv][:, 1]))
    e = iv & bv & (t > .5); d = J['elb' + s] - J['sho' + s]; X[e] += np.outer(SL - t[e], d)      # straight sleeve hem
lo = np.clip((HB(1.22) - X[:, 2]) / .3, 0, 1) * (arm == 0); X[:, 0] *= 1 + .07 * lo; X[:, 1] = .0 + (X[:, 1]) * (1 + .13 * lo)
hem = bv & (X[:, 2] < HB(.95)) & (arm == 0); X[hem, 2] = HB(.80)
near = (X[:, 2] < HB(.86)) & (arm == 0) & ~hem; X[near, 2] = HB(.80) + (X[near, 2] - HB(.815)) * .95 + .012
collar = bv & (X[:, 2] > HB(1.3))
cl = X[collar]; print('collar verts', collar.sum(), cl.min(0).round(3), cl.max(0).round(3))
# uv: front half u in 0..0.5, back half 0.5..1, sleeves in a separate strip (v < 0)
n2 = normals(X, fc); tf = tri(fc); fcen = X[tf].mean(1); front = n2[tf].mean(1)[:, 1] < 0; sl = arm[tf].mean(1) > .5
def shirt_uv(p, fr, s_, tt, a):      # sleeves: same texture density as the body, mirrored front/back so there is no seam
    if s_: return (.03 + a / np.pi * .21, -.05 - .40 * np.clip(tt / SL, 0, 1))
    u = .25 + p[0] / .56 * .5 if fr else .75 - p[0] / .56 * .5; return (np.clip(u, 0 if fr else .5, .5 if fr else 1), (p[2] - HB(.78)) / .68)
VV, UU, WW, TT = [], [], [], []; key = {}; wS = weights(ids, fc, 3)
for ti, t in enumerate(tf):
    r = []
    for q in t:
        k = (q, bool(front[ti]) if not sl[ti] else 2)
        if k not in key: key[k] = len(VV); VV.append(X[q]); UU.append(shirt_uv(X[q], front[ti], sl[ti], ta[q], an[q])); WW.append(wS[q])
        r.append(key[k])
    TT.append(r)
G['shirt'] = dict(V=np.array(VV), F=np.array(TT), uv=np.array(UU), W=np.array(WW))
# collar band: a small rolled strip following the neck opening
be = edges(fc); eu, c = np.unique(be, axis=0, return_counts=True); bd = [e for e in eu[c == 1] if collar[e[0]] and collar[e[1]]]
nx = {}; [nx.setdefault(a, []).append(b) or nx.setdefault(b, []).append(a) for a, b in bd]
loop = [bd[0][0]]; prev = None
while True:
    c_ = [q for q in nx[loop[-1]] if q != prev]
    prev = loop[-1]
    if not c_ or c_[0] == loop[0]: break
    loop.append(c_[0])
Lp = X[loop]
for _ in range(6): Lp = Lp * .5 + (np.roll(Lp, 1, 0) + np.roll(Lp, -1, 0)) * .25
m_ = Lp.mean(0); prof = [(.003, -.010), (.0045, .0), (.001, .009), (-.005, .011), (-.007, .002)]; RV, RT, RW = [], [], []; n = len(loop)
for i in range(n):
    r = Lp[i] - m_; r[2] = 0; r /= np.linalg.norm(r)
    for a, b in prof: RV.append(Lp[i] + r * a + np.array([0, 0, b])); RW.append(wS[loop[i]])
for i in range(n):
    for j in range(len(prof) - 1):
        a, b, c0, d0 = i * 5 + j, i * 5 + j + 1, ((i + 1) % n) * 5 + j, ((i + 1) % n) * 5 + j + 1; RT += [(a, c0, b), (b, c0, d0)]
G['collar'] = dict(V=np.array(RV), F=np.array(RT), uv=np.zeros((len(RV), 2)), W=np.array(RW))
# ---- shorts
ids, fc = sub(M_shorts); X, bv = relax(ids, fc, .010, 16, .006); side = np.sign(V[ids][:, 0])
for s in 'LR':
    k = (np.isin(ids, vs('th' + s))) & (side == sides[s]); t = tpos(J['hip' + s], J['knee' + s], X); X[k] = radial(X[k], J['hip' + s], J['knee' + s], lambda t: 1 + .24 * np.clip(t / .6, 0, 1))
    e = k & bv; X[e] += np.outer(SH - t[e], J['knee' + s] - J['hip' + s])
inn = (X[:, 2] < HB(.80)); X[inn, 0] = np.where(side[inn] >= 0, np.maximum(X[inn, 0], .006), np.minimum(X[inn, 0], -.006))
tf = tri(fc); G['shorts'] = dict(V=X, F=tf, uv=np.stack([np.arctan2(X[:, 0] - side * .088, -X[:, 1]) / 6.283 + .5, (X[:, 2] - .5) / .5], 1), W=weights(ids, fc, 4))
# ---- socks
ids, fc = sub(M_sock); X, bv = relax(ids, fc, .006, 3, .004); k_ = bv & (X[:, 2] > HB(.3)); X[k_, 2] = X[k_, 2] * .15 + X[k_, 2].mean() * .85 + .006; kt = np.where(X[:, 0] > 0, tpos(J['kneeL'], J['ankL'], X), tpos(J['kneeR'], J['ankR'], X))
G['socks'] = dict(V=X, F=tri(fc), uv=np.stack([np.zeros(len(X)), 1 - kt], 1), W=weights(ids, fc))
# ---- boots: hull of each foot, remeshed and smoothed into a shoe
BV, BF, BW, BU = [], [], [], []; o0 = 0
for s in 'LR':
    f = V[[i for i in vs('ft' + s) if i >= 0]]; f = f[f[:, 2] < .088]
    bm = bmesh.new(); [bm.verts.new(p) for p in f]; bmesh.ops.convex_hull(bm, input=bm.verts); [bm.verts.remove(v) for v in list(bm.verts) if not v.link_faces]
    m2 = bpy.data.meshes.new('b'); bm.to_mesh(m2); o2 = bpy.data.objects.new('b' + s, m2); bpy.context.scene.collection.objects.link(o2)
    r = o2.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .009 if LEVEL == 0 else .006
    d = o2.modifiers.new('d', 'DISPLACE'); d.strength = .006; d.mid_level = 0
    sm = o2.modifiers.new('s', 'SMOOTH'); sm.factor = .5; sm.iterations = 5 if LEVEL == 0 else 10
    m3 = bpy.data.meshes.new_from_object(o2.evaluated_get(bpy.context.evaluated_depsgraph_get())); X, fb = arr(m3); X[:, 2] = np.maximum(X[:, 2], -.004)
    # lower the instep in front of the ankle and open the collar
    w = np.zeros((len(X), NB)); w[:, names.index('ank' + s)] = 1; tf = tri(fb)
    ny = X[:, 1]; BU.append(np.stack([(ny + .16) / .28, X[:, 2] / .1], 1)); BV.append(X); BF.append(tf + o0); BW.append(w); o0 += len(X)
G['boots'] = dict(V=np.concatenate(BV), F=np.concatenate(BF), uv=np.concatenate(BU), W=np.concatenate(BW))
# ---- skin: what is not covered (keep a margin under the hems)
cov = (isp('chest') & (neckcut < NK - .045)) | isp('belly', 'pelvis') | (isp('uaL', 'uaR') & (up_t < SL - .28)) | (isp('thL', 'thR') & (th_t < SH - .25)) | (isp('shL', 'shR') & (sh_t > SK + .08)) | isp('ftL', 'ftR')
hands = isp('haL', 'haR')


def skin_group(mask):
    """own uv: head on a cylinder (upper 3/4 of the texture), limbs in the lower strip"""
    fi = np.where(mask)[0]; key = {}; VV, UU, WW, TT = [], [], [], []; cy = -.015
    ang = np.arctan2(V[:, 0], -(V[:, 1] - cy)) / (2 * np.pi)
    for i in fi:
        f = [q for q in F[i] if q >= 0]; r = []; hd = part[i] == 'head' or cen[i][2] > HB(1.40); a = ang[f]
        if hd and a.max() - a.min() > .5: a = np.where(a < 0, a + 1, a)
        for q, u in zip(f, a):
            uvq = (.5 + u, .25 + .75 * np.clip((V[q, 2] - 1.42) / .29, 0, 1)) if hd else (V[q, 0] * 2 + .5, .24 * np.clip(V[q, 2] / 1.45, 0, 1))
            k = (q, round(uvq[0], 5), hd)
            if k not in key: key[k] = len(VV); VV.append(V[q]); UU.append(uvq); WW.append(Wt[q])
            r.append(key[k])
        TT.append(r[:3])
        if len(r) == 4: TT.append([r[0], r[2], r[3]])
    return dict(V=np.array(VV), F=np.array(TT), uv=np.array(UU), W=np.array(WW), N=None)


G['skin'] = skin_group(~cov & ~hands); G['hands'] = skin_group(hands)
# gloves: thicker hands for keepers
g = {k: (v.copy() if v is not None else None) for k, v in G['hands'].items()}
ids, fc = sub(hands); X, _ = smooth(V[ids] + N[ids] * .007, fc, 3); G['gloves'] = dict(V=X, F=tri(fc), uv=np.zeros((len(X), 2)), W=weights(ids, fc))
# ---- scalp for hair (dense patch) ; hair mask h: >0 inside the hairline
hf = isp('head') & (cen[:, 2] > cen[isp('head'), 2].max() - .19); ids, fc = sub(hf); G['scalp'] = dict(V=V[ids], F=tri(fc), uv=np.zeros((len(ids), 2)), W=Wt[ids])
np.savez(OUT + '.head.npz', V=G['skin']['V'], F=G['skin']['F'], uv=G['skin']['uv'])
# ---- eyes
bpy.ops.wm.open_mainfile(filepath=SRC)
dz = np.array([0, 0, 0.]); ev, ef, eu, ew, o0 = [], [], [], [], 0; oh = J['head']
shift = V[hv].mean(0); EY = {}
for s in 'LR':
    e = bpy.data.objects['GEO-body_male_realistic.eye.' + s]; X = np.array([e.matrix_world @ v.co for v in e.data.vertices]); X[:, 0] -= CX; _, fe = arr(e.data)
    X[:, 2] += ZOFF; c = (X.min(0) + X.max(0)) / 2; r = (X.max(0) - X.min(0)).max() / 2; q = X - c; q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); print('eye', s, c, r, 'front uv', np.arccos(np.clip(-q[X[:, 1].argmin(), 1], -1, 1))); EY[s] = c.tolist()
    ang = np.arccos(np.clip(-q[:, 1], -1, 1)) / np.pi; az = np.arctan2(q[:, 2], q[:, 0]); eu.append(np.stack([.5 + ang * np.cos(az), .5 + ang * np.sin(az)], 1))
    w = np.zeros((len(X), NB)); w[:, names.index('head')] = 1; ev.append(X); ef.append(tri(fe) + o0); ew.append(w); o0 += len(X)
G['eyes'] = dict(V=np.concatenate(ev), F=np.concatenate(ef), uv=np.concatenate(eu), W=np.concatenate(ew))
# ---- write: json header + float32/uint blobs, axes converted to three.js (x, z, -y)
hdr = dict(bones=[], groups={}, eyes={s: [v[0], v[2], -v[1]] for s, v in EY.items()}); blob = b''
for n, p, a, _ in BONES: hdr['bones'].append(dict(name=n, parent=p, pos=[float(J[a][0]), float(J[a][2]), float(-J[a][1])]))
def put(a):
    global blob
    o = len(blob); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4); return [o, int(a.size)]
for k, g in G.items():
    X = g['V'][:, [0, 2, 1]] * [1, 1, -1]; w = g['W']; idx = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, idx, 1); ww /= ww.sum(1, keepdims=True)
    hdr['groups'][k] = dict(pos=put(X.astype('<f4')), uv=put(g['uv'].astype('<f4')), si=put(idx.astype('<u2')), sw=put(ww.astype('<f4')), idx=put(g['F'].astype('<u4')))
    print(k, len(X), len(g['F']), X.min(0).round(2), X.max(0).round(2))
h = json.dumps(hdr).encode(); h += b' ' * (-len(h) % 4)
open(OUT, 'wb').write(struct.pack('<I', len(h)) + h + blob); print(OUT, len(h) + len(blob))
