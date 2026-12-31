import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parents[1]/"projects/ketverso_ep01/produce.py"
spec=importlib.util.spec_from_file_location("ketverso_ep01",P)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class TestEpisode(unittest.TestCase):
    def test_chapter_schedule(self):
        for cap,start,frames in [(1,0,90),(5,240,300),(14,780,300),(18,300,300)]:
            c={"capitulo":cap,"asset_hero_video":"test.mp4"}
            self.assertEqual(m.hero_schedule(c,1200),[(start,frames)])
        self.assertEqual(m.hero_schedule({"capitulo":2},1200),[])
    def test_gaps_fail_closed(self):
        ep=m.load(m.ROOT)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);inv=m.inventory(root,ep)
            self.assertFalse(inv["ready"]);self.assertEqual(len(inv["missing"]),14)
            with self.assertRaises(RuntimeError):m.render(root,ep)
    def test_caption_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/"audio").mkdir();(root/"output").mkdir()
            (root/"audio/02_words.json").write_text(json.dumps([{"offset":0,"duration":4_000_000,"text":"early"},{"offset":10_000_000,"duration":5_000_000,"text":"late"}]))
            ep={"capitulos":[{"capitulo":2,"legenda_ativa":True}]}
            report=m.captions(root,ep,[{"start":31.5,"end":35}])
            self.assertGreaterEqual(report["first_caption_s"],32.)
            self.assertNotIn("early",(root/"output/legendas.ass").read_text())
            self.assertIn("late",(root/"output/legendas.ass").read_text())
    def test_asset_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):m.asset(Path(d),"cenas","../../outside.jpg")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"ffmpeg not installed")
    def test_layered_real(self):
        try:from PIL import Image
        except ImportError:self.skipTest("Pillow required")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"cenas").mkdir();(root/"poses/webp").mkdir(parents=True)
            Image.new("RGB",(640,360),"navy").save(root/"cenas/bg.jpg")
            im=Image.new("RGBA",(220,320),(0,0,0,0));im.paste((255,155,50,255),(30,40,180,290));im.save(root/"poses/webp/pose.webp",lossless=True)
            c={"asset_fundo":"bg.jpg","ket_sprite":"webp/pose.webp","modo_visual":"hud_ondas_cerebrais","capitulo":4,"eeg_hz":16}
            out=root/"test.mp4"
            m.render_layered(root,c,out,30)
            s=m.probe(out)["streams"][0]
            self.assertEqual((s["width"],s["height"],s["avg_frame_rate"],s["nb_frames"]),(1920,1080,"30/1","30"))
if __name__=="__main__":unittest.main()
