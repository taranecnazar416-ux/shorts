"""Finished piece of the video with sound: piece.py out.mp4 6 7"""
import sys, os, json; A = sys.argv[1:]; sys.argv = ['x']; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import make_video as m
from audio import mix_audio
S = [int(a) for a in A[1:]]; m.TRANS[:] = m.TRANS[S[0] - 1:S[0] - 1 + len(S) - 1]; m.SEQ[:] = S; st, a = {}, 0
for n in S: st[n] = a; a += m.DUR[n] - m.XF
sf = {n: [tuple(x) for x in json.load(open(f"{m.BUILD}/sfx_{n}.json"))] for n in S}; mix_audio(S, st, m.DUR, sf, m.BUILD + "/piece.wav", m.LEAD, m.TRANS, m.TRANS_SFX, m.AMB, m.MUS, [s for s in m.SONG if s[0] in S]); m.assemble(m.BUILD + "/piece.wav", A[0], 26e6)
