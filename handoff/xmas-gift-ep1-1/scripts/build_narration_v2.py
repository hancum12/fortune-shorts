import subprocess, numpy as np, json, wave, os
SR=48000
BASE='/workspace/work_xmas_ghibli'
lines = json.load(open(f'{BASE}/audio/lines.json'))
VOICE_SRC = {
    's2a': f'{BASE}/audio_v2/doc_s2a.mp3',
    's2b': f'{BASE}/audio_v2/doc_s2b.mp3',
    's2e': f'{BASE}/audio_v2/woo_s2e.mp3',
    's3d': f'{BASE}/audio_v2/woo_s3d.mp3',
}

def load(f):
    raw = subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(raw,dtype=np.float32).copy()

def detect_segments(a, thr_db=-42.0, min_sil=0.32):
    hop=int(SR*0.005); n=len(a)//hop
    env=np.sqrt(np.mean(a[:n*hop].reshape(n,hop)**2,axis=1))
    db=20*np.log10(np.maximum(env,1e-7))
    loud=np.where(db>thr_db)[0]
    segs=[]; st=loud[0]; pv=loud[0]
    for i in loud[1:]:
        if (i-pv)*0.005>=min_sil:
            segs.append((st*hop/SR,(pv+1)*hop/SR)); st=i
        pv=i
    segs.append((st*hop/SR,(pv+1)*hop/SR))
    return segs

def trim_and_tighten(a, internal=0.24, pad_head=0.02, pad_tail=0.06):
    segs=detect_segments(a)
    out=[]
    for i,(s,e) in enumerate(segs):
        s2=max(0,s-pad_head); e2=min(len(a)/SR,e+pad_tail)
        out.append(a[int(s2*SR):int(e2*SR)])
    pieces=[]
    for i,p in enumerate(out):
        if i>0:
            pieces.append(np.zeros(int(internal*SR),dtype=np.float32))
        pieces.append(p)
    return np.concatenate(pieces), segs

LEAD=0.45
GAP_IN=0.28
GAP_SCENE=0.42
EXTRA_GAP={'s3a':0.47}  # re-align scene 3+ to the fixed video cuts (scene 2 got ~0.47s shorter with new voices)
pieces=[]; t=LEAD
timeline=[]
for idx,(k,text) in enumerate(lines):
    path = VOICE_SRC.get(k, f'{BASE}/audio/{k}.mp3')
    a=load(path)
    p,segs=trim_and_tighten(a)
    sc = k[1]
    if idx>0:
        prev_sc = lines[idx-1][0][1]
        gap = GAP_SCENE if sc!=prev_sc else GAP_IN
        gap += EXTRA_GAP.get(k, 0.0)
        pieces.append(np.zeros(int(round(gap*SR)),dtype=np.float32))
        t += gap
    dur=len(p)/SR
    timeline.append({'key':k,'text':text,'scene':sc,'start':round(t,3),'end':round(t+dur,3),'src':os.path.basename(path)})
    pieces.append(p); t+=dur
narration=np.concatenate(pieces)
total=t
json.dump({'lead':LEAD,'lines':timeline,'narration_end':round(total,3)}, open(f'{BASE}/timeline_v2.json','w'), ensure_ascii=False, indent=1)
with wave.open(f'{BASE}/audio_v2/narration_raw.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(narration,-1,1)*32767).astype(np.int16).tobytes())
print('v2 narration raw ends at', round(total,3))
for L in timeline: print(f"{L['key']:4s} {L['start']:6.2f}-{L['end']:6.2f} ({L['end']-L['start']:.2f}) [{L['src']}] {L['text']}")
for sc in '123456':
    ls=[L for L in timeline if L['scene']==sc]
    print('scene',sc, ls[0]['start'],'→',ls[-1]['end'])
