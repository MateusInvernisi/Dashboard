import math, pandas as pd, streamlit as st, altair as alt
from plotly.subplots import make_subplots
import plotly.graph_objects as go
from util.antibioticos import calcular_concomitancias, calcular_concomitancias_por_dia
from util.paleta import palette_for
from util.formatacao import formatar_data_iso_br
from util.estilos import card

def _build_fallback_kpi(ab_raw: dict) -> dict:
    # linhas_do_tempo: [{antibiotico, periodos:[{inicio,fim}]}]
    linhas = ab_raw.get("linhas_do_tempo") or []
    def _to_date(x):
        ts = pd.to_datetime(x, utc=True, errors="coerce")
        return None if pd.isna(ts) else ts.date()

    days_map, days_by_ab = {}, {}
    first_ts, last_ts = None, None

    for item in linhas:
        ab = (item.get("antibiotico") or "").lower().strip()
        for per in (item.get("periodos") or []):
            ini = _to_date(per.get("inicio"))
            fim = _to_date(per.get("fim")) or pd.Timestamp.utcnow().date()
            if not ini: continue
            first_ts = ini if (first_ts is None or ini < first_ts) else first_ts
            last_ts  = fim if (last_ts  is None or fim > last_ts)  else last_ts
            cur = ini
            while cur <= fim:
                days_map.setdefault(cur, set()).add(ab)
                days_by_ab.setdefault(ab, set()).add(cur)
                cur = cur + pd.Timedelta(days=1)

    dot_total = sum(len(s) for s in days_by_ab.values())
    lot_dias  = len(days_map)
    dias_combo = sum(1 for s in days_map.values() if len(s) >= 2)
    max_concom = max([len(s) for s in days_map.values()] or [0])

    conco = calcular_concomitancias(linhas)
    top_combos = conco.get("top_combinacoes", [])

    start30 = (pd.Timestamp.utcnow().normalize() - pd.Timedelta(days=29)).date()
    cal_30d = []
    for i in range(30):
        d = start30 + pd.Timedelta(days=i)
        atbs = sorted(list(days_map.get(pd.Timestamp(d).date(), set())))
        cal_30d.append({"data": pd.Timestamp(d).date().isoformat(), "antibioticos": atbs, "qtd": len(atbs)})

    por_ab = [{"antibiotico": ab, "dot_dias": len(dias)} for ab, dias in sorted(days_by_ab.items(), key=lambda x:-len(x[1]))]

    resumo = {
        "dot_total_dias": dot_total,
        "lot_dias": lot_dias,
        "dias_com_2oumais": dias_combo,
        "max_concomitantes": max_concom,
        "first_ab_ts": first_ts.isoformat() if first_ts else None,
        "last_ab_ts": last_ts.isoformat() if last_ts else None,
        "tempo_ate_primeiro_ab_h": None,
        "dias_desde_ultimo_ab": None,
    }
    return {
        "resumo": resumo,
        "por_antibiotico_dot": por_ab,
        "por_classe": [],
        "concomitancia": {"dias_combo": dias_combo, "max_concomitantes": max_concom, "top_combinacoes": top_combos},
        "calendario_30d": cal_30d,
    }

def render_antibioticos(dados: dict):
    ab_raw = (dados.get("antibioticos") or {})
    ab_kpi = (dados.get("antibioticos_kpi") or {})
    if not ab_kpi or not ab_kpi.get("resumo"):
        ab_kpi = _build_fallback_kpi(ab_raw)

    res = ab_kpi.get("resumo") or {}
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Dias de terapia (DOT)", f"{res.get('dot_total_dias', 0)}")
    c2.metric("Dias com antibiótico", f"{res.get('lot_dias', 0)}")
    c3.metric("Dias com ≥2 ATBs", f"{res.get('dias_com_2oumais', 0)}")
    c4.metric("Máx. concomitantes", f"{res.get('max_concomitantes', 0)}")

    col1, col2, = st.columns([3,2])

    with col1:
        por_ab = ab_kpi.get("por_antibiotico_dot") or []
        if por_ab:
            with card():
                st.markdown("#### Dias de uso por antibiótico")
                df = pd.DataFrame(por_ab)
                df["dot_dias"] = pd.to_numeric(df["dot_dias"], errors="coerce").fillna(0).astype(int)
                df["antibiotico_norm"] = df["antibiotico"].astype(str).str.lower().str.strip()
                dom, rng = palette_for(df["antibiotico_norm"].unique().tolist())

                chart = (
                    alt.Chart(df)
                    .mark_bar()
                    .encode(
                        x=alt.X("dot_dias:Q", title="DOT (dias)", axis=alt.Axis(format="d")),
                        y=alt.Y("antibiotico:N", sort="-x", title="Antibiótico"),
                        color=alt.Color("antibiotico_norm:N", legend=None, scale=alt.Scale(domain=dom, range=rng)),
                        tooltip=[alt.Tooltip("antibiotico:N"), alt.Tooltip("dot_dias:Q", title="Dias de Terapia")]
                    )
                )
                st.altair_chart(chart, use_container_width=True)

        # Timeline por antibiótico
        linhas = ab_raw.get("linhas_do_tempo") or []
        if linhas:
            with card():
                st.markdown("#### Linha do tempo por antibiótico")
                rows = []
                now_utc = pd.Timestamp.now(tz="UTC")
                for item in linhas:
                    ab = (item.get("antibiotico") or "").strip()
                    for per in (item.get("periodos") or []):
                        ini = pd.to_datetime(per.get("inicio"), utc=True, errors="coerce")
                        fim = pd.to_datetime(per.get("fim"),    utc=True, errors="coerce")
                        if pd.isna(ini): continue
                        rows.append({"antibiotico": ab, "inicio": ini, "fim": fim if pd.notna(fim) else now_utc})
                if rows:
                    df = pd.DataFrame(rows)
                    df["antibiotico_norm"] = df["antibiotico"].astype(str).str.lower().str.strip()

                    # Datas formatadas e duração em dias (inteiros, truncados)
                    df["inicio_fmt"] = df["inicio"].dt.strftime("%d/%m/%Y")
                    df["fim_fmt"]    = df["fim"].dt.strftime("%d/%m/%Y")
                    df["dias"]       = (df["fim"] - df["inicio"]).dt.days   # se preferir arredondar p/ cima: .dt.ceil("D").dt.days

                    dom, rng = palette_for(df["antibiotico_norm"].unique().tolist())

                    chart = (
                        alt.Chart(df)
                        .mark_bar()
                        .encode(
                            y=alt.Y("antibiotico:N", title="Antibiótico", sort=dom),
                            x=alt.X("inicio:T", title="Início", scale=alt.Scale(type="utc"), axis=alt.Axis(format="%d/%m")),
                            x2=alt.X2("fim:T"),
                            color=alt.Color("antibiotico_norm:N", legend=None, scale=alt.Scale(domain=dom, range=rng)),
                            tooltip=[
                                alt.Tooltip("antibiotico:N", title="Antibiótico"),
                                alt.Tooltip("inicio_fmt:N",  title="Início"),
                                alt.Tooltip("fim_fmt:N",     title="Fim"),
                            ]
                        )
                        .properties(height=160)
                    )
                    st.altair_chart(chart, use_container_width=True)



    with col2:
        # Donuts de combinações por DIA (top N) — 2 colunas (grid 2 x rows)
        import math

        linhas = (ab_raw.get("linhas_do_tempo") or [])
        combos = calcular_concomitancias_por_dia(linhas)["top_combinacoes"]
        if combos:
            with card():
                st.markdown("#### Combinações de antibióticos (por dia com uso concomitante)")
                dfc = pd.DataFrame(combos)
                dfc["comb_label"] = dfc["combo"].apply(lambda xs: " + ".join(sorted(xs, key=str.lower)))
                dfc = (
                    dfc.groupby("comb_label", as_index=False)
                    .agg({"combo": "first", "dias": "sum"})
                    .sort_values("dias", ascending=False)
                )
                TOP_N = min(8, len(dfc))
                df_top = dfc.head(TOP_N).reset_index(drop=True)

                # Paleta por antibiótico
                todos = sorted({a.lower().strip() for c in combos for a in (c.get("combo") or [])})
                _, all_colors = palette_for(todos)
                COLOR_MAP = dict(zip(todos, all_colors))

                # ---- grid 2 colunas ----
                n = len(df_top)
                COLS = 2
                rows = math.ceil(n / COLS)

                fig = make_subplots(
                    rows=rows, cols=COLS,
                    specs=[[{"type": "domain"} for _ in range(COLS)] for _ in range(rows)],
                    horizontal_spacing=0.16,
                    vertical_spacing=0.20,
                    subplot_titles=()
                )

                def _wrap_combo(label: str, max_len: int = 28) -> str:
                    # quebra simpática em duas linhas quando a string é grande
                    parts = label.split(" + ")
                    if len(label) <= max_len or len(parts) < 2:
                        return label
                    mid = len(parts) // 2
                    return " + ".join(parts[:mid]) + "<br>" + " + ".join(parts[mid:])

                for i, r in df_top.iterrows():
                    rr = (i // COLS) + 1
                    cc = (i % COLS) + 1
                    atbs = [a.lower().strip() for a in r["combo"]]

                    fig.add_trace(
                        go.Pie(
                            labels=atbs,
                            values=[1] * len(atbs),
                            hole=0.55,
                            textinfo="none",
                            showlegend=False,
                            marker=dict(
                                colors=[COLOR_MAP.get(a, "#bbb") for a in atbs],
                                line=dict(width=0)
                            ),
                        ),
                        row=rr, col=cc
                    )

                    # Centro do donut (coordenadas em "paper")
                    dom = fig.data[-1]["domain"]
                    cx = (dom["x"][0] + dom["x"][1]) / 2.0
                    cy = (dom["y"][0] + dom["y"][1]) / 2.0

                    # Texto central — agora 100% centralizado
                    fig.add_annotation(
                        x=cx, y=cy, xref="paper", yref="paper",
                        text=f"{int(r['dias'])} d",
                        showarrow=False,
                        font=dict(size=16, color="#111"),
                        xanchor="center", yanchor="middle", align="center"
                    )

                    # Rótulo abaixo — se for “sair do paper”, joga para dentro da célula
                    y_label = dom["y"][0] - 0.06
                    if y_label < 0.02:
                        y_label = dom["y"][0] + 0.02  # coloca dentro da célula, junto à base
                    fig.add_annotation(
                        x=cx, y=y_label, xref="paper", yref="paper",
                        text=_wrap_combo(r["comb_label"]),
                        showarrow=False,
                        font=dict(size=12, color="#6b7280"),
                        xanchor="center", yanchor="top", align="center"
                    )

                # Altura por linha (ajuste fino conforme teu card)
                H_PER_ROW = 200
                fig.update_layout(
                    height=rows * H_PER_ROW + 36,
                    margin=dict(l=10, r=10, t=26, b=20),
                )

                # Placeholder invisível p/ manter grade simétrica quando n é ímpar (opcional)
                if n % COLS == 1:
                    fig.add_trace(
                        go.Pie(labels=["_"], values=[1], hole=0.55, textinfo="none",
                            showlegend=False, marker=dict(colors=["rgba(0,0,0,0)"])),
                        row=rows, col=2
                    )

                st.plotly_chart(fig, use_container_width=True)




    # Calendário 30d (se vier do backend/fallback)
    cal = (ab_kpi or {}).get("calendario_30d") or []
    if cal:
        with card():    
            st.markdown("#### Últimos 30 dias — quantidade de antibióticos por dia")
            df = pd.DataFrame(cal)

            # garante colunas
            if "qtd" not in df.columns:
                df["qtd"] = df["antibioticos"].apply(lambda xs: len(xs or []))
            df["data_local"] = pd.to_datetime(df["data"], errors="coerce")

            base = alt.Chart(df).properties(height=240)
            bars = base.mark_bar(color="#106EE9").encode(   # troque aqui, ex.: "#2ecc71"
                x=alt.X("data_local:T", title="Data",
                        axis=alt.Axis(format="%d/%m", labelAngle=0, ticks=True, grid=False)),
                y=alt.Y("qtd:Q", title="Qtd de ATBs no dia", scale=alt.Scale(zero=True, nice=True)),
                tooltip=[
                    alt.Tooltip("data_local:T", title="Data", format="%d/%m/%Y"),
                    alt.Tooltip("qtd:Q",        title="Qtd")
                ]
            )
            st.altair_chart(bars, use_container_width=True)

