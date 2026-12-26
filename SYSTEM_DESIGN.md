# System Design
Fluxo: tema → Gemini (roteiro+cenas.json validado) → storyboard → imagens de referência
(FLUX/SDXL) → cenas Wan 2.2/LTX com checkpoint → narração Edge TTS pt-BR → Whisper/karaokê
→ montagem FFmpeg (loudnorm -14 LUFS, 9:16/16:9, nativo 720p ≠ export 1080p upscale)
→ thumbnail → SEO → QC (schema+anti-repetição) → Drive 15_AGUARDANDO_APROVACAO.
Manifesto por produção: id único, versão, status, histórico, consumo (s GPU, cenas, falhas).
Recuperação: checkpoint.json por cena no Drive; retomada pula cenas concluídas.
