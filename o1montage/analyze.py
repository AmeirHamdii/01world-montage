"""Measure a reference video: cut rate, motion, face-size range (zoom), loudness. `01world-montage analyze video.mp4`. Research use: measure your own or licensed videos."""
import cv2,numpy as np,sys,subprocess,imageio_ffmpeg,re
F=imageio_ffmpeg.get_ffmpeg_exe()
def analyze(p):
    cap=cv2.VideoCapture(p); fps=cap.get(5) or 30; n=int(cap.get(7)); W,H=int(cap.get(3)),int(cap.get(4)); dur=n/fps
    cas=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    prev=None; d=[]; fw=[]; i=0; step=max(1,int(fps//6))
    while True:
        ok=cap.grab()
        if not ok: break
        if i%2==0:
            ok,f=cap.retrieve(); g=cv2.cvtColor(cv2.resize(f,(160,int(160*H/W))),cv2.COLOR_BGR2GRAY).astype(np.int16)
            if prev is not None: d.append(float(np.abs(g-prev).mean()))
            prev=g
            if i%6==0 and dur<120:
                fs=cas.detectMultiScale(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),1.15,6,minSize=(int(W*0.08),)*2)
                if len(fs): fw.append(max(fs,key=lambda a:a[2])[2]/W)
        i+=1
    d=np.array(d); thr=max(12,np.percentile(d,99.0)) if len(d) else 99
    cuts=[k*2/fps for k in np.where(d>12)[0]]
    cl=[]; 
    for c in cuts:
        if not cl or c-cl[-1]>0.15: cl.append(c)
    sh=np.diff([0]+cl+[dur])
    r=subprocess.run([F,'-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    I=re.findall(r'I:\s+(-?[\d.]+) LUFS',r); P=re.findall(r'Peak:\s+(-?[\d.]+) dBFS',r)
    z=(max(fw)/min(fw)) if len(fw)>3 else None
    return dict(file=p.split('/')[-1],res=f'{W}x{H}',fps=round(fps),dur=round(dur,1),cuts=len(cl),cut_every=round(dur/max(len(cl),1),1),med_shot=round(float(np.median(sh)),1),
        motion=round(float(np.median(d)),1),face_ratio_range=round(z,2) if z else None,face_w_med=round(float(np.median(fw)),2) if fw else None,lufs=I[-1] if I else None,peak=P[-1] if P else None)
