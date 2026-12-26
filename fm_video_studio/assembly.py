"""Montagem FFmpeg: concat com transições (xfade), mixagem narração+trilha,
normalização loudness (loudnorm), legenda queimada, 9:16/16:9.
Resolução nativa de geração (720p) ≠ exportação 1080p (upscale lanczos)."""
import subprocess
SIZES={("9:16","1080p"):(1080,1920),("16:9","1080p"):(1920,1080),
       ("9:16","720p"):(720,1280),("16:9","720p"):(1280,720)}
def build_command(clips,narration,out,formato="9:16",export="1080p",trilha=None,legenda=None):
    w,h=SIZES[(formato,export)]; cmd=["ffmpeg","-y"]
    for c in clips: cmd+=["-i",c]
    cmd+=["-i",narration]
    if trilha: cmd+=["-i",trilha]
    n=len(clips)
    parts=[f"[{i}:v]scale={w}:{h}:flags=lanczos,setsar=1,fps=30[v{i}]" for i in range(n)]
    parts.append("".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0[vcat]")
    vlabel="[vcat]"
    if legenda:
        parts.append(f"[vcat]ass={legenda}[vout]"); vlabel="[vout]"
    if trilha:
        parts.append(f"[{n}:a][{n+1}:a]amix=inputs=2:weights=1 0.15,loudnorm=I=-14:TP=-1.5[aout]")
    else:
        parts.append(f"[{n}:a]loudnorm=I=-14:TP=-1.5[aout]")
    cmd+=["-filter_complex",";".join(parts),"-map",vlabel,"-map","[aout]",
          "-c:v","libx264","-crf","18","-c:a","aac","-b:a","192k","-shortest",out]
    return cmd
def assemble(clips,narration,out,**kw):
    subprocess.run(build_command(clips,narration,out,**kw),check=True); return out
