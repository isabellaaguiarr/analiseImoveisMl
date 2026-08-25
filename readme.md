# Scraper DFImoveis — APARTAMENTOS à venda, Asa Sul + Asa Norte

Coleta os anúncios de **apartamento à venda** nas zonas centrais de Brasília
(Asa Sul e Asa Norte) do site dfimoveis.com.br.

## Filtro de tipo

O padrão é **só apartamento**. O casamento é exato sobre o tipo do anúncio
(normalizado sem acento/caixa): `Apartamento` entra; `Kitnet`, `Hotel Flat`,
`Casa`, `Sala`, `Loja`, `Garagem`, `Prédio`, `Lote` ficam de fora.

```bash
python dfimoveis_scraper.py                        # só apartamento (padrão)
python dfimoveis_scraper.py --tipos apartamento kitnet
python dfimoveis_scraper.py --tudo                 # sem filtro nenhum
```

O filtro age em dois pontos: no card da busca (tipo lido do `<h3>`) e de novo
no fim, contra o `tipoFormatado` da página do imóvel — que é o dado oficial.

## Por que ele varre `/apartamento` e não `/imoveis`

Medi as duas seções da Asa Sul, anúncio por anúncio:

| seção | páginas | anúncios | apartamentos |
|---|---|---|---|
| `/imoveis` (tudo) | 56 | 1.653 | 697 |
| `/apartamento` | 25 | 726 (697 apto + 29 kitnet) | **697** |

A seção `/apartamento` contém **todos** os 697 apartamentos — nenhum ficou de
fora — em menos da metade das páginas. Ela só é "suja" (deixa kitnet vazar),
e disso o filtro do parser cuida. Por isso, quando você pede um tipo só, o
script varre direto a seção daquele tipo; com dois ou mais tipos, ele volta
para `/imoveis` e filtra.

**Volume atual:** Asa Sul 726 · Asa Norte 1.147 → ~1.700 apartamentos, dos
quais ~1.840 menos os kitnets ≈ **1.800 anúncios varridos, ~1.720 apartamentos
no resultado**.

## Estrutura do site (mapeada na marra)

| coisa | detalhe |
|---|---|
| URL da busca | `/venda/df/brasilia/<bairro>/<tipo>?pagina=N` — 30 por página |
| Renderização | **HTML no servidor** — não precisa de navegador/JS |
| Card | `article[itemtype="https://schema.org/RealEstateListing"]` (microdata) |
| Página do imóvel | `/imovel/<slug>-<id>` — dados limpos em `<input type="hidden">` |

## Campos coletados

**Da listagem:** id, url, título, negócio, tipo, área, preço, preço/m², quartos,
suítes, vagas, chamada, descrição curta, anunciante, selos.

**Da página do imóvel:** código interno, id externo, CEP, cidade/bairro/UF,
endereço completo, descrição completa, condomínio, IPTU, características
(ar-condicionado, armários, etc.), qtd. de fotos, foto de capa, anunciante,
CRECI, id e e-mail do anunciante.

## Uso

```bash
pip install requests beautifulsoup4 lxml openpyxl

python dfimoveis_scraper.py --limite 30     # confere a saída primeiro
python dfimoveis_scraper.py                 # rodada completa
python dfimoveis_scraper.py --sem-detalhes  # só a listagem (~60 requests)
python dfimoveis_scraper.py --engine playwright   # fallback se bloquear
```

Saída em `saida/`: `dfimoveis_apartamento_venda.csv` e `.xlsx`, mais
`listagem.jsonl` / `detalhes.jsonl` (bruto) e `falhas.txt` se algo não abrir.

## Opções

| flag | padrão | o que faz |
|---|---|---|
| `--tipos` | `apartamento` | tipos aceitos |
| `--tudo` | off | desliga o filtro de tipo |
| `--bairros` | `asa-sul asa-norte` | bairros (slug do site) |
| `--negocio` | `venda` | `venda` ou `aluguel` |
| `--workers` | `4` | requisições simultâneas nos detalhes |
| `--delay` | `0.8` | pausa média entre requisições (s) |
| `--limite` | `0` | máx. de anúncios (0 = tudo) |
| `--sem-detalhes` | off | pula a etapa 2 |
| `--engine` | `requests` | `requests` ou `playwright` |

## Garantias de cobertura

- Paginação só encerra quando uma página vier com HTTP 200 e **zero cards**.
- Falha de rede numa página: 3 tentativas com pausa crescente; se ainda falhar,
  registra e **segue** (não aborta a varredura).
- Confere o total coletado contra o que o site anuncia no `<title>` e avisa se
  vier menos de 95%.
- Resumível: `detalhes.jsonl` é escrito linha a linha; rodar de novo pega só o
  que falta.

## Notas

- **Ritmo:** `--delay 0.8` + 4 workers ≈ 5 req/s de pico; rodada completa
  ~15-20 min. O retry já trata 429, mas não force.
- **Anti-bot:** hoje o HTML vem liso com `requests` + User-Agent de navegador.
  Se aparecer Cloudflare, `--engine playwright`
  (`pip install playwright && playwright install chromium`).
- **Legal:** dados públicos de anúncio. Análise própria é uma coisa; republicar
  o acervo é outra — valem o `robots.txt` e os termos do site.
