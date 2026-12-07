-- Pergunta: satisfação baixa anda junto com saída?
-- Notas de 1 (baixa) a 4 (muito alta), respondidas pelo funcionário.
-- Três perguntas da pesquisa, empilhadas numa tabela só.
SELECT 'Satisfação com o trabalho' AS pergunta, satisf_trabalho AS nota,
       COUNT(*) AS funcionarios, SUM(saiu) AS sairam, ROUND(100.0 * AVG(saiu), 1) AS taxa_saida_pct
FROM base GROUP BY satisf_trabalho
UNION ALL
SELECT 'Satisfação com o ambiente', satisf_ambiente,
       COUNT(*), SUM(saiu), ROUND(100.0 * AVG(saiu), 1)
FROM base GROUP BY satisf_ambiente
UNION ALL
SELECT 'Equilíbrio vida e trabalho', equilibrio_vida,
       COUNT(*), SUM(saiu), ROUND(100.0 * AVG(saiu), 1)
FROM base GROUP BY equilibrio_vida
ORDER BY pergunta, nota;
