import streamlit as st, pandas as pd, altair as alt, numpy as np
from util.estilos import card

def _ref_str(ref: dict | None) -> str:
    if not ref: return "-"
    vmin, vmax = ref.get("min"), ref.get("max")
    txt = (ref.get("texto") or "").strip()
    if vmin is not None and vmax is not None: faixa = f"{vmin:g} – {vmax:g}"
    elif vmin is not None: faixa = f"≥ {vmin:g}"
    elif vmax is not None: faixa = f"≤ {vmax:g}"
    else: faixa = None
    return (" ".join([faixa, txt]).strip() if faixa else (txt or "-"))

def _fmt_data(dt_like) -> str:
    ts = pd.to_datetime(dt_like, utc=True, errors="coerce")
    return "" if pd.isna(ts) else ts.strftime("%d/%m/%Y %H:%M")

# ========================= Exames do dia =========================
def render_exames_do_dia(do_dia: list[dict]):
    with card():
        st.markdown("### Exames do dia")
        st.caption("Resultados liberados hoje (último do dia em destaque).")
        if not do_dia:
            st.info("Nenhum exame registrado hoje (UTC).")
            return

        df = pd.DataFrame(do_dia).copy()
        df["data"]        = pd.to_datetime(df["data"], utc=True, errors="coerce")
        df["quando_full"] = df["data"].dt.strftime("%d/%m/%Y %H:%M")
        df["ref_txt"]     = df["ref"].apply(_ref_str)
        df["vnum"]        = pd.to_numeric(df["valor"], errors="coerce")
        df = df.rename(columns={"nome":"Exame", "tipo":"Tag", "unidade":"Unid"})\
               .sort_values(["Exame","data"], ascending=[True,False])

        linhas = []
        for ex, g in df.groupby("Exame", sort=False):
            last = g.iloc[0]
            prev = g.iloc[1] if len(g) > 1 else None
            rmin = (last["ref"] or {}).get("min") if isinstance(last["ref"], dict) else None
            rmax = (last["ref"] or {}).get("max") if isinstance(last["ref"], dict) else None
            crit = False
            if pd.notna(last["vnum"]):
                if (rmin is not None and last["vnum"] < rmin) or (rmax is not None and last["vnum"] > rmax):
                    crit = True
            linhas.append({
                "Exame": ex,
                "Unid": last.get("Unid") or "",
                "quando_full": last.get("quando_full") or "",
                "valor_atual": float(last["vnum"]) if pd.notna(last["vnum"]) else None,
                "valor_prev": float(prev["vnum"]) if (prev is not None and pd.notna(prev["vnum"])) else None,
                "ref_min": rmin, "ref_max": rmax, "ref_txt": last["ref_txt"], "critico": crit
            })

        bullet = pd.DataFrame(linhas)
        if bullet.empty:
            st.info("Sem medidas numéricas hoje (UTC).")
            return

        # ===== preencher o card sem estourar =====
        n = len(bullet)
        TARGET_W = 1040  # alvo aproximado da largura útil do card (px)

        if n <= 4:
            cols, spacing, row_h, sz_cur, sz_prev = n, 48, 78, 80, 66
        elif n <= 6:
            cols, spacing, row_h, sz_cur, sz_prev = n, 40, 74, 74, 60
        elif n <= 12:
            cols, spacing, row_h, sz_cur, sz_prev = 6, 26, 68, 62, 50
        else:
            cols, spacing, row_h, sz_cur, sz_prev = 6, 18, 62, 56, 46

        # largura da célula calculada para ocupar o card (com margem de segurança)
        cell_w = max(130, int((TARGET_W - spacing * (cols - 1)) / cols))

        # rótulo curto para não forçar largura
        def _short(s: str, lim=22):
            s = str(s or "")
            return s if len(s) <= lim else (s[:lim-1] + "…")
        bullet["Exame_lbl"] = bullet["Exame"].map(_short)

        base = alt.Chart(bullet).properties(width=cell_w, height=row_h)

        # Faixa de referência (mantém eixos/grades)
        ref_band = (
            base
            .transform_filter("isValid(datum.ref_min) && isValid(datum.ref_max)")
            .mark_bar(opacity=0.20)
            .encode(
                x=alt.X("ref_min:Q", title=None, axis=alt.Axis(grid=True, ticks=True, domain=False)),
                x2="ref_max:Q",
                y=alt.Y("Exame_lbl:N", title=None, axis=None),
                tooltip=[
                    alt.Tooltip("Exame:N",   title="Exame"),
                    alt.Tooltip("ref_min:Q", title="Ref mín", format="g"),
                    alt.Tooltip("ref_max:Q", title="Ref máx", format="g"),
                ]
            )
        )

        prev_point = (
            base
            .transform_filter("isValid(datum.valor_prev)")
            .mark_point(size=sz_prev, filled=True, color="#8a8f98")
            .encode(
                x=alt.X("valor_prev:Q", title=None, axis=alt.Axis(grid=True, ticks=True, domain=False)),
                y=alt.Y("Exame_lbl:N", axis=None),
                tooltip=[
                    alt.Tooltip("Exame:N",       title="Exame"),
                    alt.Tooltip("valor_prev:Q",  title="Valor anterior", format=".2f"),
                    alt.Tooltip("quando_full:N", title="Data"),
                ]
            )
        )

        cur_point = (
            base
            .mark_point(size=sz_cur, filled=True)
            .encode(
                x=alt.X("valor_atual:Q", title=None, axis=alt.Axis(grid=True, ticks=True, domain=False)),
                y=alt.Y("Exame_lbl:N", axis=None),
                color=alt.condition("datum.critico", alt.value("#e74c3c"), alt.value("#2ecc71")),
                tooltip=[
                    alt.Tooltip("Exame:N",       title="Exame"),
                    alt.Tooltip("valor_atual:Q", title="Valor atual", format=".2f"),
                    alt.Tooltip("quando_full:N", title="Data"),
                ]
            )
        )

        chart = (
            alt.layer(ref_band, prev_point, cur_point)
              .facet(
                  columns=cols,
                  spacing=spacing,  # <- MAIS AFASTADO ENTRE EXAMES
                  facet=alt.Facet(
                      "Exame_lbl:N",
                      header=alt.Header(
                          labelOrient='top',
                          labelAlign='center',
                          labelFontWeight='bold',
                          labelLimit=140,
                          labelPadding=8,
                          title=None
                      )
                  )
              )
              .resolve_scale(x="independent")
        )

        st.altair_chart(chart, use_container_width=True)

# ==================== Séries — últimos 7 resultados ====================
def render_series(series_blob: dict, labs_meta: list[dict] | None, ultimos: dict | None):
    with card():
        st.markdown("### Séries — últimos 7 resultados")
        st.caption("Evolução recente do exame selecionado.")
        if not series_blob:
            st.info("Sem séries para exibir.")
            return

        if not labs_meta:
            labs_meta = [{"key": k, "nome": k.replace("_"," ").capitalize()} for k in series_blob.keys()]
        nomes = [m["nome"] for m in sorted(labs_meta, key=lambda m: (m.get("nome") or "").lower())]
        escolha = st.selectbox("Exame", nomes, index=0)
        key_sel = next((m["key"] for m in labs_meta if m["nome"] == escolha), (escolha or "").lower())
        pts = series_blob.get(key_sel, [])
        if not pts:
            st.warning("Sem pontos para este exame.")
            return

        df = pd.DataFrame(pts)
        for c in ["ts","valor","unidade","ref_min","ref_max","nome","ref"]:
            if c not in df.columns: df[c] = None

        # Ajustes de tipos/colunas
        df["ts"]    = pd.to_datetime(df["ts"], utc=True, errors="coerce")
        df          = df.dropna(subset=["ts"])
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

        # Fallback: quando não houver ref_min/ref_max, extrair do campo 'ref' aninhado
        if ("ref_min" not in df or df["ref_min"].isna().all()) and "ref" in df:
            df["ref_min"] = df["ref"].apply(lambda r: (r or {}).get("min") if isinstance(r, dict) else None)
        if ("ref_max" not in df or df["ref_max"].isna().all()) and "ref" in df:
            df["ref_max"] = df["ref"].apply(lambda r: (r or {}).get("max") if isinstance(r, dict) else None)

        # Últimos não-nulos
        unidade = df["unidade"].dropna().iloc[-1] if df["unidade"].notna().any() else ""
        rmin = df["ref_min"].dropna().iloc[-1] if df["ref_min"].notna().any() else None
        rmax = df["ref_max"].dropna().iloc[-1] if df["ref_max"].notna().any() else None

        # Fallback extra a partir de labs_meta (se existir)
        meta = next((m for m in labs_meta if m.get("nome")==escolha or m.get("key")==key_sel), None)
        if rmin is None and meta:
            rmin = meta.get("ref_min") or ((meta.get("ref") or {}).get("min") if isinstance(meta.get("ref"), dict) else None)
        if rmax is None and meta:
            rmax = meta.get("ref_max") or ((meta.get("ref") or {}).get("max") if isinstance(meta.get("ref"), dict) else None)

        df["data_fmt"] = df["ts"].dt.strftime("%d/%m/%Y %H:%M")
        df["ref_min_val"] = rmin
        df["ref_max_val"] = rmax

        layers = []
        base = alt.Chart(df)

        if (rmin is not None) or (rmax is not None):
            layers.append(
                base.mark_area(opacity=0.12)
                    .encode(
                        x=alt.X("ts:T", title="Data"),
                        y=alt.Y("y1:Q", title=f"Valor ({unidade})", scale=alt.Scale(zero=False)),
                        y2="y2:Q"
                    )
                    .transform_calculate(
                        y1=f"{rmin}" if rmin is not None else "null",
                        y2=f"{rmax}" if rmax is not None else "null"
                    )
            )

        layers.append(
            base.mark_line(interpolate="monotone")
                .encode(
                    x=alt.X("ts:T", title="Data"),
                    y=alt.Y("valor:Q", title=f"Valor ({unidade})", scale=alt.Scale(zero=False))
                )
        )

        layers.append(
            base.mark_circle(size=64)
                .encode(
                    x="ts:T",
                    y="valor:Q",
                    tooltip=[
                        alt.Tooltip("valor:Q",       title="Valor", format=".2f"),
                        alt.Tooltip("data_fmt:N",    title="Data"),
                    ]
                )
        )

        st.altair_chart(alt.layer(*layers).resolve_scale(y="shared"), use_container_width=True)

# ========================= Últimos resultados =========================
def render_ultimos(ultimos: dict):
    with card():
        if not ultimos:
            return
        st.markdown("### Últimos resultados")

        linhas = []
        for k, item in ultimos.items():
            nome = k.capitalize()
            uni  = item.get("unidade") or ""
            ref  = item.get("ref") or {}
            rmin, rmax = ref.get("min"), ref.get("max")

            ts_atual = item.get("ts") or item.get("data")
            data_atual_fmt = _fmt_data(ts_atual)

            val = item.get("valor")
            if val is not None:
                v = float(val)
                critico = (rmin is not None and v < rmin) or (rmax is not None and v > rmax)
                linhas.append({
                    "exame": f"{nome} ({uni})" if uni else nome,
                    "tipo": "Atual",
                    "valor": v,
                    "ref_min": rmin,
                    "ref_max": rmax,
                    "critico": bool(critico),
                    "data_fmt": data_atual_fmt,
                })

            comp = item.get("comparacao") or {}
            pen = comp.get("penultimo_valor")
            ts_pen = comp.get("penultimo_ts") or comp.get("penultimo_data")
            data_pen_fmt = _fmt_data(ts_pen)

            if pen is not None:
                linhas.append({
                    "exame": f"{nome} ({uni})" if uni else nome,
                    "tipo": "Anterior",
                    "valor": float(pen),
                    "ref_min": rmin,
                    "ref_max": rmax,
                    "critico": False,
                    "data_fmt": data_pen_fmt,
                })

        df = pd.DataFrame(linhas)
        if df.empty:
            return

        ordem = (df[df["tipo"]=="Atual"].sort_values("valor", ascending=False)["exame"].tolist()
                 or df["exame"].unique().tolist())

        # Normalização apenas para largura visual (sem alterar valor exibido)
        d = df.copy()
        d["has_ref"] = d["ref_min"].notna() & d["ref_max"].notna()
        span = (d["ref_max"] - d["ref_min"])
        span = span.where(span.notna() & (span!=0), d["ref_max"])
        xnorm_ref = (d["valor"] - d["ref_min"]) / span
        max_por_exame = d.groupby("exame")["valor"].transform("max")
        xnorm_val = d["valor"] / max_por_exame
        d["largura"] = xnorm_ref.where(d["has_ref"], xnorm_val).fillna(0.0).clip(0.0, 1.0)
        MINW = 0.04
        d["largura"] = d["largura"].apply(lambda xn: MINW if (xn is None or xn <= 0) else max(float(xn), MINW))

        cores = alt.Scale(domain=["Atual","Anterior","Crítico"], range=["#2ecc71","#bfc7d5","#e74c3c"])

        barras = (
            alt.Chart(d)
            .mark_bar(size=14)
            .encode(
                y=alt.Y("exame:N", sort=ordem, title=None, axis=alt.Axis(labelLimit=0)),
                yOffset=alt.YOffset("tipo:N", scale=alt.Scale(domain=["Atual","Anterior"])),
                x=alt.X("largura:Q", axis=None, title=None, scale=alt.Scale(domain=[0,1.05])),
                color=alt.condition(
                    'datum.critico && datum.tipo=="Atual"',
                    alt.value("#e74c3c"),
                    alt.condition('datum.tipo=="Anterior"', alt.value("#bfc7d5"),
                                  alt.Color("tipo:N", title=None, scale=cores))
                ),
                tooltip=[
                    alt.Tooltip("exame:N",     title="Exame"),
                    alt.Tooltip("tipo:N",      title="Tipo"),
                    alt.Tooltip("valor:Q",     title="Valor", format=".2f"),
                    alt.Tooltip("data_fmt:N",  title="Data"),
                    alt.Tooltip("ref_min:Q",   title="Ref mín", format="g"),
                    alt.Tooltip("ref_max:Q",   title="Ref máx", format="g"),
                ]
            )
        )

        labels = (
            alt.Chart(d)
            .mark_text(align="left", dx=6, baseline="middle", fontSize=14, fontWeight="bold")
            .encode(
                y=alt.Y("exame:N", sort=ordem),
                yOffset=alt.YOffset("tipo:N"),
                x=alt.X("largura:Q", scale=alt.Scale(domain=[0,1.05])),
                text=alt.Text("valor:Q", format=".2f"),
                color=alt.condition('datum.critico && datum.tipo=="Atual"', alt.value('firebrick'), alt.value('dimgray'))
            )
        )

        st.altair_chart((barras + labels), use_container_width=True)
