-- Pergunta: quem ganha menos sai mais?
-- 4 faixas do mesmo tamanho pelo salário mensal (ver 00_base.sql).
SELECT
    faixa_salarial,
    MIN(salario_mensal)            AS salario_min,
    MAX(salario_mensal)            AS salario_max,
    COUNT(*)                       AS funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY faixa_salarial
ORDER BY faixa_salarial;
