# Analise Exploratoria de Dados de Imoveis
Objetivo

Este projeto realiza uma Analise Exploratoria de Dados (EDA) em uma base de apartamentos para venda, com foco nas variaveis numericas:

preco;
area em m2;
quartos;
suites;
vagas.

A analise serve como preparacao para a futura construcao de um modelo de regressao para previsao de precos.

# Processos realizados

Primeiro, a base foi carregada e uma copia original foi preservada para permitir comparacoes apos a limpeza.

## Depois, foi feita uma analise estrutural com verificacao de:
quantidade de linhas e colunas;
tipos das variaveis;
valores nulos;
valores unicos;
registros duplicados.

Em seguida, as principais variaveis foram analisadas antes da conversao para identificar problemas de formato.

A coluna preco recebeu tratamento especifico para remover simbolos monetarios, espacos e separadores, permitindo sua conversao para formato numerico.

As colunas area_m2, quartos, suites, vagas e preco_m2 tambem foram convertidas para valores numericos.

## Na limpeza, foram removidos apenas:
registros totalmente duplicados;
registros sem preco;
precos menores ou iguais a zero;
areas menores ou iguais a zero.

Nao foi utilizado dropna() em toda a base, pois isso poderia eliminar registros validos apenas por possuirem campos secundarios ausentes.

# Analise numerica

Foram calculadas estatisticas descritivas para preco, area, quartos e vagas, incluindo:

media;
mediana;
desvio padrao;
quartis;
variancia;
assimetria;
valores minimos e maximos.

Tambem foram criados histogramas, graficos de barras e boxplots para compreender melhor as distribuicoes.

# Outliers

Os possiveis outliers foram identificados utilizando dois metodos:

IQR;
Z-score.

Os valores extremos nao foram removidos automaticamente, pois um imovel com preco ou area muito elevada pode ser um registro valido, como um apartamento de alto padrao.

Por isso, os outliers foram apenas identificados para posterior investigacao.

# Outras analises
Foi calculado novamente o preco por metro quadrado para comparar com o valor existente na base.

## Tambem foram analisadas:
1. relacao entre area e preco;
2. relacao entre quartos e preco;
3. relacao entre vagas e preco;
4. correlacao entre as variaveis numericas;
5. preco medio e mediano por bairro;
6. preco por metro quadrado por bairro.

O bairro foi mantido porque a localizacao pode ser uma variavel importante para explicar o preco dos imoveis.

# Principais dificuldades

- conversao dos valores monetarios;
- tratamento dos valores ausentes sem perder muitos registros;
- diferenciacao entre registros duplicados e anuncios semelhantes;
- diferenciacao entre erros e outliers validos;
- verificacao da consistencia do preco por metro quadrado.
