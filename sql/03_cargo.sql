-- Pergunta: quais cargos perdem mais gente?
-- Cargos pequenos oscilam mais: olhar a coluna funcionarios antes de concluir.
SELECT
    cargo,
    COUNT(*)                       AS funcionarios,
    SUM(saiu)                      AS sairam,
    ROUND(100.0 * AVG(saiu), 1)    AS taxa_saida_pct
FROM base
GROUP BY cargo
ORDER BY taxa_saida_pct DESC;
