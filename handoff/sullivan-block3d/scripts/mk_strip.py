import subprocess, sys
from PIL import Image
for k in sys.argv[1:]:
    p=f'work_sullivan_block/clips/{k}.mp4'
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
    frames=[]
    for i,t in enumerate([0.1, d*0.5, d-0.15]):
        out=f'work_sullivan_block/qa/tmp_{k}_{i}.jpg'
        subprocess.run(['ffmpeg','-y','-v','error','-ss',str(t),'-i',p,'-frames:v','1','-vf','scale=360:-1',out])
        frames.append(Image.open(out))
    w=sum(f.width for f in frames); h=frames[0].height
    strip=Image.new('RGB',(w,h)); x=0
    for f in frames: strip.paste(f,(x,0)); x+=f.width
    strip.save(f'work_sullivan_block/qa/strip_{k}.jpg')
    print(k, round(d,2), strip.size)
