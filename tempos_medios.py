from pathlib import Path
import os
import pandas as pd
import plotly.express as px
import streamlit as st
import numpy as np
import pandas as pd

DIMENSIONS = ["TIPO_OS", "GRUPO_OS", "REGIONAL", "CIDADE", "ATIVIDADE"]
REQUIRED = ["ANO", "MES", "REGIONAL", "TIPO_OS", "GRUPO_OS", "QTD",
            "QTD_DURACAO", "QTD_DESLOCAMENTO", "TOTAL_DURACAO", "TOTAL_DESLOCAMENTO",
            "SOMA_QUADRADOS_DURACAO", "SOMA_QUADRADOS_DESLOCAMENTO", "PRODUCAO"]
NUMERIC = [c for c in REQUIRED if c not in DIMENSIONS]


def prepare(raw):
    df = raw.copy()
    df.columns = df.columns.astype(str).str.strip().str.upper()
    missing = sorted(set(REQUIRED) - set(df.columns))
    if missing:
        raise ValueError("Colunas ausentes: " + ", ".join(missing))
    if df.columns.duplicated().any():
        raise ValueError("Colunas duplicadas na planilha")
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if (df["ANO"].isna() | df["MES"].isna() | ~df["MES"].between(1,12)
        | (df["ANO"] % 1 != 0) | (df["MES"] % 1 != 0)).any():
        raise ValueError("Ano ou mês inválido na base")
    df[["ANO", "MES"]] = df[["ANO", "MES"]].astype(int)
    for col in DIMENSIONS:
        if col in df:
            df[col] = (df[col].astype("string").str.strip().str.replace(r"^([0-9]+)\.0$",r"\1",regex=True)
                       .replace("",pd.NA).fillna("Não informado"))
    for col in ["QTD","QTD_DURACAO","QTD_DESLOCAMENTO"]:
        if df[col].isna().any() or (df[col]<0).any():
            raise ValueError(f"Contagem ausente ou negativa: {col}")
    return df


def time_stats(frame, count_col, total_col, squares_col):
    valid = frame[count_col].gt(0) & frame[total_col].notna()
    part = frame.loc[valid]
    count = part[count_col].sum()
    if count <= 0:
        return float("nan"), float("nan"), 0
    total = part[total_col].sum()
    mean = total / count
    std = float("nan")
    if count > 1 and part[squares_col].notna().all():
        numerator = part[squares_col].sum() - total * total / count
        tolerance = 1e-9 * max(abs(part[squares_col].sum()), 1)
        if numerator >= -tolerance:
            std = np.sqrt(max(numerator, 0) / (count - 1))
    return mean, std, count


def summarize(frame):
    tma, sd_a, n_a = time_stats(frame,"QTD_DURACAO","TOTAL_DURACAO","SOMA_QUADRADOS_DURACAO")
    tmd, sd_d, n_d = time_stats(frame,"QTD_DESLOCAMENTO","TOTAL_DESLOCAMENTO","SOMA_QUADRADOS_DESLOCAMENTO")
    return {"Quantidade": frame["QTD"].sum(), "TMA": tma, "TMD": tmd,
            "Desvio TMA": sd_a, "Desvio TMD": sd_d, "N TMA": n_a, "N TMD": n_d,
            "Produção": frame["PRODUCAO"].sum(min_count=1)}


def grouped(frame, columns):
    columns = [columns] if isinstance(columns,str) else columns
    rows=[]
    grouper = columns[0] if len(columns)==1 else columns
    for key, part in frame.groupby(grouper,dropna=False,sort=True):
        key = (key,) if len(columns)==1 else key
        rows.append(dict(zip(columns,key),**summarize(part)))
    return pd.DataFrame(rows,columns=columns+list(summarize(frame).keys()))


def common_months(frame):
    sets = [set(part["MES"].unique()) for _,part in frame.groupby("ANO")]
    return sorted(set.intersection(*sets)) if sets else []


st.set_page_config(page_title="Tempos médios OFS",page_icon="⏱",layout="wide")
st.title("Tempos médios · OFS")
st.caption("Execução e deslocamento • Excel local • sem conexão com banco de dados")
DEFAULT = Path(__file__).resolve().parent / "TEMPOS_MEDIOS.xlsx"
SOURCE = Path(os.environ.get("TEMPOS_MEDIOS_FILE", str(DEFAULT)))
if not SOURCE.is_file():
    st.error("TEMPOS_MEDIOS.xlsx não encontrado. Coloque o Excel na mesma pasta de app.py no repositório.")
    st.stop()

@st.cache_data(show_spinner="Lendo TEMPOS_MEDIOS.xlsx…")
def load(path,modified):
    return prepare(pd.read_excel(path,sheet_name=0,engine="openpyxl"))

try:
    base=load(str(SOURCE),SOURCE.stat().st_mtime_ns)
except Exception as exc:
    st.error(f"Erro ao ler o Excel: {exc}")
    st.stop()

st.sidebar.header("Filtros")
filtered=base.copy()
for title,col in [("Tipo OS","TIPO_OS"),("Grupo OS","GRUPO_OS"),("Regional","REGIONAL"),("Ano","ANO")]:
    options=sorted(base[col].dropna().unique().tolist())
    chosen=st.sidebar.multiselect(title,options,default=options,key=col)
    filtered=filtered[filtered[col].isin(chosen)]
if filtered.empty:
    st.info("Nenhum registro para os filtros selecionados.")
    st.stop()

st.caption(f"Fonte: {SOURCE.name} • primeira aba • {len(filtered):,} linhas agregadas selecionadas")
st.caption("TMA e TMD usam a unidade de tempo da exportação. "
           "As médias são recalculadas pelos totais e contagens, nunca pela média simples das linhas.")
missing_times=((filtered.QTD_DURACAO.gt(0)&filtered.TOTAL_DURACAO.isna())|
               (filtered.QTD_DESLOCAMENTO.gt(0)&filtered.TOTAL_DESLOCAMENTO.isna())).sum()
if missing_times:
    st.warning(f"{missing_times} linhas com contagem positiva e tempo total ausente não entram na média correspondente.")
metrics=summarize(filtered)
def number(value,decimals=2):
    return "—" if pd.isna(value) else f"{value:,.{decimals}f}".replace(",","_").replace(".",",").replace("_",".")
cols=st.columns(4)
for cell,title,value,decimals in [(cols[0],"Quantidade de atividades",metrics["Quantidade"],0),
                                (cols[1],"TMA ponderado",metrics["TMA"],2),
                                (cols[2],"TMD ponderado",metrics["TMD"],2),
                                (cols[3],"Produção total",metrics["Produção"],2)]:
    cell.metric(title,number(value,decimals))
st.caption("Quantidade = soma de QTD da exportação; não é uma contagem independente de OS/AID distintos.")

months=common_months(filtered)
years=sorted(filtered.ANO.unique())
st.subheader("Comparação anual · mesmos meses")
if months:
    comparable=filtered[filtered.MES.isin(months)]
    annual=grouped(comparable,"ANO")
    st.caption("Meses presentes em todos os anos selecionados: "+", ".join(f"{m:02d}" for m in months)+
               ". Meses em comum não garantem a mesma cobertura de cidades ou atividades.")
    for metric in ["TMA","TMD"]:
        lookup=annual.set_index("ANO")[metric]
        annual[f"Δ {metric} vs ano anterior (%)"]=[
            ((lookup[y]/lookup[y-1]-1)*100 if y-1 in lookup.index and pd.notna(lookup[y-1])
             and lookup[y-1]!=0 else float("nan")) for y in annual.ANO]
    chart=annual.melt(id_vars="ANO",value_vars=["TMA","TMD"],var_name="Indicador",value_name="Tempo")
    chart["Ano"]=chart.ANO.astype(str)
    fig=px.bar(chart,x="Ano",y="Tempo",color="Indicador",barmode="group",text_auto=".2f",
               color_discrete_map={"TMA":"#185FA5","TMD":"#D97706"})
    st.plotly_chart(fig,use_container_width=True)
    st.dataframe(annual.round(2),hide_index=True,use_container_width=True)
else:
    st.info("Não há meses em comum entre os anos selecionados.")

st.subheader("Evolução mensal")
monthly=grouped(filtered,["ANO","MES"])
monthly["Ano"]=monthly.ANO.astype(str)
left,right=st.columns(2)
for cell,metric in [(left,"TMA"),(right,"TMD")]:
    fig=px.line(monthly,x="MES",y=metric,color="Ano",markers=True,title=metric)
    fig.update_xaxes(tickmode="array",tickvals=list(range(1,13)),
                     ticktext=["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"])
    with cell:st.plotly_chart(fig,use_container_width=True)

st.subheader("Resumo por regional e ano")
regional=grouped(filtered,["ANO","REGIONAL"])
st.dataframe(regional.round(2),hide_index=True,use_container_width=True)
fig=px.scatter(regional,x="TMA",y="TMD",size="Quantidade",color=regional.ANO.astype(str),
               hover_name="REGIONAL",hover_data=["Quantidade","ANO"],size_max=55,
               labels={"color":"Ano"},title="Execução × deslocamento · tamanho representa a quantidade")
st.plotly_chart(fig,use_container_width=True)

st.subheader("Totais anuais · toda a cobertura disponível")
full=grouped(filtered,"ANO")
coverage=filtered.groupby("ANO").MES.agg(lambda x:", ".join(f"{v:02d}" for v in sorted(x.unique()))).rename("Meses disponíveis")
full=full.merge(coverage,on="ANO")
st.caption("Este quadro inclui todos os meses disponíveis. Para comparar tempos entre anos, use o quadro de mesmos meses acima.")
st.dataframe(full.round(2),hide_index=True,use_container_width=True)

st.subheader("Dados da exportação")
st.caption("TMA, TMD e desvios nesta tabela são os valores originais por linha. Os quadros acima usam os totais recalculados.")
st.dataframe(filtered.sort_values(["ANO","MES","REGIONAL"],ascending=[False,False,True]),hide_index=True,use_container_width=True)
st.download_button("Baixar dados filtrados (CSV)",filtered.to_csv(index=False).encode("utf-8-sig"),
                   file_name="tempos_medios_filtrados.csv",mime="text/csv")
st.download_button("Baixar comparação anual (CSV)",full.to_csv(index=False).encode("utf-8-sig"),
                   file_name="tempos_medios_anuais.csv",mime="text/csv"