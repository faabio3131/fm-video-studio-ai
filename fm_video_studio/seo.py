"""SEO por vídeo: 3 títulos, descrição, keywords, hashtags, comentário fixado,
horário sugerido, retenção, público e versões Shorts/TikTok/Reels.
Sem promessa de viralização/enriquecimento."""
def build_seo(ep,tema,publico="CLT e famílias buscando renda extra e qualidade de vida"):
    t=ep["titulo"]
    return {
      "titulos":[t,f"{tema}: o passo a passo simples para começar hoje",
                 f"Você precisa ver isso: {tema} sem enrolação"],
      "descricao":(f"{t}\n\nNeste vídeo: {tema}, com passo a passo prático. "
                   "Conteúdo gerado com auxílio de IA. Simulações são exemplos, não promessa de ganho."),
      "palavras_chave":[tema,"mudança de vida","renda extra","qualidade de vida","disciplina"],
      "hashtags":["#MudancaDeVidaHoje","#RendaExtra","#QualidadeDeVida","#Shorts"],
      "comentario_fixado":"Qual passo você vai fazer hoje? Comenta aqui 👇",
      "horario_sugerido":"Short 11h e vídeo longo 16h (America/Sao_Paulo) — grade atual do canal",
      "retencao":"Gancho 0-3s, curiosidade progressiva, cena por frase, fechamento com CTA contextual",
      "publico_alvo":publico,
      "versoes":{"shorts":"9:16 até 60s, gancho no topo","tiktok":"mesmo arquivo 9:16, legenda curta",
                 "reels":"mesmo arquivo 9:16 via Meta Business Suite"},
    }
