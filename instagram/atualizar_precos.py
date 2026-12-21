"""Atualiza os preços da planilha All World Ofertas.

Para cada linha, segue o link curto de afiliado (meli.la), lê o preço atual
que o Mercado Livre mostra na página do produto e grava na planilha:
- coluna E (Preço): preço atual
- coluna F (Última atualização de preço): data/hora da consulta
- coluna O (Preço anterior): preço que estava antes, só quando muda

Se um link falhar, a linha fica como está e o erro é impresso.
"""
import html
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import gspread
import requests
from google.oauth2.service_account import Credentials

PLANILHA = "All World Ofertas"
PADRAO_PRECO = re.compile(r'property="og:title" content="([^"]+)"')
PADRAO_VALOR = re.compile(r" - R\$ ([\d.]+(?:,\d{2})?)\s*$")


def buscar_preco(link):
    resposta = requests.get(
        link, timeout=25, headers={"User-Agent": "Mozilla/5.0"}
    )
    resposta.raise_for_status()
    achado = PADRAO_PRECO.search(resposta.text)
    if not achado:
        return None
    titulo = html.unescape(achado.group(1))
    valor = PADRAO_VALOR.search(titulo)
    if not valor:
        return None
    preco = valor.group(1)
    return preco if "," in preco else preco + ",00"


def main():
    credenciais = Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_CREDENTIALS"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    aba = gspread.authorize(credenciais).open(PLANILHA).sheet1
    linhas = aba.get_all_records()
    agora = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime(
        "%d/%m/%Y %H:%M"
    )

    links = [str(l.get("Link de afiliado", "")).strip() for l in linhas]
    with ThreadPoolExecutor(max_workers=6) as executor:
        precos = list(
            executor.map(
                lambda link: _tentar(link), links
            )
        )

    atualizacoes = []
    mudaram = 0
    for indice, (linha, preco) in enumerate(zip(linhas, precos), start=2):
        if not preco:
            print(f"Linha {indice}: não consegui ler o preço, mantido.")
            continue
        novo = f"R$ {preco}"
        antigo = str(linha.get("Preço", "")).strip()
        atualizacoes.append(
            {"range": f"E{indice}:F{indice}", "values": [[novo, agora]]}
        )
        if antigo and antigo != novo:
            mudaram += 1
            atualizacoes.append(
                {"range": f"O{indice}", "values": [[antigo]]}
            )
            print(f"Linha {indice}: {antigo} -> {novo}")

    if "Preço anterior" not in linhas[0]:
        atualizacoes.append(
            {"range": "O1", "values": [["Preço anterior"]]}
        )
    if atualizacoes:
        aba.batch_update(atualizacoes, value_input_option="USER_ENTERED")

    # Histórico: uma linha por produto a cada consulta, para descobrir em
    # qual horário do dia cada produto costuma estar mais barato.
    historico = aba.spreadsheet.worksheet("Histórico de preços")
    hora = datetime.now(ZoneInfo("America/Sao_Paulo")).hour
    registros = [
        [agora, linha.get("Nome do produto", ""), link, f"R$ {preco}", hora]
        for linha, link, preco in zip(linhas, links, precos)
        if preco
    ]
    if registros:
        historico.append_rows(registros, value_input_option="USER_ENTERED")

    # Melhor horário: hora do dia com o menor preço já visto de cada produto.
    def numero(texto):
        limpo = str(texto).replace("R$", "").replace(".", "").replace(",", ".")
        try:
            return float(limpo)
        except ValueError:
            return None

    melhores = {}
    for registro in historico.get_all_records():
        preco = numero(registro.get("Preço"))
        if preco is None:
            continue
        chave = registro.get("Link de afiliado")
        if chave not in melhores or preco < melhores[chave][1]:
            melhores[chave] = (registro.get("Hora do dia"), preco)
    resumo = []
    for indice, link in enumerate(links, start=2):
        if link in melhores:
            hora_melhor, menor = melhores[link]
            resumo.append(
                {
                    "range": f"P{indice}:Q{indice}",
                    "values": [[f"{int(hora_melhor)}h", menor]],
                }
            )
    if resumo:
        aba.batch_update(resumo, value_input_option="USER_ENTERED")
    print(f"Pronto: {len(linhas)} produtos conferidos, {mudaram} mudaram.")


def _tentar(link):
    if not link:
        return None
    try:
        return buscar_preco(link)
    except Exception as erro:
        print(f"Erro em {link}: {erro}")
        return None


if __name__ == "__main__":
    main()
