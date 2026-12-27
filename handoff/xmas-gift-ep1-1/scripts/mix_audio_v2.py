import subprocess, numpy as np, wave, json
SR=48000
TOTAL=59.62
TARGET_I=-17.25
TP_LIMIT=-2.5

def load(path, stereo=True):
    ch = 2 if stereo else 1
    raw = subprocess.run(['ffmpeg','-v','error','-i',path,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).reshape(-1, ch).astype(np.float64)
    return a

def save(path, a):
    a = np.clip(a, -1, 1)
    pcm = (a*32767).astype(np.int16)
    with wave.open(path,'wb') as w:
        w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())

nar = load('audio_v2/narration.wav')                       # (N,2)
N = int(TOTAL*SR)
def pad_to(a, n):
    if len(a) >= n: return a[:n]
    return np.vstack([a, np.zeros((n-len(a), a.shape[1]))])
nar = pad_to(nar, N)

bgm = load('audio/bgm.mp3')
bgm = pad_to(bgm, N)
# fades: in 0.9s, out 1.5s at the end
t = np.arange(N)/SR
fi = np.clip(t/0.9, 0, 1); fi = fi*fi*(3-2*fi)
fo = np.clip((TOTAL - t)/1.5, 0, 1); fo = fo*fo*(3-2*fo)
bgm = bgm * (fi*fo)[:,None]

# voice envelope at 20ms hop
hop=960
nf = N//hop
mono = nar.mean(axis=1)
env = np.sqrt(np.mean(mono[:nf*hop].reshape(nf,hop)**2, axis=1))
env_db = 20*np.log10(np.maximum(env, 1e-7))
active = env_db > -42
# voice active RMS
v_rms = np.sqrt(np.mean(mono[:nf*hop].reshape(nf,hop)[active]**2))
v_active_db = 20*np.log10(v_rms)
# bgm rms during active frames
bm = bgm.mean(axis=1)[:nf*hop].reshape(nf,hop)
b_rms = np.sqrt(np.mean(bm[active]**2))
b_active_db = 20*np.log10(b_rms)
duck_db = v_active_db - 21.0 - b_active_db   # gain (dB) so bgm sits 21 dB under voice while speaking
free_bonus_db = 6.0
print('voice active RMS dBFS', round(v_active_db,2), 'bgm active RMS dBFS', round(b_active_db,2), 'duck gain dB', round(duck_db,2))
target_db = np.where(active, duck_db, duck_db + free_bonus_db)
# smooth: fast attack (speech start) 60ms, slow release 500ms, applied per frame
g = np.zeros(nf)
ATT=0.06; REL=0.5
cur = target_db[0]
for i in range(nf):
    tgt = target_db[i]
    # look-ahead: if voice starts within next 3 frames, use duck level already
    if i+3 < nf and active[i:i+3].any() and not active[i]:
        tgt = duck_db
    tau = ATT if tgt < cur else REL
    a = 1 - np.exp(-0.02/tau)
    cur = cur + (tgt - cur)*a
    g[i] = cur
# upsample gain envelope to sample rate (linear interp)
g_s = np.interp(np.arange(N)/hop, np.arange(nf)+0.5, g)
g_lin = 10**(g_s/20)
bgm_d = bgm * g_lin[:,None]

mix = nar + bgm_d
mix = pad_to(mix, N)
save('audio_v2/mix_premaster.wav', mix.astype(np.float32))
print('premaster written', len(mix)/SR)
