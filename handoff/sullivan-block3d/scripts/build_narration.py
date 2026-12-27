import subprocess, numpy as np, json, wave, os, sys
sys.path.insert(0, "/workspace/work_sullivan_block")
from lines import LINES

SR = 48000
BASE = "/workspace/work_sullivan_block"
ATEMPO = 1.03
LEAD = 0.5
GAP_IN = 0.28
GAP_SCENE = 0.55
EXTRA_SCENE_GAP = {"1": 1.0, "7": 0.35}  # hook 뒤 여유 + 졸업→반전 여운
TAIL = 2.0
TOTAL = 90.0


def load(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-af", f"atempo={ATEMPO}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def detect_segments(a, thr_db=-42.0, min_sil=0.32):
    hop = int(SR * 0.005); n = len(a) // hop
    env = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(env, 1e-7))
    loud = np.where(db > thr_db)[0]
    segs = []; st = loud[0]; pv = loud[0]
    for i in loud[1:]:
        if (i - pv) * 0.005 >= min_sil:
            segs.append((st * hop / SR, (pv + 1) * hop / SR)); st = i
        pv = i
    segs.append((st * hop / SR, (pv + 1) * hop / SR))
    return segs


def trim_and_tighten(a, internal=0.20, pad_head=0.02, pad_tail=0.06):
    segs = detect_segments(a)
    out = []
    for (s, e) in segs:
        s2 = max(0, s - pad_head); e2 = min(len(a) / SR, e + pad_tail)
        out.append(a[int(s2 * SR):int(e2 * SR)])
    pieces = []
    for i, p in enumerate(out):
        if i > 0:
            pieces.append(np.zeros(int(internal * SR), dtype=np.float32))
        pieces.append(p)
    return np.concatenate(pieces)


def level_line(a, target_db, max_gain=6.0, peak_ceiling_db=-1.0):
    hop = 960; n = len(a) // hop
    if n == 0:
        return a
    env = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(env, 1e-7))
    act = db > -40
    if not act.any():
        return a
    rms = 20 * np.log10(np.sqrt(np.mean(a[:n * hop].reshape(n, hop)[act] ** 2)))
    g = float(np.clip(target_db - rms, -max_gain, max_gain))
    out = a * (10 ** (g / 20))
    pk = 20 * np.log10(max(np.max(np.abs(out)), 1e-9))
    if pk > peak_ceiling_db:
        out = out * (10 ** ((peak_ceiling_db - pk) / 20))
    return out.astype(np.float32)


def main():
    pieces = [np.zeros(int(round(LEAD * SR)), dtype=np.float32)]; t = LEAD; timeline = []
    prev_scene = None
    for idx, (k, spk, text) in enumerate(LINES):
        sc = k[1]
        a = load(f"{BASE}/audio/{k}.mp3")
        p = trim_and_tighten(a)
        p = level_line(p, -18.8 if spk != "narr" else -19.5)
        if idx > 0:
            gap = GAP_SCENE if sc != prev_scene else GAP_IN
            if sc != prev_scene:
                gap += EXTRA_SCENE_GAP.get(prev_scene, 0.0)
            pieces.append(np.zeros(int(round(gap * SR)), dtype=np.float32))
            t += gap
        dur = len(p) / SR
        timeline.append({"key": k, "text": text, "scene": sc, "speaker": spk,
                         "start": round(t, 3), "end": round(t + dur, 3)})
        pieces.append(p); t += dur
        prev_scene = sc
    narration = np.concatenate(pieces)
    total = t
    json.dump({"lead": LEAD, "lines": timeline, "narration_end": round(total, 3)}, open(f"{BASE}/timeline.json", "w"),
              ensure_ascii=False, indent=1)
    with wave.open(f"{BASE}/audio/narration_raw.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(narration, -1, 1) * 32767).astype(np.int16).tobytes())
    print("narration ends at", round(total, 3), "tail after =", round(TOTAL - total, 2))
    for L in timeline:
        print(f"{L['key']:4s} sc{L['scene']} {L['start']:6.2f}-{L['end']:6.2f} ({L['end']-L['start']:4.2f}) {L['text']}")
    for sc in "12345678":
        ls = [L for L in timeline if L["scene"] == sc]
        print("scene", sc, ls[0]["start"], "→", ls[-1]["end"], f"span {ls[-1]['end']-ls[0]['start']:.2f}")


if __name__ == "__main__":
    main()
