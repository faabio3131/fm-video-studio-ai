"""Catálogo anti-duplicação: temas, títulos, personagens e prompts já usados.
Consultar ANTES de roteiro novo; registrar após aprovação (regra anti-repetição)."""
import json,pathlib
class Catalog:
    def __init__(self,path):
        self.path=pathlib.Path(path)
        self.data=json.loads(self.path.read_text()) if self.path.exists() else {"temas":[],"titulos":[],"prompts":[],"personagens":[]}
    def save(self): self.path.parent.mkdir(parents=True,exist_ok=True); self.path.write_text(json.dumps(self.data,ensure_ascii=False,indent=2))
    def register(self,ep,tema=None,personagens=None):
        if tema: self.data["temas"].append(tema)
        self.data["titulos"].append(ep["titulo"])
        self.data["prompts"] += [c["prompt_visual"] for c in ep["cenas"]]
        self.data["personagens"] += personagens or []
        self.save()
