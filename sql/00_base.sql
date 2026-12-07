-- Visão de apoio usada pelas outras consultas (não gera CSV).
-- Uma linha por funcionário. saiu = 1 quando Attrition = 'Yes'.
-- faixa_salarial: divide os funcionários em 4 grupos do mesmo tamanho
-- pelo salário mensal (1 = 25% que ganham menos, 4 = 25% que ganham mais).
-- O número do funcionário desempata salários iguais, para o corte ser sempre o mesmo.
CREATE VIEW base AS
SELECT
    EmployeeNumber                                   AS id,
    CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END    AS saiu,
    Department                                       AS departamento,
    JobRole                                          AS cargo,
    OverTime                                         AS hora_extra,
    DistanceFromHome                                 AS distancia_casa,
    YearsAtCompany                                   AS anos_empresa,
    YearsSinceLastPromotion                          AS anos_sem_promocao,
    MonthlyIncome                                    AS salario_mensal,
    JobSatisfaction                                  AS satisf_trabalho,
    EnvironmentSatisfaction                          AS satisf_ambiente,
    WorkLifeBalance                                  AS equilibrio_vida,
    JobInvolvement                                   AS envolvimento,
    StockOptionLevel                                 AS nivel_acoes,
    BusinessTravel                                   AS viagens,
    NTILE(4) OVER (ORDER BY MonthlyIncome, EmployeeNumber) AS faixa_salarial
FROM funcionarios;
