import re
import requests

link = "https://meli.la/1UggU1h"

headers = {
    "User-Agent": "Mozilla/5.0"
}

print("Consultando Mercado Livre...")

resposta = requests.get(
    link, headers=headers, timeout=30
)

print("Status:", resposta.status_code)
print("URL final:", resposta.url)

resposta.raise_for_status()

ids = re.findall(r"MLB-?(\d+)", resposta.url)

if not ids:
    print("Não foi possível identificar o anúncio.")
else:
    for numero in dict.fromkeys(ids):
        produto_id = "MLB" + numero

        consulta = requests.get(
            f"https://api.mercadolibre.com/items/{produto_id}",
            timeout=30
        )

        print("ID:", produto_id)
        print("Status da API:", consulta.status_code)

        if consulta.ok:
            produto = consulta.json()
            print("Produto:", produto.get("title"))
            print("Preço atual:", produto.get("price"))
        else:
            print("Não foi possível consultar o preço.")
