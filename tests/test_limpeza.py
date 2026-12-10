import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from luduran_etl.limpeza import (email_valido, normalizar_canal, parse_data,
                                 parse_moeda_centavos, parse_quantidade, titulo)


class TestLimpeza(unittest.TestCase):
    def test_moeda_brasileira_e_decimal(self):
        self.assertEqual(parse_moeda_centavos("R$ 1.234,56"), 123456)
        self.assertEqual(parse_moeda_centavos("1234.56"), 123456)
        self.assertEqual(parse_moeda_centavos("500,00"), 50000)

    def test_moeda_invalida_nao_vira_zero(self):
        self.assertIsNone(parse_moeda_centavos("grátis?"))
        self.assertIsNone(parse_moeda_centavos(""))
        self.assertIsNone(parse_moeda_centavos("10,999"))

    def test_datas_declaradas(self):
        for texto in ("05/03/2026", "2026-03-05", "05-03-2026", "2026/03/05"):
            self.assertEqual(parse_data(texto), "2026-03-05")
        self.assertIsNone(parse_data("31/02/2026"))
        self.assertIsNone(parse_data("março de 2026"))

    def test_texto_email_canal_e_quantidade(self):
        self.assertEqual(titulo("  SÃO   JOSÉ DOS CAMPOS "), "São José dos Campos")
        self.assertTrue(email_valido("a@empresa.example"))
        self.assertFalse(email_valido("a@b"))
        self.assertEqual(normalizar_canal("INDICACAO"), "Indicação")
        self.assertIsNone(normalizar_canal("telefone"))
        self.assertEqual(parse_quantidade("-2"), -2)
        self.assertIsNone(parse_quantidade("1,5"))


if __name__ == "__main__":
    unittest.main()
