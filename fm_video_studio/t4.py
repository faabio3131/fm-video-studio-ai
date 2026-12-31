"""Bounded, local CUDA inference. No remote generation API."""
from contextlib import contextmanager
import math
import time

MODELS_T4 = {"wan2.1-t2v-1.3b": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
             "ltx-video": "Lightricks/LTX-Video"}
DEFAULT_T4 = "wan2.1-t2v-1.3b"
FPS_T4 = 16
BUDGET_GIB = 12.0

def frame_spec(seconds, model=DEFAULT_T4):
    if not 3 <= seconds <= 4:
        raise ValueError("Hero neural: 3–4 segundos por clipe")
    target = round(seconds * FPS_T4)
    # Both codecs need aligned temporal latents; trim decoded video, not latents.
    stride = 8 if model == "ltx-video" else 4
    return target, math.ceil((target-1)/stride)*stride+1

def configure_t4_pipeline(model=DEFAULT_T4, cache_dir=None):
    import torch
    if model not in MODELS_T4:
        raise ValueError("Modelo não homologado no perfil T4")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA obrigatório para hero IA")
    total = torch.cuda.get_device_properties(0).total_memory
    torch.cuda.set_per_process_memory_fraction(min(1., BUDGET_GIB*1024**3/total), 0)
    if model.startswith("wan"):
        from diffusers import WanPipeline as cls
    else:
        from diffusers import LTXPipeline as cls
    kwargs = {"torch_dtype": torch.float16, "revision": {"wan2.1-t2v-1.3b":"0fad780a534b6463e45facd96134c9f345acfa5b","ltx-video":"8984fa25007f376c1a299016d0957a37a2f797bb"}[model]}
    if cache_dir: kwargs["cache_dir"] = str(cache_dir)
    pipe = cls.from_pretrained(MODELS_T4[model], **kwargs)
    pipe.enable_sequential_cpu_offload()
    for method in ("enable_tiling", "enable_slicing"):
        fn = getattr(pipe.vae, method, None)
        if callable(fn): fn()
    return pipe

@contextmanager
def bounded_attention():
    """Prefer fused SDPA. If unavailable, split query rows only, against ALL keys.
    Scoped to a single-thread inference process; never silently use full N² math.
    """
    import torch
    import torch.nn.functional as F
    from torch.nn.attention import SDPBackend, sdpa_kernel
    original = F.scaled_dot_product_attention
    stats = {"efficient_calls": 0, "chunked_calls": 0}
    def bounded(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, *, scale=None, enable_gqa=False):
        q, k, v = query, key, value
        kw = dict(attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal,
                  scale=scale, enable_gqa=enable_gqa)
        if not q.is_cuda or q.shape[-2]*k.shape[-2] <= 2_000_000:
            return original(q,k,v,**kw)
        try:
            with sdpa_kernel(SDPBackend.EFFICIENT_ATTENTION):
                result = original(q,k,v,**kw)
            stats["efficient_calls"] += 1
            return result
        except RuntimeError as e:
            if not any(s in str(e).lower() for s in ("no available kernel", "no viable backend", "no suitable kernel")):
                raise
        if is_causal or dropout_p:
            raise RuntimeError("Atenção longa causal/dropout não suportada pelo fallback")
        stats["chunked_calls"] += 1
        chunks = []
        with sdpa_kernel(SDPBackend.MATH):
            for start in range(0, q.shape[-2], 128):
                mask = attn_mask
                if mask is not None and mask.ndim >= 2 and mask.shape[-2] != 1:
                    mask = mask[...,start:start+128,:]
                chunks.append(original(q[...,start:start+128,:],k,v,**{**kw,"attn_mask":mask}))
        return torch.cat(chunks, dim=-2)
    F.scaled_dot_product_attention = bounded
    try:
        yield stats
    finally:
        F.scaled_dot_product_attention = original

def render_t4(pipe, prompt, output, seconds=4., model=DEFAULT_T4, steps=20, seed=74317, formato="16:9"):
    import torch
    from diffusers.utils import export_to_video
    target, generated = frame_spec(seconds, model)
    if formato not in ("16:9", "9:16"):
        raise ValueError("formato inválido")
    w,h = (832,480) if formato=="16:9" else (480,832)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(0)
    start = time.monotonic()
    with torch.inference_mode(), bounded_attention() as attention:
        args=dict(prompt=prompt,width=w,height=h,num_frames=generated,
                  num_inference_steps=steps,generator=torch.Generator(device="cpu").manual_seed(seed),
                  guidance_scale=5.0)
        frames=pipe(**args).frames[0]
    torch.cuda.synchronize(0)
    seconds_gpu=time.monotonic()-start
    peak_alloc=torch.cuda.max_memory_allocated(0)/1024**3
    peak_reserved=torch.cuda.max_memory_reserved(0)/1024**3
    if max(peak_alloc,peak_reserved)>=13: raise RuntimeError("Pico de VRAM acima do gate")
    if len(frames)<target: raise RuntimeError("Vídeo incompleto")
    export_to_video(frames[:target],str(output),fps=FPS_T4)
    return {"model":model,"device":torch.cuda.get_device_name(0),"width":w,"height":h,
            "frames":target,"fps":FPS_T4,"seconds":round(seconds_gpu,2),
            "peak_allocated_gib":round(peak_alloc,3),"peak_reserved_gib":round(peak_reserved,3),
            "attention":attention,"seed":seed,"steps":steps}
