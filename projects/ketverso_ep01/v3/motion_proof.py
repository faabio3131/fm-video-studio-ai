"""Deterministic 8-second original KetVerso articulation proof, not a final episode."""
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
from pathlib import Path
import subprocess, math, numpy as np, json, hashlib
ROOT=Path(__file__).parent
A=ROOT/'assets'
W,H=1280,720
FPS=30
BG=Image.open(A/'sala_noite.png').convert('RGB')
def crop_plate(box):
    return BG.crop(box).resize((W,H),Image.Resampling.LANCZOS).convert('RGBA')
def ease(t): 
    t=max(0,min(1,t)); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def clock(draw,x,y,r,t):
    # The clock is an independent prop: fixed body, moving hands stop mid-digit.
    for j in range(12):
        ang=j*math.tau/12-math.pi/2
        r1=r*.84; r2=r*.93
        draw.line((x+math.cos(ang)*r1,y+math.sin(ang)*r1,x+math.cos(ang)*r2,y+math.sin(ang)*r2),
                  fill=(52,43,42,255),width=5 if j%3==0 else 2)
    def hand(angle,length,width,color):
        a=angle*math.tau/360-math.pi/2
        draw.line((x,y,x+math.cos(a)*length,y+math.sin(a)*length),fill=color,width=width)
    seconds=235+12*min(2,math.floor(t*2))
    hand(295,r*.48,8,(40,34,35,255));hand(53,r*.71,6,(43,35,36,255))
    hand(seconds,r*.87,3,(143,48,42,255))
    draw.ellipse((x-6,y-6,x+6,y+6),fill=(49,39,38,255))
def rain(img,t):
    d=ImageDraw.Draw(img,"RGBA")
    for i in range(23):
        x=40+((i*83+int(t*37))%260);y=9+((i*109+int(t*330))%345)
        d.line((x,y,x-5,y+20+(i%3)*5),fill=(123,187,223,80),width=1)
def cup_art():
    im=Image.new('RGBA',(210,190));d=ImageDraw.Draw(im)
    # shaded ceramic, rendered with a distinct handle and dark liquid
    d.ellipse((143,58,199,130),fill=(45,44,43,255),outline=(19,24,28,255),width=4)
    d.ellipse((153,71,183,117),fill=(0,0,0,0),outline=(18,25,31,255),width=3)
    d.polygon([(27,49),(160,49),(148,149),(129,167),(64,167),(42,149)],fill=(215,195,163,255),outline=(25,28,31,255),width=4)
    d.polygon([(119,57),(160,49),(148,149),(129,167),(105,167),(119,131)],fill=(147,121,99,255))
    d.polygon([(32,58),(47,63),(57,138),(71,150),(63,153),(49,140)],fill=(247,227,186,255))
    d.ellipse((24,25,163,78),fill=(236,214,178,255),outline=(31,28,30,255),width=4)
    d.ellipse((34,34,153,67),fill=(67,40,32,255),outline=(109,76,46,255),width=2)
    d.arc((44,37,143,61),185,315,fill=(205,143,72,255),width=3)
    return im
CUP=cup_art()
def tabletop(t):
    # close-up of same table with no pan: cup accelerates, lifts and rotates.
    im=crop_plate((459,460,1267,914)); 
    x=564-270*ease((t-.28)/2.4);y=454-118*ease((t-.7)/2.0)
    ang=lerp(0,25,ease((t-.4)/2.2))
    shadow=Image.new('RGBA',(W,H));sd=ImageDraw.Draw(shadow)
    sd.ellipse((x-72,465,x+78,500),fill=(10,9,12,98));shadow=shadow.filter(ImageFilter.GaussianBlur(12))
    im.alpha_composite(shadow)
    obj=CUP.rotate(ang,Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(obj,(round(x-obj.width/2),round(y-obj.height)))
    # Coffee droplets separate from cup follow their own trajectories.
    if t>.85:
        d=ImageDraw.Draw(im)
        for j in range(6):
            q=max(0,t-.85-j*.12)
            if q>1.5:continue
            dx=-34-j*8-78*q;dy=-150-j*8-24*q+45*q*q
            rr=max(2,5-j%3)
            d.ellipse((x+dx-rr,y+dy-rr,x+dx+rr,y+dy+rr),fill=(98,48,27,255),outline=(36,27,25,255),width=1)
    return im
def close_clock(t):
    im=crop_plate((1068,0,1668,338));d=ImageDraw.Draw(im,'RGBA')
    clock(d, (1458-1068)*W/600, 146*H/338, 52*W/600, t)
    return im
# Puppet scene is built separately from source sheets. 
from puppet import character_frame
def frame(i):
    t=i/FPS
    if t<2.6: return character_frame(t)
    if t<5.1: return close_clock(t-2.6)
    return tabletop(t-5.1)
def main():
    # Backwards seek is stateless: the same frame is bit-identical after visiting the end.
    proof=[]
    for i in (30,108,190):
        a=frame(i).tobytes(); frame(239); b=frame(i).tobytes()
        proof.append({'frame':i,'seek_revisit_identical':a==b,'sha256':hashlib.sha256(a).hexdigest()})
    out=ROOT/'ketverso_ep01_prova_articulada_v3_8s.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(240):
        p.stdin.write(frame(i).convert('RGB').tobytes())
    p.stdin.close()
    assert p.wait()==0
    (ROOT/'motion_validation.json').write_text(json.dumps({'duration_s':8,'frames':240,'fps':30,'seek_tests':proof,'audio':'silent motion test'},indent=2))
    ims=[]
    for i in [0,39,75,78,108,150,153,195,239]:
        im=frame(i).convert('RGB').resize((480,270));d=ImageDraw.Draw(im)
        d.rectangle((8,8,89,30),fill=(0,0,0));d.text((14,13),f'{i/FPS:.2f} s',fill='white');ims.append(im)
    grid=Image.new('RGB',(1440,810))
    for j,im in enumerate(ims):grid.paste(im,((j%3)*480,(j//3)*270))
    grid.save(ROOT/'motion_review.jpg',quality=92)
if __name__=='__main__': main()
