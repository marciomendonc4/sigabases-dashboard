import streamlit as st
import pandas as pd
import altair as alt
from pathlib import Path

st.set_page_config(page_title="Análise de Volumetria", layout="wide")

ARQUIVO = "ANALISE_VOLUMETRIA_SUL_PI.xlsx"

ARQUIVO_HISTOGRAMA = "HISTOGRAMA_VOLUMETRIA.xlsx"

REGIONAIS = {
    6: "SUL MA",
    18: "LESTE MA",
    25: "NORTE MA",
    31: "NOROESTE MA",
    30: "SUL PI",
    28: "METROP. PI",
    29: "NORTE PI"
}

MESES = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr",
    5: "Mai", 6: "Jun", 7: "Jul", 8: "Ago",
    9: "Set", 10: "Out", 11: "Nov", 12: "Dez"
}

DIAS_UTEIS_MES = {
    1: 25,
    2: 23,
    3: 25,
    4: 24,
    5: 25,
    6: 24,
    7: 27,
    8: 25,
    9: 24,
    10: 26,
    11: 23,
    12: 25
}

@st.cache_data
def carregar_dados(versao_arquivo):
    df = pd.read_excel(ARQUIVO)

    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(" ", "_", regex=False)
    )

    if "ano" not in df.columns:
        st.error("Atualize a planilha de volumetria com a coluna ano.")
        st.stop()

    df["ano"] = df["ano"].astype(int)
    df["mes"] = df["mes"].astype(int)
    df["ano_mes"] = df["ano"] * 100 + df["mes"]
    df["mes_label"] = df["mes"].map(MESES) + "/" + df["ano"].astype(str).str[-2:]
    df["regional_nome"] = df["regional_id"].map(REGIONAIS).fillna(df["regional"].astype(str))

    df["periodo_climatico"] = df["mes"].apply(
        lambda x: "Período Chuvoso" if x in [11, 12, 1, 2, 3, 4] else "Período Seco"
    )

    colunas_numericas = [
        "vol_mensal",
        "demanda_recebida_dpl",
        "demanda_recebida_eqtl",
        "demanda_recebida_gere",
        "preco",
        "ups",
        "tma",
        "tmd",
        "tme",
        "dias_ativos",
        "qtd_equipe"
    ]

    for col in colunas_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        else:
            df[col] = 0

    return df

@st.cache_data
def carregar_histograma(versao_arquivo):
    df = pd.read_excel(ARQUIVO_HISTOGRAMA)

    df.columns = (
        df.columns
        .str.lower()