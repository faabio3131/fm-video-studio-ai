"""Legendas: Whisper (transcrição/alinhamento) + legenda dinâmica (karaokê ASS).
Import preguiçoso do whisper; geração ASS é pura e testável offline."""
def transcribe(audio_path,model="base"):
    import whisper  # preguiçoso
    return whisper.load_model(model).transcribe(audio_path,language="pt",word_timestamps=True)
def _ts(s):
    h=int(s//3600); m=int(s%3600//60); sec=s%60
    return f"{h}:{m:02d}:{sec:05.2f}"
def build_ass(segments, out_path, vertical=True):
    size=64 if vertical else 48
    lines=["[Script Info]","ScriptType: v4.00+","","[V4+ Styles]",
      f"Style: Default,Arial,{size},&HFFFFFF,&H00FFFF,&H000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,0,2,40,40,60,1",
      "","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for seg in segments:
        words=seg.get("words") or [{"word":seg["text"],"start":seg["start"],"end":seg["end"]}]
        kara="".join("{\kf%d}%s"%(max(1,int((w["end"]-w["start"])*100)),w["word"]) for w in words)
        lines.append(f"Dialogue: 0,{_ts(seg['start'])},{_ts(seg['end'])},Default,,0,0,0,,{kara}")
    open(out_path,"w",encoding="utf-8").write("\n".join(lines)+"\n"); return out_path
