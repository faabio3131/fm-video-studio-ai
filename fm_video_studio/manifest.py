"""Manifesto por produção: id único, versão, status, histórico, consumo/desempenho."""
import json,pathlib,time,uuid
class Manifest:
    def __init__(self,workdir,episodio_id=None):
        self.dir=pathlib.Path(workdir); self.dir.mkdir(parents=True,exist_ok=True)
        self.file=self.dir/"manifest.json"
        if self.file.exists(): self.data=json.loads(self.file.read_text())
        else:
            self.data={"producao_id":str(uuid.uuid4()),"episodio_id":episodio_id,"versao":"1.0.0",
              "status":"pendente","historico":[],"consumo":{"segundos_gpu":0,"cenas":0,"falhas":0}}
            self.save()
    def save(self): self.file.write_text(json.dumps(self.data,ensure_ascii=False,indent=2))
    def log(self,evento,status=None):
        self.data["historico"].append({"ts":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"evento":evento})
        if status: self.data["status"]=status
        self.save()
    def add_consumo(self,segundos_gpu=0,cenas=0,falhas=0):
        c=self.data["consumo"]; c["segundos_gpu"]+=segundos_gpu; c["cenas"]+=cenas; c["falhas"]+=falhas; self.save()
