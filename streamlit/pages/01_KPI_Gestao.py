# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from requests.exceptions import HTTPError

# ============================================================
# Shim de import: adiciona a pasta 'streamlit' no sys.path
# ============================================================
_here = Path(__file__).resolve()
_streamlit_dir = _here.parent.parent  # .../streamlit
if str(_streamlit_dir) not in sys.path:
    sys.path.append(str(_streamlit_dir))

# ===== IMPORTS do app (alinhados com sua árvore) =====
from servicos.api import obter_kpi_gestao, carregar_setores
from componentes.caixas import caixa_kpi
from componentes.graficos import grafico_barras, grafico_donut_percentual
from util.dicionarios import pegar_seguro
from util.formatacao import formatar_data_iso_br

st.subheader("KPI Gestão (Setor CTI)")

# ---------------------------
# Filtros (sidebar)
# ---------------------------
with st.sidebar:
    st.markdown("### Filtros Gerais")
    try:
        itens = carregar_setores()  # [{id_setor, nome}] ou ["CTI-ADULTO", ...]
    except Exception as e:
        st.error(f"Falha ao carregar setores: {e}")
        itens = []

    if not itens:
        st.warning("Nenhum setor encontrado no endpoint /kpi/setores.")
        st.stop()

    # Aceita lista de strings ou de dicts
    if isinstance(itens[0], dict):
        labels = [(it.get("nome") or it["id_setor"]) for it in itens]
        mapa = {(it.get("nome") or it["id_setor"]): it["id_setor"] for it in itens}
    else:
        labels = [str(x) for x in itens]
        mapa = {lbl: lbl for lbl in labels}

    rotulo = st.selectbox("Setor", labels, index=0)
    setor = mapa[rotulo]

    inicio = st.date_input("Início", value=date.today() - timedelta(days=30), format="DD-MM-YYYY")
    fim = st.date_input("Fim", value=date.today(), format="DD-MM-YYYY")

    inicio_str, fim_str = inicio.strftime("%Y-%m-%d"), fim.strftime("%Y-%m-%d")

# Info da seleção
col_a, col_b = st.columns(2)
with col_a:
    st.text(f"Setor:  {setor}")
    st.text(f"Início: {inicio.strftime('%d/%m/%Y')}")
    st.text(f"Fim:    {fim.strftime('%d/%m/%Y')}")

executar = st.button("Atualizar KPI Gestão", type="primary")

# ---------------------------
# Execução (compatível com backend novo)
# ---------------------------
if executar:
    try:
        kpi = obter_kpi_gestao(setor, inicio_str, fim_str, persistir=True)

        # --------- MÉTRICAS DE CABEÇALHO ---------
        c0, c1, c2, c3 = st.columns(4)
        c0.metric("Internações no período", kpi.get("contagem_internacoes", 0))

        tempos = kpi.get("tempos", {}) or {}
        uti = tempos.get("uti_dias", {}) or {}
        c1.metric("LOS UTI (mediana, dias)", uti.get("mediana", 0.0))
        c2.metric("LOS UTI (média, dias)", uti.get("media", 0.0))
        c3.metric("LOS UTI (P90, dias)", uti.get("p90", 0.0))

        st.markdown("---")

        # --------- DISTRIBUIÇÕES DE TEMPOS ---------
        rows = [
            ("UTI (dias)", tempos.get("uti_dias", {})),
            ("Pré-UTI (dias)", tempos.get("pre_uti_dias", {})),
            ("Pós-UTI (dias)", tempos.get("pos_uti_dias", {})),
            ("Ventilação (horas)", tempos.get("vm_horas", {})),
            ("CRRT (horas)", tempos.get("crrt_horas", {})),
        ]
        df_kpis = pd.DataFrame([
            {"KPI": nome, "Média": d.get("media", 0.0), "Mediana": d.get("mediana", 0.0), "P90": d.get("p90", 0.0)}
            for nome, d in rows
        ])
        df_kpis = df_kpis.melt(id_vars=["KPI"], var_name="Estatística", value_name="Valor")
        fig_kpis = grafico_barras(df_kpis, eixo_x="KPI", eixo_y="Valor", titulo="Distribuições de tempos")
        if fig_kpis:
            st.plotly_chart(fig_kpis, use_container_width=True)

        st.markdown("---")

        # --------- DESFECHOS ---------
        des = kpi.get("desfechos", {}) or {}
        linhas = [
            {"Desfecho": "Transferência", "Quantidade": pegar_seguro(des, ["transferencia_outro_hospital", "qtd"], 0),
             "Taxa": pegar_seguro(des, ["transferencia_outro_hospital", "taxa"], 0.0)},
            {"Desfecho": "Óbitos", "Quantidade": pegar_seguro(des, ["obitos", "qtd"], 0),
             "Taxa": pegar_seguro(des, ["obitos", "taxa"], 0.0)},
            {"Desfecho": "Alta Enfermaria", "Quantidade": pegar_seguro(des, ["altas_enfermaria", "qtd"], 0),
             "Taxa": pegar_seguro(des, ["altas_enfermaria", "taxa"], 0.0)},
        ]
        df_des = pd.DataFrame(linhas)
        g1, g2 = st.columns([2, 1])
        with g1:
            fig_des = grafico_barras(df_des, eixo_x="Desfecho", eixo_y="Quantidade", titulo="Destino da alta")
            if fig_des:
                st.plotly_chart(fig_des, use_container_width=True)
        with g2:
            st.dataframe(df_des)

        st.markdown("---")

        # --------- PATIENT-DAYS e UTILIZAÇÃO ---------
        pdays = kpi.get("paciente_day", {}) or {}

        cpd1, cpd2, cpd3, cpd4, cpd5 = st.columns(5)
        cpd1.metric("Patient Days", pdays.get("patient_days", 0))
        cpd2.metric("Vent Days", pdays.get("ventilator_days", 0))
        cpd3.metric("CVC Days", pdays.get("central_line_days", 0))
        cpd4.metric("Foley Days", pdays.get("foley_days", 0))
        cpd5.metric("Art-line Days", pdays.get("art_line_days", 0))

        # % pacientes ventilados (se disponível como taxa_vm)
        taxa_vm = float(pdays.get("taxa_vm", 0.0) or 0.0)
        dv1, dv2 = st.columns([1.2, 1])
        with dv1:
            st.markdown("#### % Pacientes ventilados")
            donut = grafico_donut_percentual("Ventilados", taxa_vm, "Não ventilados")
            st.plotly_chart(donut, use_container_width=True)
        with dv2:
            caixa_kpi(st, "Período", [
                ("Início", formatar_data_iso_br(pegar_seguro(kpi, ["periodo", "inicio"], ""))),
                ("Fim",    formatar_data_iso_br(pegar_seguro(kpi, ["periodo", "fim"], ""))),
            ])

        # Utilização (device-days / patient-days)
        util_rows = []
        for chave, rotulo in [
            ("utilizacao_cvc", "CVC-days / patient-days"),
            ("utilizacao_foley", "Foley-days / patient-days"),
            ("utilizacao_art_line", "Art-line-days / patient-days"),
        ]:
            u = pdays.get(chave, {}) or {}
            util_rows.append({"Indicador": rotulo, "Utilização": u.get("percentual", 0.0)})

        df_util = pd.DataFrame(util_rows)
        if not df_util.empty:
            fig_util = grafico_barras(df_util, eixo_x="Indicador", eixo_y="Utilização",
                                      titulo="Utilização de dispositivos", orientacao="h")
            if fig_util:
                fig_util.update_layout(xaxis_tickformat=".0%")
                st.plotly_chart(fig_util, use_container_width=True)
            st.dataframe(df_util)

        st.markdown("---")
        with st.expander("Ver JSON (debug)"):
            st.json(kpi)

    except HTTPError as e:
        st.error(f"Erro HTTP: {e} – {getattr(e.response, 'text', '')}")
    except Exception as e:
        st.error(f"Falha ao carregar KPI Gestão: {e}")
