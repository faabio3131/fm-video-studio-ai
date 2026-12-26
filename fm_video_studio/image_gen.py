"""Imagens de referência/personagens/thumbnail: FLUX ou SDXL via diffusers.
Import preguiçoso — só carrega em ambiente com GPU (Colab). Verificar licença
da variante antes de uso comercial (ver LICENSES.md)."""
MODELS={"sdxl":"stabilityai/stable-diffusion-xl-base-1.0","flux":"black-forest-labs/FLUX.1-schnell"}
def generate_image(prompt, out_path, model="sdxl", cfg=None, seed=None):
    import torch  # preguiçoso
    from diffusers import AutoPipelineForText2Image
    pipe=AutoPipelineForText2Image.from_pretrained(MODELS[model], torch_dtype=torch.float16)
    if cfg and cfg.cpu_offload: pipe.enable_model_cpu_offload()
    else: pipe=pipe.to("cuda")
    gen=torch.Generator("cuda").manual_seed(seed) if seed is not None else None
    img=pipe(prompt, generator=gen).images[0]; img.save(out_path); return out_path
