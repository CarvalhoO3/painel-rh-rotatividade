-- Apoio ao painel: contagens por departamento, cargo e pelos 3 fatores do topo.
-- Cada linha é um grupo de pessoas com a mesma combinação de
-- departamento, cargo, tempo de empresa (mesmas faixas da 07),
-- hora extra (1 = faz) e faixa salarial (1 a 4, como na 04).
-- O painel soma essas linhas para filtrar por departamento e cargo
-- sem levar a base linha a linha para a página.
-- O analise.py confere se os totais batem com as consultas 04, 05, 07 e 10.
SELECT
    departamento,
    cargo,
    CASE WHEN anos_empresa < 2  THEN 1
         WHEN anos_empresa < 5  THEN 2
         WHEN anos_empresa < 10 THEN 3
         ELSE 4 END                                  AS tempo_ordem,
    CASE WHEN hora_extra = 'Yes' THEN 1 ELSE 0 END   AS hora_extra,
    faixa_salarial,
    COUNT(*)                                         AS funcionarios,
    SUM(saiu)                                        AS sairam
FROM base
GROUP BY departamento, cargo, tempo_ordem, hora_extra, faixa_salarial
ORDER BY departamento, cargo, tempo_ordem, hora_extra, faixa_salarial;
