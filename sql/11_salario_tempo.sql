-- Pergunta: quem está há menos tempo na empresa ganha menos?
-- Serve para mostrar que dois fatores (tempo de empresa e salário) andam juntos,
-- motivo de olhar os fatores ao mesmo tempo na regressão logística.
SELECT
    CASE WHEN anos_empresa < 2 THEN 'Menos de 2 anos' ELSE '2 anos ou mais' END AS grupo,
    COUNT(*)                                              AS funcionarios,
    ROUND(AVG(salario_mensal), 0)                         AS salario_medio,
    ROUND(100.0 * AVG(CASE WHEN faixa_salarial = 1 THEN 1.0 ELSE 0 END), 1) AS pct_na_faixa_mais_baixa
FROM base
GROUP BY grupo
ORDER BY salario_medio;
