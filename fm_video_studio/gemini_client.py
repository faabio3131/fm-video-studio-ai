"""Gemini: temas, roteiro, storyboard, cenas.json, SEO, revisão editorial.
Import preguiçoso; sem chave, falha explícita (nunca inventa resultado)."""
import json
from .config import Config
from .schema import validate_episode

EDITORIAL_RULES = (
 "Canal Mudança de Vida Hoje: prosperidade/educação financeira, empreendedorismo, disciplina, "
 "desenvolvimento pessoal, sabedoria bíblica aplicada (referências corretas). Gancho forte nos "
 "primeiros 3 segundos, cena por frase narrada, imagem coerente com a narração. "
 "ANTI-REPETIÇÃO OBRIGATÓRIA: personagens, cenários, figurinos e imagens DIFERENTES dos vídeos "
 "anteriores (consultar catálogo anti-duplicação); nunca reutilizar a mesma imagem/personagem em "
 "dois vídeos. Sem promessa de enriquecimento garantido, sem inventar dados financeiros/médicos."
)
def _client(cfg):
    cfg.require_gemini()
    from google import genai  # import preguiçoso (google-genai)
    return genai.Client(api_key=cfg.gemini_api_key)
def generate_episode(tema, formato="9:16", duracao_alvo=30, cfg=None, catalogo=None):
    cfg=cfg or Config(); client=_client(cfg)
    prompt=(f"{EDITORIAL_RULES}\nTema: {tema}\nFormato: {formato}. Duração alvo: {duracao_alvo}s. "
      f"Temas/personagens já usados (NÃO repetir): {catalogo or []}\n"
      "Responda SOMENTE JSON válido no contrato: {episodio_id,titulo,formato,resolucao:'720p',"
      "cenas:[{cena_id,duracao_segundos(4-30),prompt_visual,fala,audio_ambiente,camera,"
      "referencias_imagem:[],estender_da_anterior:bool}]}")
    resp=client.models.generate_content(model=cfg.gemini_model, contents=prompt)
    ep=json.loads(resp.text.strip().strip("`").removeprefix("json").strip())
    errors=validate_episode(ep)
    if errors: raise ValueError(f"cenas.json inválido do Gemini: {errors}")
    return ep
