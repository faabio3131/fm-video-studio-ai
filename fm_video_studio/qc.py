"""Controle de qualidade: schema, duração, arquivos, anti-repetição."""
from .schema import validate_episode,total_duration
import pathlib
def check_episode(ep,catalogo=None):
    issues=list(validate_episode(ep))
    catalogo=catalogo or {}
    if ep.get("titulo") in catalogo.get("titulos",[]): issues.append("título já usado (anti-duplicação)")
    for c in ep.get("cenas",[]):
        if c.get("prompt_visual") in catalogo.get("prompts",[]):
            issues.append(f"{c['cena_id']}: imagem/personagem repetido de vídeo anterior")
    return {"ok":not issues,"problemas":issues,"duracao_total_s":total_duration(ep)}
def check_files(paths):
    return {p:pathlib.Path(p).exists() for p in paths}
