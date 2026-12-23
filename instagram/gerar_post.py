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
AMARELO = (255, 196, 0)   # destaque estilo canais de ofertas
LARANJA = (255, 122, 26)
VERDE_ESCURO = (18, 38, 27)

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


def _fundo_gradiente(W, H, topo, base):
    """Gradiente vertical suave (visual premium dos canais de ofertas)."""
    img = Image.new("RGB", (W, H), topo)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(H - 1, 1)
        cor = tuple(int(topo[i] + (base[i] - topo[i]) * t) for i in range(3))
        d.line((0, y, W, y), fill=cor)
    # circulos decorativos translucidos nos cantos
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    for (cx, cy, r, alfa) in [(-140, 120, 300, 42), (W + 120, 520, 340, 34),
                              (-160, H - 260, 360, 38), (W + 90, H - 80, 260, 46)]:
        dc.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, alfa))
    img.paste(camada, (0, 0), camada)
    return img


def gerar_story(nome, preco, foto, saida, logo, link=None, preco_antigo=None):
    """Story 1080x1920 desenhado PARA o balao clicavel de link.

    O link NAO vai desenhado na arte: quem publica coloca o sticker nativo
    "PEGAR A OFERTA" (editor-json do instagram-cli) no centro da bandeja
    tracejada do rodape, em x=0.5, y=0.885. A bandeja e as setas fazem o
    balao parecer parte do layout, nao um adesivo jogado por cima.
    """
    W, H = 1080, 1920
    img = _fundo_gradiente(W, H, VERDE_CLARO, VERDE_ESCURO)
    d = ImageDraw.Draw(img)

    # topo: logo + marca (abaixo da barra do Instagram)
    lg = logo_redonda(logo, 120)
    img.paste(lg, (64, 108), lg)
    d.text((212, 132), "ALLWORLD", font=fonte(50), fill=BRANCO)
    d.text((214, 192), "OFERTAS", font=fonte(32, False), fill=AMARELO)

    selo = "OFERTA DO DIA"
    f_selo = fonte(38)
    sw = d.textlength(selo, font=f_selo) + 68
    d.rounded_rectangle((W - 64 - sw, 126, W - 64, 212), radius=43, fill=AMARELO)
    d.text((W - 64 - sw / 2, 169), selo, font=f_selo, fill=VERDE_ESCURO, anchor="mm")

    d.text((W // 2, 292), "ACHADINHO QUE VALE A PENA", font=fonte(46),
           fill=BRANCO, anchor="mm")
    d.rounded_rectangle((W // 2 - 90, 330, W // 2 + 90, 342), radius=6, fill=AMARELO)

    # foto com sombra
    sombra = Image.new("RGBA", (960, 700), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((0, 0, 959, 699), radius=52,
                                             fill=(0, 0, 0, 110))
    img.paste(sombra, (72, 382), sombra)
    cartao = cartao_foto(foto, 960, 700, raio=52)
    img.paste(cartao, (60, 366), cartao)

    # nome do produto
    f_nome = fonte(47)
    linhas = quebrar_texto(d, nome, f_nome, W - 140, 3)
    y = 1108
    for ln in linhas:
        d.text((W // 2, y), ln, font=f_nome, fill=BRANCO, anchor="ma")
        y += 60

    # preco: de/por quando houver preco antigo maior
    d.rounded_rectangle((90, 1290, W - 90, 1500), radius=48, fill=CREME)
    reais, cent = formatar_preco(preco)
    texto_preco = f"R$ {reais},{cent}"
    mostrou_de = False
    if preco_antigo:
        ra, ca = formatar_preco(preco_antigo)
        try:
            valor_antigo = float(f"{ra.replace('.', '')}.{ca}")
            valor_atual = float(f"{reais.replace('.', '')}.{cent}")
        except ValueError:
            valor_antigo = valor_atual = 0
        if valor_antigo > valor_atual > 0:
            de = f"de R$ {ra},{ca}"
            f_de = fonte(42, False)
            d.text((W // 2, 1342), de, font=f_de, fill=(120, 120, 120), anchor="mm")
            largura = d.textlength(de, font=f_de)
            d.line((W // 2 - largura / 2, 1342, W // 2 + largura / 2, 1342),
                   fill=(190, 60, 40), width=5)
            desconto = round((1 - valor_atual / valor_antigo) * 100)
            if desconto >= 5:
                badge = f"-{desconto}%"
                f_badge = fonte(44)
                bw = d.textlength(badge, font=f_badge) + 52
                d.rounded_rectangle((W - 130 - bw, 1254, W - 130, 1340),
                                    radius=43, fill=LARANJA)
                d.text((W - 130 - bw / 2, 1297), badge, font=f_badge,
                       fill=BRANCO, anchor="mm")
            mostrou_de = True
    if not mostrou_de:
        d.text((W // 2, 1342), "POR APENAS", font=fonte(36, False),
               fill=VERDE_CLARO, anchor="mm")
    d.text((W // 2, 1430), texto_preco, font=fonte(112), fill=VERDE, anchor="mm")

    # chamada + setas apontando para onde entra o balao clicavel
    d.text((W // 2, 1552), "TOCA NO BOTÃO PRA PEGAR", font=fonte(42),
           fill=AMARELO, anchor="mm")
    for cx in (W // 2 - 330, W // 2 + 330):
        d.polygon([(cx - 24, 1582), (cx + 24, 1582), (cx, 1618)], fill=AMARELO)

    # bandeja tracejada: o sticker de link entra centralizado aqui
    # (centro em y=1700, ou seja, y normalizado 0.885)
    x0, y0, x1, y1, r = 130, 1600, W - 130, 1800, 100
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    dc.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=(255, 255, 255, 26))
    img.paste(camada, (0, 0), camada)
    d = ImageDraw.Draw(img)
    traco, vao = 26, 18
    x = x0 + r
    while x < x1 - r:
        fim = min(x + traco, x1 - r)
        d.line((x, y0, fim, y0), fill=AMARELO, width=5)
        d.line((x, y1, fim, y1), fill=AMARELO, width=5)
        x += traco + vao
    for cx, cy, a0 in [(x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270),
                       (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)]:
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 90, fill=AMARELO, width=5)

    d.text((W // 2, 1852), "Preço sujeito a alteração • Link de afiliado",
           font=fonte(26, False), fill=(205, 220, 208), anchor="mm")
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
