-- Pergunta: quem faz hora extra sai mais?
SELECT
    CASE hora_extra WHEN 'Yes' THEN 'Faz hora extra' ELSE 'Não faz hora extra' END AS grupo,
    COUNT(*)                       AS funcionarios,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY grupo
ORDER BY taxa_saida_pct DESC;
