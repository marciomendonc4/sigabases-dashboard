import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Comparativo de Demanda",
    page_icon="📊",
    layout="wide",
)

st.title("Comparativo de Demanda — 2025 × 2026")
st.caption("Período: 01/01 a 30/11")


@st.cache_data
def carregar_dados():
    df = pd.read_excel("deterioracao_demanda.xlsx")

    df.columns = (
        df.columns
        .str.strip()
        .str.upper()
    )

    colunas_numericas = [
        "ANO",
        "MES",
        "QTD",
        "PRODUCAO",
        "QTD_DIAS",
    ]

    for coluna in colunas_numericas:
        df[coluna] = pd.to_numeric(
            df[coluna],
            errors="coerce",
        )

    df["QTD"] = df["QTD"].fillna(0)
    df["PRODUCAO"] = df["PRODUCAO"].fillna(0)
    df["QTD_DIAS"] = df["QTD_DIAS"].fillna(0)

    colunas_texto = [
        "REGIONAL",
        "EQUIPE",
        "SIGLA",
        "BASE",
        "TIPO_EQUIPE",
        "SEGMENTO",
        "TIPO_OS",
        "GRUPO_OS",
        "PROD_IMPROD",
    ]

    for coluna in colunas_texto:
        df[coluna] = (
            df[coluna]
            .fillna("NÃO INFORMADO")
            .astype(str)
            .str.strip()
            .str.upper()
        )

    regionais = {
    30: "SUL PI",
    28: "METROP. PI",
    29: "NORTE PI",
    }

    df["REGIONAL"] = (
        pd.to_numeric(
            df["REGIONAL"],
            errors="coerce",
        )
        .map(regionais)
        .fillna("NÃO INFORMADO")
    )

    df = df[
        df["ANO"].isin([2025, 2026])
    ]

    df = df[
        df["MES"].between(1, 11)
    ]

    df = df.dropna(
        subset=["ANO", "MES", "EQUIPE"]
    )

    df["ANO"] = df["ANO"].astype(int)
    df["MES"] = df["MES"].astype(int)

    return df
