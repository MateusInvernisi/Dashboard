import streamlit as st
import pandas as pd
import altair as alt
from datetime import timedelta
from util.paleta import _color_hash
from util.formatacao import dias_para_dias_horas
from util.estilos import card

def render_ventilacao(dados: dict):
    vent = (dados.get("ventilacao") or {})
    now_utc_ts = pd.Timestamp.now(tz="UTC")

    def _to_ts(x): return pd.to_datetime(x, utc=True, errors="coerce")
    def _dias(a,b):
        if pd.isnull(a) or pd.isnull(b): return 0.0
        return max(0.0, float((b-a).total_seconds())/86400.0)

    # Episódios (fallback por periodos)
    epis = vent.get("episodios") or []
    if not epis:
        epis = []
        for p in (vent.get("periodos") or []):
            ini, fim = _to_ts(p.get("inicio")), _to_ts(p.get("fim"))
            fim_gantt = fim if pd.notnull(fim) else now_utc_ts
            if pd.notnull(ini):
                epis.append({"inicio": ini.isoformat(),
                             "fim": None if pd.isnull(fim) else fim.isoformat(),
                             "dias": round(_dias(ini, fim_gantt), 2)})

    intubado_agora = bool(vent.get("intubado_agora")) or any(p.get("fim") in (None,"") for p in (vent.get("periodos") or []))
    tempo_episodio_atual_d = vent.get("tempo_episodio_atual_d")
    if tempo_episodio_atual_d is None:
        tempo_episodio_atual_d = 0.0
        for e in epis:
            if not e.get("fim"):
                tempo_episodio_atual_d = e.get("dias") or 0.0
                break

    if epis:
        durs = [float(e.get("dias") or 0.0) for e in epis]
        epi_stats = {"duracao_media_d": round(sum(durs)/len(durs),2),
                     "duracao_max_d": round(max(durs),2),
                     "duracao_min_d": round(min(durs),2)}
    else:
        epi_stats = {"duracao_media_d":0.0,"duracao_max_d":0.0,"duracao_min_d":0.0}

    # ... (código acima igual)

    win = vent.get("janela") or {}
    periodos_raw = vent.get("periodos") or []

    def _sum_overlap_window(start, end):
        acc = 0.0
        for p in periodos_raw:
            a = _to_ts(p.get("inicio"))
            b = _to_ts(p.get("fim")) if p.get("fim") else now_utc_ts
            if pd.isnull(a): 
                continue
            s, e = max(a, start), min(b, end)
            if e > s:
                acc += _dias(s, e)
        return round(acc, 2)

    if not win:
        start_7 = now_utc_ts - pd.Timedelta(days=7)
        start_14 = now_utc_ts - pd.Timedelta(days=14)
        start_28 = now_utc_ts - pd.Timedelta(days=28)

        win = {
            "dias_vent_7d":  _sum_overlap_window(start_7,  now_utc_ts),
            "dias_vent_14d": _sum_overlap_window(start_14, now_utc_ts),
            "dias_vent_28d": _sum_overlap_window(start_28, now_utc_ts),
        }

    # --- NOVO: DLV-7 (dias livres de ventilação na última semana) ---
    win["dlv_7"] = max(0.0, 7.0 - min(7.0, win["dias_vent_7d"]))

    # --- NOVO: VFD-28 clássico (primeiros 28 dias desde o 1º episódio) ---
    primeiro_ini = None
    if periodos_raw:
        inicios_validos = [ _to_ts(p.get("inicio")) for p in periodos_raw ]
        inicios_validos = [ x for x in inicios_validos if pd.notna(x) ]
        if inicios_validos:
            primeiro_ini = min(inicios_validos)

    if primeiro_ini is not None:
        marco_28 = primeiro_ini + pd.Timedelta(days=28)
        dias_vent_primeiros_28 = _sum_overlap_window(primeiro_ini, marco_28)

        # está ventilado no dia 28? (episódio que cruza o marco)
        still_vent_d28 = any(
            (_to_ts(p.get("inicio")) < marco_28) and
            ((p.get("fim") is None) or (_to_ts(p.get("fim")) > marco_28))
            for p in periodos_raw
            if pd.notna(_to_ts(p.get("inicio")))
        )

        # óbito antes do dia 28?
        obito_ts = _to_ts(dados.get("obito_ts")) if dados.get("obito_ts") else None
        morreu_antes_d28 = (obito_ts is not None) and (obito_ts <= marco_28)

        if morreu_antes_d28 or still_vent_d28:
            win["vfd_28"] = 0.0
        else:
            win["vfd_28"] = max(0.0, round(28.0 - min(28.0, dias_vent_primeiros_28), 2))
    else:
        # sem episódios => não há VFD-28 clássico calculável
        win["vfd_28"] = 0.0

    # --- TROQUE a métrica exibida ---
    c4, c5, c6, c7 = st.columns(4)
    c4.metric("Intubado agora", "Sim" if intubado_agora else "Não")
    c5.metric("Episódio atual", dias_para_dias_horas(tempo_episodio_atual_d or 0.0))
    c6.metric("Média por episódio", dias_para_dias_horas(epi_stats["duracao_media_d"]))
    # Antes: "Vent. 7d / VFD-28" mostrando dias ventilados
    # Agora: "Livres 7d / VFD-28" mostrando DLV-7 e VFD-28 clássico
    c7.metric(
        "DLV-7",
        f"{dias_para_dias_horas(win['dlv_7'])} / {dias_para_dias_horas(win['vfd_28'])}"
    )


    if epis:
        df = pd.DataFrame(epis)
        df["inicio"] = pd.to_datetime(df["inicio"], utc=True, errors="coerce")
        df["fim"] = pd.to_datetime(df["fim"], utc=True, errors="coerce")
        df["episodio"] = [f"{i+1} Episódio" for i in range(len(df))]
        df["dias"] = pd.to_numeric(df.get("dias", 0), errors="coerce").fillna(0.0)
        df["dias_int"] = df["dias"].astype(float).astype(int)     # parte inteira, sem arredondar
        df["dias_plot"] = df["dias"].apply(lambda x: max(x, 0.05))  # “fiapo” p/ não sumir <1d

        n_eps = df["episodio"].nunique()
        domain = list(df["episodio"].unique())
        range_ = [_color_hash(x, n_eps=n_eps) for x in domain]

        # ---- Duração de cada episódio ----
        st.markdown("#### Duração de cada episódio")
        barras = (
            alt.Chart(df).mark_bar()
            .encode(
                x=alt.X("dias_plot:Q", title="Dias", scale=alt.Scale(domainMin=0, nice=True)),
                y=alt.Y("episodio:N", sort="-x"),
                color=alt.Color("episodio:N", scale=alt.Scale(domain=domain, range=range_), title="Episódio"),
                tooltip=[
                    alt.Tooltip("episodio:N", title="Episódio"),
                    alt.Tooltip("dias_int:Q", title="Dias", format="d"),
                ],
            )
        )
        labels = alt.Chart(df).mark_text(align="left", dx=6, color="white").encode(
            x="dias_plot:Q", y="episodio:N", text=alt.Text("dias_int:Q", format="d")
        )
        st.altair_chart(barras + labels, use_container_width=True)

        # ---- Ventilação ao longo do tempo ----
        st.markdown("#### Ventilação ao longo do tempo")
        df["fim_gantt"] = df["fim"].fillna(now_utc_ts)
        df["ini_fmt"] = df["inicio"].dt.strftime("%d/%m/%Y")
        df["fim_fmt"] = df["fim_gantt"].dt.strftime("%d/%m/%Y")

        gantt = (
            alt.Chart(df).mark_bar()
            .encode(
                x=alt.X("inicio:T", title="Início", scale=alt.Scale(type="utc"),
                        axis=alt.Axis(format="%d/%m/%Y", labelAngle=0)),
                x2=alt.X2("fim_gantt:T"),
                y=alt.Y("episodio:N", title="Episódio"),
                color=alt.Color("episodio:N", scale=alt.Scale(domain=domain, range=range_), title="Episódio"),
                tooltip=[
                    alt.Tooltip("episodio:N", title="Episódio"),
                    alt.Tooltip("ini_fmt:N",   title="Início"),
                    alt.Tooltip("fim_fmt:N",   title="Fim"),
                ],
            )
        )
        st.altair_chart(gantt, use_container_width=True)

    # ---- Reintubações (sempre a partir de periodos; arrays só se faltar) ----
    def _calc_reintubacoes_from_periodos(vent_dict):
        per = vent_dict.get("periodos") or []
        if not per:
            return []

        # Monta DF ordenado por início
        dfp = pd.DataFrame([
            {"inicio": _to_ts(p.get("inicio")), "fim": _to_ts(p.get("fim"))}
            for p in per
        ])
        dfp = dfp.dropna(subset=["inicio"]).sort_values("inicio").reset_index(drop=True)

        # Próximo início (da reintubação) e gap em horas
        dfp["proximo_inicio"] = dfp["inicio"].shift(-1)
        # Só conta quando há 'fim' no período i e início no período i+1
        mask_valid = dfp["fim"].notna() & dfp["proximo_inicio"].notna()
        dfp = dfp.loc[mask_valid].copy()

        # Gap: (próximo início) - (fim do período atual)
        gap_h = (dfp["proximo_inicio"] - dfp["fim"]).dt.total_seconds() / 3600.0
        dfp["horas"] = gap_h.clip(lower=0.0)  # sobreposição => 0

        # Resultado
        out = []
        for _, r in dfp.iterrows():
            out.append({
                "extubacao_ts":   r["fim"],
                "reintubacao_ts": r["proximo_inicio"],
                "horas":          float(r["horas"]),
            })
        return out

    def _calc_reintubacoes_from_arrays(vent_dict):
        ints = sorted([_to_ts(x) for x in (vent_dict.get("intubacoes_ts") or []) if pd.notna(_to_ts(x))])
        exts = sorted([_to_ts(x) for x in (vent_dict.get("extubacoes_ts") or []) if pd.notna(_to_ts(x))])
        rows = []
        for e in exts:
            nxt = next((i for i in ints if i > e), None)
            if nxt is None: continue
            rows.append({
                "extubacao_ts": e,
                "reintubacao_ts": nxt,
                "horas": max(0.0, (nxt - e).total_seconds() / 3600.0),
            })
        return rows

    # Prioriza periodos; se vazio, usa arrays
    reints = _calc_reintubacoes_from_periodos(vent) or _calc_reintubacoes_from_arrays(vent)

    if reints:
        import numpy as np
        st.markdown("#### Intervalo pós-extubação até reintubação")
        df = pd.DataFrame(reints)
        df["extubacao_ts"]   = pd.to_datetime(df["extubacao_ts"], utc=True, errors="coerce")
        df["reintubacao_ts"] = pd.to_datetime(df["reintubacao_ts"], utc=True, errors="coerce")
        df = df.dropna(subset=["extubacao_ts", "reintubacao_ts"]).sort_values("reintubacao_ts").reset_index(drop=True)

        df["dias"] = (pd.to_numeric(df.get("horas"), errors="coerce").fillna(0.0)) / 24.0
        df["dias_int"] = df["dias"].astype(float).astype(int)
        df["evento"] = [f"{i+1} Reintubação" for i in range(len(df))]
        df["classe"] = np.where(df["dias"] < 2.0, "< 2 dias", "≥ 2 dias")

        bg = alt.Chart(df).mark_rect(opacity=0.15).encode(
            y=alt.Y("evento:N", title="Evento"),
            x=alt.X("Q0:Q", axis=None), x2=alt.X2("Q2:Q")
        ).transform_calculate(Q0="0", Q2="2")

        bars = alt.Chart(df).mark_bar(height=14, cornerRadiusEnd=6).encode(
            y=alt.Y("evento:N", title="Evento", sort=df["evento"].tolist()),
            x=alt.X("dias:Q", title="Dias até reintubar"),
            color=alt.Color("classe:N", title="Destaque",
                            scale=alt.Scale(domain=["< 2 dias","≥ 2 dias"], range=["#ff6542","#bbbbbb"])),
            tooltip=[
                alt.Tooltip("evento:N",   title="Evento"),
                alt.Tooltip("dias_int:Q", title="Dias", format="d"),
                alt.Tooltip("classe:N",   title="Destaque"),
            ],
        )
        ref2d = alt.Chart(pd.DataFrame({"x":[2]})).mark_rule(strokeDash=[4,4]).encode(x="x:Q")
        labels = alt.Chart(df).mark_text(align="left", dx=6).encode(
            y="evento:N", x="dias:Q", text=alt.Text("dias_int:Q", format="d")
        )
        st.altair_chart(bg + bars + ref2d + labels, use_container_width=True)
