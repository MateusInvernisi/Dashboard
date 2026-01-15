import streamlit as st
from componentes.caixas import caixa_kpi
from util.formatacao import formatar_data_iso_br, dias_para_dias_horas

def render_header(dados: dict, setor_fallback: str | None = None):
    pac = (dados.get("paciente_info") or {})
    c1, c2, c3, c4 = st.columns(4)
    caixa_kpi(c1, " ", [
        ("Nome", pac.get("nome")),
        ("ID Internação", dados.get("id_internacao")),
        
    ])
    caixa_kpi(c2, " ", [
        ("Nascimento", pac.get("data_nascimento")),        
        ("ID Paciente", dados.get("id_paciente")),
    ])
    caixa_kpi(c3, " ", [
        ("Admissão", formatar_data_iso_br(dados.get("admissao_ts"))),
        ("Setor", dados.get("id_setor") or (setor_fallback or "-")),
    ])
    caixa_kpi(c4, " ", [
        ("Sexo", pac.get("sexo")),
        ("Internação", dias_para_dias_horas(dados.get("tempo_total_internacao_d", 0))),
    ])
