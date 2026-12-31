# FM Video Studio AI V1.0 — Mudança de Vida Hoje
Estrutura própria de produção audiovisual automatizada da FM Tecnologia IA LTDA.
**Gemini** dirige (tema, roteiro, storyboard, cenas.json, SEO) · **Wan 2.2 TI2V-5B** gera vídeo (LTX-Video alternativo) · **Colab** processa · **Drive** armazena com checkpoint por cena.
Meta financeira da etapa: **R$ 0** adicional. Nada publica automaticamente; tudo cai em `15_AGUARDANDO_APROVACAO`.
Contrato de cenas: mesmo schema de `pipeline/schemas/cenas.schema.json` do repo `canal-mudanca-de-vida-hoje`.
Rodar testes offline: `python3 -m unittest discover -s tests` (compatível com pytest).

## Ketverso / KETYVERSE
Perfil de produção híbrida com Ket fixo, 480p nativo, poses 2D e até seis clipes
neural por episódio. Consulte [procedimento e gates](docs/KETVERSO_T4.md).
