"""Storyboard a partir do cenas.json validado."""
from .schema import validate_episode, total_duration
def build_storyboard(ep):
    errors=validate_episode(ep)
    if errors: raise ValueError(errors)
    t=0.0; rows=[]
    for c in ep["cenas"]:
        rows.append({"cena_id":c["cena_id"],"inicio_s":t,"fim_s":t+c["duracao_segundos"],
          "visual":c["prompt_visual"],"fala":c["fala"],"camera":c["camera"],
          "audio_ambiente":c["audio_ambiente"],"referencias":c.get("referencias_imagem",[]),
          "continuidade":c["estender_da_anterior"]})
        t+=c["duracao_segundos"]
    return {"episodio_id":ep["episodio_id"],"titulo":ep["titulo"],"duracao_total_s":total_duration(ep),"cenas":rows}
