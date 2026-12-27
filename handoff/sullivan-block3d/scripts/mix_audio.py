import subprocess, numpy as np, wave, json, re, os

SR = 48000
BASE = "/workspace/work_sullivan_block"
TOTAL = 90.0
TARGET_I = -17.25
TP_LIMIT = -2.9


def load(path, stereo=True):
    ch = 2 if stereo else 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, ch).astype(np.float64)


def save(path, a):
    a = np.clip(a, -1, 1)
    pcm = (a * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def measure(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = p.stderr
    # take the summary block (last occurrence)
    mi = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    mt = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    return float(mi[-1]), float(mt[-1])


def main():
    N = int(TOTAL * SR)
    nar = load(f"{BASE}/audio/narration_raw.wav", stereo=False)  # (N,1)
    nar = np.hstack([nar, nar])
    if len(nar) < N:
        nar = np.vstack([nar, np.zeros((N - len(nar), 2))])
    nar = nar[:N]

    bgm = load(f"{BASE}/audio/bgm.mp3", stereo=True)
    if len(bgm) < N:
        bgm = np.vstack([bgm, np.zeros((N - len(bgm), 2))])
    bgm = bgm[:N]

    # fades: in 0.8s, out 1.5s at the end
    t = np.arange(N) / SR
    fi = np.clip(t / 0.8, 0, 1); fi = fi * fi * (3 - 2 * fi)
    fo = np.clip((TOTAL - t) / 1.5, 0, 1); fo = fo * fo * (3 - 2 * fo)
    bgm = bgm * (fi * fo)[:, None]

    # voice activity envelope (20 ms hop)
    hop = 960
    nf = N // hop
    mono = nar.mean(axis=1)
    fr = mono[:nf * hop].reshape(nf, hop)
    env = np.sqrt(np.mean(fr ** 2, axis=1))
    env_db = 20 * np.log10(np.maximum(env, 1e-7))
    active = env_db > -42
    v_rms = np.sqrt(np.mean(fr[active] ** 2))
    v_active_db = 20 * np.log10(v_rms)
    bm = bgm.mean(axis=1)[:nf * hop].reshape(nf, hop)
    b_rms = np.sqrt(np.mean(bm[active] ** 2))
    b_active_db = 20 * np.log10(np.maximum(b_rms, 1e-9))
    duck_db = v_active_db - 21.0 - b_active_db  # bgm 21 dB under voice while speaking
    free_bonus_db = 6.0
    print("voice active RMS dBFS", round(v_active_db, 2), "bgm active RMS dBFS", round(b_active_db, 2),
          "duck gain dB", round(duck_db, 2))
    target_db = np.where(active, duck_db, duck_db + free_bonus_db)
    g = np.zeros(nf)
    ATT = 0.06; REL = 0.5
    cur = target_db[0]
    for i in range(nf):
        tgt = target_db[i]
        if i + 3 < nf and active[i:i + 3].any() and not active[i]:
            tgt = duck_db
        tau = ATT if tgt < cur else REL
        a = 1 - np.exp(-0.02 / tau)
        cur = cur + (tgt - cur) * a
        g[i] = cur
    g_s = np.interp(np.arange(N) / hop, np.arange(nf) + 0.5, g)
    g_lin = 10 ** (g_s / 20)
    bgm_d = bgm * g_lin[:, None]

    mix = nar + bgm_d
    save(f"{BASE}/audio/mix_premaster.wav", mix)
    I, TP = measure(f"{BASE}/audio/mix_premaster.wav")
    print("premaster I", I, "TP", TP)

    gain_db = TARGET_I - I
    cur_path = f"{BASE}/audio/mix_premaster.wav"
    for it in range(4):
        out = f"{BASE}/audio/mix_final.wav"
        lim = 10 ** (TP_LIMIT / 20)
        af = f"volume={gain_db:.3f}dB"
        if TP + gain_db > TP_LIMIT:
            af += f",alimiter=level_in=1:level_out=1:limit={lim:.4f}:attack=5:release=80:level=disabled"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", cur_path, "-af", af, "-ar", str(SR), "-ac", "2",
                        "-c:a", "pcm_s16le", out], check=True)
        I2, TP2 = measure(out)
        print(f"iter {it}: gain {gain_db:.3f} dB -> I {I2} TP {TP2}")
        if abs(I2 - TARGET_I) <= 0.12 and TP2 <= TP_LIMIT + 0.05:
            break
        gain_db += (TARGET_I - I2)
        cur_path = out if TP + gain_db <= TP_LIMIT else f"{BASE}/audio/mix_premaster.wav"
    print("FINAL", I2, TP2, os.path.getsize(f"{BASE}/audio/mix_final.wav"))


if __name__ == "__main__":
    main()
