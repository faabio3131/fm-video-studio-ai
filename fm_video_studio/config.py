"""Configuração. Segredos SOMENTE via variáveis de ambiente ou Colab Secrets.
Nunca hardcode chaves neste repositório, em notebooks, logs ou documentos."""
import os
from dataclasses import dataclass, field

def _secret(name):
    # Colab Secrets (userdata) quando disponível; senão variável de ambiente.
    try:
        from google.colab import userdata  # type: ignore
        v = userdata.get(name)
        if v: return v
    except Exception:
        pass
    return os.environ.get(name)

@dataclass
class Config:
    gemini_api_key: str | None = field(default_factory=lambda: _secret("GEMINI_API_KEY"), repr=False)
    hf_token: str | None = field(default_factory=lambda: _secret("HF_TOKEN"), repr=False)
    gemini_model: str = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")  # camada gratuita; verificar cota
    video_model: str = os.environ.get("VIDEO_MODEL", "wan2.2-ti2v-5b")  # ou "ltx-video"
    image_model: str = os.environ.get("IMAGE_MODEL", "sdxl")  # ou "flux"
    quantize: bool = os.environ.get("QUANTIZE", "1") == "1"
    cpu_offload: bool = os.environ.get("CPU_OFFLOAD", "1") == "1"
    native_resolution: str = "720p"      # resolução NATIVA de geração
    export_resolution: str = "1080p"     # resolução final via UPSCALE (não confundir)
    def require_gemini(self):
        if not self.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY ausente: defina no Colab Secrets ou env. Nunca cole a chave no notebook.")
        return self.gemini_api_key
