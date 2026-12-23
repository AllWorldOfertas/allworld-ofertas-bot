"""Etapa 2: da planilha até a imagem pronta do post (ainda sem publicar).

Feito para rodar no Google Colab, junto com gerar_post.py e logo.png.

No Colab:
    1) Envie gerar_post.py, fluxo_instagram.py e logo.png para a pasta do notebook
       (ícone de pasta à esquerda > enviar).
    2) Em uma célula:
           from fluxo_instagram import testar_planilha
           testar_planilha(limite=3)
    3) As imagens saem na pasta "saida/". Os logs mostram cada passo.
"""
import os
import re
import requests
from io import BytesIO
from PIL import Image

from gerar_post import gerar_post_individual, gerar_story

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
    "Accept-Language": "pt-BR,pt;q=0.9",
}

PADRAO_ID = re.compile(r"MLB-?(\d{6,})", re.IGNORECASE)


# ---------------------------------------------------------------- helpers
def extrair_id(texto):
    """Acha o primeiro código MLB... em uma URL ou HTML. Devolve 'MLB123...' ou None."""
    m = PADRAO_ID.search(texto or "")
    return f"MLB{m.group(1)}" if m else None


def extrair_og_image(html):
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html or "", re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html or "", re.I)
    return m.group(1) if m else None


def baixar_imagem(url, destino):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    Image.open(BytesIO(r.content)).convert("RGB").save(destino, quality=95)
    return destino


# ---------------------------------------------------------------- busca
def resolver_link(link):
    """Abre o link curto (meli.la) e devolve (url_final, html)."""
    r = requests.get(link, headers=HEADERS, timeout=30, allow_redirects=True)
    return r.url, r.text


def foto_pela_api(codigo):
    """Tenta a API pública do Mercado Livre. Devolve URL da foto ou None."""
    for rota in (f"https://api.mercadolibre.com/products/{codigo}",
                 f"https://api.mercadolibre.com/items/{codigo}"):
        try:
            r = requests.get(rota, headers=HEADERS, timeout=30)
        except requests.RequestException:
            continue
        if not r.ok:
            print(f"   API {rota.split('/')[-2]}: status {r.status_code}")
            continue
        dados = r.json()
        fotos = dados.get("pictures") or []
        if fotos:
            return fotos[0].get("secure_url") or fotos[0].get("url")
    return None


def obter_foto(link, destino):
    """Resolve o link, acha a foto do produto e salva em `destino`.

    Ordem: API do Mercado Livre pelo código do produto; se falhar, imagem
    og:image da própria página. Devolve o caminho salvo ou None.
    """
    url_final, html = resolver_link(link)
    print(f"   link final: {url_final}")
    codigo = extrair_id(url_final) or extrair_id(html)
    print(f"   código do produto: {codigo}")

    foto_url = foto_pela_api(codigo) if codigo else None
    origem = "API"
    if not foto_url:
        foto_url = extrair_og_image(html)
        origem = "og:image da página"
    if not foto_url:
        print("   não achei foto")
        return None
    print(f"   foto ({origem}): {foto_url}")
    return baixar_imagem(foto_url, destino)


# ---------------------------------------------------------------- planilha
def ler_planilha(nome="AllWorld Ofertas"):
    import os
    import json
    import gspread

    gc = gspread.service_account_from_dict(
        json.loads(os.environ["GOOGLE_CREDENTIALS"])
    )
    try:
        aba = gc.open(nome).sheet1
    except gspread.exceptions.SpreadsheetNotFound:
        nomes = [p.title for p in gc.openall()]
        raise SystemExit(
            f'Não achei a planilha "{nome}". Planilhas disponíveis na sua conta:\n  - '
            + "\n  - ".join(nomes)
            + '\nUse: testar_planilha(nome_planilha="nome exato")')
    return aba.get_all_records()


def achar_logo(logo="logo.png"):
    """Usa logo.png; se não existir, pega qualquer arquivo Logo*.png da pasta."""
    import glob
    if os.path.exists(logo):
        return logo
    candidatos = glob.glob("Logo*.png") + glob.glob("logo*.png")
    if candidatos:
        print(f"Usando a logo: {candidatos[0]}")
        return candidatos[0]
    raise SystemExit("Não encontrei a logo. Envie o arquivo da logo para a pasta do notebook.")


def testar_planilha(limite=3, nome_planilha="AllWorld Ofertas", logo="logo.png", pasta="saida"):
    """Gera feed + story das primeiras linhas da planilha para conferência."""
    os.makedirs(pasta, exist_ok=True)
    logo = achar_logo(logo)
    linhas = ler_planilha(nome_planilha)[:limite]
    for i, linha in enumerate(linhas, start=2):
        nome = linha.get("Nome do produto")
        preco = linha.get("Preço")
        link = linha.get("Link de afiliado")
        print(f"\nLinha {i}: {nome}")
        foto = obter_foto(link, f"{pasta}/foto_{i}.jpg")
        if not foto:
            print("   pulando esta linha")
            continue
        gerar_post_individual(nome, preco, foto, f"{pasta}/feed_{i}.jpg", logo)
        gerar_story(nome, preco, foto, f"{pasta}/story_{i}.jpg", logo, link)
        print(f"   gerado: {pasta}/feed_{i}.jpg e {pasta}/story_{i}.jpg")


# ------------------------------------------------- preparar a planilha (categorias)
# Nomes tirados do menu de categorias do Mercado Livre.
CATEGORIAS = [
    "Celulares e Telefones", "Games", "Informática", "Eletrônicos, Áudio e Vídeo",
    "Televisores", "Câmeras e Acessórios", "Eletrodomésticos", "Casa e Móveis",
    "Ferramentas", "Construção", "Esportes e Fitness", "Beleza e Cuidado Pessoal",
    "Saúde", "Moda", "Bebês", "Brinquedos", "Pet Shop", "Acessórios para Veículos",
    "Supermercado", "Livros", "Indústria e Comércio", "Para seu Negócio",
    "Produtos Sustentáveis", "Outros",
]
STATUS_INSTAGRAM = ["Pendente", "Postado", "Erro"]


def _lista_suspensa(aba, coluna_idx, valores, linhas=1000):
    return {"setDataValidation": {
        "range": {"sheetId": aba.id, "startRowIndex": 1, "endRowIndex": linhas,
                  "startColumnIndex": coluna_idx, "endColumnIndex": coluna_idx + 1},
        "rule": {"condition": {"type": "ONE_OF_LIST",
                               "values": [{"userEnteredValue": v} for v in valores]},
                 "showCustomUi": True, "strict": False}}}


def preparar_planilha(nome="AllWorld Ofertas", aba=None):
    """Configura as listas suspensas pelos nomes dos cabeçalhos."""

    if aba is None:
        import os
        import json
        import gspread

        gc = gspread.service_account_from_dict(
            json.loads(os.environ["GOOGLE_CREDENTIALS"])
        )
        aba = gc.open(nome).sheet1

    colunas = aba.row_values(1)

    obrigatorias = ["Categoria", "Instagram", "Data Instagram"]

    for titulo in obrigatorias:
        if colunas.count(titulo) != 1:
            raise SystemExit(
                f"Cabeçalho ausente ou duplicado: {titulo}"
            )

    col_categoria = colunas.index("Categoria")
    col_instagram = colunas.index("Instagram")

    aba.spreadsheet.batch_update({
        "requests": [
            _lista_suspensa(
                aba, col_categoria, CATEGORIAS,
                linhas=aba.row_count
            ),
            _lista_suspensa(
                aba, col_instagram, STATUS_INSTAGRAM,
                linhas=aba.row_count
            ),
        ]
    })

    print("Listas suspensas configuradas com sucesso!")


# ------------------------------------------------- carrossel por categoria + legenda
import unicodedata
from gerar_post import formatar_preco, gerar_carrossel

AVISO = ("⚠️ Preços sujeitos a alteração. Links de afiliado oficiais do "
         "Mercado Livre: podemos receber comissão.")
HASHTAGS_BASE = "#ofertas #mercadolivre #promoção #desconto #achadinhos #allworldofertas"
LIMITE_LEGENDA = 2200  # limite do Instagram


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn")


def _preco_txt(preco):
    reais, cent = formatar_preco(preco)
    return f"R$ {reais},{cent}"


def linhas_pendentes(linhas):
    """Linhas da planilha ainda não postadas no Instagram (com o número da linha)."""
    saida = []
    for i, l in enumerate(linhas, start=2):
        if not l.get("Link de afiliado") or not l.get("Nome do produto"):
            continue
        if str(l.get("Instagram", "")).strip().lower() == "postado":
            continue
        saida.append({**l, "linha": i})
    return saida


def escolher_categoria(pendentes, minimo=3):
    """Categoria com mais produtos pendentes (precisa de pelo menos `minimo`)."""
    contagem = {}
    for p in pendentes:
        c = str(p.get("Categoria", "")).strip()
        if c:
            contagem[c] = contagem.get(c, 0) + 1
    if not contagem:
        return None
    cat, n = max(contagem.items(), key=lambda kv: kv[1])
    return cat if n >= minimo else None


def montar_legenda_carrossel(categoria, itens, incluir_links=True):
    def montar(com_links):
        linhas = [f"🔥 Ofertas em {categoria} no Mercado Livre!", ""]
        for n, it in enumerate(itens, start=1):
            nome = it["nome"] if len(it["nome"]) <= 70 else it["nome"][:67].rstrip() + "..."
            linhas += [f"{n}) {nome}", f"💰 {_preco_txt(it['preco'])}"]
            if com_links:
                linhas.append(f"🛒 {it['link']}")
            linhas.append("")
        tag = "#" + _sem_acento(categoria).lower().replace(" ", "").replace(",", "")
        linhas += ["👆 Todos os links também estão no link da bio.", "", AVISO, "",
                   f"{HASHTAGS_BASE} {tag}"]
        return "\n".join(linhas)

    legenda = montar(incluir_links)
    if len(legenda) > LIMITE_LEGENDA:
        legenda = montar(False)
    return legenda


def montar_legenda_individual(nome, preco, link, incluir_link=True):
    linhas = ["🔥 ACHADINHO ALLWORLD OFERTAS!", "", f"📦 {nome}", f"💰 Por apenas {_preco_txt(preco)}"]
    if incluir_link:
        linhas += ["", f"🛒 Compre pelo Mercado Livre: {link}"]
    linhas += ["", "👆 Link também no perfil (link da bio).", "", AVISO, "", HASHTAGS_BASE]
    return "\n".join(linhas)[:LIMITE_LEGENDA]


def testar_carrossel(
    categoria=None,
    max_itens=8,
    nome_planilha="AllWorld Ofertas",
    logo="logo.png",
    pasta="saida"
):
    os.makedirs(pasta, exist_ok=True)
    logo = achar_logo(logo)

    pend = [
        p for p in linhas_pendentes(
            ler_planilha(nome_planilha)
        )
        if p.get("Preço")
        and str(p.get("Instagram", "")).strip().lower()
        in ("", "pendente")
    ]

    categoria = categoria or escolher_categoria(
        pend, minimo=8
    )

    if not categoria:
        print("Aguardando 8 produtos da mesma categoria.")
        return None

    escolhidos = [
        p for p in pend
        if str(p.get("Categoria", "")).strip() == categoria
    ]

    itens = []
    links_usados = set()

    for p in escolhidos:
        link = p["Link de afiliado"]

        if link in links_usados:
            continue

        try:
            foto = obter_foto(
                link,
                f"{pasta}/foto_{p['linha']}.jpg"
            )
        except (requests.RequestException, OSError):
            continue

        if not foto:
            continue

        itens.append({
            "nome": p["Nome do produto"],
            "preco": p["Preço"],
            "foto": foto,
            "link": link,
            "linha": p["linha"]
        })

        links_usados.add(link)

        if len(itens) == 8:
            break

    if len(itens) != 8:
        print("Aguardando 8 produtos com fotos.")
        return None

    pasta_c = f"{pasta}/carrossel"

    arquivos = gerar_carrossel(
        itens,
        f"Ofertas em {categoria}",
        "SELEÇÃO DO DIA",
        pasta_c,
        logo
    )

    if len(arquivos) != 10:
        raise RuntimeError("Carrossel incompleto.")

    legenda = montar_legenda_carrossel(
        categoria, itens
    )

    with open(
        f"{pasta_c}/legenda.txt",
        "w",
        encoding="utf-8"
    ) as f:
        f.write(legenda)

    print(f"Carrossel de {categoria} gerado com sucesso!")

    return {
        "arquivos": arquivos,
        "legenda": legenda,
        "itens": itens,
        "categoria": categoria
    }
def preparar_proxima_oferta(
    nome_planilha="AllWorld Ofertas",
    logo="logo.png",
    pasta="saida"
):
    os.makedirs(pasta, exist_ok=True)
    logo = achar_logo(logo)

    pendentes = linhas_pendentes(
        ler_planilha(nome_planilha)
    )

    for produto in pendentes:
        linha = produto["linha"]
        nome = produto["Nome do produto"]
        preco = produto.get("Preço")
        link = produto["Link de afiliado"]

        if not preco:
            continue

        foto = obter_foto(
            link, f"{pasta}/foto_{linha}.jpg"
        )

        if not foto:
            continue

        feed = f"{pasta}/feed_{linha}.jpg"
        story = f"{pasta}/story_{linha}.jpg"

        gerar_post_individual(
            nome, preco, foto, feed, logo
        )

        gerar_story(
            nome, preco, foto, story, logo, link
        )

        legenda = montar_legenda_individual(
            nome, preco, link
        )

        print(f"Oferta preparada: {nome}")

        return {
            "linha": linha,
            "nome": nome,
            "link": link,
            "feed": feed,
            "story": story,
            "legenda": legenda
        }

    print("Nenhuma oferta disponivel.")
    return None
