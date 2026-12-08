
    qtd_2026 = (
        total_2026["MEDIA_QTD_DIARIA"].iloc[0]
        if not total_2026.empty
        else 0
    )

    valor_2026 = (
        total_2026["MEDIA_PRODUCAO_DIARIA"].iloc[0]
        if not total_2026.empty
        else 0
    )

    ticket_2025 = (
        total_2025["PRODUCAO"].iloc[0]
        / total_2025["EXECUCAO"].iloc[0]
        if (
            not total_2025.empty
            and total_2025["EXECUCAO"].iloc[0] != 0
        )
        else 0
    )

    ticket_2026 = (
        total_2026["PRODUCAO"].iloc[0]
        / total_2026["EXECUCAO"].iloc[0]
        if (
            not total_2026.empty
            and total_2026["EXECUCAO"].iloc[0] != 0
        )
        else 0
    )

    linha_total = pd.DataFrame(
        {
            "TIPO_OS": ["TOTAL"],
            "QTDE_MEDIA_2025": [qtd_2025],
            "VALOR_MEDIO_2025": [valor_2025],
            "TICKET_MEDIO_2025": [ticket_2025],
            "QTDE_MEDIA_2026": [qtd_2026],
            "VALOR_MEDIO_2026": [valor_2026],
            "TICKET_MEDIO_2026": [ticket_2026],
            "VAR_QTDE": [
                calcular_variacao(
                    qtd_2025,
                    qtd_2026,
                )
            ],
            "VAR_VALOR": [
                calcular_variacao(
                    valor_2025,
                    valor_2026,
                )
            ],
            "VAR_TICKET": [
                calcular_variacao(
                    ticket_2025,
                    ticket_2026,
                )
            ],
        }
    )

    tabela = tabela[
        [
            "TIPO_OS",
            "QTDE_MEDIA_2025",
            "VALOR_MEDIO_2025",
            "TICKET_MEDIO_2025",
            "QTDE_MEDIA_2026",
            "VALOR_MEDIO_2026",
            "TICKET_MEDIO_2026",
            "VAR_QTDE",
            "VAR_VALOR",
            "VAR_TICKET",
        ]
    ]

    tabela = tabela.sort_values(
        "TIPO_OS"
    )

    tabela = pd.concat(
        [tabela, linha_total],
        ignore_index=True,
    )

    return tabela


df_original = carregar_dados()

st.sidebar.header("Filtros")

df_filtrado = df_original.copy()

df_filtrado = aplicar_filtro(
    df_filtrado,
    "REGIONAL",
    "Regional",
)

meses = {
    1: "Jan",
    2: "Fev",
    3: "Mar",
    4: "Abr",
    5: "Mai",
    6: "Jun",
    7: "Jul",
    8: "Ago",
    9: "Set",
    10: "Out",
    11: "Nov",
    12: "Dez",
}

meses_disponiveis = sorted(
    df_filtrado["MES"]
    .dropna()
    .astype(int)
    .unique()
    .tolist()
)

meses_selecionados = st.sidebar.multiselect(
    "Mês",
    options=meses_disponiveis,
    format_func=lambda mes: meses[mes],
    placeholder="Todos",
)

if meses_selecionados:
    df_filtrado = df_filtrado[
        df_filtrado["MES"].isin(meses_selecionados)
    ]

df_filtrado = aplicar_filtro(
    df_filtrado,
    "BASE",
    "Base",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "SIGLA",
    "Sigla",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "TIPO_EQUIPE",
    "Tipo de equipe",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "SEGMENTO",
    "Segmento",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "EQUIPE",
    "Equipe",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "GRUPO_OS",
    "Grupo OS",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "TIPO_OS",
    "Tipo OS",
)

df_filtrado = aplicar_filtro(
    df_filtrado,
    "PROD_IMPROD",
    "Produtivo / Improdutivo",
)

if df_filtrado.empty:
    st.warning(
        "Nenhum registro encontrado para os filtros selecionados."
    )
    st.stop()

resumo_mensal = calcular_resumo_mensal(