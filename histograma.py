import streamlit as st
import pandas as pd
import altair as alt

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

@st.cache_data
def carregar_histograma():
    df = pd.read_excel(ARQUIVO_HISTOGRAMA)

    df.columns = (
        df.columns.str.lower().str.strip().str.replace(" ", "_", regex=False)
    )
    obrigatorias = {
        "tipo_analise", "ano", "mes", "regional_id", "segmento_equipe",
        "processo", "base", "cidade",
        "tipo_os", "tipo_atribuicao", "hora", "ordem_faixa",
        "atribuicoes", "execucoes", "qtd", "total_espera_min"
    }
    faltantes = obrigatorias - set(df.columns)
    if faltantes:
        raise ValueError("Colunas ausentes: " + ", ".join(sorted(faltantes)))

    for col in ["ano", "mes", "hora", "ordem_faixa", "regional_id"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["atribuicoes", "execucoes", "qtd", "total_espera_min"]:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", ".", regex=False), errors="coerce"
        ).fillna(0)

    for col in ["tipo_analise", "tipo_os", "tipo_atribuicao", "processo", "segmento_equipe"]:
        df[col] = df[col].astype("string").str.strip().str.upper()

    for col in ["base", "cidade"]:
        df[col] = df[col].astype("string").str.strip()

    df["segmento_equipe"] = df["segmento_equipe"].replace("", pd.NA).fillna("SEM SEGMENTO")
    for col in ["base", "cidade", "processo", "tipo_os", "tipo_atribuicao"]:
        df[col] = df[col].replace("", pd.NA).fillna("NÃO INFORMADO")

    return df


def filtrar_coluna(dados, coluna, titulo, chave, format_func=None):
    opcoes = sorted(dados[coluna].dropna().unique().tolist())
    kwargs = {"format_func": format_func} if format_func is not None else {}
    selecionados = st.multiselect(
        titulo, options=opcoes, default=opcoes, key=chave, **kwargs
    )
    return dados[dados[coluna].isin(selecionados)].copy()


def exibir_atribuicao_execucao():
    st.title("Análise de Atribuição e Execução")

    try:
        dados = carregar_histograma()
    except (FileNotFoundError, ValueError, OSError, ImportError) as erro:
        st.error(f"Não foi possível carregar a planilha de atribuição: {erro}")
        return

    invalidos = (
        dados["ano"].isna() | ~dados["mes"].between(1, 12)
        | dados["regional_id"].isna()
    )
    if invalidos.any():
        st.warning(f"{invalidos.sum():,} linhas sem ano, mês ou regional válidos foram excluídas.")
    dados = dados[~invalidos].copy()

    if dados.empty:
        st.info("Não há dados válidos na planilha.")
        return

    ordem_atribuicao = [
        "MESMO DIA", "D-1", "D-2", "D-3 OU MAIS", "INCONSISTENTE", "SEM ATRIBUIÇÃO"
    ]

    with st.sidebar: