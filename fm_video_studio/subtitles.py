"""Whisper + ASS karaoke; opening captions optional by channel."""
import math
from pathlib import Path
def transcribe(audio_path,model="base"):
    import whisper
    return whisper.load_model(model).transcribe(audio_path,language="pt",word_timestamps=True)
def _ts(s):
    cs=max(0,round(s*100)); h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); sec,frac=divmod(cs,100)
    return f"{h}:{m:02d}:{sec:02d}.{frac:02d}"
def build_ass(segments, out_path, vertical=True, legenda_inicio_segundos=None, canal=None):
    gate=32.0 if legenda_inicio_segundos is None and canal=="ketverso" else (legenda_inicio_segundos if legenda_inicio_segundos is not None else 0.)
    if not isinstance(gate,(int,float)) or not math.isfinite(gate) or gate<0:
        raise ValueError("legenda_inicio_segundos inválido")
    size=64 if vertical else 48
    lines=["[Script Info]","ScriptType: v4.00+","","[V4+ Styles]",
      f"Style: Default,Arial,{size},&HFFFFFF,&H00FFFF,&H000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,0,2,40,40,60,1",
      "","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for seg in segments:
        if seg["end"]<=gate: continue
        words=seg.get("words")
        if not words:
            # A crossing segment without word-level timing cannot be accurately split.
            if seg["start"]<gate: continue
            words=[{"word":seg["text"],"start":seg["start"],"end":seg["end"]}]
        words=[w for w in words if w["start"]>=gate and w["end"]>w["start"]]
        if not words: continue
        start=max(gate,seg["start"],words[0]["start"])
        kara="".join(r"{\kf%d}%s"%(max(1,int((w["end"]-w["start"])*100)),w["word"]) for w in words)
        lines.append(f"Dialogue: 0,{_ts(start)},{_ts(seg['end'])},Default,,0,0,0,,{kara}")
    Path(out_path).write_text("\n".join(lines)+"\n",encoding="utf-8"); return out_path
