-- Pergunta: quais fatores mais separam quem sai de quem fica?
-- Cada fator divide a empresa em dois grupos (tem o fator / não tem).
-- Comparo a taxa de saída dos dois grupos:
--   diferenca_pp = taxa do grupo com o fator - taxa do resto (em pontos percentuais)
--   vezes_maior  = taxa do grupo com o fator / taxa do resto
-- Só entram fatores ligados ao trabalho, que o RH consegue acompanhar.
-- Idade, gênero e estado civil ficam de fora de propósito.
-- Participação em ações também fica de fora: nesta base ela funciona como
-- estado civil (todos os solteiros têm nível 0).
-- As contagens (com e sem o fator) alimentam o intervalo de confiança e o
-- teste qui-quadrado calculados no analise.py.
-- grupo_relevante = 1 quando o grupo tem pelo menos 10% dos funcionários,
-- para um grupo pequeno não liderar o ranking por acaso.
WITH marcas AS (
    SELECT saiu, 'Faz hora extra' AS fator, CASE WHEN hora_extra = 'Yes' THEN 1 ELSE 0 END AS tem FROM base
    UNION ALL SELECT saiu, 'Menos de 2 anos de empresa', CASE WHEN anos_empresa < 2 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Faixa salarial mais baixa (25% que ganham menos)', CASE WHEN faixa_salarial = 1 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Viaja com frequência', CASE WHEN viagens = 'Travel_Frequently' THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Satisfação baixa com o ambiente', CASE WHEN satisf_ambiente = 1 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Satisfação baixa com o trabalho', CASE WHEN satisf_trabalho = 1 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Equilíbrio vida e trabalho ruim', CASE WHEN equilibrio_vida = 1 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Envolvimento baixo com o trabalho', CASE WHEN envolvimento = 1 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, 'Mora a mais de 10 de distância', CASE WHEN distancia_casa > 10 THEN 1 ELSE 0 END FROM base
    UNION ALL SELECT saiu, '5 anos ou mais sem promoção', CASE WHEN anos_sem_promocao >= 5 THEN 1 ELSE 0 END FROM base
),
por_fator AS (
    SELECT
        fator,
        SUM(tem)                                                    AS funcionarios_com_fator,
        SUM(saiu * tem)                                             AS sairam_com_fator,
        SUM(1 - tem)                                                AS funcionarios_sem_fator,
        SUM(saiu * (1 - tem))                                       AS sairam_sem_fator,
        100.0 * SUM(tem) / COUNT(*)                                 AS pct_funcionarios,
        100.0 * SUM(saiu * tem) / SUM(tem)                          AS taxa_com_fator,
        100.0 * SUM(saiu * (1 - tem)) / SUM(1 - tem)                AS taxa_sem_fator
    FROM marcas
    GROUP BY fator
)
SELECT
    fator,
    funcionarios_com_fator,
    sairam_com_fator,
    funcionarios_sem_fator,
    sairam_sem_fator,
    ROUND(pct_funcionarios, 1)                        AS pct_funcionarios,
    ROUND(taxa_com_fator, 1)                          AS taxa_com_fator_pct,
    ROUND(taxa_sem_fator, 1)                          AS taxa_sem_fator_pct,
    ROUND(taxa_com_fator - taxa_sem_fator, 1)         AS diferenca_pp,
    ROUND(taxa_com_fator / taxa_sem_fator, 1)         AS vezes_maior,
    CASE WHEN pct_funcionarios >= 10 THEN 1 ELSE 0 END AS grupo_relevante
FROM por_fator
ORDER BY grupo_relevante DESC, diferenca_pp DESC;
