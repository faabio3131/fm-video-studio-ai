"""Animação 2D de camadas: poses separadas, deslocamento corporal e HUD vivo."""
import math
from pathlib import Path
import subprocess

def _asset(root, name):
    path=(Path(root)/name).resolve()
    if not path.is_relative_to(Path(root).resolve()) or not path.is_file():
        raise ValueError(f"Asset ausente ou fora da cena: {name}")
    return str(path)

def build_layer_command(root, layers, output, seconds, width=832, height=480):
    if not 2<=seconds<=5: raise ValueError("Cena 2D deve ter 2–5s")
    poses=layers.get("poses",[])
    if not poses or poses[0].get("inicio_segundos")!=0: raise ValueError("Pose inicial em 0s obrigatória")
    starts=[float(p["inicio_segundos"]) for p in poses]
    if any(not math.isfinite(t) or t<0 or t>=seconds for t in starts) or starts!=sorted(set(starts)):
        raise ValueError("Timestamps das poses inválidos")
    cmd=["ffmpeg","-y","-filter_complex_threads","1","-loop","1","-framerate","24","-i",_asset(root,layers["cenario"])]
    for pose in poses:
        cmd+=["-loop","1","-framerate","24","-i",_asset(root,pose["arquivo"])]
    filters=[f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1[bg]"]
    last="[bg]"
    for i,start in enumerate(starts):
        end=starts[i+1] if i+1<len(starts) else seconds+0.01
        filters.append(f"[{i+1}:v]format=rgba,scale=-1:{round(height*.78)}[p{i}]")
        nxt=f"[o{i}]"
        filters.append(f"{last}[p{i}]overlay=x='(W-w)/2+6*sin(t*2)':y='H-h+3*sin(t*4)':enable='gte(t,{start})*lt(t,{end})'{nxt}")
        last=nxt
    # 10-step living meter advancing at timestamp, with optional pulsing alert.
    hud=layers.get("medidor")
    if hud is not None:
        segments=10; x=round(width*.08); y=round(height*.1); block=max(4,round(width*.02))
        start=float(hud.get("inicio_segundos",0)); end=float(hud.get("fim_segundos",seconds))
        if not 0<=start<end<=seconds: raise ValueError("Intervalo do medidor inválido")
        chain=[]
        for i in range(segments):
            xi=x+i*(block+3)
            time=start+(end-start)*i/segments
            chain += [f"drawbox=x={xi}:y={y}:w={block}:h=12:color=black@0.6:t=fill",
                      f"drawbox=x={xi}:y={y}:w={block}:h=12:color=cyan@0.9:t=fill:enable='gte(t,{time})'"]
        if hud.get("alerta"):
            chain.append(f"drawbox=x={x}:y={y+18}:w={block}:h=12:color=red@0.8:t=fill:enable='gte(t,{end-.25})*lt(mod(t,0.5),0.25)'")
        filters.append(last+",".join(chain)+"[hud]"); last="[hud]"
    filters.append(last+"format=yuv420p[out]")
    return cmd+["-filter_complex",";".join(filters),"-map","[out]","-t",str(seconds),"-r","24","-c:v","libx264","-crf","18","-an",str(output)]

def render_layers(root, layers, output, seconds, width=832, height=480):
    subprocess.run(build_layer_command(root,layers,output,seconds,width,height),check=True)
    return str(output)
