"""Estrutura Google Drive FM_VIDEO_STUDIO_AI/MUDANCA_DE_VIDA_HOJE/00..18.
Criação local ou no Drive montado (Colab /content/drive/MyDrive)."""
import pathlib
FOLDERS=["00_DOCUMENTACAO","01_NOTEBOOKS","02_CONFIGURACOES","03_MODELOS","04_ROTEIROS",
"05_STORYBOARDS","06_PERSONAGENS","07_IMAGENS","08_CENAS","09_NARRACOES","10_TRILHAS",
"11_LEGENDAS","12_THUMBNAILS","13_VIDEOS_FINALIZADOS","14_SEO","15_AGUARDANDO_APROVACAO",
"16_PUBLICADOS","17_TESTES_E_EVIDENCIAS","18_LOGS_E_CHECKPOINTS"]
def create_layout(base):
    root=pathlib.Path(base)/"FM_VIDEO_STUDIO_AI"/"MUDANCA_DE_VIDA_HOJE"
    for f in FOLDERS: (root/f).mkdir(parents=True,exist_ok=True)
    return root
