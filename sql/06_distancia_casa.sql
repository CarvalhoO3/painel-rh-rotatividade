-- Pergunta: morar longe aumenta a saída?
-- A base não diz a unidade da distância (km ou milhas); uso só as faixas.
SELECT
    CASE WHEN distancia_casa <= 5  THEN 1
         WHEN distancia_casa <= 10 THEN 2
         WHEN distancia_casa <= 20 THEN 3
         ELSE 4 END                                    AS ordem,
    CASE WHEN distancia_casa <= 5  THEN '1 a 5'
         WHEN distancia_casa <= 10 THEN '6 a 10'
         WHEN distancia_casa <= 20 THEN '11 a 20'
         ELSE '21 a 29' END                            AS faixa_distancia,
    COUNT(*)                       AS funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY ordem, faixa_distancia
ORDER BY ordem;
