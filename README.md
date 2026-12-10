# ETL de planilhas sujas para banco SQL

Eu sou Lucas Duran, fundador da Luduranoficiall, e construí este projeto para mostrar como eu transformo planilha bagunçada de operação real em banco SQL confiável, com rastro de cada decisão. O problema é conhecido por qualquer empresa: cliente duplicado, e-mail em caixa alta, data em quatro formatos, valor monetário como texto, quantidade negativa e venda apontando para cliente que não existe. A resposta errada é limpar no olho e perder linha sem saber por quê. A minha resposta é um pipeline com regras declaradas, rejeição motivada e relatório de qualidade gerado pela própria execução.

Todos os dados desta demonstração são 100% fictícios e sujos de propósito. Eu não usei dado de cliente, documento pessoal nem segredo. Os códigos são internos e os e-mails usam o domínio reservado de exemplo.

## Resultado real da demonstração

Eu rodei o pipeline de ponta a ponta e os números abaixo saíram do relatório gerado, sem digitação manual de contagem.

| Fonte | Lidos | Aceitos | Rejeitados | Duplicados removidos |
| --- | ---: | ---: | ---: | ---: |
| Clientes em CSV | 38 | 30 | 6 | 2 |
| Vendas em XLSX | 100 | 90 | 8 | 2 |

Correções aplicadas nos registros aceitos: 90 datas normalizadas para o padrão ISO, 90 valores monetários convertidos de texto para centavos inteiros, 68 canais normalizados, 60 textos com espaços ou caixa corrigidos e 10 e-mails normalizados.

Rejeições por motivo: chave duplicada conflitante 2, data inválida 2, e-mail inválido 2, quantidade não positiva 2, cliente desconhecido 1, estado inválido 1, nome ausente 1, produto ausente 1, quantidade inválida 1 e valor inválido 1. São 14 rejeições no total, cada uma guardada no banco com origem, linha da planilha, código, motivo e registro original.

Conferência direto no SQL: 30 clientes, 90 vendas, 0 vendas órfãs, integridade do banco aprovada e receita fictícia de R$ 164.003,08 somada a partir de centavos inteiros.

## O que este projeto prova tecnicamente

- Ingestão de CSV e de XLSX com pandas, lendo tudo como texto na entrada para eu decidir a conversão, em vez de aceitar a adivinhação de tipo da biblioteca.
- Limpeza e validação com regras explícitas e auditáveis. Data só entra nos quatro formatos declarados. Moeda com vírgula segue a regra brasileira e moeda sem vírgula usa ponto decimal. Valor que eu não consigo interpretar é rejeitado, nunca vira zero em silêncio.
- Distinção entre duplicado exato e chave duplicada conflitante. O primeiro é removido e contado. O segundo é rejeitado com motivo, porque escolher um dos dois sem avisar seria inventar verdade.
- Toda linha tem destino. Lidos é sempre igual a aceitos mais rejeitados mais duplicados removidos, e um teste automatizado cobra essa conta.
- Banco SQLite com SQL de verdade em arquivo próprio: chaves primárias, chave estrangeira, restrições de checagem, coluna gerada de valor total, índices e consultas de conferência prontas.
- Dinheiro em centavos inteiros no banco. Eu não guardo dinheiro em ponto flutuante.
- Carga idempotente por inserção com atualização em conflito, dentro de transação. Rodar de novo com os mesmos arquivos não duplica cliente, venda, rejeição nem execução.
- Relatório de qualidade em JSON para máquina e em HTML para pessoa, gerado pela execução.
- Testes automatizados com a biblioteca padrão, cobrindo limpeza, rejeição, idempotência, integridade, restrição do SQL e relatório.

## Como rodar

Os comandos completos, incluindo ambiente virtual, estão em `docs/instalacao.md`. O caminho curto, já dentro da pasta do projeto e com as dependências instaladas, é este:

```bash
PYTHONPATH=src python3 -m luduran_etl gerar-demo
PYTHONPATH=src python3 -m luduran_etl executar
PYTHONPATH=src python3 -m luduran_etl conferir
python3 -m unittest discover -s tests -v
```

O primeiro comando gera os dados fictícios de forma determinística, sem aleatoriedade. O segundo limpa, valida, carrega em `saida/luduran_etl.db` e gera `saida/relatorio_qualidade.json` e `saida/relatorio_qualidade.html`. O terceiro confere contagens e integridade direto no SQL. O quarto roda os testes.

## Estrutura

```text
luduran-etl-planilhas-sql/
  dados/demo/                 CSV e XLSX fictícios e sujos de propósito
  docs/arquitetura.md         decisões, fluxo, regras e limitações
  docs/instalacao.md          instalação e execução passo a passo
  sql/schema.sql              tabelas, restrições e índices
  sql/consultas_conferencia.sql
  src/luduran_etl/limpeza.py  regras puras de normalização
  src/luduran_etl/pipeline.py ingestão, validação, carga e relatório
  src/luduran_etl/gerador.py  gerador determinístico da demonstração
  src/luduran_etl/cli.py      linha de comando
  tests/                      testes automatizados
  saida/                      banco e relatórios gerados
```

## Limitações honestas

Eu fiz este projeto no tamanho certo da demonstração e digo onde ele para. A carga atualiza quem existe e insere quem é novo, mas não apaga do banco quem sumiu da planilha, porque apagamento automático sem regra de negócio combinada é risco, não recurso. O SQLite é a escolha certa para reproduzir em qualquer máquina sem servidor. Em operação com vários usuários ao mesmo tempo, eu levo o mesmo desenho para PostgreSQL, mantendo regras e relatório. A validação de e-mail confere formato, não existência da caixa. Nome de cidade é normalizado por texto e não é conferido contra base oficial de municípios. Esses limites estão detalhados em `docs/arquitetura.md`.

## Contato

Eu atendo 100% por texto. Quem quiser este tipo de pipeline na própria operação fala comigo direto neste link: https://wa.me/5512996262600 Eu respondo em horário comercial e o escopo é fechado por texto, com contrato e Nota Fiscal.

## Valor para contratar

Eu implanto este ETL auditável na operação do cliente a partir de R$ 1.497. O escopo inicial cobre até duas fontes em CSV ou XLSX, regras de limpeza combinadas, rejeição motivada, banco SQL e relatório de qualidade. Mais fontes, API, ERP, carga incremental, agendamento em servidor ou PostgreSQL em produção sobem o valor conforme o escopo. Contrato PJ, sigilo, LGPD e Nota Fiscal pelo CNPJ MEI 65.222.435/0001-26.
