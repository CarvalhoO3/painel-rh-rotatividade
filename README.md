# Painel de RH: quem sai, onde e quem tem mais risco

Projeto de portfólio de análise de dados sobre rotatividade de funcionários, com SQL, Python e um painel em HTML.

**[Ver o painel](https://carvalhoo3.github.io/painel-rh-rotatividade/painel.html)**

![Taxa de saída por fator](graficos/fatores.png)

## Pergunta de negócio

Se eu fosse analista de dados do RH, o que levaria para a reunião sobre saída de funcionários?

1. Quantas pessoas saem e onde a saída é maior (departamento e cargo).
2. Como a saída muda com salário, hora extra, distância de casa, tempo de empresa e satisfação.
3. Quais 3 fatores mais separam quem sai de quem fica.
4. Quem tem mais risco de sair.
5. O que o RH pode fazer com isso.

## Dados

- **Fonte:** [IBM HR Analytics Employee Attrition & Performance](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset), no Kaggle. A própria página avisa que é uma base **fictícia, criada por cientistas de dados da IBM**. São 1.470 funcionários e 35 colunas, uma linha por pessoa.
- **Licença:** [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) para a base e [Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) para o conteúdo, como declarado na página do Kaggle e no repositório da IBM ([IBM/employee-attrition-aif360](https://github.com/IBM/employee-attrition-aif360)). As duas permitem uso e redistribuição, com crédito à fonte.
- **Cópia usada para baixar:** o arquivo `data/emp_attrition.csv` desse repositório da IBM. Tem o mesmo conteúdo do CSV do Kaggle, `WA_Fn-UseC_-HR-Employee-Attrition.csv` (mesmas linhas e colunas).
- **Período:** a base não informa. É uma foto só da empresa, com a marcação de quem saiu.
- **Filtros:** nenhum. Ignorei 3 colunas com o mesmo valor em todas as linhas (`EmployeeCount`, `Over18`, `StandardHours`).

## O que foi feito

1. **Conferência dos dados:** o script confere número de linhas, campos vazios (nenhum), funcionários repetidos (nenhum) e colunas sem variação.
2. **Banco SQLite:** o CSV vira a tabela `funcionarios`, e a visão `base` (em [`sql/00_base.sql`](sql/00_base.sql)) renomeia as colunas e cria as faixas salariais.
3. **12 consultas SQL comentadas** na pasta [`sql/`](sql/):
   - `01_taxa_geral.sql`: quantos saíram e a fatia deles na folha
   - `02_departamento.sql` e `03_cargo.sql`: taxa de saída por área e por cargo
   - `04_faixa_salarial.sql`: taxa por faixa de salário (4 grupos do mesmo tamanho)
   - `05_hora_extra.sql`, `06_distancia_casa.sql`, `07_tempo_empresa.sql`: os outros recortes pedidos
   - `08_satisfacao.sql`: taxa pelas notas da pesquisa interna (trabalho, ambiente, equilíbrio vida e trabalho)
   - `09_fatores.sql`: compara a taxa de quem tem cada fator com a do resto da empresa
   - `10_perfil_risco.sql`: taxa pelo número de fatores de risco que a pessoa tem
   - `11_salario_tempo.sql`: salário médio de quem tem menos de 2 anos de empresa e do resto
   - `13_recortes_painel.sql`: contagens por departamento, cargo e pelos 3 fatores, usadas pelos filtros do painel (o script confere se os totais batem com as consultas 04, 05, 07 e 10)
4. **Regressão logística** feita no `analise.py` com numpy (sem biblioteca extra), para ver os fatores juntos.
5. **Gráficos** em [`graficos/`](graficos/) e **painel** de uma página: [`painel.html`](painel.html), que abre direto no navegador e funciona no celular. O visual fica em [`modelo/painel.html`](modelo/painel.html) e o script preenche com os dados de `resultados/`. Os gráficos do painel são desenhados no navegador, sem biblioteca externa, com filtro por departamento e cargo, dica ao passar o mouse e tabelas ordenáveis. Sem JavaScript, o painel mostra os PNG.
6. Os resultados de cada consulta ficam em CSV na pasta [`resultados/`](resultados/).

### Como escolhi os 3 fatores

Cada fator divide a empresa em dois grupos: quem tem e quem não tem. Comparo a taxa de saída dos dois e ordeno pela diferença em pontos percentuais. Só entram grupos com pelo menos 10% dos funcionários, para um grupo pequeno não ficar no topo por acaso. "Envolvimento baixo" e "equilíbrio vida e trabalho ruim" têm diferença grande, mas cada um tem menos de 6% das pessoas; eles aparecem na tabela e na regressão.

### A regressão, em português

Vários fatores andam juntos. Quem tem menos de 2 anos de empresa ganha em média 4.565 por mês, contra 6.835 do resto, e 52,1% dessas pessoas estão na faixa salarial mais baixa ([`sql/11_salario_tempo.sql`](sql/11_salario_tempo.sql)). A comparação simples não separa um fator do outro. A regressão logística olha todos ao mesmo tempo e estima quanto as **chances** de saída mudam junto com cada fator quando os outros ficam iguais. Razão de chances 2 quer dizer chances duas vezes maiores.

O que ela **não** prova: que o fator causa a saída. Ela mostra associação numa base fictícia, e foi medida na própria base, sem teste em dados novos (AUC 0,80 nos mesmos dados, o que tende a ser otimista).

![Regressão logística](graficos/regressao.png)

### Cuidados nas contas

- **Sem custo de rotatividade.** A base não traz custo de contratação, treinamento ou vaga aberta, e não diz a moeda. Estimar custo exigiria inventar um percentual do salário, então não fiz. O único número de dinheiro é a fatia da folha mensal que estava com quem saiu.
- **Distância de casa** não tem unidade na base (km ou milhas). Uso só as faixas.
- **Faixas salariais** são 4 grupos com o mesmo número de pessoas. Salários iguais na fronteira podem cair em faixas vizinhas.
- **Idade, gênero e estado civil** ficaram fora dos fatores. Não devem ser usados para decidir sobre pessoas.
- **Participação em ações** ficou fora dos fatores e da regressão: nesta base ela funciona como estado civil (todos os solteiros têm nível 0 de ações).
- Cargos pequenos oscilam mais. As tabelas mostram quantas pessoas há em cada grupo.

## Conclusões

Números gerados pelo `analise.py` (também em [`resultados/conclusoes.md`](resultados/conclusoes.md) e `resultados/numeros.json`):

<!-- CONCLUSOES:INICIO -->
1. Taxa geral: 237 de 1.470 funcionários saíram (16,1%). Juntos, eles somavam 11,9% da folha mensal.
2. Onde: Vendas tem a maior taxa (20,6%) e Pesquisa e Desenvolvimento a menor (13,8%). Por cargo, Representante de vendas lidera com 39,8% (83 pessoas); Diretor de pesquisa tem 2,5%.
3. Os 3 fatores que mais separam quem sai de quem fica: ter menos de 2 anos de empresa (+22,0 pontos percentuais, 2,7 vezes a taxa do resto), fazer hora extra (+20,1 pontos, 2,9 vezes) e estar na faixa salarial mais baixa (+17,6 pontos, 2,5 vezes).
4. Hora extra: a taxa de saída de quem faz é 30,5%; de quem não faz, 10,4%. Na regressão, com os outros fatores no modelo, quem faz hora extra tem chances de saída 4,77 vezes maiores; quem tem menos de 2 anos de empresa, 3,35 vezes; a faixa salarial mais baixa, 3,27 vezes.
5. Satisfação pesa, mas menos: com satisfação baixa no ambiente a taxa é 25,4% (contra 13,5% na nota mais alta). Distância de casa: 13,8% entre quem mora mais perto (faixa 1 a 5) e 22,1% entre quem mora mais longe (21 a 29).
6. Quem tem mais risco: entre os 32 funcionários com os 3 fatores, 81,3% saíram. Quem tem 2 ou 3 fatores é 15,2% da empresa e concentra 42,6% das saídas. Sem nenhum fator, a taxa cai para 7,4%.
<!-- CONCLUSOES:FIM -->

![Cargos](graficos/cargos.png)
![Recortes](graficos/recortes.png)
![Satisfação](graficos/satisfacao.png)
![Perfil de risco](graficos/perfil_risco.png)

## Recomendações para o RH

<!-- RECOMENDACOES:INICIO -->
1. Acompanhar de perto os primeiros 2 anos: a taxa de saída nessa fase é 34,9%, contra 10,4% de quem tem 10 anos ou mais. Conversas de acompanhamento aos 3, 6 e 12 meses e um padrinho para cada pessoa nova.
2. Pôr limite e controle na hora extra: 28,3% da empresa faz hora extra e a taxa de saída desse grupo é 30,5%. Medir por equipe todo mês e redistribuir carga nas equipes com mais gente em hora extra.
3. Revisar os salários da faixa mais baixa: entre os 25% que ganham menos (até 2.911 por mês) a taxa de saída é 29,3%, contra 10,4% na faixa mais alta. Comparar esses salários com o mercado antes de abrir novas vagas no mesmo valor.
4. Olhar o cargo de representante de vendas em separado: 39,8% de saída. Fazer entrevista de desligamento em todas as saídas desse cargo para descobrir o motivo, que a base não mostra.
5. Montar uma lista de atenção com quem ainda está na empresa e tem 2 ou 3 dos fatores (122 pessoas; das 223 com esse perfil, 101 já saíram). O objetivo é conversar e corrigir condições de trabalho, sem usar a lista para punir ninguém.
<!-- RECOMENDACOES:FIM -->

Como a base é fictícia, estas recomendações mostram o raciocínio. Numa empresa real, o próximo passo seria repetir a análise com os dados dela e medir de novo depois de cada mudança.

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas, numpy e matplotlib:

```
python -m pip install pandas matplotlib
```

O `-I` nos comandos abaixo faz o Python ignorar pacotes instalados só para o seu usuário. Se aparecer "No module named pandas", instale num ambiente virtual (`python -m venv .venv`, ative e rode o pip de novo) ou rode sem o `-I`.

Baixe o CSV para a pasta `dados/` (PowerShell, dentro da pasta do projeto):

```powershell
mkdir dados
curl.exe -L -o "dados\WA_Fn-UseC_-HR-Employee-Attrition.csv" "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"
```

Se preferir a fonte do Kaggle, baixe o zip, e coloque o `WA_Fn-UseC_-HR-Employee-Attrition.csv` em `dados/`.

Depois rode:

```
python -I analise.py
```

O comando gera `graficos/`, `resultados/` e `painel.html`.

## Ferramentas

SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.
