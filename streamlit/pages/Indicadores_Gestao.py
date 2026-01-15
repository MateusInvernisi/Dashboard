import sys
from pathlib import Path
from datetime import date, timedelta
import streamlit as st
from requests.exceptions import HTTPError
from util.altair_locale import enable_pt_locale
from servicos.api import obter_kpi_gestao, carregar_setores
from sections.gestao.visao_geral import render_visao_geral
from sections.gestao.permanencia import render_permanencia
from sections.gestao.desfechos import render_desfechos
from sections.gestao.qualidade import render_qualidade
from sections.gestao.dispositivos import render_dispositivos
from sections.gestao.ventilacao import render_ventilacao
from servicos.auth import ensure_login, logout

def aplicar_tema_pastel_gestao():
    st.markdown("""
    <style>
      /* Fundo geral suave */
      body {
        background: #f5f7fb;
      }

      /* Títulos principais */
      h1, h2, h3 {
        font-weight: 600;
        color: #1f2933;
      }

      /* Subtítulos / legendas */
      .stCaption, p {
        color: #4b5563;
      }

      /* Cartões de métricas */
      [data-testid="stMetric"] {
        background: #ffffff;
        border-radius: 18px;
        padding: 12px 16px;
        box-shadow: 0 10px 25px rgba(15,23,42,0.08);
      }

      [data-testid="stMetric"] > div:nth-child(1) {
        color: #6b7280; /* label */
        font-size: 0.85rem;
      }

      [data-testid="stMetric"] > div:nth-child(2) {
        font-size: 1.35rem;  /* valor */
        font-weight: 700;
      }

      /* Gráficos: diminuir espaço extra */
      .stPlotlyChart {
        padding: 6px 0 !important;
      }
    </style>
    """, unsafe_allow_html=True)


def aplicar_tema_pastel_gestao():
    st.markdown("""
    <style>
      /* Fundo geral suave */
      body {
        background: #f5f7fb;
      }

      /* Títulos principais */
      h1, h2, h3 {
        font-weight: 600;
        color: #1f2933;
      }

      /* Subtítulos / legendas */
      .stCaption, p {
        color: #4b5563;
      }

      /* Cartões de métricas */
      [data-testid="stMetric"] {
        background: #ffffff;
        border-radius: 18px;
        padding: 12px 16px;
        box-shadow: 0 10px 25px rgba(15,23,42,0.08);
      }

      [data-testid="stMetric"] > div:nth-child(1) {
        color: #6b7280; /* label */
        font-size: 0.85rem;
      }

      [data-testid="stMetric"] > div:nth-child(2) {
        font-size: 1.35rem;  /* valor */
        font-weight: 700;
      }

      /* Gráficos: diminuir espaço extra */
      .stPlotlyChart {
        padding: 6px 0 !important;
      }
    </style>
    """, unsafe_allow_html=True)

# ================= CSS SOMENTE PARA O CARD =================
st.markdown("""
<style>
.section-card{
  background: rgba(255,255,255,0.92);
  border: 1px solid rgba(15,23,42,0.06);
  border-radius: 16px;
  box-shadow: 0 6px 22px rgba(2,6,23,0.08);
  padding: 20px 22px;
}
</style>
""", unsafe_allow_html=True)

ensure_login()


enable_pt_locale()
st.subheader("Indicadores de Gestão por Setor — Período Selecionado")

with st.sidebar:
    st.markdown("### Filtros")
    try:
        itens = carregar_setores()
    except Exception as e:
        st.error(f"Falha ao carregar setores: {e}")
        itens = []
    if not itens:
        st.warning("Nenhum setor encontrado."); st.stop()

    if isinstance(itens[0], dict):
        labels = [(it.get("nome") or it["id_setor"]) for it in itens]
        mapa = {(it.get("nome") or it["id_setor"]): it["id_setor"] for it in itens}
    else:
        labels = [str(x) for x in itens]
        mapa = {lbl: lbl for lbl in labels}

    rotulo = st.selectbox("Setor", labels, index=0)
    setor = mapa[rotulo]
    inicio = st.date_input("Início", value=date.today()-timedelta(days=30), format="DD-MM-YYYY")
    fim    = st.date_input("Fim",    value=date.today(),               format="DD-MM-YYYY")
    inicio_str, fim_str = inicio.strftime("%Y-%m-%d"), fim.strftime("%Y-%m-%d")
    executar = st.button("Atualizar", type="primary")

if executar:
    aplicar_tema_pastel_gestao()
    aplicar_tema_pastel_gestao()

    try:
        kpi = obter_kpi_gestao(setor, inicio_str, fim_str, persistir=True)

        render_visao_geral(kpi); st.markdown("---")
        render_permanencia(kpi); st.markdown("---")
        col1,  col2 = st.columns([8,6])
        with col1:
          render_qualidade(kpi)
        with col2:
          render_desfechos(kpi)
        
        st.markdown("---")
        render_dispositivos(kpi);st.markdown("---")

        render_ventilacao(kpi)

        st.markdown("---") # Adiciona uma linha separadora
        st.subheader("Dados JSON (kpi) - Validação")
        st.json(kpi)


    except HTTPError as e:
        st.error(f"Erro HTTP: {e} – {getattr(e.response, 'text', '')}")
    except Exception as e:
        st.error(f"Falha ao carregar KPI Gestão: {e}")


# --- Rodapé fixo com o botão "Sair" no fim da sidebar ---
st.markdown("""
<style>
/* transforma o conteúdo da sidebar em um flex container em coluna */
section[data-testid="stSidebarContent"] {
    display: flex;
    flex-direction: column;
    height: 100%;
}

/* empurra o footer para o rodapé */
section[data-testid="stSidebarContent"] .logout-footer {
    margin-top: auto;             /* <-- mágico: vai pro fim */
    padding-top: 12px;
    border-top: 1px solid rgba(255,255,255,0.12);
}

/* largura total do botão no footer */
section[data-testid="stSidebarContent"] .logout-footer button {
    width: 100%;
}
</style>
""", unsafe_allow_html=True)

# bloco de rodapé (sempre no fim da sidebar)
st.sidebar.markdown('<div class="logout-footer">', unsafe_allow_html=True)
st.sidebar.button("🔒 Sair", on_click=logout, use_container_width=True)
st.sidebar.markdown('</div>', unsafe_allow_html=True)
