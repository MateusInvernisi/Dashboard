import streamlit as st
import pandas as pd
import plotly.express as px  # Importando Plotly Express

def render_dispositivos(kpi: dict):
    
    st.markdown("## 🧪 Exposição e Uso de Dispositivos Invasivos")
    
    with st.expander("ℹ️ Como interpretar estes indicadores?"):
        st.markdown("""
            Este painel mede o quanto os pacientes estão expostos a dispositivos que aumentam o risco de infecção:
            * 1. Quantos dias cada dispositivo foi utilizado.
            * 2. O percentual de uso de cada dispositivo em relação ao total de dias de internação.
            
            **Pacientes-Dia** é a soma total dos dias de internação de todos os pacientes. Os cards mostram em quantos desses dias um dispositivo estava em uso.
        """) # Corrigi a formatação da sua lista

    disp = (kpi.get("dispositivos") or {})

    # --- Extração de dados ---
    utiliz_cvc      = disp.get("utilizacao_cvc", {}) or {}
    utiliz_foley    = disp.get("utilizacao_foley", {}) or {}
    utiliz_art      = disp.get("utilizacao_art_line", {}) or {}
    utiliz_sne      = disp.get("utilizacao_sne", {}) or {}
    utiliz_sng      = disp.get("utilizacao_sng", {}) or {}
    utiliz_dreno    = disp.get("utilizacao_dreno", {}) or {}
    utiliz_penrose  = disp.get("utilizacao_penrose", {}) or {}

    pacientes_dia = int(utiliz_cvc.get("patient_days") or 0)
    dias_cvc                = int(utiliz_cvc.get("cvc_days") or 0)
    dias_sonda_vesical    = int(utiliz_foley.get("foley_days") or 0)
    dias_linha_arterial   = int(utiliz_art.get("art_line_days") or 0)
    dias_sne                = int(utiliz_sne.get("sne_days") or 0)
    dias_sng                = int(utiliz_sng.get("sng_days") or 0)
    dias_dreno              = int(utiliz_dreno.get("dreno_days") or 0)
    dias_penrose            = int(utiliz_penrose.get("penrose_days") or 0)

    # --- MUDANÇA 1: Criar as duas colunas principais ---
    col_metrics, col_chart = st.columns([5,10])

    # --- Coluna 1: Métricas ---
    with col_metrics:
        st.markdown("#### Métricas de Tempo (Exposição)")
        c1, c2, c3 = st.columns(3)
        c1.metric("Pacientes-Dia", pacientes_dia)
        c2.metric("Dias de CVC", dias_cvc)
        c3.metric("Dias Sonda Vesical", dias_sonda_vesical)
        
        
        c5, c6, c7 = st.columns(3)
        c5.metric("Dias Sonda Nasoenteral", dias_sne)
        c6.metric("Dias Sonda Nasogástrica", dias_sng)
        c7.metric("Dias Dreno de Tórax", dias_dreno)
        

        c4, c8, c9 = st.columns(3)
        c4.metric("Dias Linha Arterial", dias_linha_arterial)
        c8.metric("Dias Dreno Penrose", dias_penrose)

    # --- Coluna 2: Gráfico ---
    with col_chart:
        # Verificação de segurança (agora dentro da coluna)
        if pacientes_dia <= 0:
            st.markdown("#### Taxa de Utilização por Dispositivo")
            st.info("Ainda não há pacientes-dia calculados para o período selecionado.")
            return # Podemos usar 'return' aqui pois as métricas na col_metrics já foram renderizadas

        # --- Preparação do DataFrame ---
        linhas = [
            { "Dispositivo": "Cateter Venoso Central", "Taxa": (dias_cvc / pacientes_dia) },
            { "Dispositivo": "Sonda Vesical", "Taxa": (dias_sonda_vesical / pacientes_dia) },
            { "Dispositivo": "Linha Arterial", "Taxa": (dias_linha_arterial / pacientes_dia) },
            { "Dispositivo": "Sonda Nasoenteral", "Taxa": (dias_sne / pacientes_dia) },
            { "Dispositivo": "Sonda Nasogástrica", "Taxa": (dias_sng / pacientes_dia) },
            { "Dispositivo": "Dreno de Tórax", "Taxa": (dias_dreno / pacientes_dia) },
            { "Dispositivo": "Dreno Penrose", "Taxa": (dias_penrose / pacientes_dia) },
        ]
        
        # Filtrar o DataFrame
        linhas_filtradas = [linha for linha in linhas if linha["Taxa"] > 0.001]

        if not linhas_filtradas:
            st.markdown("#### Taxa de Utilização por Dispositivo")
            st.info("Nenhum dispositivo com taxa de utilização significativa no período.")
            return

        df = pd.DataFrame(linhas_filtradas)
        df = df.sort_values(by="Taxa", ascending=False)

        st.markdown("#### Taxa de Utilização por Dispositivo")

        # --- MUDANÇA 2: Gráfico com cor única ---
        fig = px.bar(
            df,
            x="Dispositivo",
            y="Taxa",
            # title="...", # Removido, pois já temos o st.markdown
            # color="Dispositivo"  # <-- REMOVIDO para usar cor única
        )
        
        if fig:
            try:
                fig.update_layout(
                    yaxis_tickformat=".0%",
                    showlegend=False 
                )
                fig.update_traces(
                    texttemplate='%{y:.1%}',
                    textposition='outside',
                    hovertemplate="<b>%{x}</b><br>Taxa: %{y:.1%}<extra></extra>",
                    # --- MUDANÇA 3: Define a cor única ---
                    marker_color='#4C78A8' # Um tom de azul padrão e limpo
                )
            except Exception as e:
                print(f"Erro ao formatar gráfico de dispositivos: {e}")
                pass 
            
            st.plotly_chart(fig, use_container_width=True)