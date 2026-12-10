"""Gerador determinístico de demonstração. Sem aleatoriedade e sem dado real."""
from pathlib import Path

import pandas as pd

CIDADES = [("São José dos Campos", "SP"), ("Campinas", "SP"), ("Mogi das Cruzes", "SP"),
           ("Niterói", "RJ"), ("Balneário Camboriú", "SC"), ("Belo Horizonte", "MG")]
PRODUTOS = ["Plano Essencial", "Plano Avançado", "Consultoria de Dados", "Suporte Mensal"]
CANAIS = ["WHATSAPP", "site", "indicação", "Loja"]


def _data(dia: int, mes: int, estilo: int) -> str:
    return [f"{dia:02d}/{mes:02d}/2026", f"2026-{mes:02d}-{dia:02d}",
            f"{dia:02d}-{mes:02d}-2026", f"2026/{mes:02d}/{dia:02d}"][estilo % 4]


def gerar_demo(saida: Path) -> tuple[Path, Path]:
    saida.mkdir(parents=True, exist_ok=True)
    clientes = []
    for i in range(1, 31):
        cidade, uf = CIDADES[(i - 1) % len(CIDADES)]
        nome = f"Empresa Fictícia {i:02d}"
        email = f"contato{i:02d}@empresa-ficticia.example"
        if i % 3 == 0:
            nome, email = f"  {nome.upper()}  ", email.upper()
        if i % 5 == 0:
            cidade = f" {cidade.lower()} "
        clientes.append({"codigo_cliente": f" CLI-{i:03d} " if i % 4 == 0 else f"CLI-{i:03d}",
                         "nome": nome, "email": email, "cidade": cidade,
                         "estado": uf.lower() if i % 2 == 0 else uf,
                         "data_cadastro": _data((i % 27) + 1, (i % 9) + 1, i)})
    clientes += [dict(clientes[0]), dict(clientes[1]),
                 {**clientes[2], "nome": "Nome Conflitante Fictício"},
                 {"codigo_cliente": "CLI-901", "nome": "Sem Email Válido", "email": "nao-e-email", "cidade": "Campinas", "estado": "SP", "data_cadastro": "01/10/2026"},
                 {"codigo_cliente": "CLI-902", "nome": "Email Quebrado", "email": "a@b", "cidade": "Campinas", "estado": "SP", "data_cadastro": "2026-10-01"},
                 {"codigo_cliente": "CLI-903", "nome": "", "email": "semnome@empresa-ficticia.example", "cidade": "Campinas", "estado": "SP", "data_cadastro": "01/10/2026"},
                 {"codigo_cliente": "CLI-904", "nome": "Estado Errado", "email": "uf@empresa-ficticia.example", "cidade": "Campinas", "estado": "XX", "data_cadastro": "01/10/2026"},
                 {"codigo_cliente": "CLI-905", "nome": "Data Errada", "email": "data@empresa-ficticia.example", "cidade": "Campinas", "estado": "SP", "data_cadastro": "31/02/2026"}]

    vendas = []
    for i in range(1, 91):
        reais = 100 + (i * 37) % 1400
        centavos = (i * 13) % 100
        if i % 3 == 0:
            valor = f"R$ {reais:,}".replace(",", ".") + f",{centavos:02d}"
        elif i % 3 == 1:
            valor = f"{reais},{centavos:02d}"
        else:
            valor = f"{reais}.{centavos:02d}"
        produto = PRODUTOS[(i - 1) % len(PRODUTOS)]
        vendas.append({"codigo_venda": f"VEN-{i:04d}", "codigo_cliente": f"CLI-{((i - 1) % 30) + 1:03d}",
                       "data_venda": _data((i % 27) + 1, (i % 11) + 1, i + 1),
                       "produto": f"  {produto.upper()} " if i % 4 == 0 else produto,
                       "quantidade": str((i % 4) + 1), "valor_unitario": valor, "canal": CANAIS[(i - 1) % 4]})
    base = {"codigo_cliente": "CLI-001", "data_venda": "10/11/2026", "produto": "Plano Essencial",
            "quantidade": "1", "valor_unitario": "R$ 500,00", "canal": "site"}
    vendas += [dict(vendas[0]), dict(vendas[1]), {**vendas[2], "quantidade": "9"},
               {"codigo_venda": "VEN-9001", **base, "quantidade": "-2"},
               {"codigo_venda": "VEN-9002", **base, "quantidade": "0"},
               {"codigo_venda": "VEN-9003", **base, "quantidade": ""},
               {"codigo_venda": "VEN-9004", **base, "valor_unitario": "grátis?"},
               {"codigo_venda": "VEN-9005", **base, "codigo_cliente": "CLI-999"},
               {"codigo_venda": "VEN-9006", **base, "data_venda": "32/13/2026"},
               {"codigo_venda": "VEN-9007", **base, "produto": "  "}]
    caminho_c, caminho_v = saida / "clientes_sujos.csv", saida / "vendas_sujas.xlsx"
    pd.DataFrame(clientes).to_csv(caminho_c, index=False)
    pd.DataFrame(vendas).to_excel(caminho_v, index=False)
    return caminho_c, caminho_v
