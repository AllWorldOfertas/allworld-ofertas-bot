
import os
import json
import requests
import gspread

from datetime import datetime
from zoneinfo import ZoneInfo

from fluxo_instagram import obter_foto, achar_logo
from gerar_post import gerar_post_individual, formatar_preco


def publicar_facebook():
    token = os.environ["FACEBOOK_PAGE_ACCESS_TOKEN"]
    pagina = os.environ["FACEBOOK_PAGE_ID"]

    gc = gspread.service_account_from_dict(
        json.loads(os.environ["GOOGLE_CREDENTIALS"])
    )

    aba = gc.open("All World Ofertas").sheet1

    colunas = aba.row_values(1)
    col_status = colunas.index("Facebook") + 1
    col_data = colunas.index("Data Facebook") + 1
    col_link = colunas.index("Link de afiliado") + 1

    produtos = aba.get_all_records()

    os.makedirs("saida_facebook", exist_ok=True)

    logo = achar_logo()

    for linha, produto in enumerate(produtos, start=2):

        status = str(
            produto.get("Facebook", "")
        ).strip().lower()

        if status not in ("", "pendente"):
            continue

        nome = produto.get("Nome do produto")
        preco = produto.get("Preço")
        link = produto.get("Link de afiliado")

        if not nome or not preco or not link:
            continue

        print(f"Preparando oferta: {nome}")

        foto = obter_foto(
            link,
            f"saida_facebook/foto_{linha}.jpg"
        )

        if not foto:
            continue

        arte = f"saida_facebook/feed_{linha}.jpg"

        gerar_post_individual(
            nome, preco, foto, arte, logo
        )

        reais, centavos = formatar_preco(preco)

        legenda = (
            "🔥 ACHADINHO ALL WORLD OFERTAS!\n\n"
            f"📦 {nome}\n"
            f"💰 Por apenas R$ {reais},{centavos}\n\n"
            f"🛒 Compre pelo Mercado Livre:\n{link}\n\n"
            "⚠️ Preço sujeito a alteração.\n"
            "Link de afiliado: podemos receber comissão.\n\n"
            "#ofertas #mercadolivre #promocao "
            "#achadinhos #allworldofertas"
        )

        if aba.cell(linha, col_link).value != link:
            raise SystemExit("A linha da oferta mudou.")

        status_atual = str(
            aba.cell(linha, col_status).value or ""
        ).strip().lower()

        if status_atual not in ("", "pendente"):
            raise SystemExit("Oferta não está pendente.")

        aba.update_cell(
            linha, col_status, "Publicando"
        )

        try:
            with open(arte, "rb") as imagem:
                resposta = requests.post(
                    f"https://graph.facebook.com/{pagina}/photos",
                    headers={
                        "Authorization": f"Bearer {token}"
                    },
                    files={
                        "source": ("oferta.jpg", imagem, "image/jpeg")
                    },
                    data={
                        "message": legenda,
                        "published": "true"
                    },
                    timeout=120
                )

            resultado = resposta.json()

        except (requests.RequestException, ValueError):
            raise SystemExit(
                "Resultado incerto. Confira a página antes de repetir."
            )

        if not resposta.ok or not resultado.get("id"):
            erro = resultado.get("error", {})

            print(
                "Erro Facebook:",
                resposta.status_code,
                erro.get("code")
            )

            raise SystemExit(
                "Confira a publicação antes de redefinir o status."
            )

        print("Publicação realizada:", resultado["id"])

        if aba.cell(linha, col_link).value != link:
            raise SystemExit(
                "Publicado, mas a linha mudou. Confira a planilha."
            )

        data = datetime.now(
            ZoneInfo("America/Sao_Paulo")
        ).strftime("%d/%m/%Y %H:%M")

        aba.update_cell(linha, col_data, data)
        aba.update_cell(linha, col_status, "Postado")

        print("Facebook publicado com sucesso!")
        print("Planilha atualizada!")

        return

    print("Nenhuma oferta pendente no Facebook.")


if __name__ == "__main__":
    publicar_facebook()
