# Checkpoint / Gates G01–G10 (honesto: sem evidência = não aprovado)
| Gate | Estado | Evidência / falta |
|---|---|---|
| G01 Ambiente | PARCIAL | Base local + testes offline OK; falta GPU Colab identificada |
| G02 Gemini | NÃO PROVADO | Cliente implementado; falta chave real + geração real |
| G03 Motor audiovisual | NÃO PROVADO | Wan/LTX implementados (lazy); falta 1 cena real em GPU |
| G04 Áudio pt-BR | NÃO PROVADO | Edge TTS implementado; falta síntese real |
| G05 Montagem | PARCIAL | Comando FFmpeg testado offline; falta vídeo montado real |
| G06 Drive | PARCIAL | Layout 00–18 criado/testado local; falta Drive real |
| G07 SEO | PROVADO OFFLINE | build_seo testado (3 títulos etc.) |
| G08 Recuperação | PROVADO OFFLINE | Checkpoint/retomada testado sem duplicar |
| G09 Segurança/custos | PARCIAL | Sem segredo hardcoded (teste); licenças registradas c/ ressalvas; R$0 gasto |
| G10 Homologação | NÃO PROVADO | Falta vídeo 30s completo p/ aprovação do Fabio |

## Ketverso T4
- G03-K CPU: PASS 25/25 (17 regressões legadas + 8 novas), incluindo render real de camadas e FFmpeg com mix SFX/ducking.
- G03-K GPU: NÃO APROVADO. Kaggle T4 14,562 GiB, download 19/19 e pipeline carregado; falha no passo 0/12: TypeError: bounded() got an unexpected keyword argument 'query'. Assinatura corrigida em código/notebook e regressão offline adicionada; sessão encerrada. Sem MP4 ou métrica válida, não repetir sem novo GO.
- G10-K: revisão visual humana e comparação de atuação/consistência pendentes.
