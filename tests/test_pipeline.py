import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from luduran_etl.gerador import gerar_demo
from luduran_etl.pipeline import conferir, executar


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.clientes, self.vendas = gerar_demo(self.raiz / "demo")
        self.banco, self.saida = self.raiz / "banco.db", self.raiz / "saida"
        self.relatorio = executar(self.clientes, self.vendas, self.banco, self.saida)

    def tearDown(self):
        self.tmp.cleanup()

    def test_contagens_reais_da_demo(self):
        self.assertEqual(self.relatorio["clientes"], {"lidos": 38, "aceitos": 30, "rejeitados": 6, "duplicados_removidos": 2})
        self.assertEqual(self.relatorio["vendas"], {"lidos": 100, "aceitos": 90, "rejeitados": 8, "duplicados_removidos": 2})

    def test_toda_linha_tem_destino(self):
        for secao in ("clientes", "vendas"):
            r = self.relatorio[secao]
            self.assertEqual(r["lidos"], r["aceitos"] + r["rejeitados"] + r["duplicados_removidos"])

    def test_motivos_de_rejeicao(self):
        motivos = self.relatorio["rejeicoes_por_motivo"]
        self.assertEqual(motivos["email_invalido"], 2)
        self.assertEqual(motivos["quantidade_nao_positiva"], 2)
        self.assertEqual(motivos["chave_duplicada_conflitante"], 2)
        self.assertEqual(motivos["cliente_desconhecido"], 1)
        self.assertEqual(sum(motivos.values()), 14)

    def test_idempotencia(self):
        antes = conferir(self.banco)
        executar(self.clientes, self.vendas, self.banco, self.saida)
        self.assertEqual(conferir(self.banco), antes)
        with sqlite3.connect(self.banco) as con:
            self.assertEqual(con.execute("SELECT count(*) FROM execucoes").fetchone()[0], 1)

    def test_banco_integro_e_sem_orfas(self):
        c = conferir(self.banco)
        self.assertEqual((c["clientes"], c["vendas"], c["rejeicoes"]), (30, 90, 14))
        self.assertEqual(c["integridade"], "ok")
        self.assertEqual(c["chaves_estrangeiras_violadas"], 0)
        self.assertEqual(self.relatorio["conferencia"]["vendas_orfas"], 0)

    def test_constraint_rejeita_quantidade_negativa_no_sql(self):
        with sqlite3.connect(self.banco) as con:
            con.execute("PRAGMA foreign_keys = ON")
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("INSERT INTO vendas (codigo_venda,codigo_cliente,data_venda,produto,quantidade,valor_unitario_centavos,canal) VALUES ('X','CLI-001','2026-01-01','P',-1,100,'Site')")

    def test_relatorios_gerados_com_whatsapp(self):
        salvo = json.loads((self.saida / "relatorio_qualidade.json").read_text(encoding="utf-8"))
        self.assertEqual(salvo["execucao_id"], self.relatorio["execucao_id"])
        html = (self.saida / "relatorio_qualidade.html").read_text(encoding="utf-8")
        self.assertIn("https://wa.me/5512996262600", html)
        self.assertIn("100% fictícios", html)


if __name__ == "__main__":
    unittest.main()
