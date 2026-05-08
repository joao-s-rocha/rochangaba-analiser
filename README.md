# Investment Ranker

Projeto em Python para baixar, armazenar e ranquear acoes brasileiras, FIIs, stocks dos EUA e REITs dos EUA.

## Fontes gratuitas iniciais

- `yfinance`: bom ponto de partida para precos, dividendos e alguns indicadores. Para B3, use tickers com `.SA`, como `PETR4.SA` e `MXRF11.SA`. O proprio projeto informa que usa dados publicos do Yahoo Finance e que o uso deve observar os termos do Yahoo, especialmente para uso pessoal e pesquisa.
- `brapi.dev`: API brasileira com cotacoes e dados de B3. A documentacao atual informa testes sem cadastro para algumas acoes e endpoints de FIIs, mas recursos detalhados de FIIs podem exigir plano Pro.
- Google Sheets API: gratuita dentro de cotas normais do Google Cloud; ideal para publicar os rankings gerados.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
Copy-Item config\watchlists.example.yml config\watchlists.yml
```

Inicialize o banco:

```powershell
ranker init-db
```

Baixe dados de uma watchlist:

```powershell
ranker sync --watchlist config\watchlists.yml
```

Gere o ranking local:

```powershell
ranker rank --output data\exports\ranking.csv
```

Exporte para Google Sheets:

```powershell
ranker export-sheets --spreadsheet-id "SEU_SHEET_ID" --worksheet "Ranking"
```

## Configuracao do Google Sheets

1. Crie um projeto no Google Cloud.
2. Habilite a Google Sheets API.
3. Crie uma service account e baixe o JSON.
4. Compartilhe a planilha com o e-mail da service account.
5. Configure `GOOGLE_SERVICE_ACCOUNT_FILE` e `GOOGLE_SHEET_ID` no `.env`.

## Estrategia do ranking inicial

O ranking inicial e propositalmente simples:

- maior dividend yield recebe melhor pontuacao;
- menor P/L recebe melhor pontuacao quando disponivel;
- menor P/VP recebe melhor pontuacao quando disponivel;
- maior margem de lucro recebe melhor pontuacao quando disponivel;
- ativos sem dados suficientes nao quebram a execucao, mas ficam com menos pontos.

## Campos salvos para acoes

Para acoes brasileiras e stocks norte-americanas, o banco ja comporta:

- anos com lucro, em `profitable_years`;
- patrimonio liquido, em `shareholders_equity`;
- margem liquida, em `net_margin`;
- indicador de governo como acionista principal, em `government_controlling_shareholder`;
- segmento de listagem, em `listing_segment`.

Com `yfinance`, o projeto tenta preencher automaticamente anos com lucro, patrimonio liquido e margem liquida quando esses demonstrativos estiverem disponiveis. Governo como acionista principal e segmento de listagem ficam como campos cadastrais para integrarmos depois com uma fonte especifica, porque esses dados nao costumam vir de forma padronizada nas fontes gratuitas iniciais.

Isso e uma base. O proximo passo natural e criar modelos separados para cada classe de ativo, porque FII e REIT devem ser avaliados com metricas diferentes de empresas operacionais.

## Caminho para PostgreSQL

O projeto usa SQLAlchemy. Para migrar depois, adicione o driver PostgreSQL e altere:

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/investments
```

Depois podemos adicionar Alembic para migracoes versionadas.
