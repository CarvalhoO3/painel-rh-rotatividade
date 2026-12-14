# HR attrition: who leaves, where, and who is most at risk

*[Leia em português](README.md)*

Among the 32 employees who worked overtime, had less than 2 years at the company and sat in the lowest pay band, 81.3% left. The group is small, so the 95% confidence interval runs from 64.7% to 91.1%. With none of those three factors, attrition drops to 7.4% (5.7% to 9.6%). Company-wide, 237 of 1,470 people left (16.1%, interval 14.3% to 18.1%).

The data is fictional. It is the IBM HR Analytics sample published on Kaggle, created by IBM data scientists for practice, so no number here describes a real company. I analysed it with SQL (SQLite) and Python.

[Interactive dashboard, filterable by department and job role](https://carvalhoo3.github.io/painel-rh-rotatividade/painel.html) (the page is in Portuguese)

![Attrition rate by factor](graficos/fatores.png)

## The question I set myself

I pictured an HR manager asking: "why do people leave, and where do I start?" My answer is a short list of three work-related factors that anyone can check in a spreadsheet:

| Factor | Attrition with the factor | Rest of the company | Gap (95% interval) |
|---|---|---|---|
| Less than 2 years at the company | 34.9% | 12.9% | 22.0 points (15.6 to 28.8) |
| Works overtime | 30.5% | 10.4% | 20.1 points (15.4 to 25.0) |
| Lowest pay band (bottom 25%) | 29.3% | 11.7% | 17.6 points (12.8 to 22.8) |

People with 2 or 3 of these factors are 15.2% of the workforce and account for 42.6% of everyone who left.

## What I would bring to the meeting

1. Follow new hires closely during their first 2 years, with check-ins at 3, 6 and 12 months and a buddy for each person.
2. Track overtime by team every month and rebalance work where it piles up; 28.3% of the company works overtime.
3. Benchmark the lowest pay band (up to 2,911 per month; the dataset does not state the currency) against the market before opening new roles at that level.
4. Interview every sales representative who leaves. That role has the highest attrition (39.8%), and the data does not record why people leave.
5. Keep a watch list of the 223 people with 2 or 3 factors, used to talk and fix working conditions, never to punish anyone.

## How sure I am

The overall rate, each of the 10 factors and the 3-factor group carry a 95% Wilson interval, and every "with the factor versus the rest" comparison has a chi-square test plus a Newcombe interval for the gap. Factors and the 3-factor group are in [`resultados/14_intervalos_testes.csv`](resultados/14_intervalos_testes.csv); the overall rate is in [`resultados/numeros.json`](resultados/numeros.json). Rates by role, department, satisfaction score, distance and tenure, and the panel filters, have no interval or test: they show where to look, and small groups can swing a lot.

I tested 10 factors, so I used a Bonferroni threshold (p below 0.005) instead of 0.05. Nine pass. The one that does not is "5 or more years without promotion" (14.2% versus 16.5%), whose gap interval crosses zero. For the 32-person group I switched to Fisher's exact test: its distance from the no-factor group is very unlikely to be chance (p below 0.001), but the 81.3% itself is imprecise.

Several factors move together: people with under 2 years earn 4,565 per month on average against 6,835 for everyone else, and 52.1% of them are in the lowest pay band. A logistic regression written by hand in numpy looks at all factors at once. Holding the others fixed, overtime goes with 4.77 times higher odds of leaving (95% interval 3.44 to 6.62), short tenure with 3.35 times and the lowest pay band with 3.27 times. The regression describes which factors go together with leaving; it does not prove they cause it. It was fitted and scored on the same data, so its AUC of 0.80 is likely optimistic.

![Logistic regression](graficos/regressao.png)

## The SQL behind the headline

The CSV is loaded into SQLite and a view ([`sql/00_base.sql`](sql/00_base.sql)) renames columns and builds pay bands with `NTILE(4) OVER (...)`. Twelve commented queries live in [`sql/`](sql/) and run inside `analise.py`. This one produces the headline: a CTE counts each person's risk factors and window functions give each group's share of headcount and of leavers.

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

The dashboard is built from [`modelo/painel.html`](modelo/painel.html), filled in by the same script from `resultados/`. Before writing it, the script checks that the dashboard's filter counts add up to the totals of the other queries.

## Choices I made

I left age, gender and marital status out of the factors. A watch list used to make decisions about people should not lean on them. For the same reason I dropped stock option level: every unmarried employee has level 0, so it was acting as marital status under another name.

I chose three plain factors over a regression score. The score might fit this dataset better, but a manager could not check it by hand.

I did not put a money figure on attrition. That calculation needs a percentage of salary that someone has to pick, and the data gives no basis for it.

While adding the intervals, my own cross-check caught a mismatch. Python rounded 26 of 32 (81.25%) to 81.2% while SQLite, which produces every other number, rounded it to 81.3%. I switched Python to round-half-up so both agree.

## Where the analysis stops

- It is a single snapshot with no dates, so I cannot tell whether overtime came before the decision to leave.
- There is no hiring or training cost and no currency; distance from home has no unit.
- Pay bands are four equal-sized groups; equal salaries at a boundary can land in neighbouring bands.
- Small job roles swing more. Every table shows the group size.

## What I would do next

- Hold out part of the data to test the regression on people it has not seen.
- With real data and exit dates, replace the snapshot with a survival analysis.
- Measure the actions: compare attrition in teams that cut overtime with teams that did not, over the same period.

## Data and license

Source: [IBM HR Analytics Employee Attrition & Performance](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset) on Kaggle, downloaded from IBM's repository [IBM/employee-attrition-aif360](https://github.com/IBM/employee-attrition-aif360) (same rows and columns). The dataset is licensed under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) with contents under the [Database Contents License 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). The raw CSV is not stored in this repository; only aggregated results are.

The code is released under the [MIT License](LICENSE).

## Run it

Python 3.9+ with pandas, numpy and matplotlib. From the project folder (PowerShell):

```powershell
mkdir dados
curl.exe -L -o "dados\WA_Fn-UseC_-HR-Employee-Attrition.csv" "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"
python analise.py
```

It regenerates `graficos/`, `resultados/` and `painel.html`.
