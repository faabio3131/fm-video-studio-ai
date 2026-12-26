# Architecture
Pacote `fm_video_studio/`: config · schema · gemini_client · storyboard · image_gen ·
video_gen · tts · subtitles · assembly · thumbnail · seo · qc · manifest · drive_layout · catalog.
Imports pesados (torch/diffusers/whisper/edge-tts/genai) são preguiçosos: a base importa e
testa offline sem GPU. Notebook Colab orquestra as 18 etapas. Drive: FM_VIDEO_STUDIO_AI/
MUDANCA_DE_VIDA_HOJE/00_DOCUMENTACAO … 18_LOGS_E_CHECKPOINTS.
