# sections/gestao/visao_geral.py
import streamlit as st

def render_visao_geral(kpi: dict):
    st.markdown("## 📊 Visão geral do período")
    st.caption("Resumo das internações que tiveram passagem pelo setor no período selecionado.")

    c0, c1, c2 = st.columns(3)
    
    c0.metric("Total de internações", int(kpi.get("contagem_internacoes", 0)))

    los = (kpi.get("geral", {}) or {}).get("los_periodo_setor", {}) or {}
    _to_float = lambda x: float(x or 0)
    c1.metric("Duração média da permanência no setor dentro da janela definida", f"{_to_float(los.get('media_d')):.1f}")
    c2.metric("Número de dias que 90% das internações não passam", f"{_to_float(los.get('p90_d')):.1f}")
