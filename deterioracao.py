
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


def aplicar_filtro(df, coluna, titulo):
    opcoes = sorted(
        df[coluna]
        .dropna()
        .unique()
        .tolist()
    )

    selecionados = st.sidebar.multiselect(
        titulo,
        options=opcoes,
        placeholder="Todos",
    )

    if selecionados:
        return df[df[coluna].isin(selecionados)]

    return df


def formatar_numero(valor, casas=0):
    formato = f"{{:,.{casas}f}}"

    return (
        formato.format(valor)
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def formatar_variacao(valor):
    if valor is None or pd.isna(valor):
        return None

    return f"{valor:+.1f}%".replace(".", ",")


def calcular_variacao(valor_2025, valor_2026):
    if valor_2025 == 0:
        return None

    return (
        (valor_2026 / valor_2025) - 1
    ) * 100


def obter_valor_ano(df, ano, coluna):
    resultado = df.loc[
        df["ANO"] == ano,
        coluna,
    ]

    if resultado.empty:
        return 0

    return resultado.iloc[0]


def calcular_resumo_mensal(df):
    execucao = (
        df.groupby(
            ["ANO", "MES"],
            as_index=False,
        )
        .agg(
            EXECUCAO=("QTD", "sum"),
            PRODUCAO=("PRODUCAO", "sum"),
            EQUIPES_ATIVAS=("EQUIPE", "nunique"),
        )
    )

    dias = (
        df[
            [
                "ANO",
                "MES",
                "EQUIPE",
                "QTD_DIAS",
            ]
        ]
        .drop_duplicates(
            subset=[
                "ANO",
                "MES",
                "EQUIPE",
            ]
        )
        .groupby(
            ["ANO", "MES"],
            as_index=False,
        )
        .agg(
            TOTAL_DIAS=("QTD_DIAS", "sum")
        )
    )

    resumo = execucao.merge(
        dias,
        on=["ANO", "MES"],
        how="left",
    )

    resumo["MEDIA_QTD_DIARIA"] = (
        resumo["EXECUCAO"]
        .div(
            resumo["TOTAL_DIAS"].replace(0, pd.NA)
        )
    )

    resumo["MEDIA_PRODUCAO_DIARIA"] = (
        resumo["PRODUCAO"]
        .div(
            resumo["TOTAL_DIAS"].replace(0, pd.NA)
        )
    )

    resumo = resumo.sort_values(
        ["ANO", "MES"]
    )

    resumo["EXECUCAO_ACUMULADA"] = (
        resumo
        .groupby("ANO")["EXECUCAO"]
        .cumsum()
    )
