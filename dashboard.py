import os
import sqlite3

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

DB_PATH = os.path.join(".data", "bcb.db")

st.set_page_config(page_title="Indicadores BCB", layout="wide")


@st.cache_data
def carregar(tabela, coluna_data):
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(f"SELECT * FROM {tabela}", con)
    con.close()
    df["dia"] = pd.to_datetime(df[coluna_data].astype(str).str[:10])
    return df.sort_values("dia").reset_index(drop=True)


selic = carregar("selic_meta", "data")
dolar = carregar("dolar_ptax", "data_hora_cotacao")
focus = carregar("focus_selic", "data")
hoje = pd.Timestamp.today()

st.title("Painel de Indicadores do Banco Central")
st.caption("O mercado acerta o rumo da Selic, e o dólar reage a ela?")

# ---------- filtros laterais ----------
inicio = pd.to_datetime(st.sidebar.date_input("Início do período", selic["dia"].min()))
janela = st.sidebar.slider("Janela após a decisão da Selic (cotações do dólar)", 1, 60, 20)
selic_f = selic[selic["dia"] >= inicio]
dolar_f = dolar[dolar["dia"] >= inicio]

# ---------- cartões ----------
selic_atual = selic["valor"].iloc[-1]
ref_12m = selic["dia"].iloc[-1] - pd.DateOffset(years=1)
selic_12m = selic[selic["dia"] <= ref_12m]["valor"].iloc[-1]

dolar_atual = dolar["cotacao_venda"].iloc[-1]
ref_30d = dolar["dia"].iloc[-1] - pd.Timedelta(days=30)
dolar_30d = dolar[dolar["dia"] <= ref_30d]["cotacao_venda"].iloc[-1]

ultima = focus[focus["dia"] == focus["dia"].max()]
foco_2027 = ultima[ultima["data_referencia"] == 2027]["mediana"].iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric("Selic meta", f"{selic_atual:.2f}%",
          f"{selic_atual - selic_12m:+.2f} p.p. em 12 meses")
c2.metric("Dólar PTAX (venda)", f"R$ {dolar_atual:.4f}",
          f"{(dolar_atual / dolar_30d - 1) * 100:+.2f}% em 30 dias")
c3.metric("Focus: Selic esperada 2027", f"{foco_2027:.2f}%")

st.divider()

# ---------- Selic e dólar ----------
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("Selic meta")
    fig = px.line(selic_f, x="dia", y="valor", line_shape="hv",
                  labels={"dia": "", "valor": "% ao ano"})
    st.plotly_chart(fig, width="stretch")

with col_b:
    st.subheader("Dólar PTAX e média móvel de 30 cotações")
    d = dolar_f.copy()
    d["media_30d"] = d["cotacao_venda"].rolling(30).mean()
    fig = px.line(d, x="dia", y=["cotacao_venda", "media_30d"],
                  labels={"dia": "", "value": "R$", "variable": ""})
    st.plotly_chart(fig, width="stretch")

# ---------- Focus ----------
st.header("Expectativas do mercado (Focus)")
col_c, col_d = st.columns(2)

with col_c:
    st.subheader("Curva de juros esperada (última data)")
    fig = px.bar(ultima, x="data_referencia", y="mediana", text="mediana",
                 labels={"data_referencia": "Ano", "mediana": "Selic esperada (%)"})
    st.plotly_chart(fig, width="stretch")

with col_d:
    st.subheader("Como a expectativa mudou ao longo do tempo")
    fig = px.line(focus, x="dia", y="mediana", color="data_referencia",
                  labels={"dia": "", "mediana": "%", "data_referencia": "Ano ref."})
    st.plotly_chart(fig, width="stretch")

st.divider()

# =====================================================
# PERGUNTA 1: o mercado acerta o rumo da Selic?
# =====================================================
st.header("1) O mercado acerta o rumo da Selic?")

linhas = []
for ano in sorted(focus["data_referencia"].unique()):
    esperado = focus[(focus["data_referencia"] == ano) &
                     (focus["dia"].dt.year == ano)].sort_values("dia")
    real = selic[selic["dia"].dt.year == ano]
    ano_anterior = selic[selic["dia"].dt.year == ano - 1]

    if ano < hoje.year and not esperado.empty and not real.empty and not ano_anterior.empty:
        base = ano_anterior["valor"].iloc[-1]    # Selic no início do ano
        esp = esperado["mediana"].iloc[0]        # expectativa no início do ano
        fim = real["valor"].iloc[-1]             # Selic no fim do ano
        linhas.append({
            "Ano": str(ano),
            "Selic no início": base,
            "Esperado": esp,
            "Realizado": fim,
            "Erro (p.p.)": fim - esp,
            "Acertou a direção": bool(np.sign(esp - base) == np.sign(fim - base)),
        })

if linhas:
    acerto = pd.DataFrame(linhas)
    erro_medio = acerto["Erro (p.p.)"].abs().mean()
    acertos = int(acerto["Acertou a direção"].sum())

    m1, m2 = st.columns(2)
    m1.metric("Erro médio absoluto", f"{erro_medio:.2f} p.p.")
    m2.metric("Anos em que acertou a direção", f"{acertos} de {len(acerto)}")

    comp = acerto.melt(id_vars="Ano", value_vars=["Esperado", "Realizado"],
                       var_name="Tipo", value_name="Selic (%)")
    fig = px.bar(comp, x="Ano", y="Selic (%)", color="Tipo", barmode="group")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(acerto, width="stretch", hide_index=True)
else:
    st.info("Ainda não há anos completos suficientes para comparar.")

st.divider()

# =====================================================
# PERGUNTA 2: o dólar reage quando a Selic muda?
# =====================================================
st.header("2) O dólar reage quando a Selic muda?")

selic_ev = selic.copy()
selic_ev["mudanca"] = selic_ev["valor"].diff().fillna(0)
eventos = selic_ev[selic_ev["mudanca"] != 0]

serie_dolar = dolar.set_index("dia")["cotacao_venda"]
resultados = []
for _, ev in eventos.iterrows():
    antes = serie_dolar[serie_dolar.index < ev["dia"]]
    depois = serie_dolar[serie_dolar.index >= ev["dia"]]
    if antes.empty or len(depois) <= janela:
        continue
    variacao = (depois.iloc[janela] / antes.iloc[-1] - 1) * 100
    resultados.append({
        "dia": ev["dia"],
        "tipo": "Alta da Selic" if ev["mudanca"] > 0 else "Corte da Selic",
        "mudança (p.p.)": ev["mudanca"],
        "variação do dólar (%)": variacao,
    })

reacao = pd.DataFrame(resultados)

if reacao.empty:
    st.info("Sem eventos suficientes para a janela escolhida.")
else:
    altas = reacao[reacao["tipo"] == "Alta da Selic"]
    cortes = reacao[reacao["tipo"] == "Corte da Selic"]

    k1, k2 = st.columns(2)
    if not altas.empty:
        k1.metric(f"Após altas ({len(altas)} decisões)",
                  f"{altas['variação do dólar (%)'].mean():+.2f}%",
                  f"dólar caiu em {(altas['variação do dólar (%)'] < 0).mean() * 100:.0f}% dos casos",
                  delta_color="off")
    if not cortes.empty:
        k2.metric(f"Após cortes ({len(cortes)} decisões)",
                  f"{cortes['variação do dólar (%)'].mean():+.2f}%",
                  f"dólar subiu em {(cortes['variação do dólar (%)'] > 0).mean() * 100:.0f}% dos casos",
                  delta_color="off")

    fig = px.bar(reacao, x="dia", y="variação do dólar (%)", color="tipo",
                 hover_data=["mudança (p.p.)"],
                 labels={"dia": "Data da mudança da Selic"})
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"Variação do dólar entre a última cotação antes da mudança e {janela} cotações depois. "
        "Isso mostra o que aconteceu, não prova causa: o mercado já antecipa a decisão e "
        "outros fatores também movem o câmbio."
    )

# ---------- contexto: níveis médios mensais ----------
st.subheader("Contexto: Selic e dólar (média mensal)")
sm = selic.set_index("dia")["valor"].resample("MS").mean()
dm = dolar.set_index("dia")["cotacao_venda"].resample("MS").mean()
mensal = pd.concat([sm, dm], axis=1, keys=["selic", "dolar"]).dropna()

fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(go.Scatter(x=mensal.index, y=mensal["selic"], name="Selic (%)"),
              secondary_y=False)
fig.add_trace(go.Scatter(x=mensal.index, y=mensal["dolar"], name="Dólar (R$)"),
              secondary_y=True)
st.plotly_chart(fig, width="stretch")