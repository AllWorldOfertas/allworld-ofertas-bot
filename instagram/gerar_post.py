"""Gerador de imagens de post para o Instagram da AllWorld Ofertas.

Uso rápido (teste):
    python3 gerar_post.py

Funções principais:
    gerar_post_individual(nome, preco, foto, saida, logo)  -> 1080x1350 (feed 4:5)
    gerar_story(nome, preco, foto, saida, logo, link)      -> 1080x1920 (story 9:16)
    gerar_capa_carrossel(titulo, subtitulo, saida, logo)   -> 1080x1350
"""
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ---------- identidade visual (tirada da logo) ----------
VERDE = (31, 61, 43)
VERDE_CLARO = (62, 102, 74)
CREME = (243, 237, 228)
BRANCO = (255, 255, 255)
TEXTO = (28, 28, 28)

import os

_AQUI = os.path.dirname(os.path.abspath(__file__))
# procura as fontes na pasta do script, na pasta atual do notebook e no sistema
PASTAS_FONTE = [_AQUI, os.getcwd(), os.path.join(_AQUI, "fontes"),
                "/usr/share/fonts/truetype/google-fonts/"]


def _fonte_matplotlib():
    """Última alternativa: DejaVu que vem junto com o matplotlib (existe no Colab)."""
    try:
        import matplotlib
        return os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")
    except Exception:
        return None


def fonte(tamanho, negrito=True):
    nome = "Poppins-Bold.ttf" if negrito else "Poppins-Medium.ttf"
    candidatos = [os.path.join(pasta, nome) for pasta in PASTAS_FONTE]
    candidatos += [os.path.join(pasta, "Poppins-Bold.ttf") for pasta in PASTAS_FONTE]
    candidatos += ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", _fonte_matplotlib()]
    for caminho in candidatos:
        if caminho and os.path.exists(caminho):
            try:
                return ImageFont.truetype(caminho, tamanho)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        raise SystemExit("Nenhuma fonte encontrada. Envie Poppins-Bold.ttf e "
                         "Poppins-Medium.ttf para a pasta do notebook.")


def formatar_preco(preco):
    """Aceita 309, 309.0 ou 'R$ 1.414,00' e devolve (reais, centavos)."""
    if isinstance(preco, (int, float)):
        reais, cent = divmod(round(preco * 100), 100)
        return f"{reais:,}".replace(",", "."), f"{cent:02d}"
    texto = str(preco).replace("R$", "").strip()
    if "," in texto:
        reais, cent = texto.rsplit(",", 1)
    else:
        reais, cent = texto, "00"
    return reais.strip(), cent.strip()[:2].ljust(2, "0")


def quebrar_texto(draw, texto, fnt, largura_max, max_linhas):
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if draw.textlength(teste, font=fnt) <= largura_max:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        ultima = linhas[-1]
        while draw.textlength(ultima + "…", font=fnt) > largura_max and " " in ultima:
            ultima = ultima.rsplit(" ", 1)[0]
        linhas[-1] = ultima.rstrip(",.-– ") + "…"
    return linhas


def logo_redonda(caminho, tamanho):
    logo = Image.open(caminho).convert("RGBA").resize((tamanho, tamanho), Image.LANCZOS)
    mascara = Image.new("L", (tamanho, tamanho), 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, tamanho, tamanho), fill=255)
    logo.putalpha(mascara)
    return logo


def cartao_foto(foto, largura, altura, raio=40):
    """Foto do produto dentro de um cartão branco com cantos arredondados.

    A foto é ampliada ou reduzida para preencher o cartão (com margem),
    mantendo a proporção.
    """
    cartao = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(cartao)
    d.rounded_rectangle((0, 0, largura - 1, altura - 1), radius=raio, fill=BRANCO)
    img = Image.open(foto).convert("RGB")
    img = ImageOps.contain(img, (largura - 60, altura - 60), Image.LANCZOS)
    cartao.paste(img, ((largura - img.width) // 2, (altura - img.height) // 2))
    return cartao


def seta(draw, x, y, tamanho, cor, espessura=6):
    """Seta desenhada (a fonte Poppins não tem o caractere →)."""
    draw.line((x, y, x + tamanho, y), fill=cor, width=espessura)
    h = tamanho * 0.35
    draw.line((x + tamanho - h, y - h, x + tamanho, y), fill=cor, width=espessura)
    draw.line((x + tamanho - h, y + h, x + tamanho, y), fill=cor, width=espessura)


def desenhar_preco(draw, x, y, preco, escala=1.0, cor=VERDE):
    reais, cent = formatar_preco(preco)
    f_rs = fonte(int(52 * escala))
    f_gr = fonte(int(150 * escala))
    f_ct = fonte(int(62 * escala))
    draw.text((x, y + int(62 * escala)), "R$", font=f_rs, fill=cor)
    x1 = x + draw.textlength("R$ ", font=f_rs)
    draw.text((x1, y), reais, font=f_gr, fill=cor)
    x2 = x1 + draw.textlength(reais, font=f_gr) + 6
    draw.text((x2, y + int(18 * escala)), cent, font=f_ct, fill=cor)


def gerar_post_individual(nome, preco, foto, saida, logo, selo="OFERTA"):
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), CREME)
    d = ImageDraw.Draw(img)

    # topo
    d.rectangle((0, 0, W, 150), fill=VERDE)
    lg = logo_redonda(logo, 110)
    img.paste(lg, (48, 20), lg)
    d.text((185, 38), "ALLWORLD", font=fonte(44), fill=BRANCO)
    d.text((185, 86), "OFERTAS", font=fonte(30, False), fill=(205, 220, 208))
    # selo
    sw = d.textlength(selo, font=fonte(34)) + 56
    d.rounded_rectangle((W - 48 - sw, 45, W - 48, 105), radius=30, fill=CREME)
    d.text((W - 48 - sw + 28, 52), selo, font=fonte(34), fill=VERDE)

    # foto
    cartao = cartao_foto(foto, 984, 600)
    img.paste(cartao, (48, 190), cartao)

    # nome
    f_nome = fonte(46)
    linhas = quebrar_texto(d, nome, f_nome, W - 96, 3)
    y = 818
    for ln in linhas:
        d.text((48, y), ln, font=f_nome, fill=TEXTO)
        y += 60

    # preço
    d.text((48, 1018), "POR APENAS", font=fonte(30, False), fill=VERDE_CLARO)
    desenhar_preco(d, 48, 1052, preco)

    # rodapé
    d.rectangle((0, 1250, W, H), fill=VERDE)
    f_bio = fonte(38)
    d.text((48, 1262), "LINK NA BIO", font=f_bio, fill=BRANCO)
    seta(d, 48 + d.textlength("LINK NA BIO", font=f_bio) + 24, 1286, 44, BRANCO)
    d.text((48, 1312), "Preço sujeito a alteração  •  Link de afiliado Mercado Livre",
           font=fonte(20, False), fill=(205, 220, 208))
    img.save(saida, quality=95)
    return saida


def gerar_story(nome, preco, foto, saida, logo, link=None):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(img)
    lg = logo_redonda(logo, 150)
    img.paste(lg, ((W - 150) // 2, 150), lg)
    d.text((W // 2, 335), "ACHADINHO DO DIA", font=fonte(52), fill=BRANCO, anchor="mm")

    cartao = cartao_foto(foto, 960, 820)
    img.paste(cartao, (60, 420), cartao)

    f_nome = fonte(46)
    linhas = quebrar_texto(d, nome, f_nome, W - 140, 3)
    y = 1290
    for ln in linhas:
        d.text((W // 2, y), ln, font=f_nome, fill=BRANCO, anchor="ma")
        y += 60

    d.rounded_rectangle((90, 1480, W - 90, 1660), radius=40, fill=CREME)
    reais, cent = formatar_preco(preco)
    texto_preco = f"R$ {reais},{cent}"
    d.text((W // 2, 1570), texto_preco, font=fonte(104), fill=VERDE, anchor="mm")

    # CTA grande: a API do Instagram nao permite sticker de link em story
    # publicado por robo, entao o caminho ate o produto vai desenhado na arte.
    d.rounded_rectangle((90, 1690, W - 90, 1840), radius=40, fill=BRANCO)
    d.text((W // 2, 1745), "LINK DO PRODUTO NA BIO", font=fonte(46),
           fill=VERDE, anchor="mm")
    if link:
        link_curto = str(link).replace("https://", "").replace("http://", "").strip("/")
        d.text((W // 2, 1805), link_curto, font=fonte(38), fill=VERDE_CLARO,
               anchor="mm")
    else:
        d.text((W // 2, 1805), "ou responde QUERO que te mando o link",
               font=fonte(34), fill=VERDE_CLARO, anchor="mm")
    d.text((W // 2, 1885), "Preço sujeito a alteração • Link de afiliado",
           font=fonte(24, False), fill=(205, 220, 208), anchor="mm")
    img.save(saida, quality=95)
    return saida


def gerar_capa_carrossel(titulo, subtitulo, saida, logo):
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(img)

    lg = logo_redonda(logo, 280)
    img.paste(lg, ((W - 280) // 2, 130), lg)

    d.text((W // 2, 510), "ACHADINHOS",
           font=fonte(76), fill=BRANCO, anchor="mm")

    d.text((W // 2, 610), "NO MERCADO LIVRE",
           font=fonte(52), fill=CREME, anchor="mm")

    categoria = titulo.strip()
    if categoria.lower().startswith("ofertas em "):
        categoria = categoria[11:]

    d.rounded_rectangle(
        (60, 730, W - 60, 1030),
        radius=45, fill=CREME
    )

    f_cat = fonte(64)
    linhas = quebrar_texto(
        d, categoria.upper(), f_cat, W - 200, 3
    )

    y = 880 - (len(linhas) - 1) * 40

    for linha in linhas:
        d.text((W // 2, y), linha,
               font=f_cat, fill=VERDE, anchor="mm")
        y += 80

    d.text((W // 2, 1160), "CONFIRA AS OFERTAS",
           font=fonte(36), fill=BRANCO, anchor="mm")

    d.text((W // 2 - 30, 1250), "DESLIZE",
           font=fonte(34), fill=CREME, anchor="mm")

    seta(d, W // 2 + 100, 1250, 44, CREME, 5)

    img.save(saida, quality=95)
    return saida


def gerar_slide_final(saida, logo, chamada="SIGA NOSSA PÁGINA"):
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(img)

    lg = logo_redonda(logo, 260)
    img.paste(lg, ((W - 260) // 2, 180), lg)

    d.text((W // 2, 530), chamada,
           font=fonte(68), fill=BRANCO, anchor="mm")

    textos = [
        "Fique por dentro das",
        "promoções e ofertas",
        "do Mercado Livre!"
    ]

    y = 660
    for texto in textos:
        d.text((W // 2, y), texto,
               font=fonte(48), fill=CREME, anchor="mm")
        y += 65

    d.rounded_rectangle(
        (180, 950, 900, 1070),
        radius=60, fill=CREME
    )

    d.text((W // 2, 1010), "SIGA A ALLWORLD OFERTAS",
           font=fonte(36), fill=VERDE, anchor="mm")

    d.text((W // 2, 1190), "Confira os produtos no link da bio",
           font=fonte(30, False), fill=BRANCO, anchor="mm")

    img.save(saida, quality=95)
    return saida


def gerar_carrossel(itens, titulo, subtitulo, pasta, logo, prefixo="carrossel"):
    """Gera capa + um slide por produto + slide final (todos 1080x1350, JPEG).

    itens: lista de dicts {"nome", "preco", "foto"} (máximo 8 produtos, pois o
    Instagram aceita 10 imagens por carrossel). Devolve a lista de arquivos,
    na ordem em que devem ser publicados.
    """
    os.makedirs(pasta, exist_ok=True)
    itens = itens[:8]
    arquivos = [gerar_capa_carrossel(titulo, subtitulo, f"{pasta}/{prefixo}_01_capa.jpg", logo)]
    for n, it in enumerate(itens, start=1):
        arquivos.append(gerar_post_individual(
            it["nome"], it["preco"], it["foto"],
            f"{pasta}/{prefixo}_{n + 1:02d}.jpg", logo, selo=f"Nº {n}"))
    arquivos.append(gerar_slide_final(f"{pasta}/{prefixo}_{len(itens) + 2:02d}_final.jpg", logo))
    return arquivos


if __name__ == "__main__":
    import os
    base = os.path.dirname(os.path.abspath(__file__))
    logo = os.path.join(base, "logo.png")
    foto = os.path.join(base, "exemplo_produto.png")
    saida = os.path.join(base, "saida")
    os.makedirs(saida, exist_ok=True)
    nome = "Lavadora de Alta Pressão Compacta WAP WL 1800 1400W 1500PSI 360L/h 127V"
    gerar_post_individual(nome, "R$ 309,00", foto, os.path.join(saida, "post_individual.jpg"), logo)
    gerar_story(nome, "R$ 309,00", foto, os.path.join(saida, "story.jpg"), logo)
    gerar_capa_carrossel("Ofertas em ferramentas", "OS MELHORES PREÇOS", os.path.join(saida, "capa_carrossel.jpg"), logo)
    print("Imagens geradas em", saida)
