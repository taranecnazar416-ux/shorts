"""Exact time of every spoken word: the script words are matched with the words a speech recogniser heard (build/asr_words.json) -> voice/words.json"""
import json, os, re, difflib
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); T = {int(k): v for k, v in json.load(open(H + "/voice/timings.json")).items()}; A = {int(k): v for k, v in json.load(open(H + "/build/asr_words.json")).items()}
nm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower()); NUM = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "ten": "10", "thirteen": "13", "fourteen": "14", "sixteen": "16", "thirty": "30"}; key = lambda w: NUM.get(nm(w), nm(w)); out, hit, tot, worst = {}, 0, 0, []
for n, lines in T.items():
    words = [(i, w) for i, (_, _, x) in enumerate(lines) for w in x.split()]; heard = A[n]; m = difflib.SequenceMatcher(None, [key(w) for _, w in words], [key(q[2]) for q in heard], autojunk=False); at = {}
    for a, b, k in m.get_matching_blocks():
        for j in range(k): at[a + j] = heard[b + j][:2]
    out[n] = []; g = 0
    for i, (a, b, x) in enumerate(lines):
        ws = x.split(); cost = [len(w) + 1 + (3 if w[-1] in ".,!?" else 0) for w in ws]; cum = [sum(cost[:j]) for j in range(len(ws) + 1)]; pts = [(0, a)]
        for j in range(1, len(ws)):
            q = at.get(g + j); est = a + (b - a) * cum[j] / cum[-1]
            if q and abs(q[0] - est) < .9 and q[0] > pts[-1][1] + .04 and q[0] < b - .05: pts.append((cum[j], q[0])); hit += 1; worst.append((round(abs(q[0] - est), 2), n, ws[j]))
        pts.append((cum[-1], b)); tot += len(ws) - 1; f = lambda c: next(p[1] + (r[1] - p[1]) * (c - p[0]) / (r[0] - p[0]) for p, r in zip(pts, pts[1:]) if p[0] <= c <= r[0]); out[n].append([[round(f(cum[j]), 3), round(f(cum[j + 1]), 3), ws[j]] for j in range(len(ws))]); g += len(ws)
json.dump(out, open(H + "/voice/words.json", "w")); print(f"{hit} of {tot} words matched; biggest corrections", sorted(worst)[-6:])
