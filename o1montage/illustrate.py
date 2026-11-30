"""Local concept illustrations. Original geometry, no network, model or generated photography."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw

PALETTE = dict(petrol="#0E3A43", sand="#F7F2E7", coral="#FF8A70", mint="#8FD6C4", dark="#092830")
ALIASES = {"growth": ["growth", "نمو"], "website": ["website", "موقع"], "marketing": ["marketing", "تسويق"], "idea": ["idea", "فكرة"]}


def resolve(concept):
    from .icon_library import CATALOG
    value = concept.strip().lower()
    for key, _, ar, _ in CATALOG:
        if value in (key,ar):
            return key
    for key, words in ALIASES.items():
        if value in words:
            return key
    raise ValueError("unsupported concept; choose growth/نمو, website/موقع, marketing/تسويق, idea/فكرة")


def geometry(concept, phase=1):
    """512-unit canvas; animation only changes bars or signal lines, never camera/scale."""
    concept = resolve(concept)
    if concept not in ALIASES:
        from .icon_library import geometry as icon_geometry
        return icon_geometry(concept, phase)
    p = min(1, max(0, phase)); shapes = []
    def rect(x,y,w,h,col): shapes.append(("rect", (x,y,w,h), col))
    def line(points,col,width=9): shapes.append(("line", (points,width), col))
    def circle(x,y,r,col): shapes.append(("circle", (x,y,r), col))
    def poly(points,col): shapes.append(("poly", points, col))
    if concept == "growth":
        line([(100,365),(410,365)],"sand",6)
        for i, height in enumerate([90,145,210]):
            rect(123+i*98,355-height*p,60,height*p,"mint" if i!=2 else "coral")
        line([(126,229),(224,164),(360,122)],"sand",9)
        poly([(335,111),(382,115),(364,157)],"sand")
    elif concept == "website":
        rect(92,132,328,250,"sand"); rect(102,142,308,35,"dark")
        for i,c in enumerate(["coral","mint","sand"]): circle(120+18*i,159,4,c)
        rect(118,197,112,154,"mint");rect(250,202,130,17,"petrol")
        for y in [240,267,294]: rect(250,y,100 if y==294 else 130,8,"petrol")
        rect(250,325,80,23,"coral")
        if p>.5: poly([(352,318),(377,358),(360,355),(352,370),(345,365),(352,351),(339,348)],"dark")
    elif concept == "marketing":
        poly([(116,210),(216,210),(355,147),(355,337),(216,274),(116,274)],"sand")
        rect(116,213,100,58,"mint");poly([(173,274),(218,274),(238,365),(194,365)],"coral")
        line([(358,150),(358,335)],"coral",12)
        for i in range(3):
            if p >= (i+1)/3:
                line([(386,192+i*50),(417,178+i*64)],"mint",8)
    else:
        circle(256,218,85,"sand"); rect(216,280,80,50,"sand")
        line([(240,278),(225,221),(256,235),(287,221),(272,278)],"petrol",7)
        rect(217,330,78,13,"coral");rect(225,350,62,12,"coral");rect(242,369,28,10,"mint")
        for i,a in enumerate([-155,-115,-65,-25]):
            if p >= i/4:
                a=math.radians(a);line([(256+112*math.cos(a),218+112*math.sin(a)),(256+140*math.cos(a),218+140*math.sin(a))],"mint",8)
    return shapes


def svg(concept, phase=1, transparent=False):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">']
    if not transparent: parts.append(f'<rect width="512" height="512" fill="{PALETTE["petrol"]}"/>')
    for typ, coords, color in geometry(concept,phase):
        color=PALETTE[color]
        if typ=="rect":
            x,y,w,h=coords; parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{color}"/>')
        elif typ=="circle":
            x,y,r=coords;parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
        else:
            points,width=coords if typ=="line" else (coords,0)
            pts=" ".join(f"{x},{y}" for x,y in points)
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>' if typ=="line" else f'<polygon points="{pts}" fill="{color}"/>')
    return "\n".join(parts+["</svg>"])


def image(concept, size=720, phase=1, transparent=False):
    size=int(size)
    if not 64 <= size <= 2048: raise ValueError("size must be 64..2048")
    S=size*2; scale=S/512
    im=Image.new("RGBA",(S,S),(0,0,0,0) if transparent else PALETTE["petrol"]);d=ImageDraw.Draw(im)
    for typ,c,color in geometry(concept,phase):
        color=PALETTE[color]
        if typ=="rect":
            x,y,w,h=c
            if w>0 and h>0:d.rounded_rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale),radius=7*scale,fill=color)
        elif typ=="circle":
            x,y,r=c;d.ellipse(((x-r)*scale,(y-r)*scale,(x+r)*scale,(y+r)*scale),fill=color)
        else:
            points,width=c if typ=="line" else (c,0);points=[(x*scale,y*scale) for x,y in points]
            if typ=="line":d.line(points,fill=color,width=max(1,round(width*scale)),joint="curve")
            else:d.polygon(points,fill=color)
    if phase < 1:
        # A vertical draw-on reveal, not a camera move or scale pulse.
        arr=np.array(im); arr[max(0,round(S*phase)):,:,3]=0
        im=Image.fromarray(arr)
    return im.resize((size,size),Image.Resampling.LANCZOS)


def generate(concept, output, size=720, seconds=3, fps=24, animate=False, transparent=False):
    key=resolve(concept); size=int(size)
    if not 64 <= size <= 2048: raise ValueError("size must be 64..2048")
    out=Path(output);out.parent.mkdir(parents=True,exist_ok=True)
    ext=out.suffix.lower()
    if ext not in (".svg",".png",".mp4"):raise ValueError("output must be SVG, PNG or MP4")
    if ext==".mp4":
        if transparent:raise ValueError("MP4 cannot keep transparency; use PNG or SVG")
        if not 0.25<=seconds<=30 or not 1<=fps<=60 or size%2:raise ValueError("video requires even size, seconds 0.25..30, fps 1..60")
        from .engine import encode_frames
        from .common import Progress
        encode_frames(lambda t: _video_frame(key,size,min(1,t/.9) if animate else 1),seconds,size,size,fps,out,Progress())
    elif ext==".svg":out.write_text(svg(key,transparent=transparent),encoding="utf-8")
    else:image(key,size,transparent=transparent).save(out)
    return {"output":str(out),"concept":key,"animated":bool(animate and ext==".mp4"),"limits":"fixed concept library, not free-form text-to-image", "audio":False}


def _video_frame(key, size, phase):
    fg=image(key,size,phase,transparent=True)
    bg=Image.new("RGBA",(size,size),PALETTE["petrol"])
    bg.alpha_composite(fg)
    return np.array(bg.convert("RGB"))


def render_3d(concept, output, size=720):
    """Real local Blender render, separate from SVG. Returns editable blend too."""
    import json,subprocess,tempfile
    from .blender import find_blender
    out=Path(output).resolve()
    if out.suffix.lower()!=".png" or not 128<=int(size)<=2048:
        raise ValueError("3D preview requires PNG, size 128..2048")
    key=resolve(concept);out.parent.mkdir(parents=True,exist_ok=True)
    params=dict(concept=key,shapes=geometry(key),palette=PALETTE,output=str(out),blend=str(out.with_suffix(".blend")),size=int(size))
    with tempfile.TemporaryDirectory(prefix="icon3d-") as tmp:
        p=Path(tmp)/"params.json";p.write_text(json.dumps(params))
        r=subprocess.run([find_blender(),"-b","-t","2","-P",str(Path(__file__).parent/"blender_scenes"/"icon3d.py"),"--",str(p)],capture_output=True,text=True)
        if r.returncode or not out.exists():raise RuntimeError("3D icon render failed: "+r.stdout[-500:]+r.stderr[-500:])
    return {"output":str(out),"blend":params["blend"],"concept":key,"renderer":"local Blender Cycles"}
