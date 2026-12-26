"""Narração pt-BR: Edge TTS (gratuito; verificar termos comerciais — LICENSES.md).
Vozes masculina/feminina, velocidade e pausas por SSML simples."""
VOICES={"feminina":"pt-BR-FranciscaNeural","masculina":"pt-BR-AntonioNeural"}
async def _synth(text,out,voice,rate):
    import edge_tts  # preguiçoso
    await edge_tts.Communicate(text,voice,rate=rate).save(out)
def narrate(text,out_path,voz="masculina",velocidade="+0%"):
    import asyncio
    asyncio.run(_synth(text,out_path,VOICES[voz],velocidade)); return out_path
def narrate_scenes(ep,workdir,voz="masculina"):
    import pathlib; pathlib.Path(workdir).mkdir(parents=True,exist_ok=True)
    return [narrate(c["fala"],f"{workdir}/{c['cena_id']}.mp3",voz) for c in ep["cenas"]]
