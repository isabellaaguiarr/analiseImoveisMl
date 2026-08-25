#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper DFImoveis — APARTAMENTOS à VENDA nas zonas centrais de Brasília
(Asa Sul e Asa Norte).

Duas etapas:
  1) Listagem  : /venda/df/brasilia/<bairro>/imoveis?pagina=N   (30 anúncios/página)
  2) Detalhe   : /imovel/<slug>-<id>                            (todos os campos)

Saída: JSONL (bruto, resumível), CSV e XLSX.

Uso:
    pip install requests beautifulsoup4 lxml openpyxl
    python dfimoveis_scraper.py                      # tudo (asa sul + asa norte, com detalhes)
    python dfimoveis_scraper.py --sem-detalhes       # só a listagem (rápido, ~10x menos requests)
    python dfimoveis_scraper.py --limite 50          # teste rápido
    python dfimoveis_scraper.py --engine playwright  # se o site bloquear requests puro

Resumível: se o processo cair, rode de novo — os detalhes já baixados (detalhes.jsonl)
são reaproveitados.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# raiz do projeto (o script mora em Script/)
RAIZ = Path(__file__).resolve().parent.parent

BASE = "https://www.dfimoveis.com.br"

# ---------------------------------------------------------------- configuração

BAIRROS_CENTRAIS = ["asa-sul", "asa-norte"]

# padrão: SÓ APARTAMENTO
TIPOS_PADRAO = ["apartamento"]

# slug de cada tipo na URL do site (usado para reduzir o nº de páginas varridas).
# Atenção: o filtro de tipo da URL é FROUXO — /apartamento devolve kitnet junto —
# então ele serve só para diminuir o volume; quem decide é o filtro do parser.
SLUG_TIPO = {
    "apartamento": "apartamento",
    "casa": "casa",
    "casa condominio": "casa-condominio",
    "kitnet": "kitnet",
    "hotel flat": "hotel-flat",
    "sala": "sala",
    "loja": "loja",
    "lote": "lote",
    "predio": "predio",
    "galpao": "galpao",
    "garagem": "garagem",
    "ponto comercial": "ponto-comercial",
    "rural": "rural",
    "loteamento": "loteamento",
}

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(msg, flush=True)


# ------------------------------------------------------------------ utilidades


def num(txt: Optional[str]) -> Optional[float]:
    """'R$ 2.900.000' -> 2900000.0 ; ' 157,28 m²' -> 157.28"""
    if not txt:
        return None
    t = re.sub(r"[^\d,.\-]", "", str(txt))
    if not t:
        return None
    # formato brasileiro: 1.234.567,89
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def inteiro(txt: Optional[str]) -> Optional[int]:
    if not txt:
        return None
    m = re.search(r"\d+", str(txt))
    return int(m.group()) if m else None


def limpo(txt: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (txt or "")).strip()


def id_do_url(url: str) -> Optional[str]:
    m = re.search(r"-(\d+)/?$", url.split("?")[0])
    return m.group(1) if m else None


def normaliza(txt: str) -> str:
    """minúsculas, sem acento — 'Hotel Flat' e 'Hotél-Flat' viram 'hotel flat'."""
    t = unicodedata.normalize("NFKD", limpo(txt).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def tipo_aceito(tipo: str, aceitos: Iterable[str]) -> bool:
    """Casa EXATO com o tipo do anúncio — 'Apartamento' entra, 'Kitnet' não."""
    t = normaliza(tipo)
    if not t:
        return False
    return t in {normaliza(a) for a in aceitos}


def caminho_de_busca(tipos: List[str]) -> str:
    """Se for um tipo só e o site tiver slug pra ele, varre só aquela seção."""
    if len(tipos) == 1:
        slug = SLUG_TIPO.get(normaliza(tipos[0]))
        if slug:
            return slug
    return "imoveis"


# --------------------------------------------------------------- camada de rede


class Fetcher:
    """requests puro (rápido) com fallback opcional para Playwright."""

    def __init__(self, engine: str = "requests", delay: float = 0.8, timeout: int = 30):
        self.engine = engine
        self.delay = delay
        self.timeout = timeout
        self._local = threading.local()
        self._pw = None
        if engine == "playwright":
            self._init_playwright()

    # -- requests -----------------------------------------------------------
    def _session(self) -> requests.Session:
        s = getattr(self._local, "session", None)
        if s is None:
            s = requests.Session()
            s.headers.update(HEADERS)
            retry = Retry(
                total=4,
                backoff_factor=1.5,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["GET"],
            )
            adapter = HTTPAdapter(max_retries=retry, pool_maxsize=32)
            s.mount("https://", adapter)
            s.mount("http://", adapter)
            self._local.session = s
        return s

    # -- playwright ---------------------------------------------------------
    def _init_playwright(self) -> None:
        from playwright.sync_api import sync_playwright  # noqa: F401

        self._pw_lock = threading.Lock()
        self._pw_started = False

    def _pw_page(self):
        from playwright.sync_api import sync_playwright

        if not self._pw_started:
            self._pwctx = sync_playwright().start()
            self._browser = self._pwctx.chromium.launch(headless=True)
            self._context = self._browser.new_context(user_agent=UA, locale="pt-BR")
            self._page = self._context.new_page()
            self._pw_started = True
        return self._page

    # -- api ----------------------------------------------------------------
    def get(self, url: str) -> Optional[str]:
        if not url.startswith("http"):
            url = BASE + url
        time.sleep(self.delay * random.uniform(0.6, 1.4))

        if self.engine == "playwright":
            with self._pw_lock:
                page = self._pw_page()
                page.goto(url, wait_until="domcontentloaded", timeout=self.timeout * 1000)
                return page.content()

        try:
            r = self._session().get(url, timeout=self.timeout)
        except requests.RequestException as e:
            log(f"  ! erro de rede em {url}: {e}")
            return None
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            log(f"  ! HTTP {r.status_code} em {url}")
            return None
        return r.text

    def close(self) -> None:
        if self.engine == "playwright" and getattr(self, "_pw_started", False):
            self._browser.close()
            self._pwctx.stop()


# ------------------------------------------------------- etapa 1: listagem


CARD_SEL = 'article[itemtype="https://schema.org/RealEstateListing"]'


def parse_card(art) -> Dict[str, Any]:
    """Extrai um anúncio do resultado de busca."""
    a = art.select_one('a[itemprop="url"]') or art.select_one('a[href*="/imovel/"]')
    href = a.get("href", "") if a else ""
    url = href if href.startswith("http") else BASE + href

    h2 = art.find("h2")
    h3 = art.find("h3")
    sub = limpo(h3.get_text() if h3 else "")

    # h3 = "Venda Apartamento 157 m²"
    negocio = tipo = ""
    area = None
    m = re.match(r"^(Venda|Aluguel|Temporada)\s+(.*?)\s+([\d.,]+)\s*m²", sub, re.I)
    if m:
        negocio, tipo, area = m.group(1), m.group(2), num(m.group(3))
    elif sub:
        partes = sub.split()
        negocio = partes[0] if partes else ""
        tipo = " ".join(partes[1:]) if len(partes) > 1 else ""

    if not tipo:  # fallback pelo slug da URL
        slug = href.split("/imovel/")[-1]
        tipo = slug.split("-")[0] if slug else ""

    preco_el = art.select_one('[itemprop="price"]')
    preco = num(preco_el.get("content") or preco_el.get_text()) if preco_el else None

    # pílulas: "157 m²", "3 Quartos", "2 Suítes", "1 Vaga"
    quartos = suites = vagas = None
    for pill in art.select("div.rounded-pill"):
        t = limpo(pill.get_text()).lower()
        if "quarto" in t:
            quartos = inteiro(t)
        elif "suíte" in t or "suite" in t:
            suites = inteiro(t)
        elif "vaga" in t:
            vagas = inteiro(t)
        elif "m²" in t and area is None:
            area = num(t)

    strongs = [limpo(s.get_text()) for s in art.find_all("strong")]
    preco_m2 = num(strongs[1]) if len(strongs) > 1 else None

    # imobiliária: alt do logo (o segundo <img> do card)
    anunciante = ""
    imgs = [i.get("alt", "") for i in art.find_all("img") if i.get("alt")]
    if len(imgs) > 1:
        anunciante = limpo(imgs[-1])

    descr = art.select_one('p[itemprop="description"]')
    badges = [limpo(b.get_text()) for b in art.select('[class*="badge"]')]

    return {
        "id": id_do_url(url),
        "url": url,
        "titulo": limpo(h2.get_text() if h2 else ""),
        "negocio": negocio.title(),
        "tipo": limpo(tipo).title(),
        "area_m2": area,
        "preco": preco,
        "preco_m2": preco_m2,
        "quartos": quartos,
        "suites": suites,
        "vagas": vagas,
        "chamada": limpo(art.select_one("p.text-uppercase").get_text())
        if art.select_one("p.text-uppercase")
        else "",
        "descricao_curta": limpo(descr.get_text()) if descr else "",
        "anunciante_lista": anunciante,
        "selos": "; ".join(sorted({b for b in badges if b and len(b) < 30})),
    }


def total_anunciado(html: str) -> Optional[int]:
    """Lê o total de imóveis que o site diz ter ('1.653 Imóveis à venda na Asa Sul')."""
    m = re.search(r"<title>\s*([\d.]+)\s+", html)
    if m:
        return inteiro(m.group(1).replace(".", ""))
    return None


def coletar_listagem(
    fetcher: Fetcher,
    bairro: str,
    negocio: str = "venda",
    tipos: Optional[List[str]] = None,
    max_paginas: int = 300,
) -> List[Dict[str, Any]]:
    """Percorre TODAS as páginas de resultado de um bairro, sem pular nenhuma.

    Só encerra quando uma página vier com HTTP 200 e ZERO cards (fim real da lista).
    Falha de rede numa página não interrompe a varredura: tenta de novo até 3x e,
    se ainda assim falhar, avisa e segue para a próxima página.
    """
    resultados: List[Dict[str, Any]] = []
    vistos: set = set()
    esperado: Optional[int] = None
    falhas: List[int] = []
    pagina = 1
    caminho = caminho_de_busca(tipos) if tipos else "imoveis"
    if caminho != "imoveis":
        log(f"  {bairro}: varrendo só a seção /{caminho} (menos páginas)")

    while pagina <= max_paginas:
        url = f"{BASE}/{negocio}/df/brasilia/{bairro}/{caminho}"
        if pagina > 1:
            url += f"?pagina={pagina}"

        html = None
        for tentativa in range(3):
            html = fetcher.get(url)
            if html:
                break
            log(f"  ! pág.{pagina} falhou (tentativa {tentativa + 1}/3)")
            time.sleep(2 * (tentativa + 1))

        if html is None:
            # não trata como fim da lista: registra e continua
            falhas.append(pagina)
            pagina += 1
            continue

        if esperado is None:
            esperado = total_anunciado(html)
            if esperado:
                log(f"  {bairro}: o site anuncia {esperado} imóveis "
                    f"(~{-(-esperado // 30)} páginas)")

        soup = BeautifulSoup(html, "lxml")
        cards = soup.select(CARD_SEL)
        if not cards:
            log(f"  {bairro}: fim da lista na pág.{pagina}")
            break

        novos = aceitos = 0
        for art in cards:
            try:
                d = parse_card(art)
            except Exception as e:  # um card quebrado nunca para a varredura
                log(f"  ! card ignorado: {e}")
                continue
            if not d["id"] or d["id"] in vistos:
                continue
            vistos.add(d["id"])
            novos += 1
            if tipos and not tipo_aceito(d["tipo"], tipos):
                continue
            d["bairro"] = bairro.replace("-", " ").title()
            resultados.append(d)
            aceitos += 1

        log(f"  {bairro} pág.{pagina:>3}: {len(cards)} cards | {novos} novos | "
            f"{aceitos} do(s) tipo(s) buscado(s) | acumulado {len(resultados)}")
        pagina += 1

    # conferência de cobertura
    log(f"  {bairro}: {len(vistos)} anúncios únicos vistos, "
        f"{len(resultados)} guardados ({', '.join(tipos) if tipos else 'todos'})")
    if esperado and len(vistos) < esperado * 0.95:
        log(f"  ATENÇÃO: o site anunciava {esperado} e só vi {len(vistos)}. "
            f"Rode de novo para pegar o que faltou.")
    if falhas:
        log(f"  ATENÇÃO: páginas que falharam mesmo após 3 tentativas: {falhas}")

    return resultados


# --------------------------------------------------------- etapa 2: detalhe


# ids de <input hidden> presentes na página de detalhe -> nome da coluna
CAMPOS_INPUT = {
    "idDoImovel": "id",
    "idExterno": "id_externo",
    "codigoDeBusca": "codigo",
    "tipo": "tipo_raw",
    "tipoFormatado": "tipo",
    "negocio": "negocio",
    "uf": "uf",
    "cidade": "cidade",
    "bairro": "bairro",
    "cep": "cep",
    "tituloDoImovel": "titulo",
    "enderecoDoImovel": "endereco",
    "descricaoDoImovel": "descricao",
    "quartosFormatado": "quartos",
    "suite": "suites_raw",
    "vagas": "vagas_raw",
    "metroQuadrado": "area_raw",
    "valorMetro": "preco_m2_raw",
    "valorCondominio": "condominio_raw",
    "valorIptu": "iptu_raw",
    "nomeDoAnunciante": "anunciante",
    "idDoAnunciante": "anunciante_id",
    "creciDoAnunciante": "creci",
    "emailDoAnunciante": "anunciante_email",
    "ehResidencial": "eh_residencial_flag",
}


def parse_detalhe(html: str, url: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    d: Dict[str, Any] = {"url": url}

    for el_id, coluna in CAMPOS_INPUT.items():
        el = soup.find(id=el_id)
        if el is not None and el.name == "input":
            d[coluna] = limpo(el.get("value", ""))

    # valores numéricos normalizados
    valor_el = soup.find(id="ValorImovel") or soup.find(id="valorDoImovel")
    d["preco"] = num(valor_el.get_text() if valor_el else None)
    d["area_m2"] = num(d.get("area_raw"))
    d["preco_m2"] = num(d.get("preco_m2_raw"))
    d["condominio"] = num(d.get("condominio_raw"))
    d["iptu"] = num(d.get("iptu_raw"))
    d["quartos"] = inteiro(d.get("quartos"))
    d["suites"] = inteiro(d.get("suites_raw"))
    d["vagas"] = inteiro(d.get("vagas_raw"))
    d["id"] = d.get("id") or id_do_url(url)

    # características / comodidades
    caracteristicas: List[str] = []
    h2 = soup.find(lambda t: t.name in ("h2", "h3") and "aracter" in t.get_text())
    if h2:
        card = h2.find_parent(class_=re.compile("imv-card")) or h2.parent
        for el in card.find_all(["li", "p", "span"]):
            t = limpo(el.get_text())
            if t and len(t) < 40 and t.lower() not in ("características", "ver mais", "ver menos"):
                caracteristicas.append(t)
    d["caracteristicas"] = "; ".join(dict.fromkeys(caracteristicas))

    # fotos
    fotos = [
        i.get("value") or i.get("src") or ""
        for i in soup.find_all(id="fotoDoImovel")
    ]
    fotos += [
        img.get("data-src") or img.get("src") or ""
        for img in soup.select("img[src*='img.dfimoveis'], img[data-src*='img.dfimoveis']")
    ]
    fotos = [f.split("?")[0] for f in fotos if f]
    fotos = list(dict.fromkeys(fotos))
    d["qtd_fotos"] = len(fotos)
    d["foto_capa"] = fotos[0] if fotos else ""

    d.pop("area_raw", None)
    d.pop("preco_m2_raw", None)
    d.pop("condominio_raw", None)
    d.pop("iptu_raw", None)
    d.pop("suites_raw", None)
    d.pop("vagas_raw", None)
    return d


# ------------------------------------------------------------- persistência


def carregar_jsonl(caminho: Path) -> Dict[str, Dict[str, Any]]:
    if not caminho.exists():
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    with caminho.open(encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha:
                continue
            try:
                reg = json.loads(linha)
            except json.JSONDecodeError:
                continue
            if reg.get("url"):
                out[reg["url"]] = reg
    return out


def gravar_jsonl(caminho: Path, registro: Dict[str, Any], lock: threading.Lock) -> None:
    with lock:
        with caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")


COLUNAS = [
    "id", "codigo", "id_externo", "url", "bairro", "cidade", "uf", "cep",
    "tipo", "negocio", "titulo", "endereco",
    "preco", "preco_m2", "condominio", "iptu",
    "area_m2", "quartos", "suites", "vagas",
    "caracteristicas", "qtd_fotos", "foto_capa",
    "anunciante", "creci", "anunciante_id", "anunciante_email",
    "chamada", "descricao", "selos", "coletado_em",
]


def exportar(registros: List[Dict[str, Any]], saida: Path, nome: str) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    extras = [k for k in {k for r in registros for k in r} if k not in COLUNAS]
    cols = COLUNAS + sorted(extras)

    csv_path = saida / f"{nome}.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow(r)
    log(f"CSV  -> {csv_path}")

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Imoveis"
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True)
            c.alignment = Alignment(vertical="center")
        for r in registros:
            ws.append([r.get(c, "") for c in cols])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, c in enumerate(cols, 1):
            largura = 60 if c in ("descricao", "caracteristicas", "url", "chamada") else 18
            ws.column_dimensions[get_column_letter(i)].width = largura
        xlsx_path = saida / f"{nome}.xlsx"
        wb.save(xlsx_path)
        log(f"XLSX -> {xlsx_path}")
    except ImportError:
        log("(openpyxl não instalado — XLSX pulado)")


# -------------------------------------------------------------------- main


def nome_saida(args, tipos: Optional[List[str]]) -> str:
    t = "-".join(normaliza(x).replace(" ", "_") for x in tipos) if tipos else "todos"
    return f"dfimoveis_{t}_{args.negocio}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Scraper DFImoveis — apartamentos à venda, Asa Sul/Asa Norte")
    ap.add_argument("--bairros", nargs="+", default=BAIRROS_CENTRAIS)
    ap.add_argument("--negocio", default="venda", choices=["venda", "aluguel"])
    ap.add_argument("--saida", default=RAIZ / "Data", type=Path,
                    help="onde salvar CSV/XLSX (padrão: Data/)")
    ap.add_argument("--raw", default=RAIZ / "Data_Raw", type=Path,
                    help="onde salvar os .jsonl brutos (padrão: Data_Raw/)")
    ap.add_argument("--workers", type=int, default=4, help="requisições simultâneas nos detalhes")
    ap.add_argument("--delay", type=float, default=0.8, help="pausa média entre requisições (s)")
    ap.add_argument("--limite", type=int, default=0, help="máximo de anúncios (0 = sem limite)")
    ap.add_argument("--sem-detalhes", action="store_true", help="não abrir a página de cada anúncio")
    ap.add_argument("--tipos", nargs="+", default=TIPOS_PADRAO,
                    help="tipos aceitos (padrão: apartamento). Ex.: --tipos apartamento kitnet")
    ap.add_argument("--tudo", action="store_true", help="sem filtro de tipo (traz comercial junto)")
    ap.add_argument("--engine", default="requests", choices=["requests", "playwright"])
    args = ap.parse_args()
    tipos = None if args.tudo else [t.lower() for t in args.tipos]

    log(f"Filtro de tipo: {', '.join(tipos) if tipos else 'NENHUM (tudo)'}")
    args.saida.mkdir(parents=True, exist_ok=True)
    args.raw.mkdir(parents=True, exist_ok=True)
    fetcher = Fetcher(engine=args.engine, delay=args.delay)

    # etapa 1 -----------------------------------------------------------
    log("== Etapa 1: listagem ==")
    lista: List[Dict[str, Any]] = []
    for bairro in args.bairros:
        lista += coletar_listagem(fetcher, bairro, args.negocio, tipos=tipos)
    # dedup global (um mesmo id pode aparecer em dois bairros)
    unicos: Dict[str, Dict[str, Any]] = {}
    for r in lista:
        unicos.setdefault(r["id"], r)
    lista = list(unicos.values())
    if args.limite:
        lista = lista[: args.limite]
    log(f"-> {len(lista)} anúncios encontrados após o filtro de tipo")

    (args.raw / "listagem.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in lista), encoding="utf-8"
    )

    if args.sem_detalhes:
        for r in lista:
            r["coletado_em"] = time.strftime("%Y-%m-%d %H:%M:%S")
        exportar(lista, args.saida, nome_saida(args, tipos))
        fetcher.close()
        return 0

    # etapa 2 -----------------------------------------------------------
    log("== Etapa 2: detalhes ==")
    det_path = args.raw / "detalhes.jsonl"
    cache = carregar_jsonl(det_path)
    log(f"   {len(cache)} detalhes já em cache")
    lock = threading.Lock()
    pendentes = [r for r in lista if r["url"] not in cache]

    def baixar(reg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        html = fetcher.get(reg["url"])
        if not html:
            return None
        try:
            d = parse_detalhe(html, reg["url"])
        except Exception as e:
            log(f"  ! falha ao parsear {reg['url']}: {e}")
            return None
        d["coletado_em"] = time.strftime("%Y-%m-%d %H:%M:%S")
        gravar_jsonl(det_path, d, lock)
        return d

    log(f"   abrindo {len(pendentes)} páginas de anúncio "
        f"({args.workers} em paralelo)")
    feitos = 0
    falhou: List[str] = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(baixar, r): r for r in pendentes}
        for fut in as_completed(futs):
            d = fut.result()
            feitos += 1
            if d:
                cache[d["url"]] = d
            else:
                falhou.append(futs[fut]["url"])
            if feitos % 25 == 0 or feitos == len(pendentes):
                log(f"   {feitos}/{len(pendentes)} anúncios abertos "
                    f"({len(falhou)} falhas)")
    if falhou:
        log(f"   ATENÇÃO: {len(falhou)} anúncios não abriram. "
            f"Rode o script de novo — ele retoma só esses.")
        (args.raw / "falhas.txt").write_text("\n".join(falhou), encoding="utf-8")

    # merge listagem + detalhe -----------------------------------------
    final: List[Dict[str, Any]] = []
    for r in lista:
        d = dict(r)
        det = cache.get(r["url"])
        if det:
            for k, v in det.items():
                if v not in (None, "", []):
                    d[k] = v
        d.setdefault("coletado_em", time.strftime("%Y-%m-%d %H:%M:%S"))
        final.append(d)

    if tipos:
        # confirma o tipo com o dado oficial da página do imóvel (tipoFormatado)
        final = [r for r in final if tipo_aceito(r.get("tipo", ""), tipos)]

    log(f"-> {len(final)} registros finais")
    exportar(final, args.saida, nome_saida(args, tipos))
    fetcher.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
