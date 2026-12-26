"""Vídeo: Wan 2.2 TI2V-5B prioritário; LTX-Video alternativo (menor consumo).
Text-to-video e image-to-video, quantização/offload configuráveis,
checkpoint por cena: cena concluída nunca é regerada (retomada sem duplicar).
Import preguiçoso; GPU gratuita do Colab NÃO é presumida suficiente — testar
e registrar (ver CHECKPOINT.md / gates)."""
import json, pathlib, time
MODELS={"wan2.2-ti2v-5b":"Wan-AI/Wan2.2-TI2V-5B-Diffusers","ltx-video":"Lightricks/LTX-Video"}
class SceneCheckpoint:
    def __init__(self, workdir):
        self.dir=pathlib.Path(workdir); self.dir.mkdir(parents=True,exist_ok=True)
        self.file=self.dir/"checkpoint.json"
        self.state=json.loads(self.file.read_text()) if self.file.exists() else {"cenas":{}}
    def done(self,cena_id):
        p=self.dir/f"{cena_id}.mp4"
        return self.state["cenas"].get(cena_id,{}).get("status")=="concluida" and p.exists()
    def mark(self,cena_id,seconds):
        self.state["cenas"][cena_id]={"status":"concluida","segundos_geracao":round(seconds,2)}
        self.file.write_text(json.dumps(self.state,ensure_ascii=False,indent=2))
def _pipeline(model,cfg):
    import torch
    if model.startswith("wan"):
        from diffusers import WanPipeline
        pipe=WanPipeline.from_pretrained(MODELS[model], torch_dtype=torch.bfloat16)
    else:
        from diffusers import LTXPipeline
        pipe=LTXPipeline.from_pretrained(MODELS[model], torch_dtype=torch.bfloat16)
    if cfg and cfg.cpu_offload: pipe.enable_model_cpu_offload()
    else: pipe=pipe.to("cuda")
    return pipe
def generate_scenes(ep, workdir, cfg=None, model=None):
    """Gera só cenas pendentes; retorna lista de arquivos na ordem do roteiro."""
    from .config import Config
    cfg=cfg or Config(); model=model or cfg.video_model
    ck=SceneCheckpoint(workdir); pipe=None; outputs=[]
    for cena in ep["cenas"]:
        out=pathlib.Path(workdir)/f"{cena['cena_id']}.mp4"; outputs.append(str(out))
        if ck.done(cena["cena_id"]): continue  # retomada: não duplica trabalho
        if pipe is None: pipe=_pipeline(model,cfg)
        t0=time.time()
        frames=pipe(prompt=cena["prompt_visual"],
                    num_frames=int(cena["duracao_segundos"]*16)).frames[0]
        from diffusers.utils import export_to_video
        export_to_video(frames,str(out),fps=16)
        ck.mark(cena["cena_id"], time.time()-t0)
    return outputs
