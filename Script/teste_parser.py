# -*- coding: utf-8 -*-
"""Teste do parser com fixtures que reproduzem a estrutura real do DFImoveis."""
from bs4 import BeautifulSoup
from dfimoveis_scraper import (parse_card, parse_detalhe, CARD_SEL,
                               tipo_aceito, caminho_de_busca, TIPOS_PADRAO)

CARD = """
<article class="position-relative" itemscope itemtype="https://schema.org/RealEstateListing">
 <a href="/imovel/apartamento-3-quartos-venda-asa-sul-brasilia-df-sqs-114-bloco-g-1408300" itemprop="url">
  <div class="imovel-image"><img alt="Entre a arquitetura classica"><img alt="Marco Real Estate"></div>
  <div class="imovel-content">
   <div class="label-small bold ellipse-text">IMÓVEL SEGURO</div>
   <h2 class="ellipse-text body-medium accent-color bold">SQS 114 Bloco G, ASA SUL, BRASILIA</h2>
   <h3 class="ellipse-text body-small accent-color bold">Venda Apartamento 157 m²</h3>
   <p class="ellipse-text neutral-dark body-small text-uppercase">ASA SUL - SQS 114 - ELEGANCIA ATEMPORAL</p>
   <p itemprop="price" content=" 2.900.000">R$ 2.900.000</p>
   <strong class="body-large bold">2.900.000</strong>
   <strong class="body-large bold">18.438</strong>
   <div class="border-1 py-0 px-2 bg-white body-small rounded-pill web-view">157 m²</div>
   <div class="border-1 py-0 px-2 bg-white body-small rounded-pill">3 Quartos</div>
   <div class="border-1 py-0 px-2 bg-white body-small rounded-pill">2 Suítes</div>
   <div class="border-1 py-0 px-2 bg-white body-small rounded-pill">1 Vaga</div>
   <p itemprop="description">Entre a arquitetura classica de Brasilia e o conforto contemporaneo...</p>
   <div class="imovel-image-badge">Imóvel Seguro</div>
  </div>
 </a>
</article>
"""

DETALHE = """
<html><body>
<input type="hidden" id="idDoImovel" value="1408300">
<input type="hidden" id="idExterno" value="1594363">
<input type="hidden" id="codigoDeBusca" value="EHO980">
<input type="hidden" id="tipo" value="APARTAMENTO">
<input type="hidden" id="tipoFormatado" value="Apartamento">
<input type="hidden" id="negocio" value="Venda">
<input type="hidden" id="uf" value="DF"><input type="hidden" id="cidade" value="BRASILIA">
<input type="hidden" id="bairro" value="ASA SUL"><input type="hidden" id="cep" value="70377070">
<input type="hidden" id="tituloDoImovel" value="SQS 114 Bloco G">
<input type="hidden" id="enderecoDoImovel" value="DF - BRASILIA - ASA SUL - SQS 114 Bloco G">
<input type="hidden" id="descricaoDoImovel" value="Apartamento reformado de 157 m2 na Asa Sul.">
<input type="hidden" id="quartosFormatado" value="3">
<input type="hidden" id="suite" value="2 suítes">
<input type="hidden" id="vagas" value="1 vaga">
<input type="hidden" id="metroQuadrado" value=" 157,28 m²">
<input type="hidden" id="valorMetro" value=" 18.438">
<input type="hidden" id="valorCondominio" value=" 2.100">
<input type="hidden" id="valorIptu" value=" 358">
<input type="hidden" id="nomeDoAnunciante" value="Marco Real Estate">
<input type="hidden" id="idDoAnunciante" value="448">
<input type="hidden" id="creciDoAnunciante" value="12571">
<input type="hidden" id="emailDoAnunciante" value="clientes@marcoimob.com.br">
<input type="hidden" id="ehResidencial" value="value">
<input type="hidden" id="fotoDoImovel" value="https://img.dfimoveis.com.br/fotos/1408300/abc.jpg?w=800">
<span id="ValorImovel">R$  2.900.000</span>
<div class="imv-card d-flex flex-column">
  <h2 class="headline-medium">Características</h2>
  <li>Ar Condicionado</li><li>Cozinha com Armários</li><li>Interfone</li><span>Ver mais</span>
</div>
<img src="https://img.dfimoveis.com.br/fotos/1408300/def.jpg?w=400">
</body></html>
"""

soup = BeautifulSoup(CARD, "lxml")
art = soup.select_one(CARD_SEL)
assert art is not None, "seletor do card nao casou"
c = parse_card(art)
print("--- CARD ---")
for k, v in c.items():
    print(f"  {k}: {v!r}")

assert c["id"] == "1408300"
assert c["tipo"] == "Apartamento"
assert c["negocio"] == "Venda"
assert c["preco"] == 2900000.0
assert c["preco_m2"] == 18438.0
assert c["area_m2"] == 157.0
assert (c["quartos"], c["suites"], c["vagas"]) == (3, 2, 1)
assert c["anunciante_lista"] == "Marco Real Estate"
assert c["titulo"].startswith("SQS 114")

d = parse_detalhe(DETALHE, "https://www.dfimoveis.com.br/imovel/x-1408300")
print("--- DETALHE ---")
for k, v in d.items():
    print(f"  {k}: {v!r}")

assert d["codigo"] == "EHO980"
assert d["preco"] == 2900000.0
assert d["area_m2"] == 157.28
assert d["condominio"] == 2100.0
assert d["iptu"] == 358.0
assert d["quartos"] == 3 and d["suites"] == 2 and d["vagas"] == 1
assert "Ar Condicionado" in d["caracteristicas"] and "Ver mais" not in d["caracteristicas"]
assert d["qtd_fotos"] == 2
assert d["cep"] == "70377070"

# filtro de tipo: só apartamento por padrão
APT = TIPOS_PADRAO
assert APT == ["apartamento"]
assert tipo_aceito("Apartamento", APT)
assert tipo_aceito("APARTAMENTO", APT)
assert tipo_aceito(" apartamento ", APT)
for nao in ("Kitnet", "Sala", "Loja", "Casa", "Hotel Flat", "Garagem",
            "Lote/Terreno/Área", "Prédio", "Casa Condominio", "Ponto Comercial", ""):
    assert not tipo_aceito(nao, APT), f"{nao} nao deveria passar"
assert tipo_aceito("Kitnet", ["apartamento", "kitnet"])
assert tipo_aceito("Hotél-Flat", ["hotel flat"])   # acento/hífen normalizados

# escolha do caminho de busca
assert caminho_de_busca(["apartamento"]) == "apartamento"
assert caminho_de_busca(["apartamento", "kitnet"]) == "imoveis"
assert caminho_de_busca(["casa condominio"]) == "casa-condominio"

# o card de apartamento passa no filtro; um de sala nao
assert tipo_aceito(c["tipo"], APT)

print("\nOK: todos os testes passaram")
