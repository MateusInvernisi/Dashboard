from __future__ import annotations
import streamlit as st, pandas as pd, altair as alt
from util.paleta import canonicalize_device, _color_hash
from util.estilos import card

# -------------------------------------------------
# Helpers (iguais/compatíveis com teu original)
# -------------------------------------------------
EMOJI = {
    "CVC": "💉",
    "FOLEY": "💧",
    "ART_LINE": "🩸",
    "SNE": "🥤",
    "SNG": "🥤",
    "DRENO_TORAX": "🫁",
    "PENROSE": "🩹",
    "NAO_ESPECIFICADO": "🧷",
}

def device_emoji(tipo: str | None) -> str:
    t = canonicalize_device(tipo)
    return EMOJI.get(t, "🧷")

def _tipo_label(x: str | None) -> str:
    t = canonicalize_device(x)
    return "Não especificado" if (x is None or str(x).strip().lower() in ("","none","null")) else str(x)

def _to_int(x):
    try:
        return int(float(x or 0))
    except Exception:
        return 0

def _fmt_int(x) -> str:
    return f"{_to_int(x):,}".replace(",", ".")

# -------------------------------------------------
# Render principal
# -------------------------------------------------
def render_dispositivos(dados: dict):
    # --- timestamps base (disponíveis em todos os blocos) ---
    admissao_ts = pd.to_datetime(dados.get("admissao_ts"), utc=True, errors="coerce")
    alta_ts     = pd.to_datetime(dados.get("alta_ts"),     utc=True, errors="coerce")
    now_utc     = pd.Timestamp.now(tz="UTC")
    lim_fim     = alta_ts if pd.notna(alta_ts) else now_utc

    disp_kpi = (dados.get("dispositivos_kpi") or {})
    pizza    = disp_kpi.get("pizza") or {}
    por_tipo = disp_kpi.get("por_tipo") or []

    # ================ 1) Topo — Dispositivos em uso (Hoje) =========================
    st.markdown("### Dispositivos em uso (Hoje)")
    em_uso_list = []
    for t in (por_tipo or []):
        if t.get("em_uso_agora"):
            abertas = sum(1 for ep in (t.get("episodios") or []) if ep.get("fim") in (None, "", "null"))
            em_uso_list.append({
                "tipo": t.get("tipo"),
                "abertas": abertas,
                "dias_abertos": float(t.get("dias_em_uso_agora", 0) or 0)
            })

    if not em_uso_list:
        st.info("Nenhum dispositivo ativo no momento.")
    else:
        n_cols = min(4, len(em_uso_list))
        rows = [em_uso_list[i:i + n_cols] for i in range(0, len(em_uso_list), n_cols)]
        for row in rows:
            cols = st.columns(len(row))
            for col, item in zip(cols, row):
                tipo  = _tipo_label(item["tipo"])
                emoji = device_emoji(tipo)
                col.markdown(
                    f"""
                    <div style="text-align:center; border-radius:12px; background-color:#f5f5f5;
                                padding:8px 12px; box-shadow:0 1px 4px rgba(0,0,0,0.1); position:relative;">
                        <div style="font-size:28px;">{emoji}</div>
                        <div style="font-weight:bold; color:#333; font-size:16px;">{tipo}</div>
                        <div style="font-size:22px; color:#333;">{_to_int(item['dias_abertos'])} d</div>
                        <div style="font-size:13px; color:#666;">Episódios abertos: <b>{item['abertas']}</b></div>
                        <div title="Dias acumulados de episódios abertos (até hoje)."
                             style="position:absolute; bottom:4px; right:6px; font-size:14px; color:#999; cursor:help;">ℹ️</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # ========================= BLOCO 1 — Por dispositivo (contabiliza paralelos) =========================
    st.markdown(
        "<h4 style='color:#FFD700;margin-top:1rem;'>Tempo de uso por dispositivo (contabiliza paralelos)</h4>",
        unsafe_allow_html=True
    )
    st.caption("Soma o tempo de cada tipo individualmente; pode haver sobreposição entre tipos.")

    # KPIs (em andamento x encerrados)
    c1, c2 = st.columns(2)
    c1.markdown(f"""
        <div style='text-align:center; padding-top:0.5em;'>
            <h5 style='margin-bottom:0.2em;'>Dias de uso em andamento</h5>
            <p style='color:gray; margin-top:0; margin-bottom:0.5em;'>Soma dos episódios abertos até agora.</p>
            <div><b>Total</b><br>
                <span style='font-size:1.8em; font-weight:700;'>{_fmt_int(pizza.get("em_uso_dias"))}</span><br>
                <span style='color:gray;'>Dias</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    c2.markdown(f"""
        <div style='text-align:center; padding-top:0.5em;'>
            <h5 style='margin-bottom:0.2em;'>Dias de uso encerrados</h5>
            <p style='color:gray; margin-top:0; margin-bottom:0.5em;'>Soma do início ao término dos episódios fechados.</p>
            <div><b>Total</b><br>
                <span style='font-size:1.8em; font-weight:700;'>{_fmt_int(pizza.get("encerrados_dias"))}</span><br>
                <span style='color:gray;'>Dias</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Donut status
    with card():
        st.markdown("#### Tempo de uso por status")
        st.caption("Proporção entre dias de uso em andamento e encerrados.")
        df_pizza = pd.DataFrame([
            {"status": "Em andamento", "dias": float(pizza.get("em_uso_dias", 0) or 0)},
            {"status": "Encerrados",   "dias": float(pizza.get("encerrados_dias", 0) or 0)},
        ])
        df_pizza["dias_int"] = df_pizza["dias"].apply(_to_int)
        if df_pizza["dias"].sum() > 0:
            donut = (
                alt.Chart(df_pizza).mark_arc(innerRadius=60)
                .encode(
                    theta=alt.Theta("dias:Q", stack=True, title="Dias"),
                    color=alt.Color("status:N", legend=alt.Legend(title="Status")),
                    tooltip=[alt.Tooltip("status:N", title="Status"),
                             alt.Tooltip("dias_int:Q", title="Dias")],
                )
                .properties(height=220)
            )
            st.altair_chart(donut, use_container_width=True)
        else:
            st.info("Sem dias de uso para exibir.")

    # ========================= BLOCO 1A — Distribuição detalhada por tipo =========================
    if por_tipo:
        st.markdown(
            """
            <div style='text-align:center;'>
                <h4 style='margin-bottom:0.2em;'>Distribuição detalhada por tipo</h4>
                <p style='color:gray; margin-top:0;'>Comparativo do tempo de uso total por tipo e da duração de cada episódio.</p>
            </div>
            """,
            unsafe_allow_html=True
        )
        col_A, col_B = st.columns(2)

        # --- Coluna A: Tempo de uso por tipo (UMA barra com divisa) ---
        with col_A:
            with card():  
                st.markdown("#### Tempo de uso por tipo")
                st.caption("Uma barra por tipo linha branca marca a divisão entre encerrados e em andamento.")

                df_tipo = pd.DataFrame([{
                    "tipo": _tipo_label(t.get("tipo")),
                    "dias_encerrados": float(t.get("dias_encerrados", 0) or 0),
                    "dias_em_uso_agora": float(t.get("dias_em_uso_agora", 0) or 0),
                } for t in por_tipo])

                df_tipo["total"] = df_tipo["dias_encerrados"] + df_tipo["dias_em_uso_agora"]
                n_tipos = max(1, df_tipo["tipo"].nunique())
                h_a = max(220, 28 * n_tipos)

                labels_domain = list(df_tipo["tipo"].unique())
                colors_range  = [_color_hash(canonicalize_device(lbl)) for lbl in labels_domain]

                base = alt.Chart(df_tipo)

                # 1) barra única: 0 -> total
                total_bar = base.mark_bar().encode(
                    y=alt.Y("tipo:N", title="Tipo",
                            sort=alt.SortField(field="total", order="descending"),
                            axis=alt.Axis(labelLimit=0)),
                    x=alt.X("total:Q", title="Dias"),
                    color=alt.Color("tipo:N", title="Tipo",
                                    scale=alt.Scale(domain=labels_domain, range=colors_range)),
                    tooltip=[
                        alt.Tooltip("tipo:N",            title="Tipo"),
                        alt.Tooltip("dias_encerrados:Q", title="Encerrados (dias)", format=",.0f"),
                        alt.Tooltip("dias_em_uso_agora:Q", title="Em andamento (dias)", format=",.0f"),
                        alt.Tooltip("total:Q",           title="Total (dias)", format=",.0f"),
                    ]
                )

                # 2) divisa no ponto exato da soma de encerrados
                divisa = base.mark_rule(color="#ffffff", strokeWidth=2.5).encode(
                    y="tipo:N", x="dias_encerrados:Q"
                )

                st.altair_chart((total_bar + divisa).properties(height=h_a), use_container_width=True)


        # --- Coluna B: Episódios por tipo (duração) ---
        with col_B:
            with card():
                st.markdown("#### Episódios por tipo (duração)")
                st.caption("Cada episódio é um período contínuo, rótulo mostra dias inteiros.")

                linhas = []
                for t in por_tipo:
                    tipo = _tipo_label(t.get("tipo"))
                    for i, ep in enumerate(t.get("episodios") or []):
                        ini  = pd.to_datetime(ep.get("inicio"), utc=True, errors="coerce")
                        fim  = pd.to_datetime(ep.get("fim"),    utc=True, errors="coerce")
                        dias = pd.to_numeric(ep.get("dias"), errors="coerce")
                        dias = float(dias) if pd.notna(dias) else 0.0
                        em_uso = pd.isna(fim)
                        linhas.append({
                            "tipo": tipo, "episodio": f"{tipo}-E{i+1}",
                            "inicio": ini, "fim": fim,
                            "dias": dias, "dias_plot": max(dias, 0.05),  # <- fiapo mínimo
                            "em_uso": em_uso
                        })

                df_epi = pd.DataFrame(linhas)
                if df_epi.empty:
                    st.info("Sem episódios de dispositivos para exibir.")
                else:
                    # dias numérico e inteiro (sem arredondar: só parte inteira)
                    df_epi["dias"] = pd.to_numeric(df_epi["dias"], errors="coerce").fillna(0.0)
                    df_epi["dias_int"] = df_epi["dias"].apply(lambda x: int(x))
                    df_epi["dias_plot"] = df_epi["dias"].apply(lambda x: max(x, 0.05))  # só p/ barra não sumir quando < 1

                    df_epi["episodio_label"] = df_epi.apply(
                        lambda r: f"{r['episodio']} (em uso)" if r["em_uso"] else r["episodio"], axis=1
                    )
                    df_epi["status"] = df_epi.apply(
                        lambda r: "Em uso" if r["em_uso"]
                        else (f"Retirado em {r['fim'].strftime('%d/%m/%Y')}" if pd.notna(r["fim"]) else "Encerrado"),
                        axis=1
                    )
                    df_epi = df_epi.sort_values(["dias"], ascending=[False])

                    labels_domain = list(df_epi["tipo"].unique())
                    colors_range  = [_color_hash(canonicalize_device(lbl)) for lbl in labels_domain]

                    n_eps = max(1, len(df_epi))
                    h_b = max(260, 22 * n_eps)

                    base = (
                        alt.Chart(df_epi)
                        .encode(
                            x=alt.X("dias_plot:Q", title="Dias", scale=alt.Scale(domainMin=0, nice=True)),
                            y=alt.Y("episodio_label:N", sort="-x", title="Episódio", axis=alt.Axis(labelLimit=0)),
                            color=alt.Color("tipo:N", title="Tipo",
                                            scale=alt.Scale(domain=labels_domain, range=colors_range))
                        )
                    )
                    barras = base.mark_bar()
                    # rótulo como inteiro (sem casas decimais)
                    labels = base.mark_text(align="left", dx=6).encode(
                        text=alt.Text("dias_int:Q", format="d")
                    )
                    hover  = base.mark_bar(opacity=0).encode(
                        tooltip=[
                            alt.Tooltip("inicio:T",    title="Início", format="%d/%m/%Y"),
                            alt.Tooltip("status:N",    title="Status"),
                            alt.Tooltip("dias_int:Q",  title="Dias",   format="d"),  # inteiro no tooltip
                        ]
                    )
                    st.altair_chart((barras + labels + hover).properties(height=h_b), use_container_width=True)



    # ========================= BLOCO 2 — Qualquer dispositivo (sem sobreposição) =========================
    st.markdown(
        "<h4 style='color:#FFD700;margin-top:1.2rem;'>Tempo total com algum dispositivo (sem sobreposição)</h4>",
        unsafe_allow_html=True
    )
    st.caption("União dos intervalos de todos os dispositivos, sem dupla contagem.")

    eps = []
    for t in (por_tipo or []):
        for ep in (t.get("episodios") or []):
            ini = pd.to_datetime(ep.get("inicio"), utc=True, errors="coerce")
            fim = pd.to_datetime(ep.get("fim"),    utc=True, errors="coerce")
            if pd.notna(admissao_ts) and pd.notna(ini):
                ini = max(ini, admissao_ts)
            fim = fim if pd.notna(fim) else lim_fim
            if pd.notna(ini) and pd.notna(fim) and fim > ini:
                eps.append((ini, fim))

    def merge_intervals(ivals):
        if not ivals: return []
        ivals = sorted(ivals, key=lambda x: x[0])
        merged = [ivals[0]]
        for a, b in ivals[1:]:
            la, lb = merged[-1]
            if a <= lb: merged[-1] = (la, max(lb, b))
            else: merged.append((a, b))
        return merged

    uni_all = merge_intervals(eps)
    patient_days_any = sum((b - a).total_seconds() for a, b in uni_all) / 86400.0

    device_days_total = float((pizza.get("em_uso_dias", 0) or 0) + (pizza.get("encerrados_dias", 0) or 0))
    avg_concurrency = (device_days_total / patient_days_any) if patient_days_any else 0.0
    overlap_days    = max(0.0, device_days_total - patient_days_any)

    k1, k2, k3 = st.columns(3)
    k1.metric("Dias com algum dispositivo (únicos)", f"{_fmt_int(patient_days_any)} d",
              help="União dos intervalos; sem dupla contagem.")
    k2.metric("Média de dispositivos simultâneos", f"{avg_concurrency:.2f}",
              help="(Dias em andamento + encerrados) ÷ dias únicos.")
    k3.metric("Dias de sobreposição (paralelismo)", f"{_fmt_int(overlap_days)} d",
              help="Parte do tempo total que veio de mais de 1 dispositivo ao mesmo tempo.")

    # ========================= BLOCO 3 — Linha do tempo (Gantt por tipo) =========================
    st.markdown("#### Cronologia do uso de dispositivos")
    st.caption("Início e fim de cada dispositivo pelo seu tipo.")

    def _fmt_utc(ts):
        try:
            return ts.tz_convert("UTC").strftime("%d/%m/%Y %H:%M") if pd.notna(ts) else ""
        except Exception:
            return ""

    linhas = []
    for t in (por_tipo or []):
        tipo = _tipo_label(t.get("tipo"))
        for i, ep in enumerate(t.get("episodios") or []):
            ini = pd.to_datetime(ep.get("inicio"), utc=True, errors="coerce")
            fim_raw = pd.to_datetime(ep.get("fim"), utc=True, errors="coerce")
            em_uso  = pd.isna(fim_raw)
            fim_plot = fim_raw if pd.notna(fim_raw) else lim_fim

            if pd.notna(admissao_ts) and pd.notna(ini):
                ini = max(ini, admissao_ts)

            # garante segmento visível mesmo quando fim==início
            if pd.notna(ini) and pd.notna(fim_plot):
                if fim_plot <= ini:
                    fim_plot = ini + pd.Timedelta(minutes=30)

                linhas.append({
                    "tipo": tipo,
                    "episodio": f"{tipo}-E{i+1}",
                    "inicio": ini,
                    "fim_plot": fim_plot,
                    "inicio_fmt": _fmt_utc(ini),
                    "status": "Em uso" if em_uso else f"Retirado em {_fmt_utc(fim_raw)}",
                })

    df_epi = pd.DataFrame(linhas)
    if df_epi.empty:
        st.info("Sem episódios de dispositivos para exibir.")
    else:
        df_epi = df_epi.reset_index(drop=True)
        df_epi["rid"] = df_epi.index.astype(str)  # <- força todos aparecerem (SNE, PENROSE etc.)

        y_order = df_epi["episodio"].tolist()
        row_h = 22
        chart_h = max(260, row_h * len(y_order))

        labels_domain = list(df_epi["tipo"].unique())
        colors_range  = [_color_hash(canonicalize_device(lbl)) for lbl in labels_domain]

        base = (
            alt.Chart(df_epi)
            .encode(
                y=alt.Y("episodio:N", sort=y_order, title="Episódio", axis=alt.Axis(labelLimit=0)),
                x=alt.X("inicio:T", title="Data", scale=alt.Scale(type="utc"),
                        axis=alt.Axis(format="%d/%m", labelAngle=0, labelFlush=True,
                                    labelOverlap=True, ticks=True, grid=False)),
                x2=alt.X2("fim_plot:T"),
                color=alt.Color("tipo:N", title="Tipo",
                                scale=alt.Scale(domain=labels_domain, range=colors_range)),
                detail="rid:N"
            )
        )
        gantt = base.mark_bar()
        hover = base.mark_bar(opacity=0).encode(
            tooltip=[
                alt.Tooltip("tipo:N",       title="Tipo"),
                alt.Tooltip("episodio:N",   title="Episódio"),
                alt.Tooltip("inicio_fmt:N", title="Início (UTC)"),
                alt.Tooltip("status:N",     title="Status"),
            ]
        )
        today_rule = alt.Chart(pd.DataFrame({"now": [lim_fim]})).mark_rule(strokeDash=[4, 4]).encode(x="now:T")
        st.altair_chart((gantt + hover + today_rule).properties(height=chart_h), use_container_width=True)
