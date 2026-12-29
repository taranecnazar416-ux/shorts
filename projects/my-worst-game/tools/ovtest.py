"""Runs every overlay and drawn scene on an empty picture: prints errors, unknown words and all sound cues."""
import sys, io, contextlib, os; H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); A = sys.argv[1:]; sys.argv = ['x']; sys.path.insert(0, H)
import make_video as m
from concurrent.futures import ProcessPoolExecutor
def one(n):
    im = m.Image.new("RGB", (m.W, m.H), (120, 200, 240)); E = {}; K = set(); b = io.StringIO()
    with contextlib.redirect_stdout(b):
        for t in [x * .9 for x in range(int(m.DUR[n] / .9) + 1)]:
            s = next((q for q in m.SC[n] if q.t0 <= t < q.t1), None)
            for f in (lambda: m.OV[n](im.copy(), t, lambda a, k: K.add((k, round(a, 2)))), lambda: s.fn(t) if isinstance(s, m.B) else 0):
                try: f()
                except Exception as e: E.setdefault(repr(e)[:160], round(t, 2))
    return n, E, K, set(b.getvalue().split('\n'))
if __name__ == '__main__':
    al = set(); w = set()
    with ProcessPoolExecutor(3) as ex:
        for n, E, K, W in ex.map(one, [int(a) for a in A] or m.SEQ):
            w |= W; al |= {k for k, _ in K}; [print('ERR', n, t, e) for e, t in E.items()]; [print('late', n, k) for k in K if k[1] > m.DUR[n]]
    print('\n'.join(sorted(w))); print(' '.join(sorted(al)))
