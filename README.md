# Painel de RH: quem sai, onde e quem tem mais risco

*[Read in English](README.en.md)*

Dos 32 funcionários que faziam hora extra, tinham menos de 2 anos de casa e estavam na faixa salarial mais baixa, 81,3% saíram. Como o grupo é pequeno, o intervalo de 95% vai de 64,7% a 91,1%. Sem nenhum desses três fatores, a taxa cai para 7,4% (de 5,7% a 9,6%). A empresa toda perdeu 237 de 1.470 pessoas (16,1%) numa base fictícia de RH criada pela IBM e publicada no Kaggle, que analisei com SQL e Python.

[Painel com filtro por departamento e cargo](https://carvalhoo3.github.io/painel-rh-rotatividade/painel.html)

![Taxa de saída por fator](graficos/fatores.png)

## O que eu levaria para o RH

O pedido que imaginei foi o de uma gerente de RH: "por que as pessoas saem e onde eu começo?". A resposta curta são estas cinco ações, cada uma com o número que a sustenta.

<!-- RECOMENDACOES:INICIO -->
1. Acompanhar de perto os primeiros 2 anos: a taxa de saída nessa fase é 34,9%, contra 10,4% de quem tem 10 anos ou mais. Conversas de acompanhamento aos 3, 6 e 12 meses e um padrinho para cada pessoa nova.
2. Pôr limite e controle na hora extra: 28,3% da empresa faz hora extra e a taxa de saída desse grupo é 30,5%. Medir por equipe todo mês e redistribuir carga nas equipes com mais gente em hora extra.
3. Revisar os salários da faixa mais baixa: entre os 25% que ganham menos (até 2.911 por mês) a taxa de saída é 29,3%, contra 10,4% na faixa mais alta. Comparar esses salários com o mercado antes de abrir novas vagas no mesmo valor.
4. Olhar o cargo de representante de vendas em separado: 39,8% de saída. Fazer entrevista de desligamento em todas as saídas desse cargo para descobrir o motivo, que a base não mostra.
5. Montar uma lista de atenção com quem tem 2 ou 3 dos fatores (223 pessoas). O objetivo é conversar e corrigir condições de trabalho, sem usar a lista para punir ninguém.
<!-- RECOMENDACOES:FIM -->

Como a base é fictícia, as ações mostram o raciocínio. Numa empresa real, eu repetiria a análise com os dados dela e mediria de novo depois de cada mudança.

## Os números por trás das ações

<!-- CONCLUSOES:INICIO -->
1. Taxa geral: 237 de 1.470 funcionários saíram (16,1%). Juntos, eles somavam 11,9% da folha mensal.
2. Onde: Vendas tem a maior taxa (20,6%) e Pesquisa e Desenvolvimento a menor (13,8%). Por cargo, Representante de vendas lidera com 39,8% (83 pessoas); Diretor de pesquisa tem 2,5%.
3. Os 3 fatores que mais separam quem sai de quem fica: ter menos de 2 anos de empresa (+22,0 pontos percentuais, 2,7 vezes a taxa do resto), fazer hora extra (+20,1 pontos, 2,9 vezes) e estar na faixa salarial mais baixa (+17,6 pontos, 2,5 vezes).
4. Hora extra: a taxa de saída de quem faz é 30,5%; de quem não faz, 10,4%. A diferença de 20,1 pontos tem intervalo de 95% de 15,4 a 25,0 pontos (qui-quadrado, p menor que 0,001). Na regressão, com os outros fatores no modelo, quem faz hora extra tem chances de saída 4,77 vezes maiores; quem tem menos de 2 anos de empresa, 3,35 vezes; a faixa salarial mais baixa, 3,27 vezes.
5. Satisfação pesa, mas menos: com satisfação baixa no ambiente a taxa é 25,4% (contra 13,5% na nota mais alta). Distância de casa: 13,8% entre quem mora mais perto (faixa 1 a 5) e 22,1% entre quem mora mais longe (21 a 29).
6. Quem tem mais risco: entre os 32 funcionários com os 3 fatores, 81,3% saíram (intervalo de 95%: 64,7% a 91,1%). Quem tem 2 ou 3 fatores é 15,2% da empresa e concentra 42,6% das saídas. Sem nenhum fator, a taxa cai para 7,4%.
<!-- CONCLUSOES:FIM -->

A lista acima e as ações são escritas pelo `analise.py` em [`resultados/numeros.json`](resultados/numeros.json) e [`resultados/conclusoes.md`](resultados/conclusoes.md).

![Cargos](graficos/cargos.png)
![Perfil de risco](graficos/perfil_risco.png)

### Quanto dá para confiar em cada número

A taxa geral, cada um dos 10 fatores e o grupo de 3 fatores têm intervalo de Wilson de 95%, que se comporta bem em grupo pequeno. Cada comparação "quem tem o fator contra o resto" tem um teste qui-quadrado e um intervalo para a diferença (método de Newcombe). Os fatores e o grupo de 3 fatores estão em [`resultados/14_intervalos_testes.csv`](resultados/14_intervalos_testes.csv); a taxa geral, em [`resultados/numeros.json`](resultados/numeros.json). As taxas por cargo, departamento, nota de satisfação, distância e tempo de casa, e as dos filtros do painel, saem sem intervalo nem teste: servem para mostrar onde olhar, e grupos pequenos podem variar bastante.

- A taxa geral de 16,1% tem intervalo de 14,3% a 18,1%.
- Os três fatores do topo seguem separados mesmo na ponta de baixo do intervalo: a diferença vai de 15,6 a 28,8 pontos para menos de 2 anos de empresa, de 15,4 a 25,0 para hora extra e de 12,8 a 22,8 para a faixa salarial mais baixa.
- Testei 10 fatores, então usei o limite de Bonferroni (p abaixo de 0,005) em vez de 0,05. Passam 9. O que fica de fora é "5 anos ou mais sem promoção": 14,2% de saída contra 16,5% do resto, e o intervalo da diferença passa pelo zero.
- No grupo dos 3 fatores, com 32 pessoas, troquei o qui-quadrado pelo teste exato de Fisher. A distância para quem não tem nenhum fator dificilmente vem do acaso (p menor que 0,001), mas o 81,3% em si é impreciso: qualquer valor entre 64,7% e 91,1% é compatível com os dados.

### Como escolhi os 3 fatores

Cada fator divide a empresa em dois grupos: quem tem e quem não tem. Comparo a taxa de saída dos dois e ordeno pela diferença em pontos percentuais. Só entram grupos com pelo menos 10% dos funcionários, para um grupo pequeno não ficar no topo por acaso. "Envolvimento baixo" e "equilíbrio vida e trabalho ruim" têm diferença grande, mas cada um tem menos de 6% das pessoas; eles aparecem na tabela e na regressão.

### Os fatores juntos, na regressão

Vários fatores andam juntos. Quem tem menos de 2 anos de empresa ganha em média 4.565 por mês, contra 6.835 do resto, e 52,1% dessas pessoas estão na faixa salarial mais baixa ([`sql/11_salario_tempo.sql`](sql/11_salario_tempo.sql)). A comparação simples não separa um fator do outro. A regressão logística, feita no `analise.py` só com numpy, olha todos ao mesmo tempo e estima quanto as chances de saída mudam junto com cada fator quando os outros ficam iguais. Razão de chances 2 quer dizer chances duas vezes maiores. O intervalo de 95% de cada razão está em [`resultados/12_regressao_logistica.csv`](resultados/12_regressao_logistica.csv): para hora extra, vai de 3,44 a 6,62.

![Regressão logística](graficos/regressao.png)

## A base

[IBM HR Analytics Employee Attrition & Performance](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset), no Kaggle. A própria página avisa que é uma base fictícia, criada por cientistas de dados da IBM: 1.470 funcionários, 35 colunas, uma linha por pessoa. Nenhum número daqui descreve uma empresa de verdade. A licença é a [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) para a base e a [Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) para o conteúdo, como declarado no Kaggle e no repositório da IBM ([IBM/employee-attrition-aif360](https://github.com/IBM/employee-attrition-aif360)). As duas permitem uso e redistribuição com crédito. O CSV fica fora deste repositório; aqui só entram os resultados agregados.

Baixei o `data/emp_attrition.csv` desse repositório da IBM, que tem as mesmas linhas e colunas do CSV do Kaggle (`WA_Fn-UseC_-HR-Employee-Attrition.csv`). A base não informa período: é uma foto da empresa com a marcação de quem saiu. Não filtrei linhas; só ignorei 3 colunas com o mesmo valor em todas (`EmployeeCount`, `Over18`, `StandardHours`).

## As consultas

O script confere linhas, campos vazios (nenhum), funcionários repetidos (nenhum) e colunas sem variação. Depois o CSV vira a tabela `funcionarios`, e a visão `base` ([`sql/00_base.sql`](sql/00_base.sql)) renomeia as colunas e cria as faixas salariais com `NTILE(4) OVER (...)`. São 12 consultas comentadas em [`sql/`](sql/):

- `01_taxa_geral.sql`, `02_departamento.sql` e `03_cargo.sql`: quantos saíram e onde.
- `04_faixa_salarial.sql`, `05_hora_extra.sql`, `06_distancia_casa.sql`, `07_tempo_empresa.sql` e `08_satisfacao.sql`: um recorte por consulta.
- `09_fatores.sql`: taxa de quem tem cada fator contra a do resto da empresa, com as contagens que alimentam os testes.
- `10_perfil_risco.sql`: taxa pelo número de fatores de risco da pessoa.
- `11_salario_tempo.sql`: salário médio de quem tem menos de 2 anos e do resto.
- `13_recortes_painel.sql`: contagens usadas pelos filtros do painel; o script confere se os totais batem com as consultas 04, 05, 07 e 10.

A consulta do perfil de risco é a que sustenta o número do topo. Ela soma os fatores de cada pessoa numa CTE e usa funções de janela para calcular a fatia de funcionários e de saídas de cada grupo:

```sql
WITH pontos AS (
    SELECT
        saiu,
        (CASE WHEN hora_extra = 'Yes' THEN 1 ELSE 0 END)
      + (CASE WHEN anos_empresa < 2  THEN 1 ELSE 0 END)
      + (CASE WHEN faixa_salarial = 1 THEN 1 ELSE 0 END) AS fatores
    FROM base
)
SELECT
    fatores,
    COUNT(*)                                            AS funcionarios,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS pct_funcionarios,
    SUM(saiu)                                           AS sairam,
    ROUND(100.0 * AVG(saiu), 1)                         AS taxa_saida_pct,
    ROUND(100.0 * SUM(saiu) / SUM(SUM(saiu)) OVER (), 1) AS pct_das_saidas
FROM pontos
GROUP BY fatores
```

O painel sai de [`modelo/painel.html`](modelo/painel.html), preenchido pelo script com os dados de `resultados/`. Os gráficos são desenhados no navegador, sem biblioteca externa nem fonte baixada; os PNG ficam como reserva para quem abre a página com JavaScript desligado.

![Recortes](graficos/recortes.png)
![Satisfação](graficos/satisfacao.png)

## Onde a análise para

- A base não traz custo de contratação, treinamento ou vaga aberta, e não diz a moeda. O único número de dinheiro é a fatia da folha mensal que estava com quem saiu.
- A regressão mostra quais fatores andam com a saída, sem provar que eles a causam. Foi medida na própria base, sem teste em dados novos: o AUC de 0,80 nos mesmos dados tende a ser otimista.
- É uma foto de um momento só. Sem datas, não dá para saber se a hora extra veio antes da decisão de sair ou depois.
- Distância de casa não tem unidade na base (km ou milhas), por isso uso só as faixas.
- As faixas salariais são 4 grupos com o mesmo número de pessoas, e salários iguais na fronteira podem cair em faixas vizinhas.
- Cargos pequenos oscilam mais. As tabelas mostram quantas pessoas há em cada grupo.

## Escolhas que fiz e por quê

Deixei idade, gênero e estado civil fora dos fatores. Eles estão na base, mas uma lista de atenção usada para decidir sobre pessoas não deveria se apoiar neles. Pelo mesmo motivo deixei fora a participação em ações: ao cruzar com estado civil, vi que todos os solteiros têm nível 0, então na prática ela repetia o estado civil com outro nome.

Preferi três fatores simples, que qualquer gerente consegue checar numa planilha, a uma nota de risco tirada da regressão. A nota poderia acertar mais na própria base, mas seria mais difícil de explicar e de auditar.

Não estimei custo de rotatividade em dinheiro. Essa conta parte de um percentual do salário que alguém precisa escolher, e a base não dá nenhuma pista de qual seria.

A conferência pegou um erro meu ao colocar os intervalos. O Python arredondou 26 de 32 (81,25%) para 81,2%, e o SQLite, que gera o resto dos números, para 81,3%. O mesmo grupo aparecia com dois valores em arquivos diferentes. Troquei o arredondamento do Python para "meio para cima", igual ao do SQLite, e agora os dois batem.

## Próximos passos

- Separar uma parte das pessoas para testar a regressão em dados que ela não viu, e medir o AUC de novo.
- Com dados reais e datas de saída, trocar a foto por uma análise de sobrevivência: quanto tempo as pessoas ficam e em que mês a saída acelera.
- Medir as ações: comparar a taxa de saída das equipes que reduzirem a hora extra com a das que não reduzirem, no mesmo período.
- Juntar o motivo de saída das entrevistas de desligamento, que a base não tem.

## Rodar de novo

Com Python 3.9 ou mais novo e pandas, numpy e matplotlib (`python -m pip install pandas numpy matplotlib`), baixe o CSV para `dados/` e rode o script (PowerShell, dentro da pasta do projeto):

```powershell
mkdir dados
curl.exe -L -o "dados\WA_Fn-UseC_-HR-Employee-Attrition.csv" "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"
python analise.py
```

Também serve o `WA_Fn-UseC_-HR-Employee-Attrition.csv` do zip do Kaggle. O comando gera `graficos/`, `resultados/` e `painel.html`.

Ferramentas: SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.

## Licença

O código está sob a [licença MIT](LICENSE). Os dados seguem a ODbL 1.0 e a DbCL 1.0, como descrito em "A base".
