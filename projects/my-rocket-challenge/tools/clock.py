#!/usr/bin/env python3
"""The real stopwatch of the challenge.
clock.py start r10 10      -> starts a 10 minute round and a watcher that keeps a copy of every saved version
clock.py log r10 "text"    -> writes a note with the real time, prints the time left
clock.py left r10          -> time left
At zero the watcher copies the last version to final/ and makes the file read-only: hands off the keyboard."""
import json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROUNDS = os.path.join(HERE, "..", "rounds")
cmd, rnd = sys.argv[1], sys.argv[2]; D = os.path.join(ROUNDS, rnd); CK, LOG = os.path.join(D, "clock.json"), os.path.join(D, "log.jsonl")


def note(kind, **k):
    c = json.load(open(CK)); e = round(time.time() - c["t0"], 1)
    with open(LOG, "a") as f: f.write(json.dumps(dict(t=e, kind=kind, **k), ensure_ascii=False) + "\n")
    return e, c["limit"]


mmss = lambda s: f"{int(s) // 60:02d}:{int(s) % 60:02d}"
if cmd == "start":
    if os.path.exists(CK): sys.exit("this round already ran, it can not be started twice")
    os.makedirs(os.path.join(D, "snaps")); os.makedirs(os.path.join(D, "looks")); lim = float(sys.argv[3]) * 60
    json.dump(dict(t0=time.time(), limit=lim, started=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())), open(CK, "w")); note("start", limit=lim)
    subprocess.Popen([sys.executable, __file__, "watch", rnd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); print("GO", mmss(lim))
elif cmd == "watch":
    c = json.load(open(CK)); seen = {}; BIN = os.path.join(HERE, "..", "build", "models", rnd); os.makedirs(BIN, exist_ok=True)
    while True:
        e = time.time() - c["t0"]
        for f in sorted(os.listdir(D)):
            p = os.path.join(D, f)
            if f.endswith((".glb", ".jpg", ".png")) and os.path.isfile(p):
                m = os.stat(p).st_mtime_ns
                if seen.get(f) != m and time.time_ns() - m > 400_000_000:
                    seen[f] = m; shutil.copy(p, os.path.join(BIN, f"{int(e):04d}_{f}")); note("model", file=f, kb=os.path.getsize(p) // 1024)
            if f.endswith((".html", ".js", ".py")) and os.path.isfile(p):
                m = os.stat(p).st_mtime_ns
                if seen.get(f) != m and time.time_ns() - m > 150_000_000:
                    seen[f] = m; s = open(p, encoding="utf-8").read(); shutil.copy(p, os.path.join(D, "snaps", f"{int(e):04d}_{f}")); note("save", file=f, lines=s.count("\n") + 1, chars=len(s))
        if e >= c["limit"]:
            os.makedirs(os.path.join(D, "final"), exist_ok=True)
            for f in seen: shutil.copy(os.path.join(D, f), os.path.join(D, "final", f)); os.chmod(os.path.join(D, f), 0o444); os.chmod(os.path.join(D, "final", f), 0o444)
            note("STOP"); break
        time.sleep(0.25)
elif cmd == "log": e, lim = note("note", text=sys.argv[3]); print(f"[{mmss(e)}] left {mmss(max(0, lim - e))}")
elif cmd == "left": c = json.load(open(CK)); e = time.time() - c["t0"]; print(f"[{mmss(e)}] left {mmss(max(0, c['limit'] - e))}")
