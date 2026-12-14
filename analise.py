"""
Rotatividade de funcionários: por que as pessoas saem e quem tem mais risco.
Base: IBM HR Analytics Employee Attrition & Performance (fictícia, criada pela IBM).

O que faz:
1. Confere e carrega o CSV da pasta dados/ num banco SQLite (em memória).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Ajusta uma regressão logística simples (numpy) para ver os fatores juntos.
4. Gera os gráficos em graficos/.
5. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html
   (o visual do painel fica em modelo/painel.html; o script preenche com os dados).

Como rodar:  python -I analise.py
"""
import html
import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal
import sqlite3
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
ARQUIVO = "WA_Fn-UseC_-HR-Employee-Attrition.csv"

NEUTRO = "#7a7065"    # grupos na média da empresa ou abaixo (mesmas cores do painel)
DESTAQUE = "#a63f1b"  # grupos acima da média da empresa
CINZA = "#6b6158"
GRADE = "#e6dfd2"

DEPARTAMENTOS = {
    "Research & Development": "Pesquisa e Desenvolvimento",
    "Sales": "Vendas",
    "Human Resources": "Recursos Humanos",
}
CARGOS = {
    "Sales Representative": "Representante de vendas",
    "Laboratory Technician": "Técnico de laboratório",
    "Human Resources": "Analista de RH",
    "Sales Executive": "Executivo de vendas",
    "Research Scientist": "Cientista de pesquisa",
    "Healthcare Representative": "Representante de saúde",
    "Manufacturing Director": "Diretor de produção",
    "Manager": "Gerente",
    "Research Director": "Diretor de pesquisa",
}
# os 3 fatores usados na consulta 10 (perfil de risco)
TOP3_SQL = ["Menos de 2 anos de empresa", "Faz hora extra",
            "Faixa salarial mais baixa (25% que ganham menos)"]

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8ada0",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "text.color": "#222222",
    "axes.labelcolor": "#444444",
    "xtick.color": "#444444",
    "ytick.color": "#444444",
})


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(valor, casas=1):
    return br(valor, casas) + "%"


# ---------- 1. dados ----------

def carregar_banco():
    caminho = DADOS / ARQUIVO
    if not caminho.exists():
        raise SystemExit(f"Falta o arquivo dados/{ARQUIVO}.\n"
                         "Veja a parte 'Como rodar' do README.")
    df = pd.read_csv(caminho, encoding="utf-8-sig")

    print("Conferência dos dados")
    print(f"  {len(df):,} linhas e {df.shape[1]} colunas".replace(",", "."))
    print(f"  campos vazios: {int(df.isna().sum().sum())}")
    print(f"  números de funcionário repetidos: {int(df['EmployeeNumber'].duplicated().sum())}")
    print(f"  valores de Attrition: {sorted(df['Attrition'].unique())}")
    constantes = [c for c in df.columns if df[c].nunique() == 1]
    print(f"  colunas com um valor só (ignoradas): {', '.join(constantes)}")
    if df.isna().any().any() or df["EmployeeNumber"].duplicated().any():
        raise SystemExit("A base mudou: há vazios ou funcionários repetidos. Revise antes de seguir.")

    con = sqlite3.connect(":memory:")
    df.to_sql("funcionarios", con, index=False)
    con.executescript((SQL / "00_base.sql").read_text(encoding="utf-8"))
    return con


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    r = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        if arquivo.stem == "00_base":
            continue
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        if "departamento" in df:
            df["departamento"] = df["departamento"].map(DEPARTAMENTOS)
        if "cargo" in df:
            df["cargo"] = df["cargo"].map(CARGOS)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        r[arquivo.stem] = df
        texto = df.to_string(index=False) if len(df) <= 30 else f"{len(df)} linhas (usadas pelos filtros do painel)"
        print(f"\n{arquivo.name}\n{texto}")
    return r


# ---------- 2. regressão logística ----------

def regressao_logistica(con):
    """Regressão logística ajustada à mão (método de Newton), sem biblioteca extra.

    Cada fator é um sim/não, igual ao da consulta 09. A razão de chances diz
    quanto as chances de saída mudam com o fator quando os outros fatores
    estão no modelo ao mesmo tempo. Ela mede quanto o fator anda junto com a
    saída; não diz se o fator provoca a saída.
    """
    b = pd.read_sql_query("SELECT * FROM base", con)
    fatores = {
        "Faz hora extra": b["hora_extra"].eq("Yes"),
        "Menos de 2 anos de empresa": b["anos_empresa"] < 2,
        "Faixa salarial mais baixa (25% que ganham menos)": b["faixa_salarial"] == 1,
        "Viaja com frequência": b["viagens"].eq("Travel_Frequently"),
        "Satisfação baixa com o ambiente": b["satisf_ambiente"] == 1,
        "Satisfação baixa com o trabalho": b["satisf_trabalho"] == 1,
        "Equilíbrio vida e trabalho ruim": b["equilibrio_vida"] == 1,
        "Envolvimento baixo com o trabalho": b["envolvimento"] == 1,
        "Mora a mais de 10 de distância": b["distancia_casa"] > 10,
        "5 anos ou mais sem promoção": b["anos_sem_promocao"] >= 5,
    }
    X = np.column_stack([np.ones(len(b))] + [f.astype(float).to_numpy() for f in fatores.values()])
    y = b["saiu"].to_numpy(dtype=float)

    beta = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ beta))
        hess = X.T @ (X * (p * (1 - p))[:, None])
        passo = np.linalg.solve(hess, X.T @ (y - p))
        beta += passo
        if np.abs(passo).max() < 1e-10:
            break
    p = 1 / (1 + np.exp(-X @ beta))
    erro = np.sqrt(np.diag(np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))))

    linhas = []
    for i, nome in enumerate(fatores, start=1):
        z = beta[i] / erro[i]
        linhas.append({
            "fator": nome,
            "razao_de_chances": round(math.exp(beta[i]), 2),
            "ic95_inferior": round(math.exp(beta[i] - 1.96 * erro[i]), 2),
            "ic95_superior": round(math.exp(beta[i] + 1.96 * erro[i]), 2),
            "p_valor": round(math.erfc(abs(z) / math.sqrt(2)), 4),
        })
    tabela = pd.DataFrame(linhas).sort_values("razao_de_chances", ascending=False)
    tabela.to_csv(RESULTADOS / "12_regressao_logistica.csv", index=False, encoding="utf-8-sig")

    # AUC na própria base: chance de o modelo dar nota maior a quem saiu do que a quem ficou
    notas = pd.Series(p).rank()
    n1, n0 = y.sum(), len(y) - y.sum()
    auc = (notas[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    print(f"\nRegressão logística (AUC na própria base: {auc:.3f})\n{tabela.to_string(index=False)}")
    return tabela, float(auc)


# ---------- 2b. intervalos de confiança e testes ----------

Z95 = 1.959964


def wilson(saidas, n):
    """Intervalo de Wilson de 95% para uma taxa (funciona bem em grupo pequeno)."""
    p = saidas / n
    base = 1 + Z95 ** 2 / n
    centro = (p + Z95 ** 2 / (2 * n)) / base
    meia = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n ** 2)) / base
    return centro - meia, centro + meia


def qui_quadrado(s1, n1, s2, n2):
    """Teste qui-quadrado 2x2 (sem correção), p-valor com 1 grau de liberdade."""
    tab = np.array([[s1, n1 - s1], [s2, n2 - s2]], dtype=float)
    esperado = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
    qui2 = ((tab - esperado) ** 2 / esperado).sum()
    return float(qui2), math.erfc(math.sqrt(qui2 / 2))


def fisher(s1, n1, s2, n2):
    """Teste exato de Fisher bilateral, para quando algum grupo é pequeno."""
    total_s, total = s1 + s2, n1 + n2

    def log_prob(k):
        return (math.lgamma(n1 + 1) - math.lgamma(k + 1) - math.lgamma(n1 - k + 1)
                + math.lgamma(n2 + 1) - math.lgamma(total_s - k + 1) - math.lgamma(n2 - total_s + k + 1)
                - (math.lgamma(total + 1) - math.lgamma(total_s + 1) - math.lgamma(total - total_s + 1)))

    observado = log_prob(s1)
    ks = range(max(0, total_s - n2), min(n1, total_s) + 1)
    return min(1.0, sum(math.exp(log_prob(k)) for k in ks if log_prob(k) <= observado + 1e-7))


def arred(valor):
    """Arredonda 1 casa com meio para cima, igual ao ROUND do SQLite (81,25 vira 81,3)."""
    return float(Decimal(repr(valor)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def intervalos_e_testes(r):
    """Taxa de cada grupo com intervalo de 95% e o teste da diferença entre os grupos.

    A diferença usa o intervalo de Newcombe (combina os dois intervalos de Wilson).
    São 10 fatores testados ao mesmo tempo, então também marco quem passa no
    limite de Bonferroni (0,05 / 10 = 0,005)."""
    linhas = []

    def comparar(nome, ga, sa, na, gb, sb, nb, teste):
        pa, pb = sa / na, sb / nb
        la, ua = wilson(sa, na)
        lb, ub = wilson(sb, nb)
        dif = pa - pb
        dif_min = dif - math.sqrt((pa - la) ** 2 + (ub - pb) ** 2)
        dif_max = dif + math.sqrt((ua - pa) ** 2 + (pb - lb) ** 2)
        p = qui_quadrado(sa, na, sb, nb)[1] if teste == "qui-quadrado" else fisher(sa, na, sb, nb)
        linhas.append({
            "comparacao": nome, "grupo_a": ga, "funcionarios_a": na, "sairam_a": sa,
            "taxa_a_pct": arred(100 * pa), "ic95_a_min": arred(100 * la), "ic95_a_max": arred(100 * ua),
            "grupo_b": gb, "funcionarios_b": nb, "sairam_b": sb,
            "taxa_b_pct": arred(100 * pb), "ic95_b_min": arred(100 * lb), "ic95_b_max": arred(100 * ub),
            "diferenca_pp": arred(100 * dif), "ic95_dif_min": arred(100 * dif_min),
            "ic95_dif_max": arred(100 * dif_max), "teste": teste, "p_valor": p,
        })

    for _, f in r["09_fatores"].iterrows():
        comparar(f["fator"], "com o fator", int(f["sairam_com_fator"]), int(f["funcionarios_com_fator"]),
                 "resto da empresa", int(f["sairam_sem_fator"]), int(f["funcionarios_sem_fator"]), "qui-quadrado")
    per = r["10_perfil_risco"].set_index("fatores")
    comparar("3 fatores contra nenhum", "3 fatores", int(per.loc[3, "sairam"]), int(per.loc[3, "funcionarios"]),
             "nenhum fator", int(per.loc[0, "sairam"]), int(per.loc[0, "funcionarios"]), "exato de Fisher")

    tabela = pd.DataFrame(linhas)
    # limite do p-valor: 0,005 para os 10 fatores (Bonferroni); 0,05 para a comparação única do perfil
    tabela["limite_p"] = np.where(tabela["teste"] == "qui-quadrado", 0.05 / len(r["09_fatores"]), 0.05)
    tabela["passa_limite"] = (tabela["p_valor"] < tabela["limite_p"]).astype(int)
    tabela["p_valor"] = tabela["p_valor"].map(lambda v: float(f"{v:.3g}"))
    tabela.to_csv(RESULTADOS / "14_intervalos_testes.csv", index=False, encoding="utf-8-sig")

    geral = r["01_taxa_geral"].iloc[0]
    lg, ug = wilson(int(geral["sairam"]), int(geral["funcionarios"]))
    geral_ic = (arred(100 * lg), arred(100 * ug))
    print(f"\nIntervalos e testes (taxa geral: IC 95% {geral_ic[0]} a {geral_ic[1]})\n"
          f"{tabela[['comparacao', 'taxa_a_pct', 'ic95_a_min', 'ic95_a_max', 'taxa_b_pct', 'diferenca_pp', 'ic95_dif_min', 'ic95_dif_max', 'p_valor', 'passa_limite']].to_string(index=False)}")
    return tabela, geral_ic


# ---------- 3. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="#fbf9f4")
    plt.close(fig)


def barras(ax, nomes, taxas, media, titulo, detalhes=None, destaque=None, xmax=None):
    """Barras horizontais de taxa de saída, com a média da empresa como linha."""
    nomes, taxas = list(nomes)[::-1], list(taxas)[::-1]
    detalhes = list(detalhes)[::-1] if detalhes is not None else [""] * len(nomes)
    if destaque is None:
        cores = [DESTAQUE if t > media else NEUTRO for t in taxas]
    else:
        cores = [DESTAQUE if n in destaque else NEUTRO for n in nomes]
    ax.barh(nomes, taxas, color=cores, height=0.62)
    for y, (t, d) in enumerate(zip(taxas, detalhes)):
        ax.text(t, y, f"  {pct(t)}{d}", va="center", fontsize=10)
    ax.axvline(media, color=CINZA, linewidth=1.2, linestyle="--")
    ax.text(media, -0.55, f" média {pct(media)}", color=CINZA, fontsize=9, va="top")
    ax.set_ylim(-1.1, len(nomes) - 0.5)
    ax.set_xlim(0, xmax or max(taxas) * 1.55)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title(titulo)


def grafico_fatores(df, media, top3):
    df = df[df["grupo_relevante"] == 1]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    detalhes = [f"  (resto: {pct(s)}; {br(p)}% da empresa)"
                for s, p in zip(df["taxa_sem_fator_pct"], df["pct_funcionarios"])]
    barras(ax, df["fator"], df["taxa_com_fator_pct"], media,
           "Taxa de saída de quem tem cada fator", detalhes, destaque=set(top3))
    ax.set_xlim(0, df["taxa_com_fator_pct"].max() * 2.0)
    fig.text(0.01, -0.02, "Ordem: maior diferença em relação ao resto da empresa primeiro. Em destaque: os 3 primeiros. "
             "Só grupos com pelo menos 10% dos funcionários.", fontsize=9, color=CINZA)
    salvar(fig, "fatores.png")


def grafico_cargos(df, media):
    fig, ax = plt.subplots(figsize=(9, 5))
    barras(ax, df["cargo"], df["taxa_saida_pct"], media, "Taxa de saída por cargo",
           [f"  ({n} pessoas)" for n in df["funcionarios"]])
    salvar(fig, "cargos.png")


def grafico_recortes(r, media):
    fig, eixos = plt.subplots(2, 2, figsize=(12, 7))
    fx = r["04_faixa_salarial"]
    barras(eixos[0, 0], [f"Faixa {f}: {br(a, 0)} a {br(b, 0)}" for f, a, b in
                         zip(fx["faixa_salarial"], fx["salario_min"], fx["salario_max"])],
           fx["taxa_saida_pct"], media, "Faixa salarial (salário mensal)", xmax=50)
    he = r["05_hora_extra"]
    barras(eixos[0, 1], he["grupo"], he["taxa_saida_pct"], media, "Hora extra", xmax=50)
    di = r["06_distancia_casa"]
    barras(eixos[1, 0], di["faixa_distancia"], di["taxa_saida_pct"], media,
           "Distância de casa (unidade não informada)", xmax=50)
    te = r["07_tempo_empresa"]
    barras(eixos[1, 1], te["tempo_empresa"], te["taxa_saida_pct"], media, "Tempo de empresa", xmax=50)
    salvar(fig, "recortes.png")


def grafico_satisfacao(df, media):
    perguntas = list(dict.fromkeys(df["pergunta"]))
    fig, eixos = plt.subplots(1, len(perguntas), figsize=(13, 3.6))
    rotulos = {1: "1 (baixa)", 2: "2", 3: "3", 4: "4 (alta)"}
    for ax, perg in zip(eixos, perguntas):
        parte = df[df["pergunta"] == perg]
        barras(ax, [rotulos[n] for n in parte["nota"]], parte["taxa_saida_pct"], media, perg, xmax=45)
        ax.title.set_fontsize(11.5)
    salvar(fig, "satisfacao.png")


def grafico_perfil(df, media):
    fig, ax = plt.subplots(figsize=(9, 3.6))
    nomes = [f"{f} de 3 fatores" for f in df["fatores"]]
    barras(ax, nomes, df["taxa_saida_pct"], media, "Taxa de saída pelo número de fatores de risco",
           [f"  ({n} pessoas)" for n in df["funcionarios"]])
    salvar(fig, "perfil_risco.png")


def grafico_regressao(df):
    df = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    y = np.arange(len(df))
    cores = [DESTAQUE if p < 0.05 and o > 1 else NEUTRO if p < 0.05 else CINZA
             for p, o in zip(df["p_valor"], df["razao_de_chances"])]
    ax.hlines(y, df["ic95_inferior"], df["ic95_superior"], color=cores, linewidth=2)
    ax.scatter(df["razao_de_chances"], y, color=cores, s=50, zorder=3)
    for yi, o in zip(y, df["razao_de_chances"]):
        ax.text(df["ic95_superior"].max() * 1.1, yi, br(o, 2), va="center", fontsize=10)
    ax.axvline(1, color=CINZA, linewidth=1, linestyle="--")
    ax.set_xscale("log")
    ax.set_xlim(0.8, df["ic95_superior"].max() * 1.25)
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xticks([1, 2, 4, 6])
    ax.set_xticklabels(["1", "2", "4", "6"])
    ax.set_yticks(y)
    ax.set_yticklabels(df["fator"])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRADE)
    ax.set_axisbelow(True)
    ax.set_xlabel("Razão de chances (escala log); linha = intervalo de 95%")
    ax.set_title("Regressão logística: fatores analisados juntos")
    salvar(fig, "regressao.png")


# ---------- 4. números, conclusões e recomendações ----------

def calcular_numeros(r, reg, auc, testes, geral_ic):
    geral = r["01_taxa_geral"].iloc[0]
    dep = r["02_departamento"]
    car = r["03_cargo"]
    fx = r["04_faixa_salarial"]
    he = r["05_hora_extra"].set_index("grupo")
    di = r["06_distancia_casa"]
    te = r["07_tempo_empresa"]
    sat = r["08_satisfacao"]
    fat = r["09_fatores"]
    per = r["10_perfil_risco"].set_index("fatores")
    sal = r["11_salario_tempo"].set_index("grupo")

    top3 = fat[fat["grupo_relevante"] == 1].head(3)
    if sorted(top3["fator"]) != sorted(TOP3_SQL):
        raise SystemExit("Os 3 fatores do topo mudaram: atualize sql/10_perfil_risco.sql e TOP3_SQL.")
    f = top3.set_index("fator")
    tempo, hora, salario = (f.loc[n] for n in TOP3_SQL)

    trab = sat[sat["pergunta"] == "Satisfação com o trabalho"].set_index("nota")
    amb = sat[sat["pergunta"] == "Satisfação com o ambiente"].set_index("nota")
    reg_i = reg.set_index("fator")
    sig = reg[(reg["p_valor"] < 0.05) & (reg["razao_de_chances"] > 1)]
    tres = per.loc[3]
    dois_ou_mais = per.loc[[2, 3]]
    car_alto = car.iloc[0]
    dep_alto, dep_baixo = dep.iloc[0], dep.iloc[-1]

    ts = testes.set_index("comparacao")

    def faixa(lo, hi):
        return f"{br(lo)}% a {br(hi)}%"

    def pval(v):
        return "menor que 0,001" if v < 0.001 else br(v, 3)

    he_t, tempo_t, sal_t = ts.loc["Faz hora extra"], ts.loc[TOP3_SQL[0]], ts.loc[TOP3_SQL[2]]
    tres_t = ts.loc["3 fatores contra nenhum"]
    fatores_t = ts[ts["teste"] == "qui-quadrado"]

    t = {
        "funcionarios": br(int(geral["funcionarios"]), 0),
        "sairam": br(int(geral["sairam"]), 0),
        "taxa_geral": pct(geral["taxa_saida_pct"]),
        "pct_folha_saiu": pct(geral["pct_folha_de_quem_saiu"]),
        "dep_alto": dep_alto["departamento"], "dep_alto_taxa": pct(dep_alto["taxa_saida_pct"]),
        "dep_baixo": dep_baixo["departamento"], "dep_baixo_taxa": pct(dep_baixo["taxa_saida_pct"]),
        "cargo_alto": car_alto["cargo"], "cargo_alto_taxa": pct(car_alto["taxa_saida_pct"]),
        "cargo_alto_n": br(int(car_alto["funcionarios"]), 0),
        "cargo_baixo": car.iloc[-1]["cargo"], "cargo_baixo_taxa": pct(car.iloc[-1]["taxa_saida_pct"]),
        "faixa1_taxa": pct(fx.iloc[0]["taxa_saida_pct"]), "faixa1_max": br(fx.iloc[0]["salario_max"], 0),
        "faixa4_taxa": pct(fx.iloc[-1]["taxa_saida_pct"]),
        "he_taxa": pct(he.loc["Faz hora extra", "taxa_saida_pct"]),
        "he_n": br(int(he.loc["Faz hora extra", "funcionarios"]), 0),
        "he_pct": pct(he.loc["Faz hora extra", "pct_funcionarios"]),
        "sem_he_taxa": pct(he.loc["Não faz hora extra", "taxa_saida_pct"]),
        "dist_perto_taxa": pct(di.iloc[0]["taxa_saida_pct"]),
        "dist_longe_taxa": pct(di.iloc[-1]["taxa_saida_pct"]),
        "tempo_novo_taxa": pct(te.iloc[0]["taxa_saida_pct"]), "tempo_novo_n": br(int(te.iloc[0]["funcionarios"]), 0),
        "tempo_antigo_taxa": pct(te.iloc[-1]["taxa_saida_pct"]),
        "trab1_taxa": pct(trab.loc[1, "taxa_saida_pct"]), "trab4_taxa": pct(trab.loc[4, "taxa_saida_pct"]),
        "amb1_taxa": pct(amb.loc[1, "taxa_saida_pct"]), "amb4_taxa": pct(amb.loc[4, "taxa_saida_pct"]),
        "f1": TOP3_SQL[0], "f1_dif": br(tempo["diferenca_pp"]), "f1_vezes": br(tempo["vezes_maior"]),
        "f2": TOP3_SQL[1], "f2_dif": br(hora["diferenca_pp"]), "f2_vezes": br(hora["vezes_maior"]),
        "f3": TOP3_SQL[2], "f3_dif": br(salario["diferenca_pp"]), "f3_vezes": br(salario["vezes_maior"]),
        "or_he": br(reg_i.loc["Faz hora extra", "razao_de_chances"], 2),
        "or_tempo": br(reg_i.loc["Menos de 2 anos de empresa", "razao_de_chances"], 2),
        "or_salario": br(reg_i.loc[TOP3_SQL[2], "razao_de_chances"], 2),
        "n_sig": str(len(sig)), "n_fatores_modelo": str(len(reg)),
        "auc": br(auc, 2),
        "sal_novos": br(sal.loc["Menos de 2 anos", "salario_medio"], 0),
        "sal_resto": br(sal.loc["2 anos ou mais", "salario_medio"], 0),
        "novos_faixa1": pct(sal.loc["Menos de 2 anos", "pct_na_faixa_mais_baixa"]),
        "tres_n": br(int(tres["funcionarios"]), 0), "tres_taxa": pct(tres["taxa_saida_pct"]),
        "zero_taxa": pct(per.loc[0, "taxa_saida_pct"]), "zero_pct": pct(per.loc[0, "pct_funcionarios"]),
        "dois_mais_pct": pct(dois_ou_mais["pct_funcionarios"].sum()),
        "dois_mais_saidas": pct(dois_ou_mais["pct_das_saidas"].sum()),
        "dois_mais_n": br(int(dois_ou_mais["funcionarios"].sum()), 0),
        # intervalos de 95% e testes (resultados/14_intervalos_testes.csv)
        "taxa_geral_ic": faixa(*geral_ic),
        "tres_ic": faixa(tres_t["ic95_a_min"], tres_t["ic95_a_max"]),
        "zero_ic": faixa(tres_t["ic95_b_min"], tres_t["ic95_b_max"]),
        "tres_p": pval(tres_t["p_valor"]),
        "he_ic": faixa(he_t["ic95_a_min"], he_t["ic95_a_max"]),
        "sem_he_ic": faixa(he_t["ic95_b_min"], he_t["ic95_b_max"]),
        "he_dif": br(he_t["diferenca_pp"]),
        "he_dif_ic": f"{br(he_t['ic95_dif_min'])} a {br(he_t['ic95_dif_max'])}",
        "he_p": pval(he_t["p_valor"]),
        "tempo_dif_ic": f"{br(tempo_t['ic95_dif_min'])} a {br(tempo_t['ic95_dif_max'])}",
        "sal_dif_ic": f"{br(sal_t['ic95_dif_min'])} a {br(sal_t['ic95_dif_max'])}",
        "n_testes": str(len(fatores_t)),
        "n_passa_limite": str(int(fatores_t["passa_limite"].sum())),
        "or_he_ic": f"{br(reg_i.loc['Faz hora extra', 'ic95_inferior'], 2)} a {br(reg_i.loc['Faz hora extra', 'ic95_superior'], 2)}",
    }

    conclusoes = [
        f"Taxa geral: {t['sairam']} de {t['funcionarios']} funcionários saíram ({t['taxa_geral']}). "
        f"Juntos, eles somavam {t['pct_folha_saiu']} da folha mensal.",
        f"Onde: {t['dep_alto']} tem a maior taxa ({t['dep_alto_taxa']}) e {t['dep_baixo']} a menor "
        f"({t['dep_baixo_taxa']}). Por cargo, {t['cargo_alto']} lidera com {t['cargo_alto_taxa']} "
        f"({t['cargo_alto_n']} pessoas); {t['cargo_baixo']} tem {t['cargo_baixo_taxa']}.",
        f"Os 3 fatores que mais separam quem sai de quem fica: ter menos de 2 anos de empresa "
        f"(+{t['f1_dif']} pontos percentuais, {t['f1_vezes']} vezes a taxa do resto), fazer hora extra "
        f"(+{t['f2_dif']} pontos, {t['f2_vezes']} vezes) e estar na faixa salarial mais baixa "
        f"(+{t['f3_dif']} pontos, {t['f3_vezes']} vezes).",
        f"Hora extra: a taxa de saída de quem faz é {t['he_taxa']}; de quem não faz, {t['sem_he_taxa']}. "
        f"A diferença de {t['he_dif']} pontos tem intervalo de 95% de {t['he_dif_ic']} pontos (qui-quadrado, p {t['he_p']}). "
        f"Na regressão, com os outros fatores no modelo, quem faz hora extra tem chances de saída "
        f"{t['or_he']} vezes maiores; quem tem menos de 2 anos de empresa, {t['or_tempo']} vezes; "
        f"a faixa salarial mais baixa, {t['or_salario']} vezes.",
        f"Satisfação pesa, mas menos: com satisfação baixa no ambiente a taxa é {t['amb1_taxa']} "
        f"(contra {t['amb4_taxa']} na nota mais alta). Distância de casa: {t['dist_perto_taxa']} "
        f"entre quem mora mais perto (faixa 1 a 5) e {t['dist_longe_taxa']} entre quem mora mais longe (21 a 29).",
        f"Quem tem mais risco: entre os {t['tres_n']} funcionários com os 3 fatores, {t['tres_taxa']} saíram "
        f"(intervalo de 95%: {t['tres_ic']}). "
        f"Quem tem 2 ou 3 fatores é {t['dois_mais_pct']} da empresa e concentra {t['dois_mais_saidas']} "
        f"das saídas. Sem nenhum fator, a taxa cai para {t['zero_taxa']}.",
    ]

    recomendacoes = [
        f"Acompanhar de perto os primeiros 2 anos: a taxa de saída nessa fase é {t['tempo_novo_taxa']}, "
        f"contra {t['tempo_antigo_taxa']} de quem tem 10 anos ou mais. Conversas de acompanhamento "
        f"aos 3, 6 e 12 meses e um padrinho para cada pessoa nova.",
        f"Pôr limite e controle na hora extra: {t['he_pct']} da empresa faz hora extra e a taxa "
        f"de saída desse grupo é {t['he_taxa']}. Medir por equipe todo mês e redistribuir carga nas equipes com mais gente em hora extra.",
        f"Revisar os salários da faixa mais baixa: entre os 25% que ganham menos (até {t['faixa1_max']} por mês) "
        f"a taxa de saída é {t['faixa1_taxa']}, contra {t['faixa4_taxa']} na faixa mais alta. Comparar esses "
        f"salários com o mercado antes de abrir novas vagas no mesmo valor.",
        f"Olhar o cargo de {t['cargo_alto'].lower()} em separado: {t['cargo_alto_taxa']} de saída. "
        f"Fazer entrevista de desligamento em todas as saídas desse cargo para descobrir o motivo, "
        f"que a base não mostra.",
        f"Montar uma lista de atenção com quem tem 2 ou 3 dos fatores ({t['dois_mais_n']} pessoas). "
        f"O objetivo é conversar e corrigir condições de trabalho, sem usar a lista para punir ninguém.",
    ]
    return t, conclusoes, recomendacoes, list(top3["fator"])


# ---------- 5. painel ----------
# O visual fica em modelo/painel.html. Aqui o script só junta os dados
# (todos tirados de resultados/) e preenche o modelo.

GITHUB = "https://github.com/CarvalhoO3/painel-rh-rotatividade"


def conferir_recortes(r):
    """A consulta 13 alimenta os filtros do painel: os totais dela precisam
    bater com as consultas 04, 05, 07 e 10, senão o painel mostraria outro número."""
    c = r["13_recortes_painel"].copy()
    c["fatores"] = (c["tempo_ordem"] == 1).astype(int) + c["hora_extra"] + (c["faixa_salarial"] == 1).astype(int)
    pares = [
        ("tempo_ordem", r["07_tempo_empresa"].set_index("ordem")),
        ("faixa_salarial", r["04_faixa_salarial"].set_index("faixa_salarial")),
        ("fatores", r["10_perfil_risco"].set_index("fatores")),
        ("hora_extra", r["05_hora_extra"].assign(
            hora_extra=lambda d: d["grupo"].eq("Faz hora extra").astype(int)).set_index("hora_extra")),
    ]
    for coluna, esperado in pares:
        soma = c.groupby(coluna)[["funcionarios", "sairam"]].sum()
        if not soma.equals(esperado.loc[soma.index, ["funcionarios", "sairam"]].astype(soma.dtypes.to_dict())):
            raise SystemExit(f"A consulta 13 não bate com as outras no recorte '{coluna}'.")
    print("\nConsulta 13 confere com as consultas 04, 05, 07 e 10.")


def tabela(df, colunas, titulo):
    """Tabela ordenável. colunas: (coluna, cabeçalho, casas decimais ou None para texto)."""
    cab = "".join(
        f'<th scope="col"{" class=num" if casas is not None else ""}>{html.escape(nome)}</th>'
        for _, nome, casas in colunas)
    linhas = []
    for _, lin in df.iterrows():
        cel = []
        for col, _, casas in colunas:
            v = lin[col]
            if casas is None:
                cel.append(f"<td>{html.escape(str(v))}</td>")
                continue
            texto = br(v, casas)
            if col == "p_valor":
                texto = "< 0,001" if v < 0.001 else br(v, 3)
            cel.append(f'<td class="num" data-v="{float(v)}">{texto}</td>')
        linhas.append("<tr>" + "".join(cel) + "</tr>")
    return (f'<div class="tabela-caixa" tabindex="0" role="region" aria-label="{html.escape(titulo)}">'
            f'<table class="ordenavel"><caption>{html.escape(titulo)}</caption>'
            f'<thead><tr>{cab}</tr></thead><tbody>{"".join(linhas)}</tbody></table></div>')


def dados_painel(r, reg, top3):
    def linhas(df, rotulos):
        return [{"rot": rot, "n": int(lin["funcionarios"]), "s": int(lin["sairam"]),
                 "taxa": float(lin["taxa_saida_pct"])}
                for rot, (_, lin) in zip(rotulos, df.iterrows())]

    fx = r["04_faixa_salarial"]
    rot_faixa = [f"Faixa {f}: {br(a, 0)} a {br(b, 0)}" for f, a, b in
                 zip(fx["faixa_salarial"], fx["salario_min"], fx["salario_max"])]
    te = r["07_tempo_empresa"]
    sat = r["08_satisfacao"]
    notas = {1: "Nota 1 (baixa)", 2: "Nota 2", 3: "Nota 3", 4: "Nota 4 (alta)"}
    cubo = r["13_recortes_painel"]
    return {
        "media": float(r["01_taxa_geral"].iloc[0]["taxa_saida_pct"]),
        "dep": linhas(r["02_departamento"], r["02_departamento"]["departamento"]),
        "cargo": linhas(r["03_cargo"], r["03_cargo"]["cargo"]),
        "tempo": linhas(te, te["tempo_empresa"]),
        "faixa": linhas(fx, rot_faixa),
        "he": linhas(r["05_hora_extra"], r["05_hora_extra"]["grupo"]),
        "dist": linhas(r["06_distancia_casa"], r["06_distancia_casa"]["faixa_distancia"]),
        "sat": [{"pergunta": p, "linhas": linhas(sat[sat["pergunta"] == p],
                                                 [notas[n] for n in sat[sat["pergunta"] == p]["nota"]])}
                for p in dict.fromkeys(sat["pergunta"])],
        "fatores": [{"fator": f["fator"], "n": int(f["funcionarios_com_fator"]),
                     "pct": float(f["pct_funcionarios"]), "com": float(f["taxa_com_fator_pct"]),
                     "sem": float(f["taxa_sem_fator_pct"]), "dif": float(f["diferenca_pp"]),
                     "vezes": float(f["vezes_maior"]), "relevante": bool(f["grupo_relevante"]),
                     "top": f["fator"] in top3}
                    for _, f in r["09_fatores"].iterrows()],
        "regressao": [{"fator": g["fator"], "or": float(g["razao_de_chances"]),
                       "min": float(g["ic95_inferior"]), "max": float(g["ic95_superior"]),
                       "p": float(g["p_valor"])} for _, g in reg.iterrows()],
        "rot_tempo": list(te["tempo_empresa"]),
        "rot_faixa": rot_faixa,
        "cubo": [[c["departamento"], c["cargo"], int(c["tempo_ordem"]), int(c["hora_extra"]),
                  int(c["faixa_salarial"]), int(c["funcionarios"]), int(c["sairam"])]
                 for _, c in cubo.iterrows()],
    }


def gerar_painel(r, reg, t, conclusoes, recomendacoes, top3):
    conferir_recortes(r)
    topo_reg = reg.iloc[0]
    reg_i = reg.set_index("fator")
    if not all(reg_i.loc[f, "razao_de_chances"] > 1 and reg_i.loc[f, "p_valor"] < 0.05 for f in top3):
        raise SystemExit("Algum dos 3 fatores do topo não ficou acima de 1 na regressão: revise o texto do painel.")
    v = {k: html.escape(str(x)) for k, x in t.items()}
    v.update({
        "reg_topo": html.escape(topo_reg["fator"]),
        "vezes_min": br(r["09_fatores"].set_index("fator").loc[top3, "vezes_maior"].min()),
        "vezes_max": br(r["09_fatores"].set_index("fator").loc[top3, "vezes_maior"].max()),
        "n_consultas": str(len(list(SQL.glob("*.sql"))) - 1),
        "reg_topo_or": br(topo_reg["razao_de_chances"], 2),
        "github": GITHUB,
    })

    fat = r["09_fatores"]
    blocos = {
        "conclusoes": "".join(f"<li>{html.escape(c)}</li>" for c in conclusoes),
        "recomendacoes": "".join(f"<li>{html.escape(c)}</li>" for c in recomendacoes),
        "tabela_onde": tabela(r["03_cargo"], [("cargo", "Cargo", None), ("funcionarios", "Pessoas", 0),
                                              ("sairam", "Saíram", 0), ("taxa_saida_pct", "Taxa de saída (%)", 1)],
                              "Taxa de saída por cargo"),
        "tabela_fatores": tabela(fat, [("fator", "Fator", None), ("funcionarios_com_fator", "Pessoas", 0),
                                       ("pct_funcionarios", "% da empresa", 1),
                                       ("taxa_com_fator_pct", "Saída com o fator (%)", 1),
                                       ("taxa_sem_fator_pct", "Saída do resto (%)", 1),
                                       ("diferenca_pp", "Diferença (pontos)", 1), ("vezes_maior", "Vezes maior", 1)],
                                 "Taxa de saída de quem tem cada fator e do resto da empresa"),
        "tabela_sat": tabela(pd.concat([r["08_satisfacao"].assign(grupo=lambda d: d["pergunta"] + ", nota " + d["nota"].astype(str)),
                                        r["06_distancia_casa"].assign(grupo=lambda d: "Distância de casa " + d["faixa_distancia"])]),
                             [("grupo", "Grupo", None), ("funcionarios", "Pessoas", 0), ("sairam", "Saíram", 0),
                              ("taxa_saida_pct", "Taxa de saída (%)", 1)],
                             "Taxa de saída por nota de satisfação e por distância de casa"),
        "tabela_reg": tabela(reg, [("fator", "Fator", None), ("razao_de_chances", "Razão de chances", 2),
                                   ("ic95_inferior", "IC 95% mín.", 2), ("ic95_superior", "IC 95% máx.", 2),
                                   ("p_valor", "p-valor", 4)],
                             "Regressão logística: razão de chances de cada fator"),
    }

    pagina = (PASTA / "modelo" / "painel.html").read_text(encoding="utf-8")
    for nome, valor in v.items():
        pagina = pagina.replace("{{" + nome + "}}", valor)
    for nome, valor in blocos.items():
        pagina = pagina.replace("<!--BLOCO:" + nome + "-->", valor)
    dados = json.dumps(dados_painel(r, reg, top3), ensure_ascii=False, separators=(",", ":"))
    pagina = pagina.replace("/*DADOS*/null", dados.replace("</", "<\\/"))
    sobras = re.findall(r"\{\{\w+\}\}|<!--BLOCO:\w+-->|/\*DADOS\*/", pagina)
    if sobras:
        raise SystemExit(f"O modelo do painel tem marcadores sem valor: {sorted(set(sobras))}")
    (PASTA / "painel.html").write_text(pagina, encoding="utf-8")



def main():
    GRAFICOS.mkdir(exist_ok=True)
    con = carregar_banco()
    r = rodar_consultas(con)
    reg, auc = regressao_logistica(con)
    con.close()
    testes, geral_ic = intervalos_e_testes(r)

    t, conclusoes, recomendacoes, top3 = calcular_numeros(r, reg, auc, testes, geral_ic)
    media = float(r["01_taxa_geral"].iloc[0]["taxa_saida_pct"])
    grafico_fatores(r["09_fatores"], media, top3)
    grafico_cargos(r["03_cargo"], media)
    grafico_recortes(r, media)
    grafico_satisfacao(r["08_satisfacao"], media)
    grafico_perfil(r["10_perfil_risco"], media)
    grafico_regressao(reg)

    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "conclusoes": conclusoes, "recomendacoes": recomendacoes},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "## Conclusões\n\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1))
        + "\n\n## Recomendações para o RH\n\n"
        + "\n".join(f"{i}. {c}" for i, c in enumerate(recomendacoes, start=1)) + "\n",
        encoding="utf-8")
    gerar_painel(r, reg, t, conclusoes, recomendacoes, top3)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
