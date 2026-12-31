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
def generate_episode(tema, formato=None, duracao_alvo=30, cfg=None, catalogo=None):
    cfg=cfg or Config(); client=_client(cfg)
    formato=formato or cfg.formato
    rules=EDITORIAL_RULES
    contract="{episodio_id,titulo,formato,resolucao:'720p',cenas:[{cena_id,duracao_segundos(4-30),prompt_visual,fala,audio_ambiente,camera,referencias_imagem:[],estender_da_anterior:bool}]}"
    if cfg.canal=="ketverso":
        from .config import KET_CHARACTER
        rules=("História original de hipótese, gancho visual nos primeiros 2s. "+KET_CHARACTER+
               " Não repetir roteiros, títulos, imagens ou cenários; reutilizar identidade de Ket. "
               "Cortes a cada 2–5s na abertura e 3–5s no miolo. Quatro a seis hero_ia de 3–4s só na abertura até 24s e clímax. Sem legenda nos primeiros 32s.")
        contract="{episodio_id,titulo,canal:'ketverso',formato,resolucao:'480p',character_lock:true,legenda_inicio_segundos:32,cenas:[{cena_id,duracao_segundos,prompt_visual,fala,audio_ambiente,camera,hero_ia:bool,climax:bool,referencias_imagem:[],estender_da_anterior:bool}]}"
    prompt=(f"{rules}\nTema: {tema}\nFormato: {formato}. Duração alvo: {duracao_alvo}s. "
            f"Catálogo para evitar repetição (exceto identidade fixa de Ket): {catalogo or []}\n"
            f"Responda SOMENTE JSON válido no contrato: {contract}")
    resp=client.models.generate_content(model=cfg.gemini_model, contents=prompt)
    ep=json.loads(resp.text.strip().strip("`").removeprefix("json").strip())
    if cfg.canal=="ketverso":
        from .schema import episode_defaults
        ep=episode_defaults({**ep,"canal":cfg.canal})
    errors=validate_episode(ep)
    if errors: raise ValueError(f"cenas.json inválido do Gemini: {errors}")
    return ep
