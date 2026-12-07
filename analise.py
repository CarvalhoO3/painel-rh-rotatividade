"""
Rotatividade de funcionários: por que as pessoas saem e quem tem mais risco.
Base: IBM HR Analytics Employee Attrition & Performance (fictícia, criada pela IBM).

O que faz:
1. Confere e carrega o CSV da pasta dados/ num banco SQLite (em memória).
2. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
3. Ajusta uma regressão logística simples (numpy) para ver os fatores juntos.
4. Gera os gráficos em graficos/.
5. Escreve resultados/numeros.json, resultados/conclusoes.md e painel.html.

Como rodar:  python -I analise.py
"""
import html
import json
import math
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

AZUL = "#257de0"      # grupos na média da empresa ou abaixo
LARANJA = "#e2622b"   # grupos acima da média da empresa
CINZA = "#6b7785"
GRADE = "#e6e9ed"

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
    "axes.edgecolor": "#b0b8c1",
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
        print(f"\n{arquivo.name}\n{df.to_string(index=False)}")
    return r


# ---------- 2. regressão logística ----------

def regressao_logistica(con):
    """Regressão logística ajustada à mão (método de Newton), sem biblioteca extra.

    Cada fator é um sim/não, igual ao da consulta 09. A razão de chances diz
    quanto as chances de saída mudam com o fator quando os outros fatores
    estão no modelo ao mesmo tempo. Mostra associação, não causa.
    """
    b = pd.read_sql_query("SELECT * FROM base", con)
    fatores = {
        "Faz hora extra": b["hora_extra"].eq("Yes"),
        "Menos de 2 anos de empresa": b["anos_empresa"] < 2,
        "Faixa salarial mais baixa (25% que ganham menos)": b["faixa_salarial"] == 1,
        "Sem participação em ações": b["nivel_acoes"] == 0,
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


# ---------- 3. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def barras(ax, nomes, taxas, media, titulo, detalhes=None, destaque=None, xmax=None):
    """Barras horizontais de taxa de saída, com a média da empresa como linha."""
    nomes, taxas = list(nomes)[::-1], list(taxas)[::-1]
    detalhes = list(detalhes)[::-1] if detalhes is not None else [""] * len(nomes)
    if destaque is None:
        cores = [LARANJA if t > media else AZUL for t in taxas]
    else:
        cores = [LARANJA if n in destaque else AZUL for n in nomes]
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
    fig.text(0.01, -0.02, "Ordem: maior diferença em relação ao resto da empresa primeiro. Laranja: os 3 primeiros. "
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
    cores = [LARANJA if p < 0.05 and o > 1 else AZUL if p < 0.05 else CINZA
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

def calcular_numeros(r, reg, auc):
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
        f"Na regressão, com os outros fatores no modelo, quem faz hora extra tem chances de saída "
        f"{t['or_he']} vezes maiores; quem tem menos de 2 anos de empresa, {t['or_tempo']} vezes; "
        f"a faixa salarial mais baixa, {t['or_salario']} vezes.",
        f"Satisfação pesa, mas menos: com satisfação baixa no ambiente a taxa é {t['amb1_taxa']} "
        f"(contra {t['amb4_taxa']} na nota mais alta). Distância de casa: {t['dist_perto_taxa']} "
        f"entre quem mora mais perto (faixa 1 a 5) e {t['dist_longe_taxa']} entre quem mora mais longe (21 a 29).",
        f"Quem tem mais risco: entre os {t['tres_n']} funcionários com os 3 fatores, {t['tres_taxa']} saíram. "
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

def html_barras(linhas, media, escala, destaque=None):
    """linhas: lista de (rótulo, taxa, texto da dica)."""
    escala = max(escala, max(taxa for _, taxa, _ in linhas) * 1.05)
    partes = []
    for rotulo, taxa, dica in linhas:
        if destaque is None:
            acima = taxa > media
        else:
            acima = rotulo in destaque
        classe = "barra acima" if acima else "barra"
        largura = 100 * taxa / escala
        partes.append(
            f'<div class="linha" title="{html.escape(dica)}">'
            f'<span class="rot">{html.escape(rotulo)}</span>'
            f'<span class="trilho"><span class="{classe}" style="width:{largura:.1f}%"></span>'
            f'<span class="media" style="left:{100 * media / escala:.1f}%"></span></span>'
            f'<span class="val">{pct(taxa)}</span></div>')
    return "\n".join(partes)


def cartao(titulo, corpo, nota=""):
    nota = f'<p class="nota">{nota}</p>' if nota else ""
    return f'<section class="cartao"><h3>{titulo}</h3>{corpo}{nota}</section>'


def tabela_html(df, colunas, cabecalhos):
    cab = "".join(f"<th>{c}</th>" for c in cabecalhos)
    corpo = []
    for _, lin in df.iterrows():
        cel = []
        for c in colunas:
            v = lin[c]
            if isinstance(v, float):
                v = br(v, 2 if c in ("razao_de_chances", "ic95_inferior", "ic95_superior") else 1)
                if c == "p_valor":
                    v = "< 0,001" if lin[c] < 0.001 else br(lin[c], 3)
            cel.append(f"<td>{html.escape(str(v))}</td>")
        corpo.append("<tr>" + "".join(cel) + "</tr>")
    return f'<div class="rolagem"><table><thead><tr>{cab}</tr></thead><tbody>{"".join(corpo)}</tbody></table></div>'


def gerar_painel(r, reg, t, conclusoes, recomendacoes, top3):
    media = float(r["01_taxa_geral"].iloc[0]["taxa_saida_pct"])
    esc = 50.0

    def lin(df, col_rotulo, rotulos=None):
        out = []
        for i, row in df.reset_index(drop=True).iterrows():
            rot = rotulos[i] if rotulos else str(row[col_rotulo])
            out.append((rot, float(row["taxa_saida_pct"]),
                        f"{int(row['sairam'])} de {int(row['funcionarios'])} saíram"))
        return out

    fx = r["04_faixa_salarial"]
    faixas = [f"Faixa {f} ({br(a, 0)} a {br(b, 0)})" for f, a, b in
              zip(fx["faixa_salarial"], fx["salario_min"], fx["salario_max"])]
    sat = r["08_satisfacao"]
    blocos_sat = []
    for perg in dict.fromkeys(sat["pergunta"]):
        parte = sat[sat["pergunta"] == perg]
        rot = [f"Nota {n}" + (" (baixa)" if n == 1 else " (alta)" if n == 4 else "") for n in parte["nota"]]
        blocos_sat.append(f'<h4>{perg}</h4>' + html_barras(lin(parte, "nota", rot), media, esc))
    per = r["10_perfil_risco"]
    fat = r["09_fatores"]
    fat_rel = fat[fat["grupo_relevante"] == 1]
    fat_linhas = [(f, tx, f"Resto da empresa: {pct(s)}. {n} pessoas ({br(p)}% da empresa)")
                  for f, tx, s, n, p in zip(fat_rel["fator"], fat_rel["taxa_com_fator_pct"],
                                            fat_rel["taxa_sem_fator_pct"],
                                            fat_rel["funcionarios_com_fator"], fat_rel["pct_funcionarios"])]

    cartoes = [
        cartao("Departamento", html_barras(lin(r["02_departamento"], "departamento"), media, esc)),
        cartao("Cargo", html_barras(lin(r["03_cargo"], "cargo"), media, esc),
               "Cargos com poucas pessoas oscilam mais. Passe o mouse para ver quantas."),
        cartao("Faixa salarial (salário mensal)", html_barras(lin(fx, "", faixas), media, esc),
               "4 grupos do mesmo tamanho. A base não informa a moeda."),
        cartao("Hora extra", html_barras(lin(r["05_hora_extra"], "grupo"), media, esc)),
        cartao("Distância de casa", html_barras(lin(r["06_distancia_casa"], "faixa_distancia"), media, esc),
               "A base não informa se a distância é em km ou milhas."),
        cartao("Tempo de empresa", html_barras(lin(r["07_tempo_empresa"], "tempo_empresa"), media, esc)),
        cartao("Satisfação (pesquisa interna, nota de 1 a 4)", "".join(blocos_sat)),
        cartao("Perfil de risco", html_barras(lin(per, "", [f"{f} de 3 fatores" for f in per["fatores"]]),
                                              media, esc),
               "Fatores: menos de 2 anos de empresa, hora extra e faixa salarial mais baixa."),
    ]

    v = {k: html.escape(str(x)) for k, x in t.items()}
    li = lambda itens: "".join(f"<li>{html.escape(i)}</li>" for i in itens)
    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel de RH: rotatividade de funcionários</title>
<style>
  :root {{
    --fundo: #f2f4f7; --cartao: #ffffff; --texto: #1b2430; --texto2: #5b6878;
    --linha: #e3e7ec; --trilho: #eef1f5; --azul: #257de0; --laranja: #e2622b; --media: #6b7785;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --fundo: #12161c; --cartao: #1b2129; --texto: #e9edf2; --texto2: #9aa6b4;
             --linha: #2c3440; --trilho: #262e38; --azul: #338ced; --laranja: #e76624; --media: #9aa6b4; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--fundo); color: var(--texto);
         font-family: "Segoe UI", Roboto, Arial, sans-serif; line-height: 1.45; }}
  .pagina {{ max-width: 1180px; margin: 0 auto; padding: 28px 20px 24px; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
           gap: 12px; border-bottom: 3px solid var(--azul); padding-bottom: 16px; margin-bottom: 20px; }}
  .rotulo {{ font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: var(--texto2); }}
  h1 {{ margin: 4px 0; font-size: clamp(22px, 3.4vw, 30px); }}
  .sub {{ margin: 0; color: var(--texto2); }}
  .legenda {{ font-size: 13px; color: var(--texto2); display: flex; gap: 14px; flex-wrap: wrap; }}
  .legenda i {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; vertical-align: -1px; margin-right: 5px; }}
  .legenda .tr {{ width: 0; border-left: 2px dashed var(--media); border-radius: 0; height: 13px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 20px; }}
  .kpi {{ background: var(--cartao); border: 1px solid var(--linha); border-left: 4px solid var(--azul);
          padding: 14px 16px; border-radius: 6px; }}
  .kpi.alerta {{ border-left-color: var(--laranja); }}
  .kpi .valor {{ font-size: 28px; font-weight: 700; }}
  .kpi .nome {{ font-size: 13px; color: var(--texto2); }}
  .bloco {{ background: var(--cartao); border: 1px solid var(--linha); border-radius: 8px;
            padding: 16px 20px; margin-bottom: 20px; }}
  h2 {{ font-size: 18px; margin: 2px 0 10px; }}
  h3 {{ font-size: 15px; margin: 0 0 10px; }}
  h4 {{ font-size: 13px; margin: 12px 0 6px; color: var(--texto2); font-weight: 600; }}
  .bloco li {{ margin: 6px 0; }}
  .grade {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; margin-bottom: 20px; }}
  .cartao {{ background: var(--cartao); border: 1px solid var(--linha); border-radius: 8px; padding: 16px 18px; }}
  .linha {{ display: grid; grid-template-columns: minmax(120px, 42%) 1fr 52px; align-items: center;
            gap: 8px; margin: 7px 0; font-size: 13.5px; }}
  .rot {{ overflow-wrap: anywhere; }}
  .trilho {{ position: relative; height: 16px; background: var(--trilho); border-radius: 4px; }}
  .barra {{ position: absolute; left: 0; top: 0; bottom: 0; background: var(--azul); border-radius: 0 4px 4px 0; }}
  .barra.acima {{ background: var(--laranja); }}
  .media {{ position: absolute; top: -3px; bottom: -3px; border-left: 2px dashed var(--media); }}
  .val {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
  .linha:hover .rot {{ text-decoration: underline; }}
  .nota {{ font-size: 12.5px; color: var(--texto2); margin: 10px 0 0; }}
  .rolagem {{ overflow-x: auto; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; }}
  th, td {{ padding: 7px 10px; border-bottom: 1px solid var(--linha); text-align: right; white-space: nowrap; }}
  th:first-child, td:first-child {{ text-align: left; white-space: normal; }}
  th {{ color: var(--texto2); font-weight: 600; }}
  .recs li {{ margin: 8px 0; }}
  footer {{ font-size: 12.5px; color: var(--texto2); display: flex; flex-wrap: wrap; gap: 8px;
           justify-content: space-between; border-top: 1px solid var(--linha); padding-top: 12px; }}
  @media (max-width: 560px) {{
    .grade {{ grid-template-columns: 1fr; }}
    .linha {{ grid-template-columns: 1fr 52px; }}
    .linha .trilho {{ grid-column: 1 / 3; grid-row: 2; }}
  }}
</style>
</head>
<body>
<div class="pagina">
  <header>
    <div>
      <div class="rotulo">Painel de RH · Rotatividade</div>
      <h1>Painel de RH: quem sai, onde e quem tem mais risco</h1>
      <p class="sub">{v['funcionarios']} funcionários de uma base fictícia criada pela IBM, analisados com SQL e Python</p>
    </div>
    <div class="legenda">
      <span><i style="background:var(--laranja)"></i>acima da média da empresa</span>
      <span><i style="background:var(--azul)"></i>na média ou abaixo</span>
      <span><i class="tr"></i>média ({v['taxa_geral']})</span>
    </div>
  </header>

  <section class="kpis">
    <div class="kpi alerta"><div class="valor">{v['taxa_geral']}</div><div class="nome">Taxa de saída ({v['sairam']} de {v['funcionarios']})</div></div>
    <div class="kpi alerta"><div class="valor">{v['tempo_novo_taxa']}</div><div class="nome">Saída com menos de 2 anos de empresa</div></div>
    <div class="kpi alerta"><div class="valor">{v['he_taxa']}</div><div class="nome">Saída de quem faz hora extra (sem: {v['sem_he_taxa']})</div></div>
    <div class="kpi alerta"><div class="valor">{v['faixa1_taxa']}</div><div class="nome">Saída na faixa salarial mais baixa</div></div>
    <div class="kpi alerta"><div class="valor">{v['tres_taxa']}</div><div class="nome">Saída de quem tem os 3 fatores ({v['tres_n']} pessoas)</div></div>
  </section>

  <section class="bloco">
    <h2>O que os dados mostram</h2>
    <ul>{li(conclusoes)}</ul>
  </section>

  <section class="bloco">
    <h2>Fatores que separam quem sai de quem fica</h2>
    {html_barras(fat_linhas, media, esc, destaque=set(top3))}
    <p class="nota">Taxa de saída de quem tem cada fator. Em laranja, os 3 com maior diferença para o resto da empresa.
    Só grupos com pelo menos 10% dos funcionários. Passe o mouse para ver a taxa do resto.</p>
  </section>

  <div class="grade">
    {"".join(cartoes)}
  </div>

  <section class="bloco">
    <h2>Regressão logística: os fatores analisados juntos</h2>
    <p>Muitos fatores andam juntos: quem tem menos de 2 anos de empresa ganha em média {v['sal_novos']} por mês, contra
    {v['sal_resto']} do resto, e {v['novos_faixa1']} dessas pessoas estão na faixa salarial mais baixa. A regressão olha todos ao mesmo
    tempo e estima quanto as chances de saída mudam junto com cada fator quando os outros ficam iguais. Razão de chances 2 quer dizer
    chances duas vezes maiores. {v['n_sig']} dos {v['n_fatores_modelo']} fatores ficaram acima de 1 com p-valor menor que 0,05.
    O modelo mostra associação, não causa, e foi medido na própria base (AUC {v['auc']}), sem teste em dados novos.</p>
    {tabela_html(reg, ["fator", "razao_de_chances", "ic95_inferior", "ic95_superior", "p_valor"],
                 ["Fator", "Razão de chances", "IC 95% (mín.)", "IC 95% (máx.)", "p-valor"])}
  </section>

  <section class="bloco">
    <h2>Tabela dos fatores</h2>
    {tabela_html(fat, ["fator", "funcionarios_com_fator", "pct_funcionarios", "taxa_com_fator_pct",
                       "taxa_sem_fator_pct", "diferenca_pp", "vezes_maior"],
                 ["Fator", "Pessoas", "% da empresa", "Saída com fator (%)", "Saída sem fator (%)",
                  "Diferença (pontos)", "Vezes maior"])}
  </section>

  <section class="bloco recs">
    <h2>Recomendações para o RH</h2>
    <ol>{li(recomendacoes)}</ol>
  </section>

  <section class="bloco">
    <h2>Cuidados</h2>
    <ul>
      <li>Base fictícia, criada por cientistas de dados da IBM para estudo. Serve para mostrar o método, não para tirar conclusões sobre uma empresa real.</li>
      <li>A base é uma foto só: não diz em que período as saídas aconteceram, a moeda dos salários nem a unidade da distância.</li>
      <li>Sem custo de rotatividade: a base não traz custo de contratação nem de treinamento, então nenhum valor foi estimado. O único número de dinheiro é a fatia da folha mensal de quem saiu ({v['pct_folha_saiu']}).</li>
      <li>Sem participação em ações se confunde com estado civil nesta base (todos os solteiros têm nível 0). Não use esse fator sozinho para decidir sobre pessoas.</li>
      <li>Idade, gênero e estado civil ficaram fora dos fatores: não devem ser usados para decidir sobre pessoas.</li>
    </ul>
  </section>

  <footer>
    <span>Fonte: IBM HR Analytics Employee Attrition &amp; Performance (Kaggle / repositório IBM no GitHub), licença ODbL 1.0 (base) e DbCL 1.0 (conteúdo)</span>
    <span>Luan Carvalho · SQL (SQLite) · Python (pandas, numpy, matplotlib)</span>
  </footer>
</div>
</body>
</html>
"""
    (PASTA / "painel.html").write_text(pagina, encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    con = carregar_banco()
    r = rodar_consultas(con)
    reg, auc = regressao_logistica(con)
    con.close()

    t, conclusoes, recomendacoes, top3 = calcular_numeros(r, reg, auc)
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
