# KetVerso EP01 — V3 (rascunho, não publicar)
Aprovado por Fábio apenas o padrão visual do piloto de 11 segundos em 31/12/2026.
Este pacote recompõe os 21 capítulos para revisão integral; não é aprovação da publicação.

## Operação
1. Use Python 3 com Pillow, NumPy, SciPy e FFmpeg/FFprobe com libx264/aac/mov_text.
2. Mantenha `assets/`, `audio/`, `sfx/` no workspace privado, fora do Git. O manifesto é a versão original; não salve URLs privadas no Git. O pacote de fontes privado contém ilustrações e os 21 MP3s já existentes.
3. `python render_v3.py preview` verifica todos os códigos de plano usando os assets presentes; `python render_v3.py one 1` renderiza um capítulo; `bash run_render_v3.sh` renderiza os 21 em paralelo e monta o MP4.
4. Saída `out_v3/ketverso_ep01_1080p_V3_REVISAR.mp4`, JSON de validação, contatos por capítulo e timestamps. Render local 960×540, animação em 15 cels/s e upscale Lanczos 1920×1080, 30 FPS; não é Full HD nativo. Movimento de partes do personagem e props em plate fixa; corte planejado por batidas de narração. Efeitos pontuais locais e locução AntonioNeural original; sem música nova, API de vídeo paga ou publicação.
5. Os três clipes heróis são recuperados do render anterior pertencente ao proprietário em 10 s cada. A imagem foi reenquadrada para suprimir legendas queimadas do render anterior. Não repete o teaser antigo na abertura. Registro no relatório de validação.
6. Abertura sem texto queimado, 13 planos em ~33s; MP4 limpo com CC PT-BR opcional desde o início; SRT alternativo inicia após 32s. Não confundir 30FPS de entrega com desenhos únicos.
7. O resultado é **PENDING_HUMAN_REVIEW**. Conferir atuação, composição e sincronia visual/locução, precisão factual e legendas multilíngues antes de qualquer lançamento. Ver revisão editorial.

## Limitações
- A pose de cada personagem é articulada em regiões de cabeça e mão, não é uma sequência neural de movimento corporal completo.
- As mudanças de plano seguem a ordem semântica do roteiro, com durações por capítulo medidas a partir do áudio. À avaliação artística cabe confirmar o instante preciso das ações e o contraste dos planos.
- As mesmas locações aparecem quando a história retorna a elas; não há congelamento longo de imagem como recurso de duração. Checagem de mudança de quadros é técnica, não nota artística.
- A narração existente e seu roteiro-base foram preservados. A revisão factual detectou correção necessária do cap. 6 e ressalvas de precisão dos caps. 4/8/14; rever a locução antes de publicar.
- Fonte da governança editorial: skill do repositório KetVerso (commit 17b670305de4bb07f0344c3c3c4bd60875530319). Não publicar, enviar ao YouTube ou fazer merge automático.
