"""Pipeline ETL: ingestão, limpeza auditável, carga SQLite e relatório."""
from __future__ import annotations

import hashlib
import html
import json
import sqlite3
from collections import Counter
from pathlib import Path

import pandas as pd

from .limpeza import (UFS, email_valido, normalizar_canal, parse_data,
                      parse_moeda_centavos, parse_quantidade, texto_limpo, titulo)

COL_CLIENTES = ["codigo_cliente", "nome", "email", "cidade", "estado", "data_cadastro"]
COL_VENDAS = ["codigo_venda", "codigo_cliente", "data_venda", "produto", "quantidade", "valor_unitario", "canal"]
WHATSAPP = "https://wa.me/5512996262600"


def _ler(caminho: Path, colunas: list[str]) -> pd.DataFrame:
    if caminho.suffix.lower() == ".csv":
        df = pd.read_csv(caminho, dtype=object, keep_default_na=False)
    elif caminho.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(caminho, dtype=object, keep_default_na=False)
    else:
        raise ValueError(f"Formato não suportado: {caminho.suffix}")
    df.columns = [texto_limpo(c).lower() for c in df.columns]
    faltando = [c for c in colunas if c not in df.columns]
    if faltando:
        raise ValueError(f"Colunas obrigatórias ausentes em {caminho.name}: {', '.join(faltando)}")
    return df[colunas]


def _correcoes(bruto: dict, limpo: dict, contador: Counter) -> None:
    for campo, valor in limpo.items():
        original = bruto.get(campo, "")
        if str(original) != str(valor):
            if campo in {"data_cadastro", "data_venda"}:
                contador["datas_normalizadas_para_iso"] += 1
            elif campo == "valor_unitario_centavos":
                contador["valores_monetarios_convertidos"] += 1
            elif campo == "email":
                contador["emails_normalizados"] += 1
            elif campo == "canal":
                contador["canais_normalizados"] += 1
            else:
                contador["textos_com_espacos_ou_caixa_corrigidos"] += 1


def _validar_clientes(df):
    aceitos, rejeicoes, correcoes, duplicados = [], [], Counter(), 0
    vistos: dict[str, dict] = {}
    emails: set[str] = set()
    for indice, linha in enumerate(df.to_dict("records"), start=2):
        limpo = {
            "codigo_cliente": texto_limpo(linha["codigo_cliente"]).upper(),
            "nome": titulo(linha["nome"]),
            "email": texto_limpo(linha["email"]).lower(),
            "cidade": titulo(linha["cidade"]),
            "estado": texto_limpo(linha["estado"]).upper(),
            "data_cadastro": parse_data(linha["data_cadastro"]) or "",
        }
        motivo = None
        if not limpo["codigo_cliente"]:
            motivo = "codigo_ausente"
        elif not limpo["nome"]:
            motivo = "nome_ausente"
        elif not email_valido(limpo["email"]):
            motivo = "email_invalido"
        elif not limpo["cidade"]:
            motivo = "cidade_ausente"
        elif limpo["estado"] not in UFS:
            motivo = "estado_invalido"
        elif not limpo["data_cadastro"]:
            motivo = "data_invalida"
        elif limpo["codigo_cliente"] in vistos:
            if vistos[limpo["codigo_cliente"]] == limpo:
                duplicados += 1
                continue
            motivo = "chave_duplicada_conflitante"
        elif limpo["email"] in emails:
            motivo = "email_duplicado"
        if motivo:
            rejeicoes.append(_rejeicao("clientes", indice, limpo["codigo_cliente"], motivo, linha))
            continue
        _correcoes(linha, limpo, correcoes)
        vistos[limpo["codigo_cliente"]] = limpo
        emails.add(limpo["email"])
        aceitos.append(limpo)
    return aceitos, rejeicoes, correcoes, duplicados


def _validar_vendas(df, codigos_clientes: set[str]):
    aceitos, rejeicoes, correcoes, duplicados = [], [], Counter(), 0
    vistos: dict[str, dict] = {}
    for indice, linha in enumerate(df.to_dict("records"), start=2):
        quantidade = parse_quantidade(linha["quantidade"])
        centavos = parse_moeda_centavos(linha["valor_unitario"])
        limpo = {
            "codigo_venda": texto_limpo(linha["codigo_venda"]).upper(),
            "codigo_cliente": texto_limpo(linha["codigo_cliente"]).upper(),
            "data_venda": parse_data(linha["data_venda"]) or "",
            "produto": titulo(linha["produto"]),
            "quantidade": quantidade,
            "valor_unitario_centavos": centavos,
            "canal": normalizar_canal(linha["canal"]) or "",
        }
        motivo = None
        if not limpo["codigo_venda"]:
            motivo = "codigo_ausente"
        elif limpo["codigo_cliente"] not in codigos_clientes:
            motivo = "cliente_desconhecido"
        elif not limpo["data_venda"]:
            motivo = "data_invalida"
        elif not limpo["produto"]:
            motivo = "produto_ausente"
        elif quantidade is None:
            motivo = "quantidade_invalida"
        elif quantidade <= 0:
            motivo = "quantidade_nao_positiva"
        elif centavos is None:
            motivo = "valor_invalido"
        elif centavos <= 0:
            motivo = "valor_nao_positivo"
        elif not limpo["canal"]:
            motivo = "canal_invalido"
        elif limpo["codigo_venda"] in vistos:
            if vistos[limpo["codigo_venda"]] == limpo:
                duplicados += 1
                continue
            motivo = "chave_duplicada_conflitante"
        if motivo:
            rejeicoes.append(_rejeicao("vendas", indice, limpo["codigo_venda"], motivo, linha))
            continue
        bruto = dict(linha)
        bruto["valor_unitario_centavos"] = linha["valor_unitario"]
        _correcoes(bruto, limpo, correcoes)
        vistos[limpo["codigo_venda"]] = limpo
        aceitos.append(limpo)
    return aceitos, rejeicoes, correcoes, duplicados


def _rejeicao(origem, linha, codigo, motivo, registro):
    return {"origem": origem, "linha": linha, "codigo": codigo or None, "motivo": motivo,
            "registro_original": json.dumps({k: str(v) for k, v in registro.items()}, ensure_ascii=False, sort_keys=True)}


def _schema() -> str:
    for pai in [*Path(__file__).resolve().parents, Path.cwd()]:
        candidato = pai / "sql" / "schema.sql"
        if candidato.exists():
            return candidato.read_text(encoding="utf-8")
    raise FileNotFoundError("sql/schema.sql não encontrado")


def executar(clientes: Path, vendas: Path, banco: Path, saida: Path) -> dict:
    df_c, df_v = _ler(clientes, COL_CLIENTES), _ler(vendas, COL_VENDAS)
    clientes_ok, rej_c, cor_c, dup_c = _validar_clientes(df_c)
    vendas_ok, rej_v, cor_v, dup_v = _validar_vendas(df_v, {c["codigo_cliente"] for c in clientes_ok})
    rejeicoes = rej_c + rej_v
    execucao_id = hashlib.sha256(clientes.read_bytes() + b"\0" + vendas.read_bytes()).hexdigest()[:16]
    banco.parent.mkdir(parents=True, exist_ok=True)
    saida.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(banco) as con:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript(_schema())
        with con:
            con.executemany(
                """INSERT INTO clientes VALUES (:codigo_cliente,:nome,:email,:cidade,:estado,:data_cadastro)
                   ON CONFLICT(codigo_cliente) DO UPDATE SET nome=excluded.nome,email=excluded.email,
                   cidade=excluded.cidade,estado=excluded.estado,data_cadastro=excluded.data_cadastro""", clientes_ok)
            con.executemany(
                """INSERT INTO vendas (codigo_venda,codigo_cliente,data_venda,produto,quantidade,valor_unitario_centavos,canal)
                   VALUES (:codigo_venda,:codigo_cliente,:data_venda,:produto,:quantidade,:valor_unitario_centavos,:canal)
                   ON CONFLICT(codigo_venda) DO UPDATE SET codigo_cliente=excluded.codigo_cliente,data_venda=excluded.data_venda,
                   produto=excluded.produto,quantidade=excluded.quantidade,
                   valor_unitario_centavos=excluded.valor_unitario_centavos,canal=excluded.canal""", vendas_ok)
            con.executemany(
                """INSERT INTO rejeicoes VALUES (:origem,:linha,:codigo,:motivo,:registro_original)
                   ON CONFLICT(origem,linha,motivo) DO UPDATE SET codigo=excluded.codigo,
                   registro_original=excluded.registro_original""", rejeicoes)
            con.execute("INSERT OR REPLACE INTO execucoes VALUES (?,?,?,?,?,?,?)",
                        (execucao_id, len(df_c), len(clientes_ok), len(df_v), len(vendas_ok), len(rejeicoes), dup_c + dup_v))
        receita = con.execute("SELECT coalesce(sum(valor_total_centavos),0) FROM vendas").fetchone()[0]
        orfas = con.execute("""SELECT count(*) FROM vendas v LEFT JOIN clientes c
                               ON c.codigo_cliente=v.codigo_cliente WHERE c.codigo_cliente IS NULL""").fetchone()[0]
    relatorio = {
        "execucao_id": execucao_id,
        "fontes": {"clientes": clientes.name, "vendas": vendas.name},
        "clientes": {"lidos": int(len(df_c)), "aceitos": len(clientes_ok), "rejeitados": len(rej_c), "duplicados_removidos": dup_c},
        "vendas": {"lidos": int(len(df_v)), "aceitos": len(vendas_ok), "rejeitados": len(rej_v), "duplicados_removidos": dup_v},
        "correcoes": dict(sorted((cor_c + cor_v).items())),
        "rejeicoes_por_motivo": dict(sorted(Counter(r["motivo"] for r in rejeicoes).items())),
        "rejeicoes": [{k: r[k] for k in ("origem", "linha", "codigo", "motivo")} for r in rejeicoes],
        "conferencia": {"receita_total_centavos": int(receita), "receita_total_reais": round(receita / 100, 2), "vendas_orfas": int(orfas)},
        "dados": "Demonstração 100% fictícia. Nenhum dado de cliente e nenhum documento pessoal.",
    }
    (saida / "relatorio_qualidade.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (saida / "relatorio_qualidade.html").write_text(_html(relatorio), encoding="utf-8")
    return relatorio


def _html(r: dict) -> str:
    receita = f"{r['conferencia']['receita_total_reais']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    linhas = "".join(f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>" for k, v in r["rejeicoes_por_motivo"].items())
    correcoes = "".join(f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>" for k, v in r["correcoes"].items())
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório de qualidade. Luduranoficiall</title>
<style>body{{font-family:system-ui,sans-serif;max-width:880px;margin:40px auto;padding:0 20px;background:#101010;color:#f2ead8}}h1{{color:#d8b25c}}table{{border-collapse:collapse;width:100%;margin:12px 0 28px}}td,th{{border:1px solid #444;padding:9px;text-align:left}}a.botao{{display:inline-block;background:#d8b25c;color:#101010;padding:12px 18px;border-radius:8px;font-weight:700;text-decoration:none}}</style></head>
<body><h1>ETL de planilhas sujas para banco SQL</h1>
<p>Eu construí esta demonstração com dados 100% fictícios. O relatório abaixo vem da execução real do pipeline, sem número digitado à mão.</p>
<p>Clientes: {r['clientes']['lidos']} lidos, {r['clientes']['aceitos']} aceitos, {r['clientes']['rejeitados']} rejeitados e {r['clientes']['duplicados_removidos']} duplicados removidos.</p>
<p>Vendas: {r['vendas']['lidos']} lidas, {r['vendas']['aceitos']} aceitas, {r['vendas']['rejeitados']} rejeitadas e {r['vendas']['duplicados_removidos']} duplicadas removidas.</p>
<p>Conferência no SQL: receita fictícia de R$ {receita} e {r['conferencia']['vendas_orfas']} vendas órfãs.</p>
<h2>Correções aplicadas</h2><table><tr><th>Regra</th><th>Quantidade</th></tr>{correcoes}</table>
<h2>Rejeições por motivo</h2><table><tr><th>Motivo</th><th>Quantidade</th></tr>{linhas}</table>
<p><a class="botao" href="{WHATSAPP}">Falar comigo no WhatsApp</a></p>
</body></html>
"""


def conferir(banco: Path) -> dict:
    with sqlite3.connect(banco) as con:
        con.execute("PRAGMA foreign_keys = ON")
        return {
            "clientes": con.execute("SELECT count(*) FROM clientes").fetchone()[0],
            "vendas": con.execute("SELECT count(*) FROM vendas").fetchone()[0],
            "rejeicoes": con.execute("SELECT count(*) FROM rejeicoes").fetchone()[0],
            "integridade": con.execute("PRAGMA integrity_check").fetchone()[0],
            "chaves_estrangeiras_violadas": len(con.execute("PRAGMA foreign_key_check").fetchall()),
            "receita_por_canal": [{"canal": c, "vendas": n, "receita_reais": round(v / 100, 2)}
                                  for c, n, v in con.execute("SELECT canal,count(*),sum(valor_total_centavos) FROM vendas GROUP BY canal ORDER BY 3 DESC")],
        }
