PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS clientes (
    codigo_cliente TEXT PRIMARY KEY,
    nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
    email TEXT NOT NULL UNIQUE CHECK (email LIKE '%_@_%._%'),
    cidade TEXT NOT NULL,
    estado TEXT NOT NULL CHECK (length(estado) = 2),
    data_cadastro TEXT NOT NULL CHECK (date(data_cadastro) IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS vendas (
    codigo_venda TEXT PRIMARY KEY,
    codigo_cliente TEXT NOT NULL REFERENCES clientes(codigo_cliente),
    data_venda TEXT NOT NULL CHECK (date(data_venda) IS NOT NULL),
    produto TEXT NOT NULL CHECK (length(trim(produto)) > 0),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    valor_unitario_centavos INTEGER NOT NULL CHECK (valor_unitario_centavos > 0),
    canal TEXT NOT NULL CHECK (canal IN ('WhatsApp', 'Site', 'Indicação', 'Loja')),
    valor_total_centavos INTEGER GENERATED ALWAYS AS (quantidade * valor_unitario_centavos) STORED
);

CREATE TABLE IF NOT EXISTS rejeicoes (
    origem TEXT NOT NULL,
    linha INTEGER NOT NULL,
    codigo TEXT,
    motivo TEXT NOT NULL,
    registro_original TEXT NOT NULL,
    PRIMARY KEY (origem, linha, motivo)
);

CREATE TABLE IF NOT EXISTS execucoes (
    execucao_id TEXT PRIMARY KEY,
    clientes_lidos INTEGER NOT NULL,
    clientes_aceitos INTEGER NOT NULL,
    vendas_lidas INTEGER NOT NULL,
    vendas_aceitas INTEGER NOT NULL,
    rejeicoes INTEGER NOT NULL,
    duplicados_removidos INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_vendas_cliente ON vendas(codigo_cliente);
CREATE INDEX IF NOT EXISTS idx_vendas_data ON vendas(data_venda);
CREATE INDEX IF NOT EXISTS idx_clientes_estado ON clientes(estado);
CREATE INDEX IF NOT EXISTS idx_rejeicoes_motivo ON rejeicoes(motivo);
