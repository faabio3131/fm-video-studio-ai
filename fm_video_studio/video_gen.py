"""Vídeo — fórmula híbrida cinematográfica de custo zero (R$ 0).

Motor PADRÃO "kenburns": imagens cinematográficas (image_gen.py) viram clipes
MP4 com FFmpeg zoompan suave (zoom-in / zoom-out / pan alternados), fps=30,
720p nativo ou 1080p export, 16:9 e 9:16. Não depende de Wan/LTX nem de GPU
grande — provado necessário em 26/12/2026: Wan 2.2 TI2V-5B estourou a RAM
(12,67 GB) do Colab gratuito mesmo quantizado.

Wan 2.2 / LTX-Video ficam OPCIONAIS, só para o clipe curto de abertura
(cena 1) quando usar_clipe_ia_abertura=True (padrão False).
Checkpoint por cena: cena concluída nunca é regerada (retomada sem duplicar).
Imports pesados (torch/diffusers) são preguiçosos."""
import json, pathlib, subprocess, time

MODELS = {"wan2.2-ti2v-5b": "Wan-AI/Wan2.2-TI2V-5B-Diffusers",
          "ltx-video": "Lightricks/LTX-Video"}
MOTOR_PADRAO = "kenburns"
MOTORES = ("kenburns", "hibrido_abertura_ia")
SIZES = {("9:16", "1080p"): (1080, 1920), ("16:9", "1080p"): (1920, 1080),
         ("9:16", "720p"): (720, 1280), ("16:9", "720p"): (1280, 720)}
MOVIMENTOS = ("zoom_in", "zoom_out", "pan_direita", "pan_esquerda")
FPS = 30


class SceneCheckpoint:
    def __init__(self, workdir):
        self.dir = pathlib.Path(workdir); self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / "checkpoint.json"
        self.state = json.loads(self.file.read_text()) if self.file.exists() else {"cenas": {}}

    def done(self, cena_id):
        p = self.dir / f"{cena_id}.mp4"
        return self.state["cenas"].get(cena_id, {}).get("status") == "concluida" and p.exists()

    def mark(self, cena_id, seconds):
        self.state["cenas"][cena_id] = {"status": "concluida", "segundos_geracao": round(seconds, 2)}
        self.file.write_text(json.dumps(self.state, ensure_ascii=False, indent=2))


def movimento_da_cena(indice):
    """Alterna zoom-in/zoom-out/pan entre cenas (ritmo cinematográfico)."""
    return MOVIMENTOS[indice % len(MOVIMENTOS)]


def _zoompan(movimento, frames, w, h):
    n = max(frames - 1, 1)
    if movimento == "zoom_in":
        z = f"min(1+0.12*on/{n},1.12)"; x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif movimento == "zoom_out":
        z = f"max(1.12-0.12*on/{n},1.0)"; x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif movimento == "pan_direita":
        z = "1.10"; x = f"(iw-iw/zoom)*on/{n}"; y = "ih/2-(ih/zoom/2)"
    elif movimento == "pan_esquerda":
        z = "1.10"; x = f"(iw-iw/zoom)*(1-on/{n})"; y = "ih/2-(ih/zoom/2)"
    else:
        raise ValueError(f"movimento desconhecido: {movimento}")
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={FPS}"


def build_kenburns_command(image, out, duracao_segundos, formato="9:16",
                           resolucao="720p", movimento="zoom_in"):
    """Comando FFmpeg puro/testável: imagem -> clipe MP4 kenburns, fps=30.
    Escala 2x antes do zoompan p/ evitar jitter; crop no aspecto alvo."""
    w, h = SIZES[(formato, resolucao)]
    frames = max(1, round(float(duracao_segundos) * FPS))
    filtro = (f"scale={2*w}:{2*h}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={2*w}:{2*h},setsar=1,{_zoompan(movimento, frames, w, h)},format=yuv420p")
    return ["ffmpeg", "-y", "-loop", "1", "-i", str(image),
            "-vf", filtro, "-t", str(float(duracao_segundos)),
            "-r", str(FPS), "-c:v", "libx264", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(out)]


def generate_kenburns_clip(image, out, duracao_segundos, formato="9:16",
                           resolucao="720p", movimento="zoom_in"):
    subprocess.run(build_kenburns_command(image, out, duracao_segundos,
                                          formato, resolucao, movimento), check=True)
    return str(out)


def _pipeline(model, cfg):
    import torch
    if model.startswith("wan"):
        from diffusers import WanPipeline
        pipe = WanPipeline.from_pretrained(MODELS[model], torch_dtype=torch.bfloat16)
    else:
        from diffusers import LTXPipeline
        pipe = LTXPipeline.from_pretrained(MODELS[model], torch_dtype=torch.bfloat16)
    if cfg and cfg.cpu_offload: pipe.enable_model_cpu_offload()
    else: pipe = pipe.to("cuda")
    return pipe


def _cena_ia(cena, out, cfg, model, pipe):
    """Clipe IA (Wan/LTX) — só abertura opcional. Retorna (pipe, segundos)."""
    if pipe is None: pipe = _pipeline(model, cfg)
    t0 = time.time()
    frames = pipe(prompt=cena["prompt_visual"],
                  num_frames=int(cena["duracao_segundos"] * 16)).frames[0]
    from diffusers.utils import export_to_video
    export_to_video(frames, str(out), fps=16)
    return pipe, time.time() - t0


def generate_scenes(ep, workdir, cfg=None, model=None, motor=MOTOR_PADRAO,
                    usar_clipe_ia_abertura=False, resolucao="720p",
                    image_generator=None):
    """Gera só cenas pendentes; retorna arquivos na ordem do roteiro.
    motor="kenburns" (padrão, R$ 0): imagem por cena + zoompan.
    motor="hibrido_abertura_ia": cena 1 pode vir de Wan/LTX se
    usar_clipe_ia_abertura=True. image_generator injetável p/ testes."""
    from .config import Config
    cfg = cfg or Config()
    if motor not in MOTORES:
        raise ValueError(f"motor desconhecido: {motor} (use {MOTORES})")
    formato = ep.get("formato", "9:16")
    ck = SceneCheckpoint(workdir); pipe = None; outputs = []
    for i, cena in enumerate(ep["cenas"]):
        out = pathlib.Path(workdir) / f"{cena['cena_id']}.mp4"; outputs.append(str(out))
        if ck.done(cena["cena_id"]): continue
        if i == 0 and usar_clipe_ia_abertura and motor == "hibrido_abertura_ia":
            pipe, segundos = _cena_ia(cena, out, cfg, model or cfg.video_model, pipe)
        else:
            t0 = time.time()
            img = pathlib.Path(workdir) / f"{cena['cena_id']}.png"
            if not img.exists():
                if image_generator is not None:
                    image_generator(cena["prompt_visual"], str(img))
                else:
                    from .image_gen import generate_image
                    generate_image(cena["prompt_visual"], str(img),
                                   model=cfg.image_model, cfg=cfg)
            generate_kenburns_clip(img, out, cena["duracao_segundos"], formato,
                                   resolucao, movimento_da_cena(i))
            segundos = time.time() - t0
        ck.mark(cena["cena_id"], segundos)
    return outputs
