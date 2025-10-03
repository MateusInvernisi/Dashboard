# -*- coding: utf-8 -*-
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
from requests.exceptions import HTTPError

# Shim para imports a partir de 'streamlit/'
_here = Path(__file__).resolve()
_streamlit_dir = _here.parent.parent
if str(_streamlit_dir) not in sys.path:
    sys.path.append(str(_streamlit_dir))

# Serviços de API e componentes/úteis
from servicos.api import carregar_setores, listar_ids_internados, obter_kpi_paciente
from componentes.caixas import caixa_kpi
from util.formatacao import formatar_data_iso_br, dias_para_dias_horas

st.subheader("KPI Paciente (visão individual)")

# ---------------------------
# Escolha do setor
# ---------------------------
with st.sidebar:
    st.markdown("### Seleção")
    setores = carregar_setores()
    if not setores:
        st.error("Não há setores disponíveis.")
        st.stop()

    labels = [(s.get("nome") or s["id_setor"]) for s in setores]
    mapa = { (s.get("nome") or s["id_setor"]) : s["id_setor"] for s in setores }
    label = st.selectbox("Setor", labels, index=0)
    setor = mapa[label]

    # ---------------------------
    # Lista de internações (apenas IDs)
    # ---------------------------
    try:
        ids = listar_ids_internados(setor)
    except HTTPError as e:
        st.error(f"Erro HTTP ao listar pacientes internados: {e} – {getattr(e.response, 'text', '')}")
        ids = []
    except Exception as e:
        st.error(f"Erro ao listar pacientes internados: {e}")
        ids = []

    if not ids:
        st.info("Nenhum paciente internado encontrado neste setor neste momento.")
        st.stop()

    id_escolhido = st.selectbox("ID da internação", ids, index=0)
    carregar = st.button("Carregar KPI do paciente", type="primary")

# ---------------------------
# KPI do paciente selecionado
# ---------------------------
if carregar and id_escolhido:
    try:
        dados = obter_kpi_paciente(id_escolhido)

        c1, c2, c3 = st.columns(3)
        caixa_kpi(c1, "Identificação", [
            ("ID Internação", dados.get("id_internacao")),
            ("ID Paciente", dados.get("id_paciente")),
            ("Setor", dados.get("id_setor") or setor),
            ("Admissão", formatar_data_iso_br(dados.get("admissao_ts"))),
            ("Alta", formatar_data_iso_br(dados.get("alta_ts"))),
            ("Status", dados.get("status")),
        ])
        caixa_kpi(c2, "Tempo total", [
            ("Internação", dias_para_dias_horas(dados.get("tempo_total_internacao_d", 0))),
        ])

        vent = (dados.get("ventilacao") or {})
        caixa_kpi(c3, "Ventilação", [
            ("Tempo total (dias)", dias_para_dias_horas(vent.get("tempo_total_d", 0))),
            ("T até 1ª intubação (h)", vent.get("tempo_ate_primeira_intubacao_h") or 0),
            ("Reintubação 48h", "Sim" if vent.get("reintubacao_48h_flag") else "Não"),
        ])

        # Dispositivos (se vierem)
        disp = (dados.get("dispositivos") or {})
        linhas_disp = []
        for nome_disp, periodos in disp.items():
            for p in (periodos or []):
                linhas_disp.append({
                    "dispositivo": nome_disp,
                    "inicio": p.get("inicio"),
                    "fim": p.get("fim"),
                    "fonte_fim": p.get("fonte_fim", "")
                })
        df_disp = pd.DataFrame(linhas_disp)
        if not df_disp.empty:
            st.markdown("#### Dispositivos (períodos)")
            st.dataframe(df_disp, use_container_width=True)

        # Antibióticos (se vier)
        ab = (dados.get("antibioticos") or {})
        df_dot = pd.DataFrame(ab.get("dot_por_antibiotico") or [])
        if not df_dot.empty:
            st.markdown("#### Antibioticoterapia (DOT)")
            st.dataframe(df_dot.sort_values("dot_dias", ascending=False), use_container_width=True)

        # Labs (se vier)
        labs = (dados.get("labs") or {})
        ult = (labs.get("ultimos") or {})
        if ult:
            df_ult = pd.DataFrame([
                {"exame": k, "valor": v.get("valor"), "unidade": v.get("unidade"),
                 "flag": v.get("flag"), "data": v.get("data")}
                for k, v in ult.items()
            ])
            if not df_ult.empty:
                st.markdown("#### Exames (últimos valores)")
                st.dataframe(df_ult, use_container_width=True)

        with st.expander("Ver JSON (debug)"):
            st.json(dados)

    except HTTPError as e:
        st.error(f"Erro HTTP: {e} – {getattr(e.response, 'text', '')}")
    except Exception as e:
        st.error(f"Falha ao carregar KPI Paciente: {e}")
