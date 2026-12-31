"""KetVerso V3. Original action layers, shot-specific beats, local CPU only."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageEnhance,ImageFilter
from scipy.ndimage import map_coordinates
import numpy as np,math,subprocess,json,hashlib,os,sys,random,threading
from functools import lru_cache
from storyboard_v3 import PLAN
ROOT=Path(__file__).resolve().parent; A=ROOT/'assets'; OUT=ROOT/'out_v3'; OUT.mkdir(exist_ok=True)
W,H=960,540;FPS=30;ANIMATION_FPS=15
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
CYAN=(94,225,235,255); GOLD=(244,182,83,255); WHITE=(232,238,240,255); RED=(225,67,84,255)
EP=json.loads((A/'manifest.json').read_text())
def ff(cmd):subprocess.run(['ffmpeg','-v','error','-y']+cmd,check=True)
def probe(p):return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def font(n):return ImageFont.truetype(FONT,n)
def load(p):return Image.open(p).convert('RGBA')
def norm(t):return max(0,min(1,t))
def color_for(v):return CYAN if v>=12 else GOLD if v>=6 else RED
@lru_cache(None)
def plate(scene,variant):
    src={'room':'sala_noite.png','float':'01_cena_00m00s_bairro_flutuando.jpg','bedroom':'plate_bedroom.png','corridor':'plate_corridor.png','bakery':'plate_bakery.png','monitor':'plate_monitor.png','courtyard':'plate_courtyard.png','street':'plate_street.png','desk':'plate_desk.png','gate':'plate_gate.png'}
    if scene=='science':
        arr=np.empty((H,W,3),dtype=np.uint8)
        yy,xx=np.indices((H,W));r=np.sqrt(((xx-450)/960)**2+((yy-220)/540)**2)
        for k,c in enumerate((20,40,52)):arr[:,:,k]=np.maximum(0,c-22*r).astype(np.uint8)
        im=Image.fromarray(arr).convert('RGBA');d=ImageDraw.Draw(im)
        for x in range(0,W,40):d.line((x,0,x,H),fill=(24,46,57,255),width=1)
        for y in range(0,H,40):d.line((0,y,W,y),fill=(24,46,57,255),width=1)
        return im
    p=load(A/src[scene]);sw,sh=p.size
    # fixed shot choices, no zoom within a shot. This is staging, not motion.
    v=variant%4;zoom=[1,.84,.74,.86][v]
    cw=int(sw*zoom);ch=int(cw*9/16)
    if ch>sh:ch=sh;cw=int(ch*16/9)
    x=int((sw-cw)*[.5,.25,.75,.5][v]);y=int((sh-ch)*[.5,.45,.40,.72][v])
    return p.crop((x,y,x+cw,y+ch)).resize((W,H),Image.Resampling.LANCZOS)
@lru_cache(None)
def prop(n,width):
    p=load(A/f'prop_{n}.png');h=max(1,round(p.height*width/p.width));return p.resize((width,h),Image.Resampling.LANCZOS)
def object_on(im,n,width,x,y,angle=0,shadow=True):
    p=prop(n,int(width))
    if abs(angle)>.05:p=p.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    if shadow:
        d=ImageDraw.Draw(im,'RGBA')
        d.ellipse((x-width*.46,y+p.height*.43,x+width*.46,y+p.height*.53),fill=(13,22,29,125))
    im.alpha_composite(p,(int(x-p.width/2),int(y-p.height/2)))
def glow(im,x,y,r,c):
    ov=Image.new('RGBA',(W,H));d=ImageDraw.Draw(ov)
    for i in range(6,0,-1):
        rr=r*i/6;d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=tuple(c[:3])+(8+i*3,))
    im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(max(2,r/12))))
def ring(d,x,y,r,col,width=3):
    d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=width)
def wave(d,x,y,w,h,t,hz,col=CYAN,amp=1):
    pts=[]
    for k in range(0,int(w)+1,4):
        a=(k/w)*(hz/3)*math.tau+t*4;v=(math.sin(a)+.18*math.sin(a*2.23))*h*.38*amp
        pts.append((x+k,y+v))
    if len(pts)>1:d.line(pts,fill=col,width=3)
@lru_cache(None)
def sprite_source(n):
    file={'calm':'ket_01_calmo_explicando.png','tired':'ket_02_cansado_bocejando.png','suspect':'ket_03_desconfiado_analisando.png','power':'ket_04_poder_ciano_ativo.png','guard':'cast_guard.png','director':'cast_director.png','worker':'cast_worker.png','operator':'cast_operator.png'}[n]
    p=load(A/file);a=np.array(p);a[:,:,3][a[:,:,3]<24]=0;p=Image.fromarray(a);return p.crop(p.getbbox())
@lru_cache(maxsize=500)
def articulated(n,phase,height):
    """Localized limb/head deformation at fixed body anchor. 12 poses, cached."""
    p=sprite_source(n); ww=round(p.width*height/p.height);p=p.resize((ww,height),Image.Resampling.LANCZOS)
    a=np.array(p);h,w=a.shape[:2];Y,X=np.indices((h,w),dtype=np.float32)
    s=math.sin(phase*math.tau/16)
    # move head only around neck, leave shoulders/bottom fixed. Local hand/forearm motion.
    hf=np.clip((h*.39-Y)/(h*.18),0,1)
    # Different hand regions fitted for each pose. Upper torso stays attached.
    target={'calm':(.15,.48),'tired':(.34,.44),'suspect':(.50,.56),'power':(.18,.37),'guard':(.24,.59),'director':(.84,.42),'worker':(.42,.55),'operator':(.47,.69)}[n]
    wx,wy=target[0]*w,target[1]*h
    rr=np.exp(-(((X-wx)/(max(w*.16,1)))**2+((Y-wy)/(max(h*.14,1)))**2)*2.2)
    dx=(3.4*s)*hf+(5.5*s)*rr
    dy=(3.0*math.sin(phase*math.tau/16+.5))*hf+(8.0*s)*rr
    coords=[Y-dy,X-dx]
    b=np.stack([map_coordinates(a[:,:,i],coords,order=1,mode='constant',cval=0) for i in range(4)],axis=-1).astype('uint8')
    return Image.fromarray(b)
def actor(im,n,t,u,x,scale=1,phase=0):
    h=round(450*scale)
    frame=articulated(n,int(t*9+phase)%16,h)
    yy=H-frame.height+8
    im.alpha_composite(frame,(int(x-frame.width/2),yy))
    if n=='power':
        d=ImageDraw.Draw(im)
        cx=x-frame.width*.30;cy=yy+frame.height*.38
        for j in range(3):
            r=12+22*((t*.8+j/3)%1)
            d.arc((cx-r,cy-r,cx+r,cy+r),int(t*110)%360,int(t*110)%360+235,fill=CYAN,width=2)
@lru_cache(None)
def child_frame(k,variant):
    from puppet import character_frame
    fr=character_frame(k/12*2.5)
    if variant=='eye':fr=fr.crop((520,0,1280,428))
    elif variant=='hand':fr=fr.crop((560,310,1264,706))
    elif variant=='head':fr=fr.crop((695,10,1180,283))
    return fr.resize((W,H),Image.Resampling.LANCZOS)
def tick_clock(im,x,y,r,t,stop=False,off=False):
    d=ImageDraw.Draw(im);c=(36,29,30,255)
    object_on(im,'clock',int(r*2.35),x,y,0,False)
    d=ImageDraw.Draw(im)
    for ang,l,col,thick in [(299,r*.48,c,5),(53,r*.72,c,4),(235+6*min(2,int(t*2)) if stop else 215+6*int(t*3),r*.80,RED,2)]:
        a=ang*math.tau/360-math.pi/2;d.line((x,y,x+math.cos(a)*l,y+math.sin(a)*l),fill=col,width=thick)
    d.ellipse((x-4,y-4,x+4,y+4),fill=c)
def graph_panel(im,t,hz,variant=0,science=False):
    d=ImageDraw.Draw(im,'RGBA')
    x,y,w,h=(115,100,730,340) if science else (330,100,555,280)
    col=color_for(hz)
    d.rounded_rectangle((x,y,x+w,y+h),radius=13,fill=(8,22,30,238),outline=(52,93,100,255),width=2)
    for ii in range(1,9):
        xx=x+ii*w/9;d.line((xx,y+25,xx,y+h-30),fill=(30,58,65,255),width=1)
    for ii in range(1,6):
        yy=y+ii*h/6;d.line((x+15,yy,x+w-15,yy),fill=(30,58,65,255),width=1)
    val=hz+.14*math.sin(t*4)
    wave(d,x+27,y+h*.52,w-54,h*.45,t,val,col)
    d.text((x+26,y+15),f'{val:.1f} Hz',font=font(38),fill=col)
    for i in range(10):
        bx=x+27+i*(w-52)/10;by=y+h-39
        d.rounded_rectangle((bx,by,bx+(w-60)/10-6,by+14),radius=3,fill=col if i<min(10,round(hz/2)) else (42,60,67,255))
def monitor(im,t,u,action,val):
    if action in ('gauge','screen'):
        h=float(val) if val.replace('.','',1).isdigit() else 15.3
        if val=='off':
            im=ImageEnhance.Brightness(im).enhance(1-.65*smooth(u*4))
            d=ImageDraw.Draw(im);d.ellipse((169,338,176,345),fill=RED if int(t*4)%2 else (64,35,40,255))
            return im
        graph_panel(im,t,h)
        d=ImageDraw.Draw(im)
        for k in range(3):
            xx=75+k*87;yy=420
            d.rounded_rectangle((xx,yy,xx+70,yy+42),radius=5,fill=(11,28,35,255),outline=(43,75,80,255),width=2)
            wave(d,xx+5,yy+22,60,25,t+k,4,CYAN)
        return im
    return im
def science(im,t,u,action,val,idx):
    d=ImageDraw.Draw(im,'RGBA');cx,cy=W/2,H/2
    if action=='gauge':
        graph_panel(im,t,float(val),science=True);return im
    if action=='count':
        total=int(val);count=round(total*smooth(u*1.35));cols=23;rows=8
        for i in range(min(total,cols*rows)):
            x=100+i%cols*34;y=124+i//cols*34
            a=i<round(min(total,cols*rows)*smooth(u*1.35));cc=CYAN if a else (46,72,81,255)
            d.ellipse((x-5,y-10,x+5,y),fill=cc);d.rounded_rectangle((x-7,y+3,x+7,y+16),radius=4,fill=cc)
        d.text((80,22),str(count),font=font(62),fill=WHITE)
    elif action in ('brain','neuron','receptor'):
        # diagrammatic synapse and receptors: animated particles bind to receptor sites.
        centers=[(220,145),(370,205),(310,335),(495,130),(620,270),(765,190),(740,365),(480,395)]
        for j,(x,y) in enumerate(centers):
            for k,(xx,yy) in enumerate(centers):
                if j<k and math.hypot(x-xx,y-yy)<250:
                    d.line((x,y,xx,yy),fill=(59,111,128,255),width=5)
                    f=(t*.8+j*.13+k*.2)%1
                    px=x+(xx-x)*f;py=y+(yy-y)*f
                    d.ellipse((px-5,py-5,px+5,py+5),fill=GOLD)
            r=18+3*math.sin(t*5+j)
            d.ellipse((x-r,y-r,x+r,y+r),fill=(21,65,85,255),outline=CYAN,width=3)
            ring(d,x,y,8,GOLD,2)
        if action=='receptor':
            for j in range(5):
                x=180+j*144;y=455
                d.arc((x-22,y-23,x+22,y+23),0,180,fill=CYAN,width=5)
                yy=y-110*(1-smooth((u-j*.045)*1.5));d.regular_polygon((x,yy,12),6,rotation=t*30,fill=GOLD)
    elif action=='heart':
        for j in range(4):ring(d,cx,cy,(t*85+j*44)%180+20,RED,3)
        wave(d,120,cy,720,145,t,5,RED)
        r=45+8*math.sin(t*7);d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=RED)
    elif action in ('waves','spectrum'):
        col=CYAN if val!='sound' else GOLD
        for j in range(7):
            r=25+(t*130+j*50)%350
            d.arc((140-r,270-r,140+r,270+r),-65,65,fill=col,width=3)
        d.rectangle((530,90,560,450),fill=(73,89,99,255),outline=WHITE,width=2)
        for j in range(5):
            x=570+(t*160+j*43)%250
            d.ellipse((x-5,cy-5,x+5,cy+5),fill=col)
        if action=='spectrum':
            for k in range(260):
                c=(int(80+170*k/260),int(100+100*(1-k/260)),int(230-160*k/260),255)
                d.line((320+k,430,320+k,455),fill=c,width=1)
            d.polygon([(455,415),(445,402),(465,402)],fill=WHITE)
    elif action in ('grid','building'):
        for i in range(11):
            x=95+i*77;points=[]
            for j in range(30):
                y=85+j*13;dx=26*math.sin(y/70+t*2+i*.3)*smooth(u*1.7);points.append((x+dx,y))
            d.line(points,fill=CYAN,width=2)
        for i in range(10):
            y=85+i*42;d.line([(95+j*26,y+20*math.sin(j/4+t*2+i*.12)) for j in range(30)],fill=(87,139,151,255),width=2)
        d.rounded_rectangle((365,140,595,400),14,outline=GOLD,width=4)
        d.line((360,170+220*((t*.4)%1),600,170+220*((t*.4)%1)),fill=GOLD,width=4)
    elif action=='coffee':
        object_on(im,'cup',180,320,290,0,False);object_on(im,'cup',180,650,290,0,False)
        for j in range(10):
            x=100+j*76;h=round(50+110*math.exp(-j*.27)*(1-.4*u))
            d.rectangle((x,470-h,x+44,470),fill=GOLD)
    return im
def rain(im,t,intensity=1):
    d=ImageDraw.Draw(im)
    for i in range(50):
        x=(i*97+int(t*36))%W;y=(i*73+int(t*(300+12*(i%5))))%H
        d.line((x,y,x-5,y+12+i%6),fill=(91,137,183,255),width=1)
    return im
def room_clock(t,stop=False):
    # approved close-up, original clock plate with moving independent second hand
    from motion_proof import close_clock
    return close_clock(t if not stop else max(1.1,t)).resize((W,H),Image.Resampling.LANCZOS)
def hero_frames(cap):
    file=A/f'hero_{cap:02}.mp4'
    cmd=['ffmpeg','-v','error','-i',str(file),'-vf','fps=15,scale=960:540','-f','rawvideo','-pix_fmt','rgba','-']
    b=subprocess.check_output(cmd);arr=np.frombuffer(b,dtype=np.uint8).reshape((-1,H,W,4));return arr.copy()
@lru_cache(maxsize=1)
def hero_cached(cap): return hero_frames(cap)
def frame(shot,t,u):
    scene,action,val=shot['code'].split(':');idx=shot['shot']
    if scene.startswith('hero'):
        arr=hero_cached(int(scene[4:]));k=min(len(arr)-1,int((shot.get('hero_offset',0)+t)*15))
        return Image.fromarray(arr[k])
    if scene=='science':return science(plate(scene,0).copy(),t,u,action,val,idx)
    if action=='child':
        variant=val if val in ('eye','hand','head') else 'close'
        return child_frame(min(12,round(smooth(u)*12)),variant).copy()
    if scene=='room' and action=='clock':return room_clock(t,val=='stop')
    if scene=='room' and action=='cup' and val=='lift':
        from motion_proof import tabletop
        return tabletop(t).resize((W,H),Image.Resampling.LANCZOS)
    # Scene-specific fixed composition. No background animation by camera.
    variant=idx%4 if scene not in ('monitor','street','gate') else 0
    im=plate(scene,variant).copy();
    if scene=='gate' and shot['chapter']<20:im=ImageEnhance.Brightness(im).enhance(.76)
    d=ImageDraw.Draw(im,'RGBA')
    if scene=='monitor' and action in ('screen','gauge'):return monitor(im,t,u,action,val)
    if action in ('ket','adult','guard','director','worker','operator','crowd'):
        n=val if val in ('calm','tired','suspect','power') else 'tired' if val=='yawn' else 'suspect' if val in ('look','shock') else 'calm'
        if action not in ('ket','adult','crowd'):n=action
        if action=='crowd':
            for j,cast in enumerate(['guard','worker','director']):
                actor(im,cast,t,u,195+j*285,.72 if j!=1 else .82,phase=j*5)
        else:
            x=[695,262,490,685][idx%4];scale=[.98,.9,1.2,1.03][idx%4]
            actor(im,n,t,u,x,scale,idx%16)
            if val=='thermos':object_on(im,'thermos',84,280,375,4*math.sin(t*3),False)
            if val=='shock':
                glow(im,110,155,75,RED)
            if n=='power': 
                x2=230 if x>500 else 730
                object_on(im,'pen',174,x2,245-29*smooth(u),18*math.sin(t*2),False)
                for j in range(3):ring(ImageDraw.Draw(im),x2,245-29*smooth(u),30+(j*20+t*30)%65,CYAN,2)
        return im
    if action=='clock':
        tick_clock(im,475,245,118,t,val in ('off','stop'))
        if val=='off':im=ImageEnhance.Brightness(im).enhance(.48)
        return im
    if action in ('money','count'):
        if action=='count':return science(plate('science',0).copy(),t,u,'count',val,idx)
        for j in range(3):object_on(im,'money',210,460+(j-1)*42,320-j*25-30*smooth(u),(-1+j)*11,False)
        if val.isdigit():ImageDraw.Draw(im).text((355,75),f'R$ {val}',font=font(62),fill=GOLD,stroke_width=2,stroke_fill=(12,20,24,255))
        return im
    if action in ('car','truck','dog'):
        n=action;ww={'car':290,'truck':350,'dog':190}[n]
        if val in ('drive','run'):
            x=-ww/2+(W+ww)*smooth(u); y=385+7*math.sin(t*13) if n=='dog' else 405
            object_on(im,n,ww,x,y,2*math.sin(t*9) if n=='dog' else 0)
        else:
            # independently levitate foreground car while background remains fixed.
            yy=405-100*smooth(u)
            if val=='lower':yy=295+110*smooth(u)
            if val=='hold':yy=305+3*math.sin(t*2)
            object_on(im,'car',330,490,yy,5*math.sin(t*2),False)
            d=ImageDraw.Draw(im);d.ellipse((340,445,640,460),fill=(17,24,28,170))
            for j in range(3):
                h=18+(t*75+j*25)%120
                d.arc((340,yy+75-h,645,yy+75+h),15,165,fill=CYAN,width=3)
        return im
    if action=='gravity':
        for j in range(3):
            x=120+j*350;y=383-100*smooth(u)-12*math.sin(t*3+j)
            object_on(im,'car',180,x,y,8*math.sin(t*1.1+j),False)
        for j in range(16):
            x=(j*67)%W;y=510-(t*105+j*29)%210
            d.line((x,y,x+3,y-12),fill=CYAN,width=2)
        return im
    if action=='rain':return rain(im,t)
    if action in ('lamp','power','alarm'):
        off=val=='off'
        if off and u>.18:im=ImageEnhance.Brightness(im).enhance(.30)
        if not off:
            c=GOLD if val=='amber' else RED if action=='alarm' else CYAN
            x=690 if scene=='street' else 250;y=165
            r=85+18*math.sin(t*2.8)
            glow(im,x,y,r,c)
            if action=='alarm' or val=='flash':
                glow(im,480,85,180,RED if math.sin(t*8)>0 else CYAN)
        if action=='power' and val=='off':
            d=ImageDraw.Draw(im);rng=random.Random(int(t*10));points=[(810,8)]+[(785+rng.randrange(-25,25),20+k*30) for k in range(8)]
            if t<.45:d.line(points,fill=CYAN,width=5)
        return im
    if action=='doors':
        # individual elevator door leaves slide, anchored to fixed doorway.
        d=ImageDraw.Draw(im)
        open_amt=smooth(u) if val!='close' else 1-smooth(u)
        x0,y0,x1,y1=38,34,240,498
        d.rectangle((x0,y0,x1,y1),fill=(13,23,28,255),outline=(103,121,124,255),width=4)
        mid=(x0+x1)/2;gap=(x1-x0)/2*open_amt
        d.rectangle((x0,y0,mid-gap,y1),fill=(81,97,99,255),outline=(34,58,62,255),width=3)
        d.rectangle((mid+gap,y0,x1,y1),fill=(81,97,99,255),outline=(34,58,62,255),width=3)
        return im
    if action=='curtain':
        d=ImageDraw.Draw(im)
        width=215*smooth(u);d.rectangle((42,20,42+width,H),fill=(30,43,56,255))
        for x in range(45,int(42+width),14):d.line((x,20,x,H),fill=(51,65,76,255),width=3)
        return im
    if action=='machine':
        d=ImageDraw.Draw(im);y=170+70*smooth(u);d.polygon([(415,y),(675,y-20),(710,y+160),(410,y+185)],fill=(214,213,194,255),outline=(132,142,129,255),width=3)
        for i in range(4):d.line((435+i*55,y+2,435+i*60,y+164),fill=(180,185,171,255),width=2)
        return im
    if action in ('cup','coffee','thermos','parcel','phone','notebook','pen','dumbbell','drill','button','socket','sensor','contract','backpack'):
        n={'coffee':'cup','sensor':'socket','contract':'notebook'}.get(action,action)
        widths={'cup':210,'thermos':140,'parcel':250,'phone':180,'notebook':250,'pen':300,'dumbbell':290,'drill':260,'button':220,'socket':170,'backpack':220}
        ww=widths.get(n,230);x,y=480,330;ang=0
        if scene=='desk':y=385
        if scene=='monitor':y=380
        if val in ('lift','float'):y-=110*smooth(u);ang=18*smooth(u)
        # Small intentional motion for handling, placing or opening each subject;
        # plate remains fixed, never add a Ken Burns pan.
        if val in ('close','log'):x+=32*(1-smooth(u));ang=-7+7*smooth(u)
        if val in ('water','smell'):y-=45*smooth(u);ang=3*math.sin(t*2)
        if val=='quiet':x+=36*(1-smooth(u));ang=-13+7*smooth(u)
        if val=='tea':y+=15*(1-smooth(u))
        if val in ('away','move'):ang=5*math.sin(t*2)
        if val=='question':x+=30*smooth(u)
        if val=='ping':y-=18*smooth(u*2)
        if val=='open' and n=='notebook':ang=-4+4*smooth(u)
        if val in ('fall','drop'):y=170+175*min(1,u*1.4);ang=-22+30*smooth(u)
        if val in ('move','away','deliver'):x=180+620*smooth(u);y=355;ang=3*math.sin(t*3)
        if n=='drill':x=515+9*math.sin(t*25);ang=-18
        if n=='phone':ang=2*math.sin(t*20)
        if n=='button':ww=int(220-12*smooth(u))
        if n=='pen':ang=15*math.sin(t*2);y=270-70*smooth(u)
        object_on(im,n,ww,x,y,ang,val not in ('lift','float'))
        d=ImageDraw.Draw(im)
        if n=='phone':
            # notification graphic (no falsified text)
            if u>.22:
                d.rounded_rectangle((x-56,y-ww*.56,x+56,y-ww*.33),radius=7,fill=(42,117,126,255),outline=CYAN,width=2)
                for j in range(3):d.line((x-40,y-ww*.51+j*9,x+39-j*7,y-ww*.51+j*9),fill=WHITE,width=2)
        if n in ('cup','thermos') and val in ('pour','steam','tea','smell','two'):
            for j in range(4):
                points=[(x-28+j*18+7*math.sin(k/6+t*3+j),y-95-k*3) for k in range(25)]
                d.line(points,fill=(197,213,211,255),width=2)
        if n in ('socket','button'):
            col=RED if n=='button' else CYAN
            for j in range(3):ring(d,x,y,70+(t*70+j*28)%90,col,2)
        if n=='notebook' and val in ('open','log','close'):
            a=35+120*(1-smooth(u) if val=='close' else smooth(u))
            d.polygon([(x-105,y-60),(x,y-74),(x+a,y-10),(x,y+25),(x-105,y+45)],fill=(223,211,181,255),outline=(80,70,56,255),width=3)
            for j in range(5):d.line((x+12,y-43+j*13,x+max(20,a-15),y-32+j*13),fill=(172,165,143,255),width=1)
        if n=='drill':
            for j in range(18):
                q=(t*3+j/18)%1;px=x+95+q*100;py=y-20+q*60*math.sin(j*2)
                d.ellipse((px,py,px+3,py+3),fill=GOLD)
        return im
    raise ValueError(shot['code'])
def plan():
    rows=[];start=0
    for c in EP['capitulos']:
        cap=c['capitulo'];dur=float(probe(ROOT/'audio'/f'{cap:02}.mp3')['format']['duration']);frames=math.ceil(dur*FPS)
        codes=PLAN[cap].split()
        # preserve each 10-second animated hero interval exactly in the V1 audio timeline.
        # Partition pre/post regions independently; actual hero continuous action is not a still.
        hero={5:8,14:26,18:10}.get(cap)
        shots=[]
        if hero is not None:
            offset=min(round(hero*FPS),frames-300)
            ci=next(i for i,z in enumerate(codes) if z.startswith('hero'))
            ends=ci+2
            def part(codes2,a,b):
                if not codes2:return []
                return [(z,round(a+(b-a)*i/len(codes2)),round(a+(b-a)*(i+1)/len(codes2))) for i,z in enumerate(codes2)]
            shots=part(codes[:ci],0,offset)
            for j in range(2):shots.append((codes[ci+j],offset+j*150,offset+(j+1)*150))
            shots+=part(codes[ends:],offset+300,frames)
        else:
            shots=[(z,round(frames*i/len(codes)),round(frames*(i+1)/len(codes))) for i,z in enumerate(codes)]
        # Clamp all lingering non-hero shots to 5s (3s in opening) with separate fixed cuts.
        cutmax=90 if cap==1 else 150;expanded=[]
        for z,a,b in shots:
            k=math.ceil((b-a)/cutmax)
            for j in range(k):expanded.append((z,round(a+(b-a)*j/k),round(a+(b-a)*(j+1)/k)))
        words=json.loads((ROOT/'audio'/f'{cap:02}_words.json').read_text())
        records=[]
        hpos=0
        for i,(z,a,b) in enumerate(expanded):
            assert b>a
            s={'shot':start+i+1,'chapter':cap,'code':z,'start_frame':a,'end_frame':b,'global_start_frame':start+a,'seconds':(b-a)/30,'word_context':' '.join(w['text'] for w in words if a/30<=w['offset']/1e7<b/30)}
            if z.startswith('hero'):s['hero_offset']=hpos;hpos+=(b-a)/30
            records.append(s)
        rows.append({'chapter':cap,'title':c['titulo'],'frames':frames,'start_frame':start,'end_frame':start+frames,'duration_s':frames/30,'shots':records});start+=frames
    return rows
def mix(c,row,out):
    events=c.get('sfx_events',[]);cmd=['-i',str(ROOT/'audio'/f"{row['chapter']:02}.mp3")]
    parts=['[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[n]'];labels=[]
    for i,e in enumerate(events):
        if e['offset_s']>=row['duration_s']:continue
        file=ROOT/'sfx'/f"{e['sfx']}.wav"
        if not file.exists():raise FileNotFoundError(file)
        cmd+=['-i',str(file)];label=f'[s{i}]';labels.append(label)
        parts.append(f"[{i+1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={e['volume']*.44},adelay={round(e['offset_s']*1000)}:all=1{label}")
    if labels:parts.append('[n]'+''.join(labels)+f'amix=inputs={len(labels)+1}:normalize=0:duration=first[m]');last='[m]'
    else:last='[n]'
    parts.append(last+f"atrim=duration={row['duration_s']:.9f}[a]")
    ff(cmd+['-filter_complex',';'.join(parts),'-map','[a]','-c:a','pcm_s16le',str(out)])
def render_chapter(row):
    i=row['chapter'];dest=OUT/f'{i:02}_v.mp4'
    if dest.exists():
        try:
            v=next(x for x in probe(dest)['streams'] if x['codec_type']=='video')
            if int(v['nb_frames'])==row['frames']:return
        except Exception:pass
    tmp=dest.with_suffix('.partial.mp4')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-vf','scale=1920:1080:flags=lanczos,setsar=1','-c:v','libx264','-threads','3','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    records=[];thumbs=[]
    try:
        for shot in row['shots']:
            n=shot['end_frame']-shot['start_frame'];old=None;last=None;diff=0;unique=0
            for k in range(n):
                # 15 drawings/s, 30fps delivery; every second exported frame is a cel hold.
                if k%2==0:
                    im=frame(shot,k/FPS,k/max(1,n-1)).convert('RGB');raw=im.tobytes()
                    if old is not None and raw!=old:unique+=1
                    old=raw;last=raw
                    if k==0:first=im.copy()
                    if k==2*(n//4):thumbs.append(im.resize((240,135)))
                p.stdin.write(last)
            a=np.asarray(first,dtype=np.int16);b=np.asarray(im,dtype=np.int16);mad=float(np.mean(np.abs(a-b)))
            records.append({'code':shot['code'],'n':n,'moving_frame_changes':unique,'endpoint_mad':mad})
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError('ffmpeg')
        n=int(next(s for s in probe(tmp)['streams'] if s['codec_type']=='video')['nb_frames']);assert n==row['frames'],(i,n,row['frames'])
        tmp.replace(dest)
        (OUT/f'{i:02}_motion.json').write_text(json.dumps(records,ensure_ascii=False))
        tile=Image.new('RGB',(960,135*math.ceil(len(thumbs)/4)))
        for j,img in enumerate(thumbs):tile.paste(img,(j%4*240,j//4*135))
        tile.save(OUT/f'{i:02}_contact.jpg',quality=90)
    except BaseException:
        try:p.kill()
        except:pass
        tmp.unlink(missing_ok=True);raise
def concat(files,out):
    listfile=out.with_suffix('.concat');listfile.write_text('\n'.join(f"file '{p.resolve()}'" for p in files)+'\n')
    ff(['-f','concat','-safe','0','-i',str(listfile),'-c','copy',str(out)])
def ts(x):
    ms=round(x*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
def captions(rows):
    groups=[]
    for row in rows:
        words=json.loads((ROOT/'audio'/f"{row['chapter']:02}_words.json").read_text());g=[]
        for w in words:
            a=row['start_frame']/30+w['offset']/1e7;b=a+w['duration']/1e7
            if g and (len(g)>=7 or b-g[0][0]>3.2 or sum(len(k[2])+1 for k in g)+len(w['text'])>52):
                groups.append(g);g=[]
            g.append((a,b,w['text']))
        if g:groups.append(g)
    full=[];late=[]
    for i,g in enumerate(groups):
        a,b=g[0][0],g[-1][1];line=' '.join(x[2] for x in g)
        full.append(f'{i+1}\n{ts(a)} --> {ts(b)}\n{line}\n')
        if a>=32:late.append(f'{len(late)+1}\n{ts(a)} --> {ts(b)}\n{line}\n')
    (OUT/'ketverso_ep01_pt-BR.srt').write_text('\n'.join(full))
    (OUT/'ketverso_ep01_pt-BR_apos32s.srt').write_text('\n'.join(late))
def main():
    rows=plan();(OUT/'storyboard_timed.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    if len(sys.argv)>1 and sys.argv[1]=='preview':
        for r in rows:
            for s in r['shots']:frame(s,1.0,.4)
        print('All shot codes resolved');return
    if len(sys.argv)>1 and sys.argv[1]=='one':
        i=int(sys.argv[2]);render_chapter(rows[i-1]);mix(EP['capitulos'][i-1],rows[i-1],OUT/f'{i:02}_a.wav');print('PASS',i);return
    for row,c in zip(rows,EP['capitulos']):
        render_chapter(row);mix(c,row,OUT/f"{row['chapter']:02}_a.wav");print('CHAPTER_PASS',row['chapter'],flush=True)
    concat([OUT/f'{i:02}_v.mp4' for i in range(1,22)],OUT/'joined_video.mp4')
    concat([OUT/f'{i:02}_a.wav' for i in range(1,22)],OUT/'joined_audio.wav')
    captions(rows)
    # Clean video + full optional Portuguese CC; no caption burned before or after 32s,
    # second SRT is supplied for the requested late-only presentation.
    ff(['-i',str(OUT/'joined_video.mp4'),'-i',str(OUT/'joined_audio.wav'),'-i',str(OUT/'ketverso_ep01_pt-BR.srt'),'-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-af','loudnorm=I=-14:TP=-1.9,aresample=48000','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=por','-disposition:s:0','0','-movflags','+faststart',str(OUT/'ketverso_ep01_1080p_V3_REVISAR.mp4')])
    chapters=[];motion=[]
    for row in rows:
        s=row['start_frame']//30;chapters.append(f"{s//60:02}:{s%60:02} {row['title']}")
        motion.extend(json.loads((OUT/f"{row['chapter']:02}_motion.json").read_text()))
    (OUT/'capitulos_youtube_V3.txt').write_text('\n'.join(chapters)+'\n')
    v=OUT/'ketverso_ep01_1080p_V3_REVISAR.mp4';p=probe(v);vv=next(s for s in p['streams'] if s['codec_type']=='video')
    report={'status':'PENDING_HUMAN_REVIEW','sha256':hashlib.sha256(v.read_bytes()).hexdigest(),'duration':float(p['format']['duration']),'fps':vv['avg_frame_rate'],'frames':vv['nb_frames'],'width':vv['width'],'height':vv['height'],'native_composite':'960x540; 15 distinct cels/s, 30fps 1080p delivery','shot_count':len(motion),'motion':motion,'chapters':rows,'paid_api_cost_brl':0,'published':False,'legacy_hero_source_sha256':'927aacfe272072c233ec8bd49480f1c6d87a471b7243ac6c4a6975894c672dbe','notes':'3 hero intervals extracted from prior user-owned render, cropped to remove baked caption; all other shots newly composed. Full optional CC, late-only SRT separately. Quality requires human screening.'}
    (OUT/'validation_v3.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('FULL_RENDER_PASS',json.dumps({k:report[k] for k in ('duration','sha256','shot_count','fps','width','height')}),flush=True)
if __name__=='__main__':main()
