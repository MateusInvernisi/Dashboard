import time
import requests
import streamlit as st
from servicos.auth import is_authenticated, login, logout, API_BASE

st.markdown("""
<style>
.badge {
  display: inline-flex;              
  align-items: center;
  justify-content: center;
  background: #cbf3ff;                
  color: #000000;                     
  border: none;                      
  border-radius: 50%;                
  width: 70px;                        
  height: 60px;                       
  font-size: 0.78rem;                
  font-weight: 600;
  margin: 4px 20px 4px 0;              
  box-shadow: 0 2px 6px rgba(0,0,0,0.15);
  transition: transform 0.2s ease-in-out;
}
.badge:hover {
  transform: scale(1.1);
  background: #0d3a77;               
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

# Mostra versão da API (se disponível)
try:
    r = requests.get(f"{API_BASE}/health", timeout=3)
    versao = r.headers.get("X-API-Version")
    if versao:
        st.sidebar.markdown(f"<small><i>Versão da API: {versao}</i></small>", unsafe_allow_html=True)
except Exception:
    pass

col1, col2, col3 = st.columns([1, 2, 1])

if not is_authenticated():
     
     with col2: 
        st.title("Dashboard Hospitalar Analítico")
        st.markdown("### 🔐 Autenticar-se")
        with st.form("login_form_home", clear_on_submit=False):
            u = st.text_input("Usuário")
            p = st.text_input("Senha", type="password")
            ok = st.form_submit_button("Entrar", type="primary")

        if ok:
            if login(u, p):
                st.success("Login efetuado!")
                st.rerun()
            else:
                st.error(st.session_state.get("last_error", "Usuário ou senha inválidos."))
else:   

    from pathlib import Path
    import base64

    def css_bg_from_png(path: str) -> str:
        b64 = base64.b64encode(Path(path).read_bytes()).decode()
        return f"background-image: url('data:image/png;base64,{b64}');"

    bg_rule = css_bg_from_png("assets/home.jpg")  # use barra normal!

    st.markdown(f"""
    <style>
    .tech-stripe {{
    height: 56px;
    border-radius: 999px;
    margin: 8px 0 18px 0;
    {bg_rule}
    background-size: cover;
    background-repeat: no-repeat;
    background-position: center;
    border: 1px solid rgba(255,255,255,0.18);
    box-shadow: 0 4px 18px rgba(0,0,0,0.20) inset, 0 2px 6px rgba(0,0,0,0.15);
    }}
    </style>
    """, unsafe_allow_html=True)

    # ====== Parâmetro opcional: imagem do hero ======
    bemVindo_imagem = 'assets/hero_hospital.png'
    
    # ====== HERO ======
    with st.container():
        c1, c2 = st.columns([1.25, 1])

        # >>> HERO (TEXTO) DENTRO DO CARD <<<
        with c1:
            st.markdown("""
            <div class="section-card">
              <h4>🏥 Painel Analítico - Indicadores Hospitalares</h4>
              <p><b>Visualize, compare e acompanhe</b> indicadores clínicos e de gestão em tempo real.<br>
              Este painel integra <b>exames laboratoriais</b>, <b>uso de antibióticos</b> e <b>ventilação</b>,
              além de uma visão <b>setorial consolidada</b> por período.</p>

              <div>
                <span class="badge">Gestão</span>
                <span class="badge">Paciente</span>
                <span class="badge">Laboratório</span>
                <span class="badge">Fármacos</span>
                <span class="badge">Dispositivos</span>
                <span class="badge">Ventilação</span>
              </div>

              <p class="muted" style="margin-top:8px">Use a barra lateral para acessar <i>Gestão</i> ou <i>Paciente</i>.</p>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            if bemVindo_imagem:
                st.image(bemVindo_imagem, use_container_width=True)
            else:
                # Placeholder simpático quando não há imagem
                st.markdown("##### ")
                st.markdown("###### ")

    # ====== VITRINE DE DESTAQUES ======
    c1, c2, = st.columns(2)

    # >>> GESTÃO DENTRO DO CARD <<<
    with c1:
        st.markdown('<div class="tech-stripe"></div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="section-card">
          <h3>📈 Gestão</h3>
          <p class='muted'>Indicadores consolidados por setor e período. Compare tendências e entenda variações.</p>
        </div>
        """, unsafe_allow_html=True)

    # >>> PACIENTE DENTRO DO CARD <<<
    with c2:
        st.markdown('<div class="tech-stripe"></div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="section-card">
          <h3>🧪 Paciente</h3>
          <p class='muted'>Resumo clínico por internação: exames, antibióticos, dispositivos e ventilação.</p>
        </div>
        """, unsafe_allow_html=True)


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
