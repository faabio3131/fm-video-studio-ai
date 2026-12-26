"""Contrato cenas.json — mesmo schema de pipeline/schemas/cenas.schema.json
do repo canal-mudanca-de-vida-hoje. Validação offline sem dependências."""
FORMATS={"16:9","9:16"}; RESOLUTIONS={"720p"}
SCENE_REQUIRED=["cena_id","duracao_segundos","prompt_visual","fala","audio_ambiente","camera","estender_da_anterior"]
EP_REQUIRED=["episodio_id","titulo","formato","resolucao","cenas"]
def validate_episode(ep):
    errors=[]
    if not isinstance(ep,dict): return ["episódio não é objeto"]
    for k in EP_REQUIRED:
        if k not in ep: errors.append(f"campo obrigatório ausente: {k}")
    if ep.get("formato") not in FORMATS: errors.append("formato deve ser 16:9 ou 9:16")
    if ep.get("resolucao") not in RESOLUTIONS: errors.append("resolucao deve ser 720p")
    cenas=ep.get("cenas")
    if not isinstance(cenas,list) or not cenas: errors.append("cenas: array não vazio obrigatório")
    else:
        seen=set()
        for i,c in enumerate(cenas):
            for k in SCENE_REQUIRED:
                if k not in c: errors.append(f"cena {i}: ausente {k}")
            d=c.get("duracao_segundos")
            if not isinstance(d,(int,float)) or not (4<=d<=30): errors.append(f"cena {i}: duracao_segundos fora de 4-30")
            if c.get("cena_id") in seen: errors.append(f"cena_id duplicado: {c.get('cena_id')}")
            seen.add(c.get("cena_id"))
            if "referencias_imagem" in c and not isinstance(c["referencias_imagem"],list):
                errors.append(f"cena {i}: referencias_imagem deve ser array")
            if not isinstance(c.get("estender_da_anterior"),bool):
                errors.append(f"cena {i}: estender_da_anterior deve ser boolean")
    return errors
def total_duration(ep): return sum(c["duracao_segundos"] for c in ep.get("cenas",[]))
