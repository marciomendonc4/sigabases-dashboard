from pathlib import Path
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import numpy as np
import pandas as pd

DIMENSIONS = ["TIPO_OS", "TIPO_EQUIPE", "GRUPO_OS", "REGIONAL", "CIDADE", "ATIVIDADE"]
REQUIRED = ["ANO", "MES", "REGIONAL", "TIPO_OS", "TIPO_EQUIPE", "GRUPO_OS", "QTD",
            "QTD_DURACAO", "QTD_DESLOCAMENTO", "TOTAL_DURACAO", "TOTAL_DESLOCAMENTO",
            "SOMA_QUADRADOS_DURACAO", "SOMA_QUADRADOS_DESLOCAMENTO"]
NUMERIC = [c for c in REQUIRED if c not in DIMENSIONS]


def prepare(raw):
    df = raw.copy()
    df.columns = df.columns.astype(str).str.strip().str.upper()
    df = df.drop(columns=[c for c in df.columns if "PRODU" in c or "FINANC" in c or "RECEITA" in c or "FATUR" in c], errors="ignore")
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
    region_names = {"18": "LESTE MA", "25": "NORTE MA", "31": "NOROESTE MA", "6": "SUL MA"}
    df["REGIONAL"] = df["REGIONAL"].replace(region_names)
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
    return {"Quantidade": frame["QTD"].sum(), "TME": tma, "Deslocamento médio": tmd,
            "Desvio TME": sd_a, "Desvio Deslocamento médio": sd_d, "N TME": n_a, "N Deslocamento médio": n_d}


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


def compare_years(frame, first, last):
    pair = frame[frame.ANO.isin([first,last])]
    months = common_months(pair) if set(pair.ANO.unique()) == {first,last} else []
    if not months:
        return None
    pair = pair[pair.MES.isin(months)]
    before = summarize(pair[pair.ANO == first])
    after = summarize(pair[pair.ANO == last])
    types = grouped(pair,["ANO","TIPO_OS"])
    old = types[types.ANO == first].set_index("TIPO_OS")
    new = types[types.ANO == last].set_index("TIPO_OS")
    common = old.index.intersection(new.index)
    changes = pd.DataFrame({
        f"TME {first}": old.loc[common,"TME"], f"TME {last}": new.loc[common,"TME"],
        f"N {first}": old.loc[common,"N TME"], f"N {last}": new.loc[common,"N TME"]
    }).dropna()
    changes = changes[(changes[f"N {first}"] > 0) & (changes[f"N {last}"] > 0)]
    changes["Variação absoluta"] = changes[f"TME {last}"] - changes[f"TME {first}"]
    changes["Variação (%)"] = changes["Variação absoluta"].div(changes[f"TME {first}"].replace(0,np.nan))*100
    fixed_before = fixed_after = float("nan")
    if not changes.empty:
        weights = changes[f"N {first}"] / changes[f"N {first}"].sum()
        fixed_before = (weights*changes[f"TME {first}"]).sum()
        fixed_after = (weights*changes[f"TME {last}"]).sum()
    return {"months":months,"before":before,"after":after,
            "types":changes.sort_values("Variação absoluta",ascending=False),
            "fixed_before":fixed_before,"fixed_after":fixed_after}


def type_year_table(frame, metric):
    summary = grouped(frame, ["TIPO_OS", "ANO"])
    values = summary.pivot(index="TIPO_OS", columns="ANO", values=metric)
    values = values.reindex(columns=[2024, 2025, 2026])
    result = values.rename(columns={y: str(y) for y in values.columns}).copy()
    for first, last in [(2024,2025),(2025,2026),(2024,2026)]:
        difference = values[last] - values[first]
        result[f"Δ {last}/{first}"] = difference
        result[f"Δ {last}/{first} (%)"] = difference.div(values[first].replace(0,np.nan))*100
    result.columns.name = None
    return result.reset_index()


def regional_bubbles(regional):
    data = regional.copy().sort_values(["REGIONAL", "ANO"])
    data["Ano"] = data["ANO"].astype(str)
    data["Rótulo"] = data["REGIONAL"] + " · " + data["Ano"]
    bubbles = px.scatter(data, x="TME", y="Deslocamento médio", size="Quantidade",
                         color="Ano", text="Rótulo", hover_name="REGIONAL",
                         hover_data=["Quantidade","ANO"], size_max=55,
                         labels={"Deslocamento médio":"TMD · deslocamento"},
                         color_discrete_map={"2024":"#73A9CF","2025":"#1674C5","2026":"#D28D8D"})
    bubbles.update_traces(textposition="top center", textfont_size=11, cliponaxis=False)
    traces = []
    # Lines follow chronological years, not the ordering of the coordinates.
    years = sorted(data.ANO.unique())
    for name, points in data.groupby("REGIONAL"):
        points = points.set_index("ANO").reindex(years)
        traces.append(go.Scatter(x=points["TME"], y=points["Deslocamento médio"],
                                 mode="lines", line=dict(width=2,color="rgba(150,150,150,0.65)"),
                                 connectgaps=False, showlegend=False,
                                 name=name, hoverinfo="skip"))
    fig = go.Figure(data=traces+list(bubbles.data), layout=bubbles.layout)
    fig.update_layout(margin=dict(t=70,r=130,b=70,l=70), height=650)
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def year_normal_curves(frame, metric, deviation, count_column):
    stats = grouped(frame, "ANO")
    valid = stats[stats[metric].notna() & stats[deviation].gt(0) & stats[count_column].gt(1)]
    fig = go.Figure()
    if valid.empty:
        return fig, stats
    upper = float((valid[metric] + 4*valid[deviation]).max())
    x = np.linspace(0, max(upper, 1), 1200)
    colors = {2024: "#73A9CF", 2025: "#1674C5", 2026: "#D28D8D"}
    for index, (_, row) in enumerate(valid.iterrows()):
        mean, std = float(row[metric]), float(row[deviation])
        density = np.exp(-0.5*((x-mean)/std)**2)/(std*np.sqrt(2*np.pi))
        year = int(row["ANO"])
        color = colors.get(year, px.colors.qualitative.Safe[index % len(px.colors.qualitative.Safe)])
        fig.add_trace(go.Scatter(
            x=x,y=density,mode="lines",name=str(year),
            line=dict(color=color,width=3),
            hovertemplate=(str(year)+"<br>Tempo: %{x:.2f}<br>Densidade teórica: %{y:.5f}"
                           +f"<br>Média: {mean:.2f}<br>Desvio: {std:.2f}<br>N: {int(row[count_column]):,}<extra></extra>")))
        fig.add_vline(x=mean,line_color=color,line_dash="dot",opacity=0.45)
    fig.update_layout(xaxis_title=metric,yaxis_title="Densidade normal teórica",
                      legend_title="Ano",height=480,hovermode="closest")
    return fig, stats


st.set_page_config(page_title="Tempos médios OFS",page_icon="⏱",layout="wide")
st.title("Tempos médios · OFS")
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
for title,col in [("Regional","REGIONAL"),("Tipo OS","TIPO_OS"),("Tipo de equipe","TIPO_EQUIPE"),("Grupo OS","GRUPO_OS"),("Ano","ANO")]:
    options=sorted(base[col].dropna().unique().tolist())
    chosen=st.sidebar.multiselect(title,options,default=options,key=col)
    filtered=filtered[filtered[col].isin(chosen)]
if filtered.empty:
    st.info("Nenhum registro para os filtros selecionados.")
    st.stop()

missing_times=((filtered.QTD_DURACAO.gt(0)&filtered.TOTAL_DURACAO.isna())|
               (filtered.QTD_DESLOCAMENTO.gt(0)&filtered.TOTAL_DESLOCAMENTO.isna())).sum()
if missing_times:
    st.warning(f"{missing_times} linhas com contagem positiva e tempo total ausente não entram na média correspondente.")
metrics=summarize(filtered)
def number(value,decimals=2):
    return "—" if pd.isna(value) else f"{value:,.{decimals}f}".replace(",","_").replace(".",",").replace("_",".")
cols=st.columns(3)
for cell,title,value,decimals in [(cols[0],"Quantidade de atividades",metrics["Quantidade"],0),
                                (cols[1],"TME (execução)",metrics["TME"],2),
                                (cols[2],"Deslocamento médio",metrics["Deslocamento médio"],2)]:
    cell.metric(title,number(value,decimals))

st.markdown("**O tempo de execução aumentou?**")
comparison_years=sorted(filtered.ANO.unique())
if len(comparison_years)<2:
    st.info("Selecione pelo menos dois anos para gerar o resumo comparativo.")
for first,last in zip(comparison_years,comparison_years[1:]):
    comparison=compare_years(filtered,first,last)
    if comparison is None:
        st.write(f"{first} → {last}: sem meses em comum para comparação.")
        continue
    before,after=comparison["before"],comparison["after"]
    old,new=before["TME"],after["TME"]
    if pd.isna(old) or pd.isna(new):
        st.write(f"{first} → {last}: duração insuficiente para comparação.")
        continue
    change=new-old
    relative=change/old*100 if old else float("nan")
    direction="aumentou" if change>0 else "diminuiu" if change<0 else "permaneceu igual"
    period=", ".join(f"{m:02d}" for m in comparison["months"])
    st.write(f"**{first} → {last}:** o TME {direction}, de **{number(old)}** para **{number(new)}** "
             f"(diferença: **{number(change)}**; **{number(relative)}%**). "
             f"Meses comparados: {period}. Observações válidas: {number(before['N TME'],0)} e {number(after['N TME'],0)}.")
    changes=comparison["types"]
    if not changes.empty:
        largest=changes[changes["Variação absoluta"]>0]
        if not largest.empty:
            name=largest.index[0];r=largest.iloc[0]
            st.write(f"A maior alta absoluta entre os tipos presentes nos dois anos foi **{name}**: "
                     f"**+{number(r['Variação absoluta'])}** (**{number(r['Variação (%)'])}%**). "
                     f"Esse tipo possui {number(r[f'N {first}'],0)} e {number(r[f'N {last}'],0)} observações válidas.")
        else:
            st.write("Nenhum tipo comparável apresentou aumento do TME.")
        fixed_old,fixed_new=comparison["fixed_before"],comparison["fixed_after"]
        cover_old=changes[f"N {first}"].sum()/before["N TME"]*100 if before["N TME"] else 0
        cover_new=changes[f"N {last}"].sum()/after["N TME"]*100 if after["N TME"] else 0
        st.write(f"Mantendo a distribuição de tipos OS de {first}, nos tipos comparáveis, "
                 f"o TME passa de **{number(fixed_old)}** para **{number(fixed_new)}** "
                 f"(**{number((fixed_new/fixed_old-1)*100 if fixed_old else float('nan'))}%**). "
                 f"Os tipos comparáveis cobrem {number(cover_old)}% e {number(cover_new)}% das observações. "
                 "Isso ajuda a separar a mudança de duração dentro dos tipos da mudança na mistura de serviços.")
        table=changes.reset_index()
        st.dataframe(table.round(2),hide_index=True,use_container_width=True)
        biggest=table.reindex(table["Variação absoluta"].abs().sort_values(ascending=False).index).head(12)
        fig=px.bar(biggest.sort_values("Variação absoluta"),x="Variação absoluta",y="TIPO_OS",
                   orientation="h",color="Variação absoluta",color_continuous_scale="RdBu_r",
                   color_continuous_midpoint=0,title=f"Mudança do TME por tipo OS · {first} → {last}",
                   hover_data=[f"TME {first}",f"TME {last}",f"N {first}",f"N {last}","Variação (%)"])
        st.plotly_chart(fig,use_container_width=True)
st.write("As diferenças são descritivas, na unidade de tempo da base. Não constituem teste de significância estatística "
         "nem demonstram que as etapas de segurança causaram a mudança. Equipes, cidades, complexidade dos serviços "
         "e o instante registrado como início também podem mudar entre anos. Um aumento a partir de 2025 é compatível "
         "com a hipótese das novas etapas apenas se essas etapas estiverem incluídas no intervalo de duração registrado.")

months=common_months(filtered)
years=sorted(filtered.ANO.unique())
if months:
    comparable=filtered[filtered.MES.isin(months)]
    annual=grouped(comparable,"ANO")
    for metric in ["TME","Deslocamento médio"]:
        lookup=annual.set_index("ANO")[metric]
        annual[f"Δ {metric} vs ano anterior (%)"]=[
            ((lookup[y]/lookup[y-1]-1)*100 if y-1 in lookup.index and pd.notna(lookup[y-1])
             and lookup[y-1]!=0 else float("nan")) for y in annual.ANO]
    chart=annual.melt(id_vars="ANO",value_vars=["TME","Deslocamento médio"],var_name="Indicador",value_name="Tempo")
    chart["Ano"]=chart.ANO.astype(str)
    fig=px.bar(chart,x="Ano",y="Tempo",color="Indicador",barmode="group",text_auto=".2f",
               color_discrete_map={"TME":"#185FA5","Deslocamento médio":"#D97706"})
    st.plotly_chart(fig,use_container_width=True)
    st.dataframe(annual.round(2),hide_index=True,use_container_width=True)
else:
    st.info("Não há meses em comum entre os anos selecionados.")

monthly=grouped(filtered,["ANO","MES"])
monthly["Ano"]=monthly.ANO.astype(str)
left,right=st.columns(2)
for cell,metric in [(left,"TME"),(right,"Deslocamento médio")]:
    fig=px.line(monthly,x="MES",y=metric,color="Ano",markers=True,title=metric)
    fig.update_xaxes(tickmode="array",tickvals=list(range(1,13)),
                     ticktext=["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"])
    with cell:st.plotly_chart(fig,use_container_width=True)

regional=grouped(filtered,["ANO","REGIONAL"])
st.dataframe(regional.round(2),hide_index=True,use_container_width=True)
fig=px.scatter(regional,x="TME",y="Deslocamento médio",size="Quantidade",color=regional.ANO.astype(str),
               hover_name="REGIONAL",hover_data=["Quantidade","ANO"],size_max=55,
               labels={"color":"Ano"})
st.plotly_chart(fig,use_container_width=True)
if months:
    st.markdown("**Regionais: execução × deslocamento, nos mesmos meses**")
    st.write("Meses usados: " + ", ".join(f"{m:02d}" for m in months) +
             ". As linhas ligam os anos de cada regional; as cores indicam o ano e as bolhas representam a quantidade.")
    regional=grouped(comparable,["ANO","REGIONAL"])
    st.dataframe(regional.round(2),hide_index=True,use_container_width=True)
    st.plotly_chart(regional_bubbles(regional),use_container_width=True)

    for indicator, metric in [("TME · execução", "TME"),("TMD · deslocamento", "Deslocamento médio")]:
        st.markdown(f"**{indicator} por tipo OS · 2024, 2025 e 2026**")
        comparison_table=type_year_table(comparable,metric)
        st.dataframe(comparison_table.round(2),hide_index=True,use_container_width=True)
        st.download_button(
            f"Baixar tabela {indicator.split(' · ')[0]} (CSV)",
            comparison_table.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"comparacao_{indicator.split(' · ')[0].lower()}_por_tipo_os.csv",mime="text/csv")
    st.write("Δ mostra a diferença absoluta na unidade da base. Δ (%) mostra a variação percentual. "
             "Valores positivos indicam aumento; campos vazios indicam ano sem dados ou base zero para o percentual. "
             "As tabelas respeitam os filtros e usam os mesmos meses do gráfico.")
else:
    st.info("O gráfico regional e as tabelas comparativas exigem meses comuns entre os anos selecionados.")

if months:
    st.markdown("**Curvas sobrepostas por ano**")
    st.write("Uma curva por ano selecionado, reunindo as regionais filtradas nos mesmos meses. "
             "São aproximações normais calculadas pelas médias e desvios amostrais agregados, não distribuições observadas. "
             "As áreas representam proporções teóricas, não o volume de atividades. As linhas pontilhadas marcam as médias.")
    for metric, deviation, count_column, title in [
        ("TME", "Desvio TME", "N TME", "TME · execução"),
        ("Deslocamento médio", "Desvio Deslocamento médio", "N Deslocamento médio", "TMD · deslocamento")
    ]:
        st.markdown(f"**{title}**")
        curve, stats = year_normal_curves(comparable,metric,deviation,count_column)
        if curve.data:
            st.plotly_chart(curve,use_container_width=True)
        else:
            st.info("Não há desvios válidos e positivos para desenhar as curvas.")
        st.dataframe(stats[["ANO",metric,deviation,count_column]].round(2),
                     hide_index=True,use_container_width=True)
    st.write("Mais à direita = maior tempo médio; mais larga = maior dispersão. "
             "Sobreposição não prova igualdade entre anos. Durações podem ser assimétricas, por isso a normal "
             "pode representar mal a distribuição real. A parte negativa da aproximação não é exibida; "
             "a curva não é renormalizada. Anos com desvio zero, ausente ou N menor que 2 ficam apenas na tabela.")

full=grouped(filtered,"ANO")
coverage=filtered.groupby("ANO").MES.agg(lambda x:", ".join(f"{v:02d}" for v in sorted(x.unique()))).rename("Meses disponíveis")
full=full.merge(coverage,on="ANO")
st.dataframe(full.round(2),hide_index=True,use_container_width=True)

detail = filtered.sort_values(["ANO","MES","REGIONAL"],ascending=[False,False,True]).rename(
    columns={"TMA": "TME", "TMD": "Deslocamento médio",
             "DESVIO_DURACAO": "Desvio TME", "DESVIO_DESLOCAMENTO": "Desvio deslocamento"})
st.dataframe(detail,hide_index=True,use_container_width=True)
st.download_button(
    "Baixar comparação anual (CSV)",
    data=full.to_csv(index=False).encode("utf-8-sig"),
    file_name="tempos_medios_anuais.csv",
    mime="text/csv",
)