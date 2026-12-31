from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
import numpy as np, math
from scipy.ndimage import map_coordinates
ROOT=Path(__file__).parent
PUPPET=Image.open(ROOT/'assets/ket_filho_sofa.png').convert('RGBA')
ROOM=Image.open(ROOT/'assets/sala_noite.png').convert('RGBA')
# Cutout has clean alpha; remove soft halo under threshold to preserve the illustrated ink.
rgba=np.array(PUPPET)
rgba[:,:,3]=np.where(rgba[:,:,3]<12,0,np.minimum(255,rgba[:,:,3].astype('int16')*255//253)).astype('uint8')
PUPPET=Image.fromarray(rgba)
PATCH=(280,690,600,1040)
ARR=np.array(PUPPET.crop(PATCH))
Y,X=np.indices(ARR.shape[:2],dtype=np.float32)
GX=X+PATCH[0];GY=Y+PATCH[1]
def ease(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
# Isolate actual hand silhouette from the original hand-painted character.
from PIL import ImageFilter
from scipy.ndimage import distance_transform_edt
HAND_BOX=(375,777,526,980)
HAND_POLY=[(389,816),(386,807),(393,794),(413,783),(435,785),(456,796),(477,818),(494,846),(508,873),(516,902),(522,926),(517,949),(509,961),(499,966),(488,961),(482,972),(470,974),(460,969),(451,965),(443,956),(435,951),(433,937),(433,916),(426,891),(419,869),(405,847),(396,835),(386,829)]
_mask=Image.new('L',PUPPET.size); ImageDraw.Draw(_mask).polygon(HAND_POLY,fill=255)
_mask=_mask.filter(ImageFilter.GaussianBlur(.8))
hand=PUPPET.copy();hand.putalpha(_mask)
# Inpaint only hidden lap, leaving cuff and knees intact. Nearest valid cloth with a
# small feather at the cut boundary; most of patch stays occluded by the hand.
full=np.array(PUPPET)
mask=np.array(_mask)>40
r=(slice(760,1000),slice(355,550))
patch=full[r].copy();local=mask[r]
_,idx=distance_transform_edt(local,return_indices=True)
clean=patch[idx[0],idx[1]].copy()
# Lap texture sampled from adjacent cloth, not the dark outline of the removed hand.
# Match the seam that crosses the thigh with an x-offset and modest y-offset.
yy,xx=np.indices(local.shape)
xc=np.minimum(xx+355+78,650);yc=np.clip(yy+760-12,845,1000)
cloth=full[yc,xc].copy()
cloth[:,:,3]=255
clean_img=Image.fromarray(cloth).filter(ImageFilter.GaussianBlur(2))
bg=PUPPET.copy();bg.paste(clean_img,(355,760),_mask.crop((355,760,550,1000)).filter(ImageFilter.MaxFilter(5)))
def apply_wrist(p,relax):
    if relax<=.001:return
    p.paste(bg.crop((355,760,550,1000)),(355,760))
    # true independent rotation about wrist (forearm remains attached at cuff)
    moved=hand.rotate(lerp_angle(relax),Image.Resampling.BICUBIC,center=(416,803))
    p.alpha_composite(moved)
def lerp_angle(r): return -11*r
def eyelid(d,top,bottom,closure,color):
    # Close eyelid progressively over eye whites without changing hair or head.
    cur=[(x1+(x2-x1)*closure,y1+(y2-y1)*closure) for (x1,y1),(x2,y2) in zip(top,bottom)]
    d.polygon(top+cur[::-1],fill=color)
    if closure>.02:
        d.line(cur,fill=(45,26,25,255),width=3)
HEADBOX=(200,0,735,560)
HY,HX=np.indices((560,535),dtype=np.float32)
def head_tilt(p,amount):
    # articulated neck joint: local rotation and nod, body remains anchored.
    a=np.array(p.crop(HEADBOX));gx=HX+200; gy=HY
    dx=gx-530;dy=gy-430; theta=math.radians(-4*amount)
    w=np.clip((550-gy)/130,0,1)*np.clip((gx-200)/45,0,1)*np.clip((735-gx)/40,0,1)
    rx=(np.cos(theta)*dx-np.sin(theta)*dy-dx)*w
    ry=(np.sin(theta)*dx+np.cos(theta)*dy-dy)*w-18*amount*w
    coords=[HY+ry,HX+rx]
    b=np.stack([map_coordinates(a[:,:,i],coords,order=1,mode='nearest') for i in range(4)],axis=-1).astype('uint8')
    p.paste(Image.fromarray(b),HEADBOX[:2])
def character_frame(t):
    relax=ease((t-.13)/1.87)
    shut=ease((t-.24)/1.3)
    # subtle independent eye blink, then both eyelids settle.
    p=PUPPET.copy();apply_wrist(p,relax)
    d=ImageDraw.Draw(p)
    eyelid(d,[(372,350),(384,346),(394,344),(407,342)],
              [(372,350),(384,362),(394,365),(407,357)],shut,(233,164,111,255))
    eyelid(d,[(453,330),(469,324),(488,320),(504,317),(520,315)],
              [(453,330),(469,343),(488,347),(504,339),(520,315)],shut,(235,165,111,255))
    head_tilt(p,ease((t-.8)/1.35))
    # tiny eyebrow settles, while eyes and wrist are independently keyframed
    # Fixed camera, constant body location.
    im=ROOM.copy()
    sprite=p.resize((430,645),Image.Resampling.LANCZOS)
    # sofa seat is at y~715, child sits aligned with it.
    im.alpha_composite(sprite,(1195,305))
    # Clock is part of the same room, with moving hand already ticking.
    # It is outside this close-up; no double clock animation.
    im=im.crop((880,318,1672,764)).resize((1280,720),Image.Resampling.LANCZOS)
    return im
