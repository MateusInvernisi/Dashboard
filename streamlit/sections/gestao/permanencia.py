import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go  # Import 'go' para a anotação de tipo
from typing import Optional

# --- FUNÇÃO DE GERAÇÃO DE GRÁFICO MODERNIZADA ---
# Eu movi a função moderna para dentro deste arquivo.
# Você também pode movê-la para o seu 'componentes/graficos.py' se preferir.

def grafico_barras_moderno(df: pd.DataFrame, eixo_x: str, eixo_y: str, titulo: str) -> Optional[go.Figure]:
    """
    Gera um gráfico de barras horizontal moderno e limpo usando Plotly Express.
    """
    try:
        # Cria o gráfico de barras, usando orientação horizontal ('h') e customizando cores
        fig = px.bar(
            df,
            x=eixo_y,                   # O valor (eixo Y na vertical) vai para o Eixo X
            y=eixo_x,                   # A estatística (eixo X na horizontal) vai para o Eixo Y
            orientation='h',            # Define o gráfico como horizontal
            title=titulo,
            color=eixo_x,               # Colore as barras com base na estatística (Média/P90)
            color_discrete_sequence=['#4C78A8', '#E45756'], # Cores modernas (azul e vermelho)
            text=eixo_y,                # Exibe o valor do lado de cada barra
        )

        # Configurações de layout para um visual moderno
        fig.update_layout(
            # Título centralizado
            title={
                'text': titulo,
                'x': 0.5,
                'xanchor': 'center',
                'yanchor': 'top',
                'font': {'size': 16, 'family': 'Inter'} # Tamanho ligeiramente menor para colunas
            },
            # Remove o fundo do gráfico para um look limpo
            plot_bgcolor='rgba(0,0,0,0)', # Fundo transparente
            paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=10, r=10, t=50, b=10),
            height=250 # Altura fixa ideal para poucos itens em colunas
        )

        # Configurações dos eixos
        fig.update_xaxes(
            title_text='Valor (Dias)',  # Título do Eixo X
            showgrid=True,              # Mostrar linhas de grade
            gridcolor='#EBEBEB',        # Cor suave para as grades
            zeroline=False              # Remover linha zero
        )

        fig.update_yaxes(
            title_text='',              # Remove o título do Eixo Y (a estatística já está lá)
            autorange="reversed",       # Garante que a Média fique no topo se necessário
            showgrid=False
        )

        # Configuração do texto de anotação (valores)
        fig.update_traces(
            texttemplate='%{text:.2f}d', # Formato do texto em cada barra (mais curto)
            textposition='outside',         # Coloca o valor fora da barra
            marker_line_width=0             # Remove bordas
        )

        return fig

    except Exception as e:
        st.error(f"Erro ao gerar o gráfico: {e}")
        return None

# --- SEU CÓDIGO ORIGINAL (MODIFICADO PARA USAR O NOVO GRÁFICO) ---

def render_permanencia(kpi: dict):
    st.markdown("<h2 style='text-align: center;'>🏥 Tempo de permanência no setor </h2>", unsafe_allow_html=True)

    geral = (kpi.get("geral", {}) or {})

    los_per = geral.get("los_periodo_setor", {}) or {}
    los_alt = geral.get("los_por_alta_no_periodo", {}) or {}

    los_per_media = float(los_per.get("media_d") or 0.0)
    los_per_p90   = float(los_per.get("p90_d") or 0.0)

    los_alt_media = float(los_alt.get("media_d") or 0.0)
    los_alt_p90   = float(los_alt.get("p90_d") or 0.0)

    col_1, space,  col_2 = st.columns([5,1,5])

    with col_1:
        st.caption("""
            <b>Permanência Média (Geral)</b><br>
            Tempo médio de internação de <i>todos</i> os pacientes que passaram pelo setor no período,
            incluindo os que ainda estão internados.
            """,
            unsafe_allow_html=True)
        st.markdown("#### LOS no período (dias)")
        c1, c2 = st.columns(2)
        c1.metric("Média de dias", f"{los_per_media:.1f}")
        c2.metric("P90 (90% dos pacientes)", f"{los_per_p90:.1f}")

        df1 = pd.DataFrame([
            {"Estatística": "Média", "Valor": los_per_media},
            {"Estatística": "P90",   "Valor": los_per_p90},
        ])
        
        # --- ALTERAÇÃO AQUI ---
        # Trocando 'grafico_barras' por 'grafico_barras_moderno'
        fig1 = grafico_barras_moderno(df1, eixo_x="Estatística", eixo_y="Valor",
                                      titulo="Permanência no período")
        if fig1:
            st.plotly_chart(fig1, use_container_width=True)

    with col_2:
        st.caption("""
            <b>Permanência Média (Altas/Saídas)</b><br>
            Tempo médio de internação <i>apenas</i> dos pacientes que tiveram saída
            (alta ou óbito) no período selecionado.
            """,
            unsafe_allow_html=True)
        st.markdown("#### LOS até a alta (dias)")
        c3, c4 = st.columns(2)
        c3.metric("Média de dias", f"{los_alt_media:.1f}")
        c4.metric("P90 (90% dos pacientes)", f"{los_alt_p90:.1f}")

        df2 = pd.DataFrame([
            {"Estatística": "Média", "Valor": los_alt_media},
            {"Estatística": "P90",   "Valor": los_alt_p90},
        ])

        # --- ALTERAÇÃO AQUI ---
        # Trocando 'grafico_barras' por 'grafico_barras_moderno'
        fig2 = grafico_barras_moderno(df2, eixo_x="Estatística", eixo_y="Valor",
                                      titulo="Permanência até a alta")
        if fig2:
            st.plotly_chart(fig2, use_container_width=True)