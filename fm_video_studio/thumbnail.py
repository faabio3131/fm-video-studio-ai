"""Thumbnail: imagem gerada (image_gen) + texto grande dor→solução sem cobrir rosto.
Regra do canal: título diz ganho e para quem; capa não repete o título inteiro."""
def compose(base_image,texto,out_path):
    from PIL import Image,ImageDraw,ImageFont
    img=Image.open(base_image).convert("RGB").resize((1280,720))
    d=ImageDraw.Draw(img)
    try: font=ImageFont.truetype("DejaVuSans-Bold.ttf",92)
    except Exception: font=ImageFont.load_default()
    d.multiline_text((48,420),texto,font=font,fill=(255,255,255),stroke_width=6,stroke_fill=(0,0,0))
    img.save(out_path); return out_path
