"""Video v4 edit (v3) — SINGLE-PASS trim: webm ke clusters out-of-order hain,
isliye seek-based cutting unreliable hai. Poori recording ek baar decode karo,
har sub-segment ko trim filter se nikalo, ek hi concat me jodo.
Usage: python3 edit_video4.py <rec.webm> <timeline.jsonl>
Output: morning-briefing-agent-demo-v4.mp4 (audio = audio-full-v3.m4a reuse)
"""
import json, subprocess, sys, os

WEBM = sys.argv[1]
TL = sys.argv[2]
D = os.path.dirname(os.path.abspath(__file__))  # demo/
ROOT = os.path.dirname(D)  # starter/

events = {}
with open(TL) as f:
    for line in f:
        try:
            r = json.loads(line)
            events.setdefault(r["event"], r["t"])
        except Exception:
            pass

def T(name, default=None):
    if name not in events:
        print(f"WARN: timeline me '{name}' nahi hai")
        return default
    return events[name]

# Scene durations (voiceover clip + 0.7 gap, last = clip only) — v3 audio se match.
DURS = [10.10, 5.22, 7.50, 4.50, 7.94, 7.42, 9.22, 5.98, 7.94, 8.24]
TOTAL = sum(DURS)

s1s, s1e = T("s1-start"), T("s1-end")
s2s, s2e = T("s2-start"), T("s2-end")
s3s, s3c, s3set = T("s3-start"), T("s3-clicked"), T("s3-settled")
s4s, s4t, s4set = T("s4-start"), T("s4-typed"), T("s4-settled")
s5s, s5e = T("s5-start"), T("s5-end")
s6s, s7s, s7e = T("s6-start"), T("s7-start"), T("s7-end")
s8s, a1c, a2set = T("s8-start"), T("s8-approve1-clicked"), T("s8-approve2-settled")
s9s, s9c, s9set = T("s9-start"), T("s9-clicked"), T("s9-settled")
s10s, s10e = T("s10-start"), T("s10-end")

scenes = [
    ([(s1s, s1e)], s1e),
    ([(s2s, s2e)], s2e),
    ([(s3s, s3c + 1.5)], s3set),
    ([(s4s, s4t + 1.5)], s4set),
    ([(s5s, s5e)], s5e),
    ([(s6s, s7s)], s7s),
    ([(s7s, s7e)], s7e),
    ([(s8s, a1c + 1.0)], a2set),
    ([(s9s, s9c + 1.5)], s9set),
    ([(s10s, s10e)], s10e),
]

# Har scene ke sub-segments banao; scene ki total duration = target (hold se bharo,
# ya action zyada ho to trim karo). Video end se aage mat jao (102.88s).
VEND = 102.80
segs = []
for i, (parts, settled) in enumerate(scenes, 1):
    dur = DURS[i - 1]
    total = sum(e - s for s, e in parts)
    ss = list(parts)
    if total < dur - 0.05:
        ss.append((settled, min(settled + (dur - total), VEND)))
    # agar abhi bhi zyada hai (action hi lamba), to pehle segment ko trim karo
    acc = 0.0
    out = []
    for s, e in ss:
        if acc >= dur:
            break
        e2 = min(e, s + (dur - acc))
        out.append((round(s, 2), round(e2, 2)))
        acc += e2 - s
    segs.extend(out)
    print(f"scene {i}: {[(a, b) for a, b in out]} = {acc:.2f}s / {dur:.2f}s")

n = len(segs)
print(f"total sub-segments: {n}")
# filtergraph: split -> trim each -> concat
fg = f"[0:v]split={n}" + "".join(f"[v{k}]" for k in range(n)) + ";"
for k, (s, e) in enumerate(segs):
    fg += f"[v{k}]trim=start={s:.2f}:end={e:.2f},setpts=PTS-STARTPTS[t{k}];"
fg += "".join(f"[t{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,fps=30,tpad=stop_duration=0.3:stop_mode=clone,format=yuv420p[vout]"

def run(cmd):
    print("+", " ".join(cmd)[:400], flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f"FAILED: {cmd[0]}")

run(["ffmpeg", "-y", "-v", "error", "-i", WEBM, "-filter_complex", fg,
     "-map", "[vout]", "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
     os.path.join(D, "video-only-v4.mp4")])
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(D, "video-only-v4.mp4"),
     "-i", os.path.join(D, "audio-full-v3.m4a"), "-c:v", "copy", "-c:a", "aac", "-shortest",
     os.path.join(ROOT, "morning-briefing-agent-demo-v4.mp4")])
r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
                    "-of", "csv=p=0", os.path.join(ROOT, "morning-briefing-agent-demo-v4.mp4")],
                   capture_output=True, text=True)
print(r.stdout.strip())
print("EDIT-V4-OK")
