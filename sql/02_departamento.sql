-- Pergunta: em qual departamento a taxa de saída é maior?
SELECT
    departamento,
    COUNT(*)                       AS funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY departamento
ORDER BY taxa_saida_pct DESC;
