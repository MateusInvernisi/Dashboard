from pathlib import Path
import sys, streamlit as st
from requests.exceptions import HTTPError
from util.altair_locale import enable_pt_locale
from servicos.api import carregar_setores, listar_ids_internados, obter_kpi_paciente
from sections.paciente.header import render_header
from sections.paciente.ventilacao import render_ventilacao
from sections.paciente.antibioticos import render_antibioticos
from sections.paciente.labs import render_exames_do_dia, render_series, render_ultimos
from sections.paciente.dispositivos import render_dispositivos
from servicos.auth import ensure_login, logout
from streamlit.components.v1 import html as _html

def forcar_layout_compacto(pad_y: int = 6, pad_x: int = 16, hide_header: bool = True):
    """Encolhe padding do corpo/side/header e reaplica após qualquer re-render."""
    key = "_layout_compacto_injetado"
    if st.session_state.get(key):
        return
    st.session_state[key] = True

    # Fallback CSS (caso o JS não rode)
    st.markdown(f"""
    <style>
      div[data-testid="stMainBlockContainer"],
      section[data-testid="stMain"] > div.block-container,
      .block-container {{
        padding: {pad_y}px {pad_x}px !important;
      }}
      section[data-testid="stSidebar"] > div {{
        padding-top: {pad_y}px !important;
        padding-bottom: {pad_y}px !important;
      }}
    </style>
    """, unsafe_allow_html=True)

    # JS: aplica inline + 'important' e reaplica em cada mutação do DOM
    _html(f"""
    <script>
    (function() {{
      const PADY = {pad_y}, PADX = {pad_x}, HIDE = {str(hide_header).lower()};

      function apply() {{
        const doc = window.parent.document;

        const main = doc.querySelector("div[data-testid='stMainBlockContainer']");
        if (main) {{
          main.style.setProperty('padding-top',    PADY + 'px', 'important');
          main.style.setProperty('padding-bottom', PADY + 'px', 'important');
          main.style.setProperty('padding-left',   PADX + 'px', 'important');
          main.style.setProperty('padding-right',  PADX + 'px', 'important');
        }}

        const bc = doc.querySelector("section[data-testid='stMain'] > div.block-container");
        if (bc) {{
          bc.style.setProperty('padding', PADY + 'px ' + PADX + 'px', 'important');
        }}

        const sidebar = doc.querySelector("section[data-testid='stSidebar'] > div");
        if (sidebar) {{
          sidebar.style.setProperty('padding-top',    PADY + 'px', 'important');
          sidebar.style.setProperty('padding-bottom', PADY + 'px', 'important');
        }}

        const header = doc.querySelector("header[data-testid='stHeader']");
        if (header) {{
          if (HIDE) {{
            header.style.setProperty('display', 'none', 'important');
          }} else {{
            header.style.setProperty('height', '36px', 'important');
          }}
        }}
      }}

      // Aplica agora e sempre que o DOM mudar (tabs, navegação, reruns)
      apply();
      new MutationObserver(apply).observe(window.parent.document.body, {{ subtree: true, childList: true }});
      window.addEventListener('load', apply);
      window.addEventListener('hashchange', apply);
    }})();
    </script>
    """, height=0)

ensure_login()
st.set_page_config(page_title="KPI Paciente", page_icon="🧑‍⚕️", layout="wide", initial_sidebar_state="expanded")
forcar_layout_compacto(pad_y=6, pad_x=16, hide_header=True)
enable_pt_locale()

# ======== Sidebar ========
with st.sidebar:
    st.markdown("### Seleção")
    setores = carregar_setores()
    if not setores:
        st.error("Não há setores disponíveis."); st.stop()
    labels = [(s.get("nome") or s["id_setor"]) for s in setores]
    mapa   = {(s.get("nome") or s["id_setor"]): s["id_setor"] for s in setores}
    label  = st.selectbox("Setor", labels, index=0)
    setor  = mapa[label]

    try:
        ids = listar_ids_internados(setor)
    except Exception as e:
        st.error(f"Falha ao listar internados: {e}"); ids = []
    if not ids:
        st.info("Nenhum paciente internado neste setor."); st.stop()

    id_escolhido = st.selectbox("ID da internação", ids, index=0)
    carregar = st.button("Carregar KPI do paciente", type="primary")

# ======== Conteúdo ========
if carregar and id_escolhido:
    try:
        dados = obter_kpi_paciente(id_escolhido)

        # cabeçalho
        render_header(dados, setor_fallback=setor)
        st.markdown("---")

        # abas
        tab_labs, tab_atb, tab_disp, tab_vent = st.tabs([
            "🧪 Laboratórios", "💊 Antibióticos", "🩺 Dispositivos", "🫁 Ventilação"
        ])

        with tab_vent:
            render_ventilacao(dados)

        with tab_atb:
            render_antibioticos(dados)

        with tab_labs:
            labs = (dados.get("labs") or {})
            render_exames_do_dia(labs.get("do_dia") or [])
            col1, col2, = st.columns([1,1])
            with col1:
                render_ultimos(labs.get("ultimos") or {})                

            with col2:
                series_blob = labs.get("series_ultimos7") or {}    
                if not series_blob:
                    series_blob = (labs.get("series") or {}).get("series_ultimos7") or {}
                    render_series(series_blob, labs_meta=labs.get("exames"), ultimos=labs.get("ultimos"))

        with tab_disp:
            render_dispositivos(dados)
        
        st.markdown("---") # Adiciona uma linha separadora
        st.subheader("Dados JSON (kpi) - Validação")
        st.json(dados)

    except HTTPError as e:
        st.error(f"Erro HTTP: {e} – {getattr(e.response, 'text', '')}")
    except Exception as e:
        st.error(f"Falha ao carregar KPI Paciente: {e}")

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