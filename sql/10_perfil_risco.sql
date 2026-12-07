-- Pergunta: quem tem mais risco de sair?
-- Conto quantos dos 3 fatores que lideraram a consulta 09 cada pessoa tem
-- (hora extra, menos de 2 anos de empresa, faixa salarial mais baixa).
-- O analise.py confere se esses 3 continuam no topo da 09.
WITH pontos AS (
    SELECT
        saiu,
        (CASE WHEN hora_extra = 'Yes' THEN 1 ELSE 0 END)
      + (CASE WHEN anos_empresa < 2  THEN 1 ELSE 0 END)
      + (CASE WHEN faixa_salarial = 1 THEN 1 ELSE 0 END) AS fatores
    FROM base
)
SELECT
    fatores,
    COUNT(*)                                            AS funcionarios,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS pct_funcionarios,
    SUM(saiu)                                           AS sairam,
    ROUND(100.0 * AVG(saiu), 1)                         AS taxa_saida_pct,
    ROUND(100.0 * SUM(saiu) / SUM(SUM(saiu)) OVER (), 1) AS pct_das_saidas
FROM pontos
GROUP BY fatores
ORDER BY fatores;
