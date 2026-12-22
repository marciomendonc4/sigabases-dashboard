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
        st.header("Filtros — Atribuição e Execução")
        anos = sorted(dados["ano"].astype(int).unique(), reverse=True)
        ano_sel = st.selectbox("Ano", options=anos, index=0, key="hist_ano")
        dados = dados[dados["ano"] == ano_sel].copy()

        dados = filtrar_coluna(
            dados, "mes", "Mês", "hist_mes",
            format_func=lambda x: MESES.get(int(x), str(x))
        )
        dados = filtrar_coluna(
            dados, "regional_id", "Regional", "hist_regional",
            format_func=lambda x: REGIONAIS.get(int(x), str(int(x)))
        )
        dados = filtrar_coluna(dados, "base", "Base", "hist_base")
        dados = filtrar_coluna(dados, "cidade", "Cidade", "hist_cidade")
        dados = filtrar_coluna(dados, "segmento_equipe", "Segmento da equipe", "hist_segmento")
        dados = filtrar_coluna(dados, "processo", "Processo", "hist_processo")
        dados = filtrar_coluna(dados, "tipo_os", "Tipo OS", "hist_tipo_os")
        dados = filtrar_coluna(dados, "tipo_atribuicao", "Tipo de atribuição", "hist_atribuicao")

    if dados.empty:
        st.info("Não há dados para os filtros selecionados.")
        return

    distribuicao = dados[dados["tipo_analise"] == "DISTRIBUICAO"].copy()
    histograma = dados[dados["tipo_analise"] == "HISTOGRAMA"].copy()
    validos = histograma[histograma["ordem_faixa"].between(1, 9)].copy()

    total_validos = validos["qtd"].sum()
    total_historico = histograma["qtd"].sum()
    espera_media = validos["total_espera_min"].sum() / total_validos if total_validos else 0
    abaixo_1h = validos.loc[validos["ordem_faixa"] == 1, "qtd"].sum()
    acima_8h = validos.loc[validos["ordem_faixa"] == 9, "qtd"].sum()
    anteriores = validos.loc[
        validos["tipo_atribuicao"].isin(["D-1", "D-2", "D-3 OU MAIS"]), "qtd"
    ].sum()

    def pct(qtd):
        return f"{qtd / total_validos:.1%}" if total_validos else "—"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tempo médio de balde", f"{espera_media / 60:.2f} h" if total_validos else "—")
    k2.metric("Tempo de balde <1h", pct(abaixo_1h))
    k3.metric("Atribuídas em dias anteriores", pct(anteriores))
    k4.metric("Espera >8h", pct(acima_8h))
    #st.caption(
    #    f"Indicadores de espera: {total_validos:,.0f} OS com intervalo válido; "
    #    f"{total_historico - total_validos:,.0f} sem atribuição ou inconsistentes."
    #    .replace(",", ".")
    #)

    st.subheader("Distribuição horária de atribuições e execuções")
    if distribuicao.empty:
        st.info("Não há dados de distribuição horária para a seleção.")
    else:
        df_horas = (
            distribuicao.groupby("hora")[["atribuicoes", "execucoes"]]
            .sum()
            .reindex(range(24), fill_value=0)
            .rename_axis("hora")
            .reset_index()
        )
        df_horas["hora_label"] = df_horas["hora"].map(lambda hora: f"{hora:02d}h")
        formato = st.radio(
            "Alternar",
            ["Quantidade", "Percentual"],
            horizontal=True, key="atr_exec_formato"
        )
        col_atr = "atribuicoes"
        col_exec = "execucoes"
        titulo_y = "Quantidade de OS"
        formato_y = ",.0f"
        if formato == "Percentual":
            for coluna in [col_atr, col_exec]:
                total = df_horas[coluna].sum()
                df_horas[coluna] = df_horas[coluna] / total if total else 0.0
            titulo_y = "Participação por horário"
            formato_y = ".1%"

        df_horas_plot = df_horas.melt(
            id_vars=["hora", "hora_label"],
            value_vars=[col_atr, col_exec],
            var_name="indicador", value_name="valor"
        )
        df_horas_plot["indicador"] = df_horas_plot["indicador"].map({
            "atribuicoes": "Atribuições", "execucoes": "Inícios de execução"
        })
        graf_base = alt.Chart(df_horas_plot).encode(
            x=alt.X("hora_label:N", sort=[f"{h:02d}h" for h in range(24)], title="Hora do dia"),
            y=alt.Y("valor:Q", title=titulo_y, axis=alt.Axis(format=formato_y), scale=alt.Scale(zero=True)),
            color=alt.Color(
                "indicador:N", title=None,
                scale=alt.Scale(domain=["Atribuições", "Inícios de execução"], range=["#6BAED6", "#D62728"])
            ),
            tooltip=[
                alt.Tooltip("hora_label:N", title="Hora"),
                alt.Tooltip("indicador:N", title="Indicador"),
                alt.Tooltip("valor:Q", title=titulo_y, format=formato_y)
            ]
        )
        barras = graf_base.transform_filter(alt.datum.indicador == "Atribuições").mark_bar()
        linha = graf_base.transform_filter(alt.datum.indicador == "Inícios de execução").mark_line(
            point=True, strokeWidth=3
        )
        st.altair_chart((barras + linha).properties(height=420), use_container_width=True)
        #st.caption(
        #    "Totais dos meses e anos selecionados, por hora real de cada evento. "
        #    "Atribuições consideram as OS presentes na base de execução, não toda a demanda recebida."
        #)

    st.subheader("Histograma de tempo entre atribuição e execução")
    if not total_validos:
        st.info("Não há tempos de balde válidos para a seleção.")
        return

    ordem_faixas = ["<1h", "1-2h", "2-3h", "3-4h", "4-5h", "5-6h", "6-7h", "7-8h", ">8h"]
    df_hist_resumo = (
        validos.groupby(["ordem_faixa", "tipo_atribuicao"], as_index=False)["qtd"]
        .sum()
    )
    df_hist_resumo["faixa_espera"] = df_hist_resumo["ordem_faixa"].map(
        dict(enumerate(ordem_faixas, start=1))
    )
    df_hist_resumo["percentual"] = df_hist_resumo["qtd"] / total_validos
    df_hist_resumo["ordem_tipo"] = df_hist_resumo["tipo_atribuicao"].map(
        {tipo: i for i, tipo in enumerate(ordem_atribuicao)}
    )

    barras_hist = alt.Chart(df_hist_resumo).mark_bar().encode(
        x=alt.X("faixa_espera:N", sort=ordem_faixas, scale=alt.Scale(domain=ordem_faixas), title="Tempo de balde"),
        y=alt.Y("qtd:Q", title="Quantidade de OS", stack="zero"),
        color=alt.Color(
            "tipo_atribuicao:N", title="Tipo de atribuição",
            scale=alt.Scale(
                domain=ordem_atribuicao[:4],
                range=["#6BAED6", "#F2A541", "#E76F51", "#9467BD"]
            )
        ),
        order=alt.Order("ordem_tipo:Q", sort="ascending"),
        tooltip=[
            alt.Tooltip("faixa_espera:N", title="Tempo de balde"),
            alt.Tooltip("tipo_atribuicao:N", title="Tipo de atribuição"),
            alt.Tooltip("qtd:Q", title="Quantidade", format=",.0f"),
            alt.Tooltip("percentual:Q", title="% das OS válidas", format=".1%")
        ]
    )
    st.altair_chart(barras_hist.properties(height=420), use_container_width=True)



if __name__ == "__main__":
    st.set_page_config(page_title="Análise de Atribuição e Execução", layout="wide")
    exibir_atribuicao_execucao()
