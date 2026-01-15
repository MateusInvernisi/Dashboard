import streamlit as st
import pandas as pd
import plotly.express as px  # Importar Plotly Express
import plotly.graph_objects as go
from typing import Optional

# --- NOVA FUNÇÃO DE GRÁFICO DE DONUT ---

def grafico_donut_desfechos(df: pd.DataFrame, label_col: str, value_col: str, titulo: str) -> Optional[go.Figure]:
    """
    Gera um gráfico de Donut (Rosca) moderno para distribuição de desfechos.
    """
    try:
        fig = px.pie(
            df,
            names=label_col,
            values=value_col,
            title=titulo,
            hole=0.45, # Define o buraco central, criando o Donut
            color_discrete_sequence=px.colors.qualitative.Plotly # Paleta de cores profissional
        )

        # Atualiza os traços (as fatias)
        fig.update_traces(
            textposition='inside',
            textinfo='percent', # Mostrar apenas o percentual (Taxa) dentro da fatia
            hovertemplate="<b>%{label}</b><br>Quantidade: %{value}<br>Percentual: %{percent}<extra></extra>",
            marker_line_width=1.5, # Adiciona uma fina linha branca entre as fatias
            marker_line_color='white'
        )

        # Atualiza o layout
        fig.update_layout(
            title={
                'text': titulo,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'family': 'Inter'}
            },
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text='Desfechos',
            legend=dict(
                orientation="v", # Legenda vertical
                yanchor="auto",
                y=0.5,
                xanchor="left",
                x=1.0 # Posiciona a legenda à direita, fora do gráfico
            )
        )
        return fig
    except Exception as e:
        st.error(f"Erro ao gerar gráfico donut: {e}")
        return None

def render_desfechos(kpi: dict):
    st.markdown("## 🧭 Desfechos das saídas no período")
    st.caption("Destinos de saída dos pacientes no período selecionado.")
    geral = (kpi.get("geral") or {})
    destinos = (geral.get("destino_alta") or [])
    destinos_g = (geral.get("destino_alta_granular") or [])

    def _pick(lista, chave):
        it = next((d for d in lista if (str(d.get("destino") or "").lower() == chave)), None)
        q = int((it or {}).get("quantidade") or 0)
        t = float((it or {}).get("percentual") or 0.0)
        return q, t

    if destinos_g:
        destinos = destinos_g

    linhas = []
    for key, label in [
        ("enfermaria",              "Alta para enfermaria"),
        ("domicilio",               "Alta para domicílio"),
        ("transferencia_outro_setor",   "Transferência para outro hospital"),
        ("transferencia_cti",           "Transferência para outro CTI"),
        ("transferencia_outro_hospital","Transferência para outro hospital"),
        ("obito",                  "Óbitos no setor"),
    ]:
        q, t = _pick(destinos, key)
        linhas.append({"Desfecho": label, "Quantidade": q, "Taxa": t})

    df = pd.DataFrame(linhas)
    df = df[df["Quantidade"] > 0]

    if df.empty:
        st.info("Nenhum desfecho registrado no período.")
        return
    
    fig_donut = grafico_donut_desfechos(
        df,
        label_col="Desfecho",
        value_col="Quantidade",
        titulo="Distribuição de Saídas por Desfecho"
    )

    if fig_donut:
        st.plotly_chart(fig_donut, use_container_width=True)