"""Contrato cenas.json — mesmo schema de pipeline/schemas/cenas.schema.json
do repo canal-mudanca-de-vida-hoje. Validação offline sem dependências."""
import math, re
FORMATS={"16:9","9:16"}; RESOLUTIONS={"720p","480p"}
def episode_defaults(ep):
    if ep.get("canal") != "ketverso": return ep
    from .config import Config
    cfg=Config(canal="ketverso")
    return {**{"formato":cfg.formato,"resolucao":cfg.resolucao_nativa,
               "resolucao_nativa":cfg.resolucao_nativa,"character_lock":True,
               "legenda_inicio_segundos":cfg.legenda_inicio_segundos},**ep}
def _number(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

SCENE_REQUIRED=["cena_id","duracao_segundos","prompt_visual","fala","audio_ambiente","camera","estender_da_anterior"]
EP_REQUIRED=["episodio_id","titulo","formato","resolucao","cenas"]
def validate_episode(ep):
    errors=[]
    if not isinstance(ep,dict): return ["episódio não é objeto"]
    ep=episode_defaults(ep)
    ket=ep.get("canal")=="ketverso"
    if ket:
        if ep.get("resolucao_nativa") != "480p" or ep.get("resolucao") != "480p": errors.append("ketverso: geração nativa 480p obrigatória")
        if ep.get("character_lock") is not True: errors.append("ketverso: character_lock obrigatório")
        v=ep.get("legenda_inicio_segundos")
        if not _number(v) or v<0: errors.append("legenda_inicio_segundos inválido")
    for k in EP_REQUIRED:
        if k not in ep: errors.append(f"campo obrigatório ausente: {k}")
    if ep.get("formato") not in FORMATS: errors.append("formato deve ser 16:9 ou 9:16")
    if ep.get("resolucao") not in (RESOLUTIONS if ket else {"720p"}): errors.append("resolucao inválida")
    cenas=ep.get("cenas")
    if not isinstance(cenas,list) or not cenas: errors.append("cenas: array não vazio obrigatório")
    else:
        seen=set(); t=0.; heroes=0
        for i,c in enumerate(cenas):
            if not isinstance(c,dict): errors.append(f"cena {i}: objeto obrigatório"); continue
            for k in SCENE_REQUIRED:
                if k not in c: errors.append(f"cena {i}: ausente {k}")
            d=c.get("duracao_segundos")
            if ket:
                hero=c.get("hero_ia",False)
                if not isinstance(hero,bool): errors.append(f"cena {i}: hero_ia deve ser boolean")
                if hero is True:
                    heroes+=1
                    if not _number(d) or not 3<=d<=4: errors.append(f"cena {i}: hero IA fora de 3-4 segundos")
                    if t>=24 and c.get("climax") is not True: errors.append(f"cena {i}: hero fora da abertura/clímax")
                elif not _number(d) or not (2 if t<32 else 3)<=d<=5: errors.append(f"cena {i}: corte 2–5s na abertura, 3–5s no miolo")
                if not re.fullmatch(r"[A-Za-z0-9_-]+",str(c.get("cena_id",""))): errors.append(f"cena {i}: cena_id inválido")
            elif not _number(d) or not 4<=d<=30: errors.append(f"cena {i}: duracao_segundos fora de 4-30")
            if _number(d): t+=d
            if c.get("cena_id") in seen: errors.append(f"cena_id duplicado: {c.get('cena_id')}")
            seen.add(c.get("cena_id"))
            if "referencias_imagem" in c and not isinstance(c["referencias_imagem"],list):
                errors.append(f"cena {i}: referencias_imagem deve ser array")
            if not isinstance(c.get("estender_da_anterior"),bool):
                errors.append(f"cena {i}: estender_da_anterior deve ser boolean")
        if ket and (heroes>6 or (t>=32 and heroes<4)): errors.append("ketverso: 4–6 hero IA por episódio (piloto curto: até 6)")
    return errors
def total_duration(ep): return sum(c["duracao_segundos"] for c in ep.get("cenas",[]))
