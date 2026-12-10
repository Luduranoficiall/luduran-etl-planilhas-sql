import argparse
import json
from pathlib import Path

from .gerador import gerar_demo
from .pipeline import conferir, executar


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="luduran-etl", description="ETL auditável de planilhas sujas para SQLite.")
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("gerar-demo", help="Gera CSV e XLSX fictícios e sujos de propósito.")
    p.add_argument("--saida", type=Path, default=Path("dados/demo"))
    p = sub.add_parser("executar", help="Limpa, valida, carrega e gera o relatório de qualidade.")
    p.add_argument("--clientes", type=Path, default=Path("dados/demo/clientes_sujos.csv"))
    p.add_argument("--vendas", type=Path, default=Path("dados/demo/vendas_sujas.xlsx"))
    p.add_argument("--banco", type=Path, default=Path("saida/luduran_etl.db"))
    p.add_argument("--saida", type=Path, default=Path("saida"))
    p = sub.add_parser("conferir", help="Confere contagens e integridade direto no SQL.")
    p.add_argument("--banco", type=Path, default=Path("saida/luduran_etl.db"))
    args = parser.parse_args(argv)
    if args.comando == "gerar-demo":
        print("\n".join(str(p) for p in gerar_demo(args.saida)))
    elif args.comando == "executar":
        print(json.dumps(executar(args.clientes, args.vendas, args.banco, args.saida), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(conferir(args.banco), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
