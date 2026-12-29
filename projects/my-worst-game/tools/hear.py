"""Speech recogniser hears every part -> build/asr_words.json (used by align.py)"""
import json, sys, glob, os
import wave, numpy as np
from faster_whisper import WhisperModel
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); m = WhisperModel(sys.argv[1], compute_type="int8", cpu_threads=4, download_root=sys.argv[2]); out = {}
def load(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(10**9), np.int16).astype(np.float32) / 32768; n = int(len(a) * 16000 / w.getframerate()); return np.interp(np.arange(n) * w.getframerate() / 16000, np.arange(len(a)), a).astype(np.float32)
P = [int(a) for a in sys.argv[3:]] or range(1, 17)
if sys.argv[3:]: out = json.load(open(H + "/build/asr_words.json"))
for n in P: out[str(n)] = [[w.start, w.end, w.word.strip()] for s in m.transcribe(load(H + f"/voice/part{n:02d}.wav"), language="en", word_timestamps=True, beam_size=1)[0] for w in s.words]
json.dump(out, open(H + "/build/asr_words.json", "w")); print(sum(map(len, out.values())), "words")
