# Arquitetura

Eu desenhei o pipeline em quatro etapas com fronteira clara entre elas: ingestão, limpeza com validação, carga transacional e relatório. Cada etapa pode ser lida e testada sem depender da seguinte.

## Fluxo

1. Ingestão. Eu leio o CSV de clientes e o XLSX de vendas com pandas, sempre com tipo objeto e sem interpretar texto vazio como nulo da biblioteca. Assim, quem decide o que é data, moeda e quantidade sou eu, com regra escrita, e não a inferência automática. Coluna obrigatória ausente para a execução na hora, com o nome da coluna na mensagem de erro.
2. Limpeza e validação. As funções puras de `limpeza.py` normalizam texto, data, moeda, quantidade, e-mail e canal. O `pipeline.py` aplica as regras de negócio linha a linha, na ordem da planilha, e registra a linha real do arquivo em cada rejeição. A numeração começa em 2 porque a linha 1 é o cabeçalho, que é como a pessoa enxerga a planilha aberta.
3. Carga. Eu crio o banco a partir de `sql/schema.sql`, ligo a checagem de chave estrangeira e carrego clientes, vendas, rejeições e a execução dentro de uma transação. Se algo falhar no meio, nada fica pela metade.
4. Relatório. Eu gero JSON e HTML a partir das contagens da execução e de conferência feita no próprio SQL, incluindo receita somada e vendas órfãs.

## Decisões e o motivo de cada uma

### Regra declarada em vez de adivinhação

Data entra somente em dia, mês e ano com barra, ano, mês e dia com hífen, dia, mês e ano com hífen e ano, mês e dia com barra. Eu não uso conversor que adivinha se o primeiro número é dia ou mês, porque adivinhação em data de venda vira relatório errado com cara de certo. Data fora da lista ou inexistente no calendário é rejeitada com motivo.

Moeda segue uma regra só. Com vírgula, o formato é brasileiro e o ponto separa milhar. Sem vírgula, o ponto é separador decimal. Eu converto com decimal exato e guardo centavos inteiros. Valor com mais de duas casas decimais é rejeitado, porque arredondar dinheiro em silêncio também é inventar número.

### Rejeitar é diferente de descartar

Eu não apago linha ruim. Cada rejeição vai para a tabela `rejeicoes` com origem, linha, código, motivo e o registro original completo em JSON. Quem recebe o relatório sabe exatamente o que corrigir na planilha de origem. O duplicado exato é o único caso removido sem rejeição, e mesmo ele é contado no relatório.

### Duplicado exato e chave conflitante

Se a mesma chave volta com o mesmo conteúdo já normalizado, é duplicado exato. Se volta com conteúdo diferente, é conflito e a linha posterior é rejeitada. Eu mantenho a primeira ocorrência de forma determinística e deixo o conflito visível para decisão humana. Essa escolha é simples de explicar e de auditar. Se a regra de um cliente for manter a última ocorrência, a mudança é local e os testes apontam o efeito.

### Defesa em duas camadas

A validação em Python dá motivo legível para cada rejeição. As restrições do SQL garantem que nem um erro futuro no código grave quantidade negativa, valor não positivo, canal fora da lista, e-mail repetido ou venda sem cliente. Um teste tenta inserir quantidade negativa direto no SQL e exige a recusa do banco.

### Idempotência

Eu uso inserção com atualização em conflito nas chaves de negócio e na chave composta das rejeições. O identificador da execução é a impressão digital do conteúdo dos dois arquivos. Rodar os mesmos arquivos de novo produz o mesmo banco e o mesmo relatório. Isso importa porque pipeline de verdade é reexecutado após falha, e reexecução não pode duplicar receita.

### Dependências mínimas

Eu uso pandas para ingestão e openpyxl para ler XLSX. Banco, linha de comando, JSON, HTML e testes vêm da biblioteca padrão do Python. Menos dependência significa menos superfície de quebra para quem for reproduzir.

## Modelo de dados

- `clientes`: código interno como chave, nome, e-mail único, cidade, estado com duas letras e data de cadastro em padrão ISO.
- `vendas`: código como chave, chave estrangeira para o cliente, data em padrão ISO, produto, quantidade positiva, valor unitário em centavos, canal dentro da lista declarada e valor total em coluna gerada pelo banco.
- `rejeicoes`: origem, linha, código, motivo e registro original.
- `execucoes`: impressão digital dos arquivos e as contagens da carga.

Eu criei índices para venda por cliente, venda por data, cliente por estado e rejeição por motivo, que são os cortes das consultas de conferência.

## Limitações honestas

- A carga não apaga registros que sumiram da planilha. Apagamento exige regra de negócio combinada e, no desenho atual, a receita conferida no SQL reflete o banco inteiro. Na demonstração o banco nasce dos arquivos gerados, então as contagens fecham com as fontes.
- O SQLite atende reprodução local e operação de um processo por vez. Concorrência de vários usuários pede PostgreSQL.
- Eu confiro formato de e-mail e sigla de estado. Eu não confiro existência da caixa de e-mail nem município contra base oficial.
- A leitura carrega o arquivo inteiro na memória. Para arquivo de milhões de linhas, eu processo em blocos e mantenho as mesmas regras.
- O canal aceito é uma lista fechada. Canal novo entra por decisão no código e no esquema, nunca por texto livre.
- Não há dado pessoal neste projeto. Em operação real, eu aplico minimização, acesso controlado e as obrigações da LGPD antes de qualquer carga.
