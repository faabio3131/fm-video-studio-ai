import json, os, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fm_video_studio.schema import validate_episode, total_duration
from fm_video_studio.storyboard import build_storyboard
from fm_video_studio.seo import build_seo
from fm_video_studio.drive_layout import create_layout, FOLDERS
from fm_video_studio.manifest import Manifest
from fm_video_studio.video_gen import SceneCheckpoint
from fm_video_studio.qc import check_episode
from fm_video_studio.subtitles import build_ass
from fm_video_studio.assembly import build_command
from fm_video_studio.config import Config

EP={"episodio_id":"teste-001","titulo":"15 dias sem açúcar","formato":"9:16","resolucao":"720p",
 "cenas":[{"cena_id":"cena-01","duracao_segundos":6,"prompt_visual":"mulher malhada com água",
   "fala":"Sua mudança começa hoje.","audio_ambiente":"pássaros","camera":"plano médio",
   "referencias_imagem":[],"estender_da_anterior":False}]}

class TestSchema(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate_episode(EP),[]); self.assertEqual(total_duration(EP),6)
    def test_invalid_duration(self):
        ep=json.loads(json.dumps(EP)); ep["cenas"][0]["duracao_segundos"]=60
        self.assertTrue(any("4-30" in e for e in validate_episode(ep)))
    def test_storyboard(self):
        sb=build_storyboard(EP); self.assertEqual(sb["duracao_total_s"],6)
class TestSeoQc(unittest.TestCase):
    def test_seo(self):
        s=build_seo(EP,"sem açúcar"); self.assertEqual(len(s["titulos"]),3)
        self.assertIn("shorts",s["versoes"])
    def test_anti_repeticao(self):
        cat={"titulos":[],"prompts":["mulher malhada com água"]}
        self.assertFalse(check_episode(EP,cat)["ok"])
class TestLayoutManifestCheckpoint(unittest.TestCase):
    def test_layout(self):
        with tempfile.TemporaryDirectory() as d:
            root=create_layout(d)
            self.assertEqual(sorted(p.name for p in root.iterdir()),sorted(FOLDERS))
            self.assertEqual(len(FOLDERS),19)
    def test_manifest_e_retomada(self):
        with tempfile.TemporaryDirectory() as d:
            m=Manifest(d,"teste-001"); m.log("inicio","processando"); m.add_consumo(10,1,0)
            m2=Manifest(d); self.assertEqual(m2.data["status"],"processando")
            self.assertEqual(m2.data["consumo"]["cenas"],1)
            ck=SceneCheckpoint(d); pathlib.Path(d,"cena-01.mp4").write_bytes(b"x"); ck.mark("cena-01",12.0)
            self.assertTrue(SceneCheckpoint(d).done("cena-01"))  # retomada não regera
            self.assertFalse(SceneCheckpoint(d).done("cena-02"))
class TestOfflinePieces(unittest.TestCase):
    def test_ass(self):
        with tempfile.TemporaryDirectory() as d:
            out=f"{d}/l.ass"; build_ass([{"start":0,"end":2,"text":"olá mundo",
              "words":[{"word":"olá ","start":0,"end":1},{"word":"mundo","start":1,"end":2}]}],out)
            self.assertIn("\\kf",pathlib.Path(out).read_text())
    def test_ffmpeg_cmd(self):
        cmd=build_command(["a.mp4"],"n.mp3","out.mp4",formato="9:16",export="1080p")
        self.assertIn("scale=1080:1920:flags=lanczos",cmd[cmd.index("-filter_complex")+1])
    def test_config_sem_segredo_hardcoded(self):
        src=pathlib.Path(__file__).resolve().parents[1].joinpath("fm_video_studio/config.py").read_text()
        self.assertNotIn("AIza",src); self.assertIn("GEMINI_API_KEY",src)
        os.environ.pop("GEMINI_API_KEY",None)
        with self.assertRaises(RuntimeError): Config(gemini_api_key=None).require_gemini()
    def test_notebook_valido(self):
        nb=json.loads((pathlib.Path(__file__).resolve().parents[1]/"notebooks/FM_VIDEO_STUDIO_AI_MUDANCA_DE_VIDA_HOJE.ipynb").read_text())
        self.assertEqual(nb["nbformat"],4); self.assertGreaterEqual(len(nb["cells"]),30)
if __name__=="__main__": unittest.main()
