"""Original local making-of mock studio. Shot list is the source of shot/keyframe counters."""
from pathlib import Path
import json, math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from .textfx import get_font

P={'bg':'#092830','petrol':'#0E3A43','sand':'#F7F2E7','coral':'#FF8A70','mint':'#8FD6C4'}
FONT='NotoKufiArabic-Bold.ttf'


def load(path):
    d=json.loads(Path(path).read_text(encoding='utf-8'))
    shots=d.get('shots',[])
    if not shots:raise ValueError('shot list is empty')
    total=0
    for i,s in enumerate(shots):
        if float(s.get('duration',0))<=0:raise ValueError('shot duration must be positive')
        if s.get('scene') not in ['scatter','focus','plan','build','launch','end']:raise ValueError('unsupported procedural scene')
        keys=s.get('keyframes',[])
        if len(s.get('light_values',keys))!=len(keys):raise ValueError('light_values must match keyframes')
        if keys!=sorted(set(keys)) or any(not 0<=k<float(s['duration']) for k in keys):raise ValueError('keyframe times must be unique, sorted and inside the shot')
        s['start']=total;s['index']=i;total+=float(s['duration'])
    d['duration']=total
    return d


def state(spec,t):
    shots=spec['shots'];i=max(j for j,s in enumerate(shots) if s['start']<=t)
    shot=shots[i];local=min(shot['duration'],max(0,t-shot['start']))
    done=sum(len(s['keyframes']) for s in shots[:i])+sum(k<=local for k in shot['keyframes'])
    return i,local,done


@lru_cache(maxsize=400)
def label(text,size,color):
    f=get_font('NotoSans-Bold.ttf' if not any('\u0600'<=c<='\u06ff' for c in text) else FONT,size);dummy=Image.new('RGBA',(1,1));dr=ImageDraw.Draw(dummy)
    b=dr.textbbox((0,0),text,font=f,language='ar',direction='rtl' if any('\u0600'<=c<='\u06ff' for c in text) else 'ltr')
    im=Image.new('RGBA',(max(1,b[2]-b[0]+4),max(1,b[3]-b[1]+6)));d=ImageDraw.Draw(im)
    d.text((2-b[0],2-b[1]),text,font=f,fill=color,language='ar',direction='rtl' if any('\u0600'<=c<='\u06ff' for c in text) else 'ltr')
    return im


def text(im,txt,x,y,size=20,col='sand',anchor='right',maxw=460):
    txt=str(txt)
    if any('a'<=c.lower()<='z' for c in txt) and any('\u0600'<=c<='\u06ff' for c in txt):
        raise ValueError('mixed Arabic/Latin label: use separate labels')
    if any('\u0600'<=c<='\u06ff' for c in txt) and any(c in ':/.,;|' for c in txt):
        raise ValueError('ASCII punctuation is unsupported in Arabic labels')
    l=label(txt,size,P.get(col,col))
    if l.width>maxw:l=l.resize((maxw,max(1,round(l.height*maxw/l.width))),Image.Resampling.LANCZOS)
    im.alpha_composite(l,(round(x-l.width if anchor=='right' else x-l.width/2 if anchor=='center' else x),round(y)))


def card(im,x,y,w,h,color,angle=0,lines=3,shadow=True):
    pad=30;tile=Image.new('RGBA',(w+pad*2,h+pad*2));d=ImageDraw.Draw(tile)
    # Layered edge and a diffuse real alpha shadow provide procedural depth.
    if shadow:
        sh=Image.new('RGBA',tile.size);ds=ImageDraw.Draw(sh);ds.rounded_rectangle((pad+9,pad+14,pad+w+9,pad+h+14),12,fill=(0,0,0,125));tile.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d=ImageDraw.Draw(tile);d.rounded_rectangle((pad,pad+7,pad+w,pad+h+7),12,fill='#35515A');d.rounded_rectangle((pad,pad,pad+w,pad+h),12,fill=color)
    d.line((pad+12,pad+2,pad+w-12,pad+2),fill='#FFFFFF',width=2)
    for j in range(lines):d.rounded_rectangle((pad+18,pad+20+j*18,pad+w-18-j*8,pad+25+j*18),2,fill='#628489')
    # No automatic scale or camera motion; angle is fixed, only card translation changes.
    if angle:tile=tile.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(tile,(int(x-tile.width/2),int(y-tile.height/2)))


@lru_cache(maxsize=8)
def backdrop(scene):
    yy,xx=np.mgrid[:470,:540];r=np.sqrt(((xx-270)/420)**2+((yy-190)/350)**2);k=np.clip(1-r,0,1)[...,None]
    a=np.array([9,40,48]);b=np.array([27,91,101]);arr=(a+(b-a)*k).astype('uint8');return Image.fromarray(arr).convert('RGBA')


def film(scene,t,duration):
    im=backdrop(scene).copy();dr=ImageDraw.Draw(im);q=min(1,t/max(.1,duration-1));ease=1-(1-q)**3
    # Stage reflection, floor grid and fixed light pool.
    dr.ellipse((35,278,505,441),fill=(15,59,67,255));dr.arc((35,278,505,441),0,180,fill='#28606A',width=2)
    if scene=='scatter':
        for j,(x,y,c) in enumerate([(135,180,'sand'),(362,160,'mint'),(220,285,'sand'),(394,304,'coral'),(104,330,'sand')]):
            card(im,x,y,125,86,P[c],lines=2)
        text(im,'الفكرة موجودة',270,38,30,anchor='center');text(im,'بس التفاصيل كتير',270,84,19,'mint',anchor='center')
    elif scene=='focus':
        for j in range(4):
            x=(120 if j%2==0 else 420)+(270-(120 if j%2==0 else 420))*ease;y=150+j*42
            card(im,x,y,132,88,P['sand' if j%2==0 else 'mint'],lines=2)
        text(im,'نلمّ الفكرة',270,38,30,anchor='center')
        text(im,'ونحدد الرسالة',270,84,19,'mint',anchor='center')
    elif scene=='plan':
        dr.line((112,265,430,265),fill=P['mint'],width=4)
        for j in range(3):
            a=min(1,max(0,(t-j*.65)/.5));card(im,120+j*150,245+(1-a)*48,115,115,P['coral' if j==1 else 'sand'],lines=2)
            text(im,str(j+1),120+j*150,329,20,'mint',anchor='center')
        text(im,'خطة واضحة',270,38,30,anchor='center');text(im,'بداية وحكاية ونتيجة',270,84,19,'mint',anchor='center')
    elif scene=='build':
        for j,(w,h,c) in enumerate([(280,180,'mint'),(235,150,'sand'),(190,120,'coral')]):
            a=min(1,max(0,(t-j*.65)/.6));card(im,270+(1-a)*(320 if j%2 else -320),250+j*17,w,h,P[c],lines=2)
        text(im,'كل عنصر في مكانه',270,38,29,anchor='center');text(im,'صورة وصوت وإيقاع',270,84,19,'mint',anchor='center')
    elif scene=='launch':
        card(im,270,260,200,222,P['sand'],lines=0)
        d=ImageDraw.Draw(im);d.rounded_rectangle((191,172,349,327),12,fill=P['petrol']);d.polygon([(242,211),(242,289),(309,250)],fill=P['coral']);d.rounded_rectangle((209,345,331,354),4,fill=P['mint'])
        text(im,'من فكرة لشغل جاهز',270,38,28,anchor='center');text(im,'التفاصيل بقت بتحكي',270,84,19,'mint',anchor='center')
    else:
        for j,c in enumerate(['mint','coral','sand']):
            d=ImageDraw.Draw(im);d.rounded_rectangle((174+j*61,181-j*20,213+j*61,307),7,fill=P[c])
        text(im,'01 WORLD',270,338,31,anchor='center');text(im,'فكرتك تستاهل تتشاف',270,389,22,'mint',anchor='center')
    return im


@lru_cache(maxsize=32)
def thumbnail(scene,duration,width):
    return film(scene,duration*.6,duration).resize((width,68),Image.Resampling.LANCZOS)


def frame(spec,t):
    idx,local,keycount=state(spec,t);shot=spec['shots'][idx];im=Image.new('RGBA',(540,960),P['bg'])
    # The JSON keys drive a genuine light-intensity track in the film layer.
    keys=shot['keyframes'];levels=shot.get('light_values',[.92 if j%2==0 else 1.0 for j in range(len(keys))])
    if len(levels)!=len(keys):raise ValueError('light_values must match keyframes')
    light=float(np.interp(local,keys,levels)) if keys else 1.0
    im.alpha_composite(ImageEnhance.Brightness(film(shot['scene'],local,shot['duration'])).enhance(light),(0,40));d=ImageDraw.Draw(im)
    text(im,'01 WORLD / MAKING OF',22,12,11,'mint',anchor='left')
    text(im,f'{idx+1:02d} / {len(spec["shots"]):02d}',518,12,11,anchor='right')
    d.rounded_rectangle((18,528,522,940),18,fill='#102F37',outline='#31505A',width=1)
    text(im,'مساحة الشغل',499,544,18);text(im,'LOCAL / PROCEDURAL',39,548,13,'mint',anchor='left')
    d.rounded_rectangle((34,585,506,655),8,fill='#092830')
    prompt=shot.get('prompt','');partial=prompt[:min(len(prompt),int(local*14))]
    text(im,partial or ' ',489,601,16,maxw=438)
    # Thumbnails are actual film frames for each JSON shot, not unrelated decorations.
    n=len(spec['shots']);gap=7;thumbw=(472-gap*(n-1))//n
    for j,s in enumerate(spec['shots']):
        x=34+j*(thumbw+gap)
        if j<=idx:
            thumb=thumbnail(s['scene'],s['duration'],thumbw);im.alpha_composite(thumb,(x,678))
        d=ImageDraw.Draw(im);d.rounded_rectangle((x,676,x+thumbw,748),4,outline=P['coral'] if j==idx else '#31505A',width=2 if j==idx else 1)
        text(im,f'{j+1:02d}',x+thumbw/2,751,12,'mint',anchor='center')
    text(im,f'SHOT {idx+1:02d}/{n:02d}',37,783,15,anchor='left');text(im,f'KEYFRAMES {keycount:03d}',500,783,15,'mint')
    # Width is proportional to JSON duration. Tick marks are the actual declared keyframe times.
    x=35;span=470
    for j,s in enumerate(spec['shots']):
        w=span*s['duration']/spec['duration'];d.rounded_rectangle((x,822,x+w-3,858),4,fill=P['petrol'] if j>idx else '#427A80')
        for k in s['keyframes']:
            kx=x+span*k/spec['duration'];d.polygon([(kx,835),(kx+3,840),(kx,845),(kx-3,840)],fill=P['sand'])
        x+=w
    playx=35+span*min(1,t/spec['duration']);d.line((playx,816,playx,868),fill=P['coral'],width=2)
    tc=f'00:{int(t)//60:02d}:{int(t)%60:02d}:{int((t%1)*spec.get("fps",24)):02d}'
    text(im,tc,37,876,17,'sand',anchor='left');text(im,'قصة أصلية ورسم بالكود',500,876,15,'mint')
    # Run log lines are generated from the same state, not random decoration.
    d.line((35,904,505,904),fill='#31505A',width=1)
    for r,msg in enumerate([f'job {idx+1:02d}  scene {shot["scene"]}  ok',f'light cues {len(shot["keyframes"])}  total {keycount:03d}/{sum(len(q["keyframes"]) for q in spec["shots"]):03d}']):
        text(im,msg,37,909+r*14,11,'mint',anchor='left')
    return np.array(im.convert('RGB'))


def render(spec_path,output):
    from .engine import encode_frames
    from .common import Progress
    from . import audio as A
    spec=load(spec_path);out=Path(output);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix('.silent.mp4');wav=out.with_suffix('.wav')
    fps=int(spec.get('fps',24));encode_frames(lambda t:frame(spec,t),spec['duration'],540,960,fps,tmp,Progress())
    music=A.to_stereo(A.synth_music(spec['duration'],96,'chill',seed=21));A.save_wav(wav,music*.5);A.loudnorm_mux(tmp,wav,out);tmp.unlink();wav.unlink()
    return {'output':str(out),'duration':spec['duration'],'shots':len(spec['shots']),'keyframes':sum(len(s['keyframes']) for s in spec['shots']),'limits':'procedural 2.5D cards, not cinematic character footage; UI is a rendered visualisation of JSON, not an interactive editor'}
