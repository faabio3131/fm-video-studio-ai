import json, os, pathlib, sys, tempfile, unittest
from unittest.mock import Mock, patch
import types, shutil, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fm_video_studio.schema import validate_episode, total_duration
from fm_video_studio.storyboard import build_storyboard
from fm_video_studio.seo import build_seo
from fm_video_studio.drive_layout import create_layout, FOLDERS
from fm_video_studio.manifest import Manifest
from fm_video_studio.video_gen import (SceneCheckpoint, build_kenburns_command,
    movimento_da_cena, generate_scenes, MOTOR_PADRAO)
from fm_video_studio.qc import check_episode
from fm_video_studio.subtitles import build_ass
from fm_video_studio.assembly import build_command, PRESET_CINEMATOGRAFICO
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

class TestModoCinemaZeroCusto(unittest.TestCase):
    def _filtro(self,cmd): return cmd[cmd.index("-filter_complex")+1]
    def test_kenburns_9x16_720p(self):
        cmd=build_kenburns_command("cena.png","cena.mp4",6,formato="9:16",resolucao="720p",movimento="zoom_in")
        vf=cmd[cmd.index("-vf")+1]
        self.assertIn("zoompan",vf); self.assertIn("s=720x1280",vf); self.assertIn("fps=30",vf)
        self.assertIn("crop=1440:2560",vf); self.assertEqual(cmd[cmd.index("-r")+1],"30")
    def test_kenburns_16x9_1080p_movimentos(self):
        for mov in ("zoom_out","pan_direita","pan_esquerda"):
            cmd=build_kenburns_command("c.png","c.mp4",5,formato="16:9",resolucao="1080p",movimento=mov)
            self.assertIn("s=1920x1080",cmd[cmd.index("-vf")+1])
        self.assertEqual([movimento_da_cena(i) for i in range(4)],
                         ["zoom_in","zoom_out","pan_direita","pan_esquerda"])
        with self.assertRaises(ValueError):
            build_kenburns_command("c.png","c.mp4",5,movimento="girar")
    def test_motor_padrao_kenburns_sem_ia(self):
        self.assertEqual(MOTOR_PADRAO,"kenburns")
        with tempfile.TemporaryDirectory() as d:
            # checkpoint concluído: não gera imagem nem chama Wan/LTX
            pathlib.Path(d,"cena-01.mp4").write_bytes(b"x")
            SceneCheckpoint(d).mark("cena-01",1.0)
            def explode(prompt,out): raise AssertionError("não devia gerar")
            outs=generate_scenes(EP,d,image_generator=explode)
            self.assertTrue(outs[0].endswith("cena-01.mp4"))
            with self.assertRaises(ValueError): generate_scenes(EP,d,motor="wan")
    def test_xfade_e_preset(self):
        cmd=build_command(["a.mp4","b.mp4"],"n.mp3","out.mp4",formato="16:9",
                          export="1080p",trilha="t.mp3",duracoes=[6,6],
                          transicao="dissolve",duracao_transicao=0.5)
        f=self._filtro(cmd)
        self.assertIn("xfade=transition=dissolve:duration=0.5:offset=5.500",f)
        self.assertIn(PRESET_CINEMATOGRAFICO,f)
        self.assertIn("eq=contrast=1.06:saturation=1.12",f); self.assertIn("vignette=PI/5",f)
        self.assertIn("sidechaincompress",f)  # ducking
        self.assertIn("loudnorm=I=-14",f)
    def test_sem_preset_e_concat_fallback(self):
        cmd=build_command(["a.mp4","b.mp4"],"n.mp3","out.mp4",preset_cinematografico=False)
        f=self._filtro(cmd); self.assertIn("concat=n=2",f); self.assertNotIn("vignette",f)
    def test_notebook_motor_video_executavel(self):
        nb=json.loads((pathlib.Path(__file__).resolve().parents[1]/"notebooks/FM_VIDEO_STUDIO_AI_MUDANCA_DE_VIDA_HOJE.ipynb").read_text())
        codigo="\n".join("".join(c.get("source",[])) for c in nb["cells"] if c["cell_type"]=="code")
        self.assertIn('MOTOR_VIDEO="kenburns"',codigo)
        self.assertIn("video_gen.generate_scenes",codigo)
        self.assertIn("assembly.assemble",codigo)
        self.assertNotIn("# video_gen.generate_scenes",codigo)
class TestKetverso(unittest.TestCase):
    def episode(self):
        base={**EP["cenas"][0],"duracao_segundos":4}
        return {"canal":"ketverso","episodio_id":"kv-001","titulo":"Mentes",
                "cenas":[{**base,"cena_id":"a","hero_ia":True},
                          {**base,"cena_id":"b","hero_ia":False,"camadas":{"cenario":"bg.png","poses":[{"arquivo":"pose.png","inicio_segundos":0}]}}]}
    def test_profile_and_defaults(self):
        from fm_video_studio.schema import episode_defaults
        cfg=Config(canal="ketverso")
        self.assertEqual((cfg.video_model,cfg.formato,cfg.resolucao_nativa,cfg.legenda_inicio_segundos),
                         ("wan2.1-t2v-1.3b","16:9","480p",32.0))
        self.assertTrue(cfg.character_lock)
        self.assertEqual(validate_episode(self.episode()),[])
        self.assertEqual(episode_defaults(self.episode())["resolucao"],"480p")
        ep=self.episode(); ep["cenas"][0]["duracao_segundos"]=5
        self.assertTrue(any("hero IA fora" in e for e in validate_episode(ep)))
    def test_t4_model_dtype_offload(self):
        from fm_video_studio.t4 import configure_t4_pipeline,frame_spec
        pipe=Mock(); cls=Mock(); cls.from_pretrained.return_value=pipe
        torch=Mock(); torch.float16=object(); torch.cuda.is_available.return_value=True
        torch.cuda.get_device_properties.return_value.total_memory=int(14.56*1024**3)
        with patch.dict(sys.modules,{"torch":torch,"diffusers":types.SimpleNamespace(WanPipeline=cls,LTXPipeline=cls)}):
            self.assertIs(configure_t4_pipeline(),pipe)
        args,kw=cls.from_pretrained.call_args
        self.assertEqual(args[0],"Wan-AI/Wan2.1-T2V-1.3B-Diffusers")
        self.assertIs(kw["torch_dtype"],torch.float16)
        pipe.enable_sequential_cpu_offload.assert_called_once()
        pipe.vae.enable_tiling.assert_called_once()
        pipe.vae.enable_slicing.assert_called_once()
        self.assertLess(torch.cuda.set_per_process_memory_fraction.call_args.args[0],1.)
        self.assertEqual(frame_spec(4),(64,65))
    def test_diffusers_keyword_sdpa_compatibility(self):
        from fm_video_studio.t4 import bounded_attention
        torch=types.ModuleType("torch"); nn=types.ModuleType("torch.nn")
        functional=types.ModuleType("torch.nn.functional")
        attention=types.ModuleType("torch.nn.attention")
        torch.nn=nn; nn.functional=functional
        original=Mock(return_value="attention-result")
        functional.scaled_dot_product_attention=original
        attention.SDPBackend=Mock(); attention.sdpa_kernel=Mock()
        q=types.SimpleNamespace(is_cuda=False); k=object(); v=object()
        fake={"torch":torch,"torch.nn":nn,"torch.nn.functional":functional,"torch.nn.attention":attention}
        with patch.dict(sys.modules,fake):
            with bounded_attention():
                self.assertEqual(functional.scaled_dot_product_attention(query=q,key=k,value=v),"attention-result")
                original.assert_called_once_with(q,k,v,attn_mask=None,dropout_p=0.0,is_causal=False,scale=None,enable_gqa=False)
            self.assertIs(functional.scaled_dot_product_attention,original)
    def test_hero_routing_and_resume(self):
        def write(*args,**kw):
            pathlib.Path(args[2]).write_bytes(b"test")
            return {"peak_reserved_gib":1}
        with tempfile.TemporaryDirectory() as d, patch("fm_video_studio.t4.configure_t4_pipeline") as pipe, patch("fm_video_studio.t4.render_t4",side_effect=write) as hero, patch("fm_video_studio.layers.render_layers",side_effect=write) as layers, patch("fm_video_studio.video_gen._valid_clip",return_value=True):
            # Mocks prove routing only; actual FFmpeg smoke below.
            generate_scenes(self.episode(),d,motor="miko_2d_hibrido")
            pipe.assert_called_once(); hero.assert_called_once(); layers.assert_called_once()
            generate_scenes(self.episode(),d,motor="miko_2d_hibrido")
            hero.assert_called_once(); layers.assert_called_once()
    def test_pre_generated_does_not_invoke_gpu(self):
        ep=self.episode();ep["cenas"]=ep["cenas"][:1]
        with tempfile.TemporaryDirectory() as d, patch("fm_video_studio.t4.configure_t4_pipeline") as gpu, patch("fm_video_studio.video_gen._valid_clip",return_value=True):
            pathlib.Path(d,"a.mp4").write_bytes(b"test")
            generate_scenes(ep,d,motor="miko_2d_hibrido")
            gpu.assert_not_called()
    def test_subtitles_gate_crossing(self):
        segments=[{"start":0,"end":3,"text":"early"},{"start":31,"end":33,"text":"cross",
          "words":[{"word":" early","start":31,"end":32},{"word":" late","start":32,"end":33}]}]
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d,"caption.ass"); build_ass(segments,p,canal="ketverso")
            text=p.read_text(); self.assertNotIn("early",text); self.assertIn("Dialogue: 0,0:00:32.00",text); self.assertIn("late",text)
    def test_sfx_and_ducking(self):
        cmd=build_command(["a.mp4"],"n.mp3","out.mp4",trilha="b.mp3",canal="ketverso",
                          sfx_events=[{"arquivo":"fx.wav","inicio_segundos":1.25,"volume":0.5}])
        f=cmd[cmd.index("-filter_complex")+1]
        self.assertIn("[3:a]volume=0.5,adelay=1250:all=1[sfx0]",f)
        self.assertIn("sidechaincompress",f)
        self.assertIn("[baseaudio][sfx0]amix=inputs=2:duration=first:normalize=0[mixed]",f)
        self.assertIn("[mixed]loudnorm=I=-14:TP=-1.5",f)
        self.assertNotIn("xfade",f)
        with self.assertRaises(ValueError):
            build_command(["a.mp4"],"n.mp3","out.mp4",sfx_events=[{"arquivo":"a","inicio_segundos":-1,"volume":1}])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_real_layers_and_audio_mix(self):
        from fm_video_studio.layers import render_layers
        from fm_video_studio.video_gen import _valid_clip
        from fm_video_studio.assembly import assemble
        try: from PIL import Image,ImageDraw
        except ImportError: self.skipTest("Pillow unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); Image.new("RGB",(832,480),"#26334d").save(root/"bg.png")
            for idx,color in enumerate(("#e48931","#1ebec9")):
                img=Image.new("RGBA",(240,300),(0,0,0,0)); draw=ImageDraw.Draw(img); draw.ellipse((40,10,160,130),fill=color); draw.rectangle((65,120,140,270),fill=color); img.save(root/f"p{idx}.png")
            layer={"cenario":"bg.png","poses":[{"arquivo":"p0.png","inicio_segundos":0},{"arquivo":"p1.png","inicio_segundos":1}],"medidor":{"inicio_segundos":0,"fim_segundos":2,"alerta":True}}
            clip=root/"scene.mp4"; render_layers(root,layer,clip,2)
            self.assertTrue(_valid_clip(clip,2,(832,480)))
            for name,duration in (("n",2),("bg",2),("fx",0.1)):
                subprocess.run(["ffmpeg","-loglevel","error","-y","-f","lavfi","-i","sine=frequency=311:sample_rate=48000","-t",str(duration),str(root/f"{name}.wav")],check=True)
            out=root/"final.mp4"
            assemble([str(clip)],str(root/"n.wav"),str(out),formato="16:9",export="720p",canal="ketverso",trilha=str(root/"bg.wav"),sfx_events=[{"arquivo":str(root/"fx.wav"),"inicio_segundos":1,"volume":0.5}])
            self.assertTrue(_valid_clip(out,2,(1280,720)))
if __name__=="__main__": unittest.main()
