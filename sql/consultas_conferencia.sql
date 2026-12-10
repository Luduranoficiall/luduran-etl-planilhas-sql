-- Totais carregados
SELECT 'clientes' AS tabela, count(*) AS registros FROM clientes
UNION ALL SELECT 'vendas', count(*) FROM vendas
UNION ALL SELECT 'rejeicoes', count(*) FROM rejeicoes;

-- Receita por canal, em reais, a partir de centavos inteiros
SELECT canal, count(*) AS vendas,
       round(sum(valor_total_centavos) / 100.0, 2) AS receita_reais
FROM vendas GROUP BY canal ORDER BY receita_reais DESC;

-- Vendas sem cliente. O resultado correto é zero.
SELECT count(*) AS vendas_orfas FROM vendas v
LEFT JOIN clientes c ON c.codigo_cliente = v.codigo_cliente
WHERE c.codigo_cliente IS NULL;

-- Rejeições por motivo
SELECT origem, motivo, count(*) AS total FROM rejeicoes
GROUP BY origem, motivo ORDER BY origem, total DESC, motivo;

-- Clientes com maior receita
SELECT c.codigo_cliente, c.nome, c.estado, count(*) AS vendas,
       round(sum(v.valor_total_centavos) / 100.0, 2) AS receita_reais
FROM clientes c JOIN vendas v ON v.codigo_cliente = c.codigo_cliente
GROUP BY c.codigo_cliente ORDER BY receita_reais DESC LIMIT 10;
