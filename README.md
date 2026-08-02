# Originador de alvos de aquisição — base CNPJ (Receita Federal)

Pipeline que baixa a base completa de dados abertos do CNPJ, converte para
Parquet e (Fase 2) gera uma lista ranqueada de PMEs maduras com sócios em idade
de aposentadoria e sem sucessor no quadro — alvos de aquisição por sucessão.

**Status:** Fase 1 (ingestão) pronta. Fase 2 (scoring) e Fase 3 (app de
triagem) pendentes.

**Fonte dos dados:** a Receita publica a base mensal num Nextcloud do SERPRO
(share público em `arquivos.receitafederal.gov.br`). O pipeline acessa via
WebDAV — detecção de competência por listagem de pastas (`PROPFIND`) e
download com retomada (`Range`). Host e token do share ficam em
`config.yaml` (`receita:`), caso a Receita mude o endereço de novo.

## Como rodar

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# smoke test: pipeline completo com fixtures sintéticas, sem baixar nada
originacao smoke

# testes
pytest

# detecta a competência mais recente publicada pela Receita
originacao detect

# ingestão completa: download + extração + Parquet (idempotente; retomável)
originacao ingest

# resumo de uma base já convertida
originacao resumo
```

Toda a calibragem (UF, municípios, perfis de CNAE, pesos do score, cortes,
limite de memória) fica em **`config.yaml`** — nada de tese hardcodada em
Python.

## Quanto demora, quanto ocupa

| Etapa | Tempo típico | Disco |
|---|---|---|
| Download (~5 GB, servidor da Receita é instável) | 1–4 h | 5 GB |
| Extração dos CSVs | ~20 min | +85 GB |
| Conversão para Parquet (particionado por UF) | 20–60 min | +8 GB |

Precisa de ~100 GB livres no pico. Com `remover_csv_apos_parquet: true` os
CSVs são apagados após a conversão. Funciona com 8 GB de RAM: o DuckDB roda
com `memory_limit: 4GB` e faz spill em `data/tmp`.

O pipeline é idempotente: rodar de novo retoma downloads interrompidos do
ponto onde pararam (header Range), pula o que já foi feito (`manifest.json`
por competência) e a reconversão sobrescreve em vez de duplicar.

## Como recalibrar

Edite `config.yaml`:

- `filtros.uf` / `filtros.municipios` — recorte geográfico
- `filtros.perfil_cnae` — `servicos_recorrentes` ou `logistica_portuaria`
  (ou adicione um perfil novo em `perfis_cnae`)
- `filtros_duros` — regras de descarte absoluto
- `score.pesos` e `score.parametros` — pesos e cortes de cada sinal

## Aviso legal (LGPD) — leia antes de usar

Os dados são públicos (dados abertos da Receita Federal), mas contêm **nomes
de pessoas físicas** (sócios). A base legal para o tratamento aqui é o
**legítimo interesse** (art. 7º, IX da LGPD), para a finalidade específica de
**prospecção B2B de aquisição de empresas** — abordagem comercial dirigida à
empresa, não à pessoa.

- **Não use os dados para nenhuma outra finalidade** (marketing de consumo,
  enriquecimento de cadastro, scoring de crédito etc.).
- O CPF dos sócios já vem **mascarado pela Receita** (`***XXXXXX**`) e mesmo
  assim **não é incluído em nenhuma saída exportável** deste sistema.
- Toda exportação carrega a coluna `competencia` (data-base da Receita) para
  rastreabilidade da origem do dado.
- Respeite pedidos de não-contato de qualquer pessoa abordada.
