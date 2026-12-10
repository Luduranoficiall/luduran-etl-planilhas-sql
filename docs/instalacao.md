# Instalação e execução

Eu testei este projeto com Python 3.12, pandas 2.1.4 e openpyxl 3.1.2. O requisito declarado é Python 3.11 ou mais novo.

## Passo a passo

Dentro da pasta do projeto, eu crio o ambiente virtual e instalo as duas dependências:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Depois eu gero a demonstração, executo o pipeline e confiro o banco:

```bash
PYTHONPATH=src python3 -m luduran_etl gerar-demo
PYTHONPATH=src python3 -m luduran_etl executar
PYTHONPATH=src python3 -m luduran_etl conferir
```

Os arquivos de entrada ficam em `dados/demo/clientes_sujos.csv` e `dados/demo/vendas_sujas.xlsx`. O banco fica em `saida/luduran_etl.db`. O relatório fica em `saida/relatorio_qualidade.json` e em `saida/relatorio_qualidade.html`, que abre em qualquer navegador.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

Eu uso o unittest da biblioteca padrão de propósito. Quem reproduz não precisa instalar ferramenta de teste para conferir o projeto.

## Rodando com outros arquivos

A linha de comando aceita caminhos próprios, mantendo os mesmos nomes de coluna da demonstração:

```bash
PYTHONPATH=src python3 -m luduran_etl executar \
  --clientes caminho/clientes.csv \
  --vendas caminho/vendas.xlsx \
  --banco saida/meu_banco.db \
  --saida saida
```

Colunas de clientes: `codigo_cliente`, `nome`, `email`, `cidade`, `estado` e `data_cadastro`. Colunas de vendas: `codigo_venda`, `codigo_cliente`, `data_venda`, `produto`, `quantidade`, `valor_unitario` e `canal`.

## Consultas de conferência

Com a ferramenta de linha de comando do SQLite instalada, eu rodo as consultas prontas assim:

```bash
sqlite3 saida/luduran_etl.db < sql/consultas_conferencia.sql
```

Sem a ferramenta, o comando `conferir` da linha de comando do projeto já entrega contagens, integridade, chaves estrangeiras e receita por canal.
