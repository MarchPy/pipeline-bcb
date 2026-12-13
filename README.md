# Painel de Indicadores do Banco Central

Pipeline de dados que coleta indicadores econômicos das APIs públicas do Banco Central, guarda em SQLite e mostra em um dashboard interativo.

**Pergunta do projeto:** o mercado acerta o rumo da Selic, e o dólar reage a ela?

## O que o projeto faz

1. **Extrai** dados de três fontes do BCB, com tentativas automáticas em caso de falha.
2. **Armazena** em um banco SQLite, uma tabela por fonte, sem duplicar registros.
3. **Exibe** um dashboard com indicadores e gráficos.

## O que o dashboard mostra

- Cartões com a Selic atual, a variação do dólar em 30 dias e a expectativa do Focus para 2027.
- Selic meta ao longo do tempo.
- Dólar PTAX com média móvel de 30 cotações.
- Curva de juros esperada pelo mercado e como a expectativa mudou ao longo do tempo.
- **Pergunta 1:** erro médio e acerto de direção do Focus, comparando a Selic esperada no início de cada ano com a realizada no fim.
- **Pergunta 2:** variação do dólar após cada mudança da Selic, separando altas e cortes, com janela ajustável.
- Médias mensais de Selic e dólar, como contexto.

Os resultados mudam conforme o período carregado e os dados mais recentes, por isso o painel os calcula na hora, sem conclusões fixas.

## Ferramentas utilizadas

| Categoria | Ferramenta |
|---|---|
| Linguagem | Python 3 |
| Coleta de dados (APIs REST) | requests |
| Fontes de dados | API SGS e API Olinda do Banco Central do Brasil |
| Tratamento e análise | pandas e numpy |
| Banco de dados | SQLite (módulo sqlite3) e SQL |
| Visualização | Plotly |
| Dashboard | Streamlit |
| Ambiente | venv e pip |
| Controle de versão | Git e GitHub |

## Fontes de dados

| Dado | API | Tabela |
|---|---|---|
| Selic meta (série 432) | SGS | `selic_meta` |
| Dólar PTAX (compra e venda) | Olinda, PTAX | `dolar_ptax` |
| Expectativa anual da Selic | Olinda, Expectativas (Focus) | `focus_selic` |

O histórico carregado cobre os últimos 5 anos.

## Estrutura

```
pipeline-bcb/
├── src/
│   ├── fetch_data.py   # requisições às APIs
│   ├── database.py     # criação das tabelas e carga
│   └── dashboard.py    # painel em Streamlit
├── main.py             # executa a coleta
├── requirements.txt
└── .data/              # banco SQLite (não versionado)
```

## Como rodar

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

python main.py                 # coleta e grava no banco
streamlit run dashboard.py # abre o painel
```

Rode sempre da raiz do projeto, pois o caminho do banco é relativo.

Para atualizar os dados, deixe `Database.update_data = True` antes de criar o objeto. Como a carga usa `INSERT OR IGNORE`, rodar de novo não duplica nada.

## Decisões técnicas

- **Chaves primárias:** data na Selic, data e hora no PTAX, e data mais ano de referência no Focus.
- **Focus filtrado por `baseCalculo = 0`**, pois a API devolve duas bases para a mesma data e ano.
- **Retry com pausa** para lidar com timeouts da API do BCB.

## Autor

João Pedro Alexandre Marchiori · https://www.linkedin.com/in/jo%C3%A3o-pedro-alexandre-marchiori-087648184/