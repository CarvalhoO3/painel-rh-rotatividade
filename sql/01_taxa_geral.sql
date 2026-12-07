-- Pergunta: quantas pessoas saíram e quanto elas pesavam na folha?
-- taxa_saida_pct = quem saiu / total de funcionários da base.
-- A base não informa a moeda nem o período em que as saídas aconteceram,
-- então a folha aparece só como proporção, sem virar custo de rotatividade.
SELECT
    COUNT(*)                                                  AS funcionarios,
    SUM(saiu)                                                 AS sairam,
    ROUND(100.0 * AVG(saiu), 1)                               AS taxa_saida_pct,
    SUM(salario_mensal)                                       AS folha_mensal_total,
    SUM(CASE WHEN saiu = 1 THEN salario_mensal ELSE 0 END)    AS folha_mensal_de_quem_saiu,
    ROUND(100.0 * SUM(CASE WHEN saiu = 1 THEN salario_mensal ELSE 0 END)
          / SUM(salario_mensal), 1)                           AS pct_folha_de_quem_saiu
FROM base;
