-- Pergunta: em que fase da carreira na empresa as pessoas mais saem?
SELECT
    CASE WHEN anos_empresa < 2  THEN 1
         WHEN anos_empresa < 5  THEN 2
         WHEN anos_empresa < 10 THEN 3
         ELSE 4 END                                    AS ordem,
    CASE WHEN anos_empresa < 2  THEN 'Menos de 2 anos'
         WHEN anos_empresa < 5  THEN '2 a 4 anos'
         WHEN anos_empresa < 10 THEN '5 a 9 anos'
         ELSE '10 anos ou mais' END                    AS tempo_empresa,
    COUNT(*)                       AS funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY ordem, tempo_empresa
ORDER BY ordem;
