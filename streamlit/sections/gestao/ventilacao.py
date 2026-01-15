import streamlit as st
import pandas as pd
import plotly.express as px  # Importando Plotly Express

def render_ventilacao(kpi: dict):
    # Título mais claro e amigável
    st.subheader("🌬️ Indicadores de Ventilação Mecânica")

    # --- MUDANÇA: Adicionando um expander completo de explicações ---
    with st.expander("ℹ️ Como interpretar este painel? "):
        st.markdown("""
            Este painel analisa o uso da Ventilação Mecânica na unidade, focando em:
            1.  **Eventos:** Quantas intubações ocorreram e quantos pacientes já chegaram intubados.
            2.  **Tempos:** Quanto tempo se levou para intubar e quanto tempo os pacientes ficaram em VM.
            3.  **Taxas:** Qual a proporção de pacientes ventilados e quantos precisaram ser reintubados.
        """)


    # --- Extração de Dados ---
    geral = (kpi.get("geral", {}) or {})
    disp = (kpi.get("dispositivos", {}) or {})
    intub = (disp.get("tempo_ate_intubacao_h", {}) or {})
    ventp = (disp.get("tempo_ventilacao_no_periodo", {}) or {})
    
    # --- MUDANÇA: Extraindo dados de reintubação e proporção de ventilação ---
    reintub_data = geral.get("reintubacao_48h", {})
    prop_vent_data = disp.get("proporcao_pacientes_ventilados", {})

    taxa_reintub = float(reintub_data.get("taxa", 0.0))
    taxa_vent_pac = float(prop_vent_data.get("percentual", 0.0))


    # --- Métricas Principais ---
    st.markdown("##### Métricas Principais de Ventilação")
    
    # --- MUDANÇA: Métricas ajustadas (Mediana removida) e com legendas (help) ---
    vi1, vi2, vi3 = st.columns(3)
    vi1.metric(
        "Total de Intubações", 
        int(intub.get("quantidade_intubados", 0) or 0),
        help="O número total de pacientes que foram intubados na unidade durante o período."
    )
    vi2.metric(
        "Intubados desde o Iníco", 
        int(intub.get("quantidade_zero_h", 0) or 0),
        help="Pacientes que já chegaram na unidade intubados (tempo '0' para intubação)."
    )
    vi3.metric(
        "P90 até Intubação (h)", 
        f"{float(intub.get('p90_h') or 0):.0f} h",
        help="90% dos pacientes foram intubados antes deste tempo (em horas)."
    )
    
    # --- MUDANÇA: Novas métricas de Taxa ---
    st.markdown("##### Taxas de Ventilação")
    vr1, vr2 = st.columns(2)
    vr1.metric(
        "Taxa de Pacientes Ventilados",
        f"{taxa_vent_pac:.1%}",
        help="Proporção de pacientes que usaram VM em algum momento, em relação ao total de pacientes na unidade."
    )
    vr2.metric(
        "Taxa de Reintubação (48h)",
        f"{taxa_reintub:.1%}",
        help="Proporção de pacientes que precisaram ser intubados novamente em menos de 48h após a extubação."
    )

    st.divider() # Adiciona um separador visual

    # --- Gráficos Estatísticos ---
    st.markdown("##### Análise Estatística dos Tempos de Ventilação")
    col_v1, col_v2 = st.columns(2)

    # Gráfico 1: Tempo até Intubação
    with col_v1:
        # --- MUDANÇA: Mediana removida ---
        data_intub = {
            "Estatística": ["Média", "P90"],
            "Valor (h)": [
                float(intub.get("media_h") or 0.0),
                float(intub.get("p90_h") or 0.0)
            ]
        }
        df_intub = pd.DataFrame(data_intub)
        
        fig_intub = px.bar(
            df_intub,
            x="Estatística",
            y="Valor (h)",
            color="Estatística",  # Uma cor para cada barra
            title="Tempo até a 1ª Intubação (Horas)",
            # text_auto=True # Removido para customizar
        )
        
        # --- MUDANÇA: Legenda com 1 casa decimal e 'h' de horas ---
        fig_intub.update_traces(
            texttemplate='%{y:.1f}h', 
            textposition='outside'
        )
        fig_intub.update_layout(showlegend=False) 
        
        st.plotly_chart(fig_intub, use_container_width=True)
        st.caption("Comparativo de média e P90 para o tempo até a primeira intubação.")

    # Gráfico 2: Duração da Ventilação
    with col_v2:
        # --- MUDANÇA: Mediana removida ---
        data_vent = {
            "Estatística": ["Média", "P90"],
            "Valor (dias)": [
                float(ventp.get("media_d") or 0.0),
                float(ventp.get("p90_d") or 0.0)
            ]
        }
        df_vent = pd.DataFrame(data_vent)
        
        fig_vent = px.bar(
            df_vent,
            x="Estatística",
            y="Valor (dias)",
            color="Estatística",
            title="Duração da Ventilação (Dias)",
            # text_auto=True # Removido para customizar
        )
        
        # --- MUDANÇA: Legenda com 1 casa decimal e 'd' de dias ---
        fig_vent.update_traces(
            texttemplate='%{y:.1f}d', 
            textposition='outside'
        )
        fig_vent.update_layout(showlegend=False)
        
        st.plotly_chart(fig_vent, use_container_width=True)
        st.caption("Comparativo de média e P90 para a duração total da ventilação.")