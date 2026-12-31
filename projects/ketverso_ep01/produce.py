"""Render an original KetVerso episode on CPU only. No publication or paid APIs."""
from __future__ import annotations
import argparse, asyncio, hashlib, json, math, os, re, ssl, subprocess, sys, tempfile
from pathlib import Path

FPS=30
W,H=1920,1080
ROOT=Path(__file__).resolve().parent
MANIFEST="ep01_ketverso_producao.json"
HERO_CHAPTERS={1:0.,5:8.,14:26.,18:10.}

def run(cmd):
    # Use a writable fontconfig cache, not a system directory.
    env={**os.environ,"XDG_CACHE_HOME":str(Path(tempfile.gettempdir())/"ketverso-font-cache")}
    subprocess.run(cmd,check=True,env=env)
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)]))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(root):
    ep=json.loads((root/MANIFEST).read_text(encoding="utf-8"))
    profile=ep["perfil_estudio"]
    assert profile["resolucao"]=="1920x1080" and profile["fps"]==30 and profile["legenda_inicio_segundos"]==32
    assert ep["publicacao_automatica_youtube"] is False
    assert profile["custo_api_paga_brl"]==0 and profile["tts_voice"]=="pt-BR-AntonioNeural"
    assert [c["capitulo"] for c in ep["capitulos"]]==list(range(1,22))
    return ep
def asset(root,kind,name):
    if not name: return None
    base=(root/kind).resolve(); path=(base/name).resolve()
    if not path.is_relative_to(base): raise ValueError("Asset fora do diretório")
    return path
def inventory(root,ep):
    from PIL import Image
    expected={}
    for c in ep["capitulos"]:
        for kind,key in (("cenas","asset_fundo"),("poses","ket_sprite"),("hero_clips","asset_hero_video")):
            p=asset(root,kind,c.get(key))
            if p: expected[p]=kind
    missing=[]; checks=[]
    for p,kind in sorted(expected.items()):
        if not p.is_file(): missing.append(str(p.relative_to(root)));continue
        if kind=="hero_clips":
            pr=probe(p); v=next(x for x in pr["streams"] if x["codec_type"]=="video")
            if float(pr["format"]["duration"])<9.9: raise ValueError(f"Hero curto: {p.name}")
            info={"width":v["width"],"height":v["height"],"duration":float(pr["format"]["duration"])}
        else:
            with Image.open(p) as im:
                info={"format":im.format,"width":im.width,"height":im.height,"mode":im.mode}
                if kind=="poses" and (im.format!="WEBP" or im.mode!="RGBA" or im.getchannel("A").getextrema()[0]!=0): raise ValueError(f"Pose sem alfa WebP: {p.name}")
                if kind=="cenas" and abs(im.width/im.height-16/9)>.05: raise ValueError(f"Fundo fora de 16:9: {p.name}")
        checks.append({"path":str(p.relative_to(root)),"sha256":sha(p),"bytes":p.stat().st_size,**info})
    return {"missing":missing,"verified":checks,"ready":not missing}
def timed(root,ep):
    rows=[];f=0
    for c in ep["capitulos"]:
        audio=root/"audio"/f"{c['capitulo']:02}.mp3"
        words=audio.with_name(audio.stem+"_words.json")
        if not audio.is_file() or not words.is_file(): raise ValueError(f"Narração faltante: {c['capitulo']}")
        duration=float(probe(audio)["format"]["duration"])
        n=math.ceil(duration*FPS)
        rows.append({"capitulo":c["capitulo"],"titulo":c["titulo"],"audio_duration":duration,"start_frame":f,"frames":n,"start":f/FPS,"end":(f+n)/FPS})
        f+=n
    return rows
async def narrate(root,ep):
    import edge_tts
    import edge_tts.communicate as service
    # Preserve TLS verification while respecting the OS trust store.
    service.SSL_CTX=ssl.create_default_context()
    audio=root/"audio";audio.mkdir(exist_ok=True)
    for c in ep["capitulos"]:
        dst=audio/f"{c['capitulo']:02}.mp3"; side=dst.with_name(dst.stem+"_words.json")
        if dst.exists() and side.exists() and dst.stat().st_size>1000:
            probe(dst); continue
        tmp=dst.with_suffix(".partial")
        boundaries=[]
        try:
            async def stream():
                com=edge_tts.Communicate(c["narracao"],ep["perfil_estudio"]["tts_voice"],rate=c["tts_rate"],boundary="WordBoundary")
                with tmp.open("wb") as out:
                    async for x in com.stream():
                        if x["type"]=="audio":out.write(x["data"])
                        elif x["type"]=="WordBoundary":boundaries.append({k:x[k] for k in ("offset","duration","text")})
            await asyncio.wait_for(stream(),120)
            if tmp.stat().st_size<1000 or not boundaries: raise RuntimeError("TTS vazio")
            probe(tmp);tmp.replace(dst)
            side.write_text(json.dumps(boundaries,ensure_ascii=False))
            print("TTS_PASS",c["capitulo"],flush=True)
        finally:tmp.unlink(missing_ok=True)
    rows=timed(root,ep)
    out=root/"output";out.mkdir(exist_ok=True)
    (out/"timestamps.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    (out/"capitulos_youtube.txt").write_text("\n".join(f"{int(r['start'])//60:02}:{int(r['start'])%60:02} {r['titulo']}" for r in rows)+"\n",encoding="utf-8")
    return rows

def ass_time(t):
    cs=max(0,round(t*100));h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"
def captions(root,ep,rows):
    lines=["[Script Info]","ScriptType: v4.00+","PlayResX: 1920","PlayResY: 1080","WrapStyle: 2","","[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Clean,DejaVu Sans,46,&H00FFFFFF,&H00FFFFFF,&H00211C16,&H80000000,0,0,0,0,100,100,0,0,1,2,1,2,140,140,72,1",
           "","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    count=0; earliest=None
    for c,r in zip(ep["capitulos"],rows):
        if not c["legenda_ativa"]: continue
        words=json.loads((root/"audio"/f"{c['capitulo']:02}_words.json").read_text())
        groups=[]; g=[]
        for w in words:
            start=r["start"]+w["offset"]/1e7;end=min(r["end"],start+w["duration"]/1e7)
            if start<32 or end<=start: continue
            if g and (len(g)>=7 or end-g[0][0]>3.4 or sum(len(v[2])+1 for v in g)+len(w["text"])>54):
                groups.append(g);g=[]
            g.append((start,end,w["text"]))
        if g:groups.append(g)
        for g in groups:
            start=g[0][0];end=min(r["end"],g[-1][1]+.14)
            line=" ".join(v[2] for v in g).replace("\\"," ").replace("{","(").replace("}",")").replace("\n"," ")
            if end<=start:continue
            earliest=start if earliest is None else min(earliest,start)
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Clean,,0,0,0,,{line}")
            count+=1
    dst=root/"output"/"legendas.ass";dst.write_text("\n".join(lines)+"\n")
    return {"count":count,"first_caption_s":earliest,"path":str(dst)}
def hero_schedule(c,frames):
    if not c.get("asset_hero_video"):return []
    cap=c["capitulo"]; length=3*FPS if cap==1 else 10*FPS
    start=min(round(HERO_CHAPTERS[cap]*FPS),frames-length)
    if start<0:raise ValueError("Capítulo curto demais para hero")
    return [(start,length)]
def secs(frames):return f"{frames/FPS:.9f}"
def render_hero(path,out,frames):
    run(["ffmpeg","-v","error","-y","-i",str(path),"-an","-vf","scale=1920:1080:flags=lanczos,fps=30,setsar=1,format=yuv420p","-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-crf","20",str(out)])
def render_layered(root,c,out,frames,opening=False):
    bg=asset(root,"cenas",c["asset_fundo"]); sprite=asset(root,"poses",c.get("ket_sprite"))
    cut=75 if opening else 150
    # Smooth within each shot, hard change in camera framing each 2.5/5 s.
    zoom=f"1.02+0.055*mod(on,{cut})/{cut}+0.035*mod(floor(on/{cut}),2)"
    x=f"(iw-iw/zoom)*(0.2+0.6*mod(floor(on/{cut}),2))"
    vf=f"[0:v]scale=2880:1620:force_original_aspect_ratio=increase,crop=2880:1620,zoompan=z='{zoom}':x='{x}':y='(ih-ih/zoom)/2':d={frames}:s=1920x1080:fps=30,setsar=1[bg]"
    cmd=["ffmpeg","-v","error","-y","-i",str(bg)];parts=[vf];last="[bg]"
    if sprite:
        cmd+=["-loop","1","-framerate","30","-i",str(sprite)]
        parts += ["[1:v]format=rgba,scale=-1:760[sprite]",f"{last}[sprite]overlay=x='W-w-105+35*exp(-t*5)':y='H-h+8*sin(t*2.2)':shortest=1[s1]"]
        last="[s1]"
    if c["modo_visual"]=="hud_ondas_cerebrais" or (not opening and c.get("eeg_hz") is not None and c["capitulo"] in (5,6,7,10,11,12,14,15,16,17,18,19)):
        hz=float(c["eeg_hz"]);color="0x36e0fa" if hz>=10 else "0xffb33d" if hz>=5 else "0xff4141"
        meter=min(10,max(0,round(hz/2)))
        parts.append(last+f"drawbox=x=54:y=56:w=470:h=136:color=black@0.75:t=fill,drawtext=fontcolor=white:fontsize=30:x=78:y=69:text='EEG  |  {hz:.1f} Hz'[hud]")
        last="[hud]"
        for n in range(10):
            label=f"[b{n}]";col=color if n<meter else "0x26374a"
            parts.append(last+f"drawbox=x={78+40*n}:y=120:w=31:h=29:color={col}:t=fill:enable='gte(t,{n*.09})'"+label);last=label
        parts.append(last+f"drawbox=x=78:y=161:w=392:h=3:color={color}:t=fill:enable='lt(mod(t,0.8),0.48)'[pulse]");last="[pulse]"
    parts.append(last+"format=yuv420p[v]")
    run(cmd+["-filter_complex_threads","1","-filter_complex",";".join(parts),"-map","[v]","-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","20",str(out)])
def join_video(paths,out):
    listing=out.with_suffix(".concat.txt")
    listing.write_text("\n".join(f"file '{p.resolve()}'" for p in paths)+"\n")
    run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(out)])
def make_sfx(root,name):
    import numpy as np, wave
    p=root/"sfx"/f"{name}.wav";p.parent.mkdir(exist_ok=True)
    if p.exists():return p
    sr=48000; rng=np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8],16))
    ambient=any(k in name for k in ("ambience","hum","loop","drill","alarm"))
    duration=3.0 if ambient else 1.35
    t=np.arange(round(sr*duration))/sr; noise=rng.uniform(-1,1,t.size)
    env=np.minimum(t*30,1)*np.exp(-t/(1.5 if ambient else .4))
    if any(k in name for k in ("beep","ping","chime","warning","pulse","notification","bell")):
        # Isolated, original diegetic tones; no melody or music.
        f=650 if "red" in name or "critical" in name else 900
        x=np.sin(2*np.pi*f*t)*(.55+.45*np.sin(2*np.pi*3*t))*env
    elif any(k in name for k in ("bass","boom","thud","riser","thunder","dramatic","whoosh")):
        x=(.6*np.sin(2*np.pi*(45*t+18*t*t))+.4*noise)*env
    elif "tick" in name:
        x=noise*np.exp(-((t%1)*45))*env
    elif "drill" in name:
        x=(.45*np.sin(2*np.pi*115*t)+.55*noise)*env
    else:x=noise*env
    x=(x*.13*32767).astype("<i2") # deliberately quieter than narration; per-event gain applied later
    with wave.open(str(p),"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(x.tobytes())
    return p
def mix_chapter(root,c,row,out):
    audio=root/"audio"/f"{c['capitulo']:02}.mp3"; dur=row["frames"]/FPS
    events=c.get("sfx_events",[]);cmd=["ffmpeg","-v","error","-y","-i",str(audio)]
    parts=["[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[narr]"]
    labels=[]
    for i,e in enumerate(events):
        if not 0<=float(e["offset_s"])<dur:raise ValueError(f"SFX fora capítulo {c['capitulo']}: {e}")
        if not re.fullmatch(r"[a-z0-9_]+",e["sfx"]):raise ValueError("SFX name invalid")
        p=make_sfx(root,e["sfx"]);cmd+=["-i",str(p)]
        label=f"[s{i}]";labels.append(label)
        parts.append(f"[{i+1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={float(e['volume'])*.5},adelay={round(float(e['offset_s'])*1000)}:all=1{label}")
    if labels:parts.append("[narr]"+"".join(labels)+f"amix=inputs={len(labels)+1}:normalize=0:duration=first[mix]");last="[mix]"
    else:last="[narr]"
    parts.append(last+f"atrim=duration={dur:.9f}[a]")
    run(cmd+["-filter_complex",";".join(parts),"-map","[a]","-c:a","pcm_s16le",str(out)])
def render(root,ep):
    check=inventory(root,ep)
    if not check["ready"]: raise RuntimeError("Assets faltantes: "+", ".join(check["missing"]))
    rows=timed(root,ep)
    out=root/"output";out.mkdir(exist_ok=True); visual=[]; audios=[]; hero_records=[]
    ass=captions(root,ep,rows)
    for c,row in zip(ep["capitulos"],rows):
        cap=c["capitulo"];frames=row["frames"];chunks=[];pos=0
        for start,length in hero_schedule(c,frames):
            if start>pos:
                dst=out/f"{cap:02}-bg-pre.mp4";render_layered(root,c,dst,start-pos,cap==1);chunks.append(dst)
            dst=out/f"{cap:02}-hero.mp4";render_hero(asset(root,"hero_clips",c["asset_hero_video"]),dst,length);chunks.append(dst);pos=start+length
            hero_records.append({"capitulo":cap,"arquivo":c["asset_hero_video"],"inicio":row["start"]+start/FPS,"duracao":length/FPS})
        if frames>pos:
            dst=out/f"{cap:02}-bg-post.mp4";render_layered(root,c,dst,frames-pos,cap==1);chunks.append(dst)
        final=out/f"{cap:02}-video.mp4";join_video(chunks,final)
        stream=next(x for x in probe(final)["streams"] if x["codec_type"]=="video")
        if int(stream.get("nb_frames",-1))!=frames:raise RuntimeError(f"Capítulo {cap}: frames divergentes")
        visual.append(final)
        audio=out/f"{cap:02}-mix.wav";mix_chapter(root,c,row,audio);audios.append(audio)
        print("CAPITULO_RENDER_PASS",cap,flush=True)
    v=out/"joined.mp4";join_video(visual,v)
    ap=out/"joined.wav";listing=out/"audio.concat.txt";listing.write_text("\n".join(f"file '{p.resolve()}'" for p in audios)+"\n")
    run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(ap)])
    final=out/"ketverso_ep01_1080p.mp4"
    run(["ffmpeg","-v","error","-y","-i",str(v),"-i",str(ap),"-vf",f"ass={ass['path']}","-af","loudnorm=I=-14:TP=-1.5,aresample=48000","-c:v","libx264","-preset","veryfast","-crf","19","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",str(final)])
    info=probe(final); video=next(s for s in info["streams"] if s["codec_type"]=="video")
    audio=next(s for s in info["streams"] if s["codec_type"]=="audio")
    duration=float(info["format"]["duration"])
    assert video["width"]==W and video["height"]==H and video["avg_frame_rate"]=="30/1" and abs(duration-rows[-1]["end"])<.2
    assert ass["first_caption_s"]>=32
    report={"status":"PENDING_HUMAN_REVIEW","duration":duration,"width":W,"height":H,"fps":FPS,"audio_codec":audio["codec_name"],"sha256":sha(final),"size":final.stat().st_size,"cost_paid_api_brl":0,"gpu_used":False,"assets":check,"captions":ass,"hero":hero_records,"chapters":rows}
    (out/"validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({"file":str(final),"duration":duration,"sha256":report["sha256"],"status":report["status"]}))
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=ROOT);p.add_argument("mode",choices=["inventory","narrate","render"]);args=p.parse_args();root=args.root.resolve();ep=load(root)
    if args.mode=="inventory":print(json.dumps(inventory(root,ep),ensure_ascii=False,indent=2))
    elif args.mode=="narrate":asyncio.run(narrate(root,ep))
    elif args.mode=="render":render(root,ep)
if __name__=="__main__":main()
