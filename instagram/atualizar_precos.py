import requests

produto_id = "MLB5245234281"

url = f"https://api.mercadolibre.com/items/{produto_id}"

print("Consultando Mercado Livre...")

resposta = requests.get(url, timeout=30)

print("Status da API:", resposta.status_code)

if resposta.ok:
    produto = resposta.json()

    print("Produto:", produto.get("title"))
    print("Preço atual:", produto.get("price"))
    print("Preço original:", produto.get("original_price"))
    print("Moeda:", produto.get("currency_id"))
else:
    print("Não foi possível consultar o preço.")
    print(resposta.text)
    resposta.raise_for_status()
