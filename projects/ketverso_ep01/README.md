# EP01 KetVerso — produção CPU
Branch exclusiva feat/ketverso-ep01. Dependência de motor: candidata da PR #3.
Sem GPU, API paga, publicação ou música externa. Arquivos de mídia/fontes pré-lançamento
ficam no diretório local ignorado pelo Git; manifest/checksums e código podem ser revisados.
## Operação
- Colocar JSON original na raiz deste projeto, sete fundos em cenas/, quatro WebP
  transparentes em poses/webp/ e três clipes de dez segundos em hero_clips/.
- Usar `python produce.py inventory` para validar assets; render falha fechado quando ausente.
- Instalar Edge TTS, Pillow, NumPy, FFmpeg; `python produce.py narrate` sintetiza AntonioNeural
  e grava WordBoundary por capítulo. Usar sistema de certificados verificado, nunca SSL desabilitado.
- `python produce.py render` valida composição 1920×1080/30fps, cortes abertura/corpo,
  clipes hero 3/10/10/10s, HUD, SFX locais sintetizados (não música), ASS a partir do capítulo 2
  e nunca antes de 32s. Timestamps calculados da duração real, com alinhamento a frame.
- Saída output/ketverso_ep01_1080p.mp4, capitulos_youtube.txt, validation.json.
- Aceite humano e verificação de licença de narração/ativos antes de publicação. O lançamento
  sugerido é 01/01/2027 às 15h BRT; não agendar automaticamente.
