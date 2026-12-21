import streamlit as st
import pandas as pd
import altair as alt
from pathlib import Path

st.set_page_config(page_title="Análise de Volumetria", layout="wide")

ARQUIVO = "ANALISE_VOLUMETRIA_SUL_PI.xlsx"
if not Path(ARQUIVO).is_file():
    if Path("ANALISE_VOLUMETRIA_SUL_PI(1).xlsx").is_file():
        ARQUIVO = "ANALISE_VOLUMETRIA_SUL_PI(1).xlsx"
    elif Path("ANALISE_VOLUMETRIA.xlsx").is_file():
        ARQUIVO = "ANALISE_VOLUMETRIA.xlsx"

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
@st.cache_data
def carregar_dados():
    df = pd.read_excel(ARQUIVO)

    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(" ", "_", regex=False)
    )

    if "tipo" not in df.columns:
        df["tipo"] = "BASE VOLUMETRIA"

    if "ano" not in df.columns:
        raise ValueError("A planilha de volumetria precisa da coluna ANO para separar os períodos.")
    df["ano"] = pd.to_numeric(df["ano"], errors="coerce").astype("Int64")

    df["mes"] = df["mes"].astype(int)
    df["mes_label"] = df["mes"].map(MESES)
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
def carregar_histograma():
    df = pd.read_excel(ARQUIVO_HISTOGRAMA)

    df.columns = (
        df.columns.str.lower().str.strip().str.replace(" ", "_", regex=False)
    )
    obrigatorias = {
        "tipo_analise", "ano", "mes", "processo", "base", "cidade",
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

    for col in ["tipo_analise", "tipo_os", "tipo_atribuicao"]:
        df[col] = df[col].astype("string").str.strip().str.upper()

    return df


df = carregar_dados()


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
    "qtd_equipe",
    "ups_dpl",
    "ups_gere",
    "ups_eqtl",
]

for col in colunas_numericas:
    if col in df.columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0)

st.title("Análise de Volumetria")
st.caption("Comparativo entre volumetria contratual esperada e demanda recebida para execução.")

df_geografia = df.copy()

with st.sidebar:
    st.header("Filtros")

    anos_disponiveis = sorted(df["ano"].dropna().astype(int).unique(), reverse=True)
    if not anos_disponiveis:
        st.error("Não há anos válidos na planilha de volumetria.")
        st.stop()

    ano_sel = st.selectbox("Ano", options=anos_disponiveis, index=0, key="ano_global")
    df = df[df["ano"] == ano_sel].copy()

    regionais_sel = st.multiselect(
        "Regional",
        options=sorted(df_geografia["regional_id"].dropna().unique()),
        default=sorted(df_geografia["regional_id"].dropna().unique()),
        format_func=lambda x: REGIONAIS.get(x, str(x))
    )

    df_filtro_regional = df_geografia[df_geografia["regional_id"].isin(regionais_sel)]

    meses_sel = st.multiselect(
        "Mês",
        options=sorted(df["mes"].dropna().unique()),
        default=sorted(df["mes"].dropna().unique()),
        format_func=lambda x: MESES.get(int(x), str(x))
    )

    bases_sel = st.multiselect(
        "Base",
        options=sorted(df_filtro_regional["base"].dropna().unique()),
        default=sorted(df_filtro_regional["base"].dropna().unique())
    )

    df_filtro_base = df_filtro_regional[
        df_filtro_regional["base"].isin(bases_sel)
    ]

    cidades_sel = st.multiselect(
        "Cidade",
        options=sorted(df_filtro_base["cidade"].dropna().unique()),
        default=sorted(df_filtro_base["cidade"].dropna().unique())
    )

    #df_filtro_cidade = df_filtro_regional[
    #    df_filtro_regional["cidade"].isin(cidades_sel)
    #]

    df_filtro_cidade = df_filtro_base[
    df_filtro_base["cidade"].isin(cidades_sel)
    ]

    

    processos_sel = st.multiselect(
        "Processo",
        options=sorted(df_filtro_cidade["processo"].dropna().unique()),
        default=sorted(df_filtro_cidade["processo"].dropna().unique())
    )

    df_filtro_processo = df_filtro_cidade[
        (df_filtro_cidade["processo"].isin(processos_sel))
        & (df_filtro_cidade["ano"] == ano_sel)
        & (df_filtro_cidade["mes"].isin(meses_sel))
    ]

    servicos_sel = st.multiselect(
        "Serviço",
        options=sorted(df_filtro_processo["servico2"].dropna().unique()),
        default=sorted(df_filtro_processo["servico2"].dropna().unique())
    )

    fontes_demanda = st.multiselect(
        "Fonte da demanda",
        ["DPL", "EQTL", "GERE"],
        default=["DPL"]
    )

    incluir_nao_lidos = st.checkbox(
        "Incluir Base Não Lidos",
        value=False
    )

df_filtrado = df[
    (df["regional_id"].isin(regionais_sel)) &
    (df["mes"].isin(meses_sel)) &
    (df["base"].isin(bases_sel)) &
    (df["cidade"].isin(cidades_sel)) &
    (df["processo"].isin(processos_sel)) &
    (df["servico2"].isin(servicos_sel))
].copy()

df_filtrado = df_filtrado[
    df_filtrado["tipo"] == "BASE VOLUMETRIA"
].copy()

if not incluir_nao_lidos:
    df_filtrado = df_filtrado[
        df_filtrado["tipo"] == "BASE VOLUMETRIA"
    ].copy()

df_filtrado["demanda_selecionada"] = 0
df_filtrado["ups_selecionada"] = 0

if "DPL" in fontes_demanda:
    df_filtrado["demanda_selecionada"] += df_filtrado["demanda_recebida_dpl"]
    df_filtrado["ups_selecionada"] += df_filtrado["ups_dpl"]

if "EQTL" in fontes_demanda:
    df_filtrado["demanda_selecionada"] += df_filtrado["demanda_recebida_eqtl"]
    df_filtrado["ups_selecionada"] += df_filtrado["ups_eqtl"]

if "GERE" in fontes_demanda:
    df_filtrado["demanda_selecionada"] += df_filtrado["demanda_recebida_gere"]
    df_filtrado["ups_selecionada"] += df_filtrado["ups_gere"]

df_extra_mes = pd.DataFrame(columns=["mes", "demanda_extra"])

if incluir_nao_lidos:
    df_nao_lidos = df[
        (df["tipo"] == "BASE NÃO LIDOS") &
        (df["regional_id"].isin(regionais_sel)) &
        (df["mes"].isin(meses_sel)) &
        (df["base"].isin(bases_sel)) &
        (df["cidade"].isin(cidades_sel)) &
        (df["processo"].isin(processos_sel))
    ].copy()

    df_nao_lidos["demanda_extra"] = 0

    if "DPL" in fontes_demanda:
        df_nao_lidos["demanda_extra"] += df_nao_lidos["demanda_recebida_dpl"]

    if "EQTL" in fontes_demanda:
        df_nao_lidos["demanda_extra"] += df_nao_lidos["demanda_recebida_eqtl"]

    if "GERE" in fontes_demanda:
        df_nao_lidos["demanda_extra"] += df_nao_lidos["demanda_recebida_gere"]

    df_extra_mes = (
        df_nao_lidos
        .groupby("mes", as_index=False)
        .agg(demanda_extra=("demanda_extra", "sum"))
    )


df_mes = (
    df_filtrado
    .groupby(["mes", "mes_label", "periodo_climatico"], as_index=False)
    .agg(
        vol_mensal=("vol_mensal", "sum"),
        demanda_mensal=("demanda_selecionada", "sum"),
    )
    .sort_values("mes")
)

df_mes = df_mes.merge(
    df_extra_mes,
    on="mes",
    how="left"
)

df_mes["demanda_extra"] = df_mes["demanda_extra"].fillna(0)

df_mes["demanda_mensal"] = (
    df_mes["demanda_mensal"] +
    df_mes["demanda_extra"]
)

df_mes["vol_acumulada"] = df_mes["vol_mensal"].cumsum()
df_mes["demanda_acumulada"] = df_mes["demanda_mensal"].cumsum()
df_mes["limite_80"] = df_mes["vol_acumulada"] * 0.8
df_mes["limite_120"] = df_mes["vol_acumulada"] * 1.2
df_mes["aderencia_acumulada"] = df_mes["demanda_acumulada"] / df_mes["vol_acumulada"].replace(0, pd.NA)

#financeiro

df_filtrado["valor_vol_mensal"] = (
    df_filtrado["vol_mensal"] * df_filtrado["preco"]
)

df_filtrado["valor_demanda"] = (
    df_filtrado["demanda_selecionada"] * df_filtrado["preco"]
)

df_fin_mes = (
    df_filtrado
    .groupby(["mes", "mes_label", "periodo_climatico"], as_index=False)
    .agg(
        financeiro_esperado=("valor_vol_mensal", "sum"),
        financeiro_recebido=("valor_demanda", "sum")
    )
    .sort_values("mes")
)

df_fin_mes["financeiro_esperado_acum"] = df_fin_mes["financeiro_esperado"].cumsum()
df_fin_mes["financeiro_recebido_acum"] = df_fin_mes["financeiro_recebido"].cumsum()
df_fin_mes["limite_80_fin"] = df_fin_mes["financeiro_esperado_acum"] * 0.8
df_fin_mes["limite_120_fin"] = df_fin_mes["financeiro_esperado_acum"] * 1.2

fin_esperado_total = df_fin_mes["financeiro_esperado"].sum()
fin_recebido_total = df_fin_mes["financeiro_recebido"].sum()
aderencia_fin = fin_recebido_total / fin_esperado_total if fin_esperado_total else 0
gap_fin = fin_recebido_total - fin_esperado_total

st.subheader("Análise financeira")

colf1, colf2, colf3, colf4 = st.columns(4)

colf1.metric("Financeiro esperado", f"R$ {fin_esperado_total:,.0f}".replace(",", "."))
colf2.metric("Financeiro recebido", f"R$ {fin_recebido_total:,.0f}".replace(",", "."))
colf3.metric("Aderência financeira", f"{aderencia_fin:.1%}")
colf4.metric("Gap financeiro", f"R$ {gap_fin:,.0f}".replace(",", "."))


vol_total = df_mes["vol_mensal"].sum()
demanda_total = df_mes["demanda_mensal"].sum()
aderencia = demanda_total / vol_total if vol_total else 0
gap = demanda_total - vol_total

st.subheader("Análise volumetria")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Volumetria esperada", f"{vol_total:,.0f}".replace(",", "."))
col2.metric("Demanda recebida", f"{demanda_total:,.0f}".replace(",", "."))
col3.metric("Aderência", f"{aderencia:.1%}")
col4.metric("Gap", f"{gap:,.0f}".replace(",", "."))

st.divider()

st.subheader("Demanda acumulada vs Volumetria acumulada")

df_acum_plot = df_mes.melt(
    id_vars=["mes", "mes_label"],
    value_vars=["vol_acumulada", "demanda_acumulada", "limite_80", "limite_120"],
    var_name="indicador",
    value_name="valor"
)

nomes_indicadores = {
    "vol_acumulada": "Volumetria acumulada",
    "demanda_acumulada": "Demanda acumulada",
    "limite_80": "Limite 80%",
    "limite_120": "Limite 120%"
}

df_acum_plot["indicador"] = df_acum_plot["indicador"].map(nomes_indicadores)

linha_principal = (
    alt.Chart(
        df_acum_plot[
            df_acum_plot["indicador"].isin([
                "Volumetria acumulada",
                "Demanda acumulada"
            ])
        ]
    )
    .mark_line(point=True, strokeWidth=3)
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values()), title="Mês"),
        y=alt.Y("valor:Q", title="Quantidade"),
        color=alt.Color("indicador:N", title="Indicador"),
        tooltip=[
            "mes_label",
            "indicador",
            alt.Tooltip("valor:Q", format=",.0f")
        ]
    )
)

linha_limites = (
    alt.Chart(
        df_acum_plot[
            df_acum_plot["indicador"].isin([
                "Limite 80%",
                "Limite 120%"
            ])
        ]
    )
    .mark_line(point=False, strokeDash=[6,4])
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values())),
        y="valor:Q",
        color="indicador:N"
    )
)

graf_acum = (
    linha_principal +
    linha_limites
).properties(height=420)

st.altair_chart(graf_acum, use_container_width=True)

st.subheader("Demanda mensal vs Volumetria mensal")
df_mensal_plot = df_mes.melt(
    id_vars=["mes", "mes_label", "periodo_climatico"],
    value_vars=["vol_mensal", "demanda_mensal"],
    var_name="indicador",
    value_name="valor"
)

df_tmd_cidade = (
    df_filtrado
    .groupby(["regional_nome", "cidade"], as_index=False)
    .agg(
        demanda=("demanda_selecionada", "sum"),
        tmd_total=("tmd", "sum"),
        tma_total=("tma", "sum"),
        tme_total=("tme", "sum")
    )
)

df_tmd_cidade["tmd_por_demanda"] = (
    df_tmd_cidade["tmd_total"] /
    df_tmd_cidade["demanda"].replace(0, pd.NA)
)

df_tmd_cidade["pct_tmd_tma"] = (
    df_tmd_cidade["tmd_total"] /
    df_tmd_cidade["tma_total"].replace(0, pd.NA)
)

df_mensal_plot["indicador"] = df_mensal_plot["indicador"].map({
    "vol_mensal": "Volumetria mensal",
    "demanda_mensal": "Demanda mensal"
})

df_mensal_plot["cor"] = df_mensal_plot.apply(
    lambda row:
        "Chuvoso"
        if row["indicador"] == "Volumetria mensal"
        and row["periodo_climatico"] == "Período Chuvoso"
        else "Seco"
        if row["indicador"] == "Volumetria mensal"
        and row["periodo_climatico"] == "Período Seco"
        else "Demanda",
    axis=1
)

graf_mensal = (
    alt.Chart(df_mensal_plot)
    .mark_bar()
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values()), title="Mês"),
        y=alt.Y("valor:Q", title="Quantidade"),
        color=alt.Color(
            "cor:N",
            title="Legenda",
            scale=alt.Scale(
                domain=["Demanda", "Chuvoso", "Seco"],
                range=["#6BAED6", "#1F77B4", "#D62728"]
            )
        ),
        xOffset="indicador:N",
        tooltip=[
            "mes_label",
            "periodo_climatico",
            "indicador",
            alt.Tooltip("valor:Q", format=",.0f")
        ]
    )
    .properties(height=420)
)

st.altair_chart(graf_mensal, use_container_width=True)



st.subheader("Financeiro acumulado esperado vs recebido")

df_fin_acum_plot = df_fin_mes.melt(
    id_vars=["mes", "mes_label"],
    value_vars=[
        "financeiro_esperado_acum",
        "financeiro_recebido_acum",
        "limite_80_fin",
        "limite_120_fin"
    ],
    var_name="indicador",
    value_name="valor"
)

df_fin_acum_plot["indicador"] = df_fin_acum_plot["indicador"].map({
    "financeiro_esperado_acum": "Financeiro esperado acumulado",
    "financeiro_recebido_acum": "Financeiro recebido acumulado",
    "limite_80_fin": "Limite 80%",
    "limite_120_fin": "Limite 120%"
})

linha_fin_principal = (
    alt.Chart(
        df_fin_acum_plot[
            df_fin_acum_plot["indicador"].isin([
                "Financeiro esperado acumulado",
                "Financeiro recebido acumulado"
            ])
        ]
    )
    .mark_line(point=True, strokeWidth=3)
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values()), title="Mês"),
        y=alt.Y("valor:Q", title="R$"),
        color=alt.Color("indicador:N", title="Indicador"),
        tooltip=[
            "mes_label",
            "indicador",
            alt.Tooltip("valor:Q", format=",.0f")
        ]
    )
)

linha_fin_limites = (
    alt.Chart(
        df_fin_acum_plot[
            df_fin_acum_plot["indicador"].isin([
                "Limite 80%",
                "Limite 120%"
            ])
        ]
    )
    .mark_line(point=False, strokeDash=[6, 4])
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values())),
        y="valor:Q",
        color="indicador:N"
    )
)

graf_fin_acum = (
    linha_fin_principal + linha_fin_limites
).properties(height=420)

st.altair_chart(graf_fin_acum, use_container_width=True)


st.subheader("Financeiro mensal esperado vs recebido")

df_fin_mensal_plot = df_fin_mes.melt(
    id_vars=["mes", "mes_label", "periodo_climatico"],
    value_vars=["financeiro_esperado", "financeiro_recebido"],
    var_name="indicador",
    value_name="valor"
)

df_fin_mensal_plot["indicador"] = df_fin_mensal_plot["indicador"].map({
    "financeiro_esperado": "Financeiro esperado",
    "financeiro_recebido": "Financeiro recebido"
})

graf_fin_mensal = (
    alt.Chart(df_fin_mensal_plot)
    .mark_bar()
    .encode(
        x=alt.X("mes_label:N", sort=list(MESES.values()), title="Mês"),
        y=alt.Y("valor:Q", title="R$"),
        color=alt.Color("indicador:N", title="Indicador"),
        xOffset="indicador:N",
        tooltip=[
            "mes_label",
            "periodo_climatico",
            "indicador",
            alt.Tooltip("valor:Q", format=",.0f")
        ]
    )
    .properties(height=420)
)

st.altair_chart(graf_fin_mensal, use_container_width=True)




st.subheader("Resumo por período")

df_periodo = (
    df_filtrado
    .groupby("periodo_climatico", as_index=False)
    .agg(
        volumetria=("vol_mensal", "sum"),
        demanda=("demanda_selecionada", "sum")
    )
)

df_periodo["aderencia"] = df_periodo["demanda"] / df_periodo["volumetria"].replace(0, pd.NA)

st.dataframe(
    df_periodo,
    use_container_width=True,
    hide_index=True
)

st.subheader("Diagnóstico por cidade")

situacoes_sel = st.multiselect(
    "Situação",
    [
        "🔴 Alta demanda",
        "🟢 Demanda adequada",
        "🟡 Baixa demanda",
        "⚪ Sem volumetria"
    ],
    default=[
        "🔴 Alta demanda",
        "🟢 Demanda adequada",
        "🟡 Baixa demanda"
    ]
)

df_cidade = (
    df_filtrado
    .groupby(["regional_nome", "cidade"], as_index=False)
    .agg(
        volumetria=("vol_mensal", "sum"),
        demanda=("demanda_selecionada", "sum")
    )
)



df_cidade = df_cidade[
    (df_cidade["volumetria"] > 0) |
    (df_cidade["demanda"] > 0)
]

df_cidade["limite_80"] = df_cidade["volumetria"] * 0.8
df_cidade["limite_120"] = df_cidade["volumetria"] * 1.2

df_cidade["aderencia"] = (
    df_cidade["demanda"] /
    df_cidade["volumetria"].replace(0, pd.NA)
)

df_cidade["aderencia_pct"] = df_cidade["aderencia"] * 100

df_cidade["gap"] = (
    df_cidade["demanda"] -
    df_cidade["volumetria"]
)

df_cidade["diagnostico"] = df_cidade.apply(
    lambda row:
        "Demanda insuficiente"
        if row["demanda"] < row["limite_80"]
        else "Dentro da faixa contratual"
        if row["demanda"] <= row["limite_120"]
        else "Demanda acima da volumetria",
    axis=1
)



def classificar_situacao(x):
    if pd.isna(x):
        return "⚪ Sem volumetria"

    if x > 1.2:
        return "🔴 Alta demanda"

    if x >= 0.8:
        return "🟢 Demanda adequada"

    return "🟡 Baixa demanda"


df_cidade["situacao"] = df_cidade["aderencia"].apply(classificar_situacao)

df_cidade = df_cidade[
    df_cidade["situacao"].isin(situacoes_sel)
]

df_cidade = df_cidade.sort_values(
    "aderencia",
    ascending=False
)

st.dataframe(
    df_cidade,
    use_container_width=True,
    hide_index=True,
    column_config={
        "regional_nome": "Regional",

        "cidade": "Cidade",

        "volumetria": st.column_config.NumberColumn(
            "Volumetria",
            format="%.0f"
        ),

        "demanda": st.column_config.NumberColumn(
            "Demanda",
            format="%.0f"
        ),

        "limite_80": st.column_config.NumberColumn(
            "Limite 80%",
            format="%.0f"
        ),

        "limite_120": st.column_config.NumberColumn(
            "Limite 120%",
            format="%.0f"
        ),

        "aderencia_pct": st.column_config.NumberColumn(
            "Aderência %",
            format="%.1f"
        ),

        "gap": st.column_config.NumberColumn(
            "Gap",
            format="%.0f"
        ),

        "situacao": "Situação",

        "diagnostico": "Diagnóstico"
    }
)





st.subheader("Análise de UPS por cidade")

with st.sidebar:
    st.divider()
    st.header("Parâmetros UPS")

    meta_ups = st.number_input(
        "Meta UPS/equipe/dia",
        min_value=1.0,
        value=42.0,
        step=1.0
    )

    periodos_ups_sel = st.multiselect(
        "Período UPS",
        ["Período Chuvoso", "Período Seco"],
        default=["Período Chuvoso", "Período Seco"]
    )

    faixa_aceitacao = st.slider(
        "Faixa de aceitação (%)",
        min_value=50,
        max_value=120,
        value=90
    )

limite_ups = meta_ups * (faixa_aceitacao / 100)

df_ups_base = df_filtrado[
    df_filtrado["periodo_climatico"].isin(periodos_ups_sel)
].copy()

df_ups_base["dias_uteis"] = df_ups_base["mes"].map(DIAS_UTEIS_MES)

qtd_meses_periodo = max(df_ups_base["mes"].nunique(), 1)

df_equipes_atual = (
    df_filtrado[df_filtrado["mes"] == 4]
    .groupby(["regional_nome", "cidade"], as_index=False)
    .agg(qtd_equipe_atual=("qtd_equipe", "mean"))
)

df_ups_cidade = (
    df_ups_base
    .groupby(["regional_nome", "cidade"], as_index=False)
    .agg(
        ups_total=("ups_selecionada", "sum"),
        dias_uteis_medio=("dias_uteis", "mean")
    )
)

df_ups_cidade = df_ups_cidade.merge(
    df_equipes_atual,
    on=["regional_nome", "cidade"],
    how="left"
)

df_ups_cidade["ups_medio_mes"] = (
    df_ups_cidade["ups_total"] / qtd_meses_periodo
)

df_ups_cidade["ups_medio_dia"] = (
    df_ups_cidade["ups_medio_mes"] /
    df_ups_cidade["dias_uteis_medio"].replace(0, pd.NA)
)

df_ups_cidade["equipes_sustentadas"] = (
    df_ups_cidade["ups_medio_dia"] / limite_ups
)

df_ups_cidade["ups_equipe_dia"] = (
    df_ups_cidade["ups_medio_dia"] /
    df_ups_cidade["qtd_equipe_atual"].replace(0, pd.NA)
)

df_ups_cidade["saldo_equipes"] = (
    df_ups_cidade["equipes_sustentadas"] -
    df_ups_cidade["qtd_equipe_atual"]
)

df_ups_cidade["pct_meta"] = (
    df_ups_cidade["ups_equipe_dia"] / meta_ups
)

df_ups_cidade["pct_meta"] = pd.to_numeric(
    df_ups_cidade["pct_meta"],
    errors="coerce"
).fillna(0)



def classificar_nota_ups(x):
    if pd.isna(x):
        return "Sem dados"
    if x >= 0.90:
        return "A"
    if x >= 0.80:
        return "B"
    if x >= 0.70:
        return "C"
    return "D"

def classificar_situacao_ups(x):
    if pd.isna(x):
        return "⚪ Sem dados"
    if x >= limite_ups:
        return "🟢 Saudável"
    return "🔴 Abaixo do aceitável"

df_ups_cidade["nota_ups"] = df_ups_cidade["pct_meta"].apply(classificar_nota_ups)
df_ups_cidade["pct_meta"] = (
    df_ups_cidade["pct_meta"] * 100
).round(2)
df_ups_cidade["situacao_ups"] = df_ups_cidade["ups_equipe_dia"].apply(classificar_situacao_ups)

df_ups_cidade = df_ups_cidade.sort_values("saldo_equipes", ascending=False)

nota_geral = classificar_nota_ups(
    df_ups_cidade["ups_equipe_dia"].mean() / meta_ups
)

col_ups1, col_ups2, col_ups3, col_ups4 = st.columns(4)

media_ups_equipe = df_ups_cidade["ups_equipe_dia"].mean()
col_ups1.metric(
    "UPS médio/equipe/dia",
    f"{media_ups_equipe:.1f}" if pd.notna(media_ups_equipe) else "—"
)
if df_equipes_atual.empty:
    st.caption("A referência de equipes em abril não está disponível para os filtros selecionados.")

col_ups2.metric(
    "Meta considerada",
    f"{meta_ups:.0f}"
)

col_ups3.metric(
    "Limite aceitável",
    f"{limite_ups:.1f}"
)

col_ups4.metric(
    "Rank geral",
    nota_geral
)

st.dataframe(
    df_ups_cidade,
    use_container_width=True,
    hide_index=True,
    column_config={
        "regional_nome": "Regional",
        "cidade": "Cidade",
        "qtd_equipe_atual": st.column_config.NumberColumn("Equipes atuais", format="%.1f"),
        "dias_uteis_medio": st.column_config.NumberColumn("Dias úteis médios", format="%.1f"),
        "ups_equipe_dia": st.column_config.NumberColumn("UPS/equipe/dia", format="%.1f"),
        "equipes_sustentadas": st.column_config.NumberColumn("Equipes sustentadas", format="%.1f"),
        "saldo_equipes": st.column_config.NumberColumn("Saldo equipes", format="%.1f"),
        "pct_meta": st.column_config.NumberColumn("% da meta", format="%.2f%%"),
        "nota_ups": "Nota UPS",
        "situacao_ups": "Situação UPS"
    },
    column_order=[
        "regional_nome",
        "cidade",
        "qtd_equipe_atual",
        "dias_uteis_medio",
        "ups_equipe_dia",
        "equipes_sustentadas",
        "saldo_equipes",
        "pct_meta",
        "nota_ups",
        "situacao_ups"
    ]
)

st.subheader("Saldo de equipes por regional")

df_ups_regional = (
    df_ups_cidade
    .groupby("regional_nome", as_index=False)
    .agg(
        equipes_atuais=("qtd_equipe_atual", "sum"),
        equipes_sustentadas=("equipes_sustentadas", "sum"),
        saldo_equipes=("saldo_equipes", "sum")
    )
)

df_ups_regional = df_ups_regional.sort_values("saldo_equipes", ascending=False)

st.dataframe(
    df_ups_regional,
    use_container_width=True,
    hide_index=True,
    column_config={
        "regional_nome": "Regional",
        "equipes_atuais": st.column_config.NumberColumn("Equipes atuais", format="%.1f"),
        "equipes_sustentadas": st.column_config.NumberColumn("Equipes sustentadas", format="%.1f"),
        "saldo_equipes": st.column_config.NumberColumn("Saldo de equipes", format="%.1f")
    }
)

if False: 

    st.subheader("tmd por cidade")

    df_tmd_cidade = (
        df_filtrado
        .groupby(["regional_nome", "cidade"], as_index=False)
        .agg(
            demanda=("demanda_selecionada", "sum"),
            tmd_total=("tmd", "sum"),
            tma_total=("tma", "sum"),
            tme_total=("tme", "sum")
        )
    )

    df_tmd_cidade["tmd_por_demanda"] = (
        df_tmd_cidade["tmd_total"] /
        df_tmd_cidade["demanda"].replace(0, pd.NA)
    )

    df_tmd_cidade["pct_tmd_tma"] = (
        df_tmd_cidade["tmd_total"] /
        df_tmd_cidade["tma_total"].replace(0, pd.NA)
    )

    df_tmd_cidade = df_tmd_cidade.sort_values(
        "pct_tmd_tma",
        ascending=False
    )

    st.dataframe(
        df_tmd_cidade,
        use_container_width=True,
        hide_index=True,
        column_config={
            "regional_nome": "Regional",
            "cidade": "Cidade",
            "demanda": st.column_config.NumberColumn("Demanda", format="%.0f"),
            "tmd_total": st.column_config.NumberColumn("TMD total", format="%.0f"),
            "tma_total": st.column_config.NumberColumn("TMA total", format="%.0f"),
            "tme_total": st.column_config.NumberColumn("TME total", format="%.0f"),
            "tmd_por_demanda": st.column_config.NumberColumn("TMD por demanda", format="%.1f"),
            "pct_tmd_tma": st.column_config.NumberColumn("% TMD/TMA", format="%.1%")
        }
    )

def normalizar_filtro(valores):
    return (
        pd.Series(valores, dtype="string")
        .str.normalize("NFKD")
        .str.replace(r"[\u0300-\u036f]", "", regex=True)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.upper()
    )


def filtrar_atribuicao(dados, df, regionais_sel, meses_sel, bases_sel, cidades_sel, processos_sel):
    dados = dados.copy()
    mapa = df[["regional_id", "base", "cidade"]].drop_duplicates().copy()
    for col in ["base", "cidade"]:
        dados[col + "_chave"] = normalizar_filtro(dados[col])
        mapa[col + "_chave"] = normalizar_filtro(mapa[col])

    bases_cidade = mapa[["cidade_chave", "base_chave"]].dropna().drop_duplicates()
    bases_unicas = bases_cidade[
        ~bases_cidade["cidade_chave"].duplicated(keep=False)
    ].set_index("cidade_chave")["base_chave"]
    dados["base_chave"] = (
        dados["cidade_chave"].map(bases_unicas).fillna(dados["base_chave"])
    )

    dados = dados[
        dados["mes"].isin(meses_sel)
        & dados["base_chave"].isin(normalizar_filtro(bases_sel))
        & dados["cidade_chave"].isin(normalizar_filtro(cidades_sel))
        & normalizar_filtro(dados["processo"]).isin(normalizar_filtro(processos_sel))
    ].copy()

    ambiguos = False
    if "regional_id" in dados.columns:
        dados = dados[dados["regional_id"].isin(regionais_sel)].copy()
    else:
        chaves = ["base_chave", "cidade_chave"]
        locais = mapa.loc[mapa["regional_id"].isin(regionais_sel), chaves].drop_duplicates()
        dados = dados.merge(locais, on=chaves, how="inner", validate="many_to_one")
        if set(regionais_sel) != set(df["regional_id"].dropna().unique()):
            conflitos = mapa.groupby(chaves)["regional_id"].nunique()
            ambiguos = not dados.merge(
                conflitos[conflitos > 1].reset_index()[chaves], on=chaves
            ).empty

    return dados, ambiguos


def exibir_atribuicao_execucao():
    st.divider()
    st.subheader("Análise de atribuição e execução")

    try:
        dados = carregar_histograma()
    except (FileNotFoundError, ValueError, OSError, ImportError) as erro:
        st.warning(f"Não foi possível carregar a análise de atribuição: {erro}")
        return

    total_linhas = len(dados)
    dados, ambiguos = filtrar_atribuicao(
        dados, df_geografia, regionais_sel, dados["mes"].dropna().unique(),
        bases_sel, cidades_sel, processos_sel
    )
    if ambiguos:
        st.warning("Há localidades associadas a mais de uma regional. Inclua regional_id na exportação para filtrar essas localidades com precisão.")

    if dados.empty:
        st.info(
            f"Nenhuma das {total_linhas:,} linhas de atribuição corresponde aos filtros atuais. "
            "Verifique se a planilha de volumetria corresponde às mesmas regionais da exportação de atribuição."
        )
        return

    anos_hist = sorted(dados["ano"].dropna().astype(int).unique(), reverse=True)
    if not anos_hist:
        st.info("Não há anos válidos na base de atribuição.")
        return

    col_ano, col_mes = st.columns(2)
    ano_hist_sel = col_ano.selectbox(
        "Ano da atribuição/execução", options=anos_hist, index=0, key="atr_exec_ano"
    )
    dados = dados[dados["ano"] == ano_hist_sel].copy()
    meses_hist = sorted(dados["mes"].dropna().astype(int).unique())
    meses_hist_sel = col_mes.multiselect(
        "Mês da atribuição/execução", options=meses_hist, default=meses_hist,
        format_func=lambda x: MESES.get(int(x), str(x)), key="atr_exec_meses"
    )
    dados = dados[dados["mes"].isin(meses_hist_sel)].copy()
    if dados.empty:
        st.info("Não há dados para o período selecionado.")
        return

    tipos_os = sorted(dados["tipo_os"].dropna().unique().tolist())
    ordem_atribuicao = [
        "MESMO DIA", "D-1", "D-2", "D-3 OU MAIS", "INCONSISTENTE", "SEM ATRIBUIÇÃO"
    ]
    tipos_atribuicao = [
        tipo for tipo in ordem_atribuicao if tipo in dados["tipo_atribuicao"].unique()
    ]

    col1, col2 = st.columns(2)
    tipos_os_sel = col1.multiselect(
        "Tipo OS", tipos_os, default=tipos_os, key="atr_exec_tipo_os"
    )
    tipos_atribuicao_sel = col2.multiselect(
        "Tipo de atribuição", tipos_atribuicao, default=tipos_atribuicao,
        key="atr_exec_tipo_atribuicao"
    )

    dados = dados[
        dados["tipo_os"].isin(tipos_os_sel)
        & dados["tipo_atribuicao"].isin(tipos_atribuicao_sel)
    ].copy()

    if dados.empty:
        st.info("Não há dados para a seleção.")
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
    k1.metric("Tempo médio de espera", f"{espera_media / 60:.2f} h" if total_validos else "—")
    k2.metric("Espera <1h", pct(abaixo_1h))
    k3.metric("Atribuídas em dias anteriores", pct(anteriores))
    k4.metric("Espera >8h", pct(acima_8h))
    st.caption(
        f"Indicadores de espera: {total_validos:,.0f} OS com intervalo válido; "
        f"{total_historico - total_validos:,.0f} sem atribuição ou inconsistentes."
        .replace(",", ".")
    )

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
            "Exibição da distribuição", ["Quantidade", "Percentual"],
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
        st.caption(
            "Totais dos meses e anos selecionados, por hora real de cada evento. "
            "Atribuições consideram as OS presentes na base de execução, não toda a demanda recebida."
        )

    st.subheader("Histograma de tempo entre atribuição e execução")
    if not total_validos:
        st.info("Não há tempos de espera válidos para a seleção.")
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
        x=alt.X("faixa_espera:N", sort=ordem_faixas, scale=alt.Scale(domain=ordem_faixas), title="Tempo de espera"),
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
            alt.Tooltip("faixa_espera:N", title="Tempo de espera"),
            alt.Tooltip("tipo_atribuicao:N", title="Tipo de atribuição"),
            alt.Tooltip("qtd:Q", title="Quantidade", format=",.0f"),
            alt.Tooltip("percentual:Q", title="% das OS válidas", format=".1%")
        ]
    )
    st.altair_chart(barras_hist.properties(height=420), use_container_width=True)


exibir_atribuicao_execucao()
