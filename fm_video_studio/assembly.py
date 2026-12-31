"""Montagem FFmpeg cinematográfica custo zero: transições suaves xfade
(fade/dissolve), preset de color grading leve (eq + vignette discreta),
mixagem narração+trilha com ducking (sidechain), loudnorm=-14 LUFS,
legenda queimada, 9:16/16:9. Nativo 720p ≠ export 1080p (upscale lanczos)."""
import subprocess, math
SIZES = {("9:16", "1080p"): (1080, 1920), ("16:9", "1080p"): (1920, 1080),
         ("9:16", "720p"): (720, 1280), ("16:9", "720p"): (1280, 720)}
TRANSICOES = ("fade", "dissolve")
# Grading leve: contraste/saturação discretos + vinheta suave (não amador).
PRESET_CINEMATOGRAFICO = "eq=contrast=1.06:saturation=1.12:brightness=0.01,vignette=PI/5"


def _cadeia_video(n, duracoes, transicao, dur_transicao):
    """xfade encadeado se durações conhecidas; senão concat simples.
    Offset acumulado desconta a sobreposição de cada transição."""
    if n == 1 or not duracoes or len(duracoes) != n or transicao is None:
        return ["".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vcat]"]
    if transicao not in TRANSICOES:
        raise ValueError(f"transição desconhecida: {transicao} (use {TRANSICOES} ou None)")
    parts, atual, acumulado = [], "[v0]", float(duracoes[0])
    for i in range(1, n):
        offset = max(acumulado - dur_transicao, 0.0)
        rotulo = "[vcat]" if i == n - 1 else f"[vx{i}]"
        parts.append(f"{atual}[v{i}]xfade=transition={transicao}"
                     f":duration={dur_transicao}:offset={offset:.3f}{rotulo}")
        atual = rotulo
        acumulado += float(duracoes[i]) - dur_transicao
    return parts


def build_command(clips, narration, out, formato="9:16", export="1080p",
                  trilha=None, legenda=None, duracoes=None,
                  transicao="fade", duracao_transicao=0.5,
                  preset_cinematografico=True, sfx_events=None, canal=None):
    if canal=="ketverso":
        transicao=None  # cortes mantêm timestamps de SFX e fala
        preset_cinematografico=False  # preservar paleta cel-shading
    w, h = SIZES[(formato, export)]; cmd = ["ffmpeg", "-y"]
    for c in clips: cmd += ["-i", c]
    cmd += ["-i", narration]
    if trilha: cmd += ["-i", trilha]
    n = len(clips)
    sfx_events=list(sfx_events or [])
    for event in sfx_events:
        start=event.get("inicio_segundos"); volume=event.get("volume")
        if not isinstance(start,(int,float)) or not math.isfinite(start) or start<0:
            raise ValueError("timestamp SFX inválido")
        if not isinstance(volume,(int,float)) or not math.isfinite(volume) or not 0<=volume<=2:
            raise ValueError("volume SFX inválido (0–2)")
        if not isinstance(event.get("arquivo"),str) or not event["arquivo"]:
            raise ValueError("arquivo SFX obrigatório")
        cmd += ["-i",event["arquivo"]]
    grade = f",{PRESET_CINEMATOGRAFICO}" if preset_cinematografico else ""
    parts = [f"[{i}:v]scale={w}:{h}:flags=lanczos,setsar=1,fps=30{grade},format=yuv420p[v{i}]"
             for i in range(n)]
    parts += _cadeia_video(n, duracoes, transicao, duracao_transicao)
    vlabel = "[vcat]"
    if legenda:
        parts.append(f"[vcat]ass={legenda}[vout]"); vlabel = "[vout]"
    if trilha:
        parts.append(f"[{n}:a]asplit=2[narr][side]")
        parts.append(f"[{n+1}:a]volume=0.35[bg]")
        parts.append("[bg][side]sidechaincompress=threshold=0.02:ratio=8"
                     ":attack=20:release=300[bgduck]")
        parts.append("[narr][bgduck]amix=inputs=2:weights=1 0.6:duration=first[baseaudio]")
        base="[baseaudio]"
    else:
        base=f"[{n}:a]"
    if sfx_events:
        labels=[]
        for i,event in enumerate(sfx_events):
            index=n+1+int(bool(trilha))+i
            delay=round(event["inicio_segundos"]*1000)
            label=f"[sfx{i}]"; labels.append(label)
            parts.append(f"[{index}:a]volume={event['volume']},adelay={delay}:all=1{label}")
        parts.append(base+"".join(labels)+f"amix=inputs={len(labels)+1}:duration=first:normalize=0[mixed]")
        base="[mixed]"
    parts.append(base+"loudnorm=I=-14:TP=-1.5,aresample=48000[aout]")
    cmd += ["-filter_complex", ";".join(parts), "-map", vlabel, "-map", "[aout]",
            "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
            "-shortest", out]
    return cmd


def assemble(clips, narration, out, **kw):
    subprocess.run(build_command(clips, narration, out, **kw), check=True); return out
