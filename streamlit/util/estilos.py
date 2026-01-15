# ===== Card bonito + correção de overflow/sombra em colunas/abas =====
from contextlib import contextmanager
import streamlit as st

st.markdown("""
<style>
/* 1) Desativa clipping em contêineres que costumam cortar sombra */
section.main .block-container,
div[data-testid="stVerticalBlock"],
div[data-testid="stVerticalBlock"] > div,
div[data-testid="column"],
div[data-testid="stTabs"],
div[data-testid="stTabs"] > div,
div[data-testid="stTabContent"],
div[role="tabpanel"],
div.element-container {
  overflow: visible !important;
}

/* 2) Visual do card aplicado no wrapper nativo do border=True */
div[data-testid="stVerticalBlockBorderWrapper"]{
  background: #ffffff !important;
  border: 1px solid #eaf0fb !important;
  border-radius: 20px !important;
  box-shadow: 0 18px 40px rgba(15,23,42,.12), 0 4px 10px rgba(15,23,42,.08) !important;
  padding: 24px 26px !important;
  background-image:
    radial-gradient(1200px 300px at 8% 0%, rgba(16,110,233,.06), transparent 55%),
    radial-gradient(800px 220px at 92% -8%, rgba(6,148,162,.05), transparent 55%) !important;
  background-blend-mode: normal, normal;
  /* fallback se algum ancestor ainda clipar */
  filter: drop-shadow(0 10px 22px rgba(15,23,42,0.10));
}

/* Espaço entre cards */
div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stVerticalBlockBorderWrapper"]) {
  margin-bottom: 1.1rem !important;
}

/* Títulos/textos dentro do card */
div[data-testid="stVerticalBlockBorderWrapper"] h1,
div[data-testid="stVerticalBlockBorderWrapper"] h2,
div[data-testid="stVerticalBlockBorderWrapper"] h3{
  margin-top: 0 !important; margin-bottom: .6rem !important;
  color: #0f172a !important; letter-spacing: .2px;
}
div[data-testid="stVerticalBlockBorderWrapper"] p,
div[data-testid="stVerticalBlockBorderWrapper"] .stCaption{ color:#334155 !important; }

/* 3) Modo alternativo: cartão via <div class="elev-card"> dentro do container */
.elev-card{
  position: relative;
  background: #ffffff;
  border: 1px solid #eaf0fb;
  border-radius: 20px;
  padding: 24px 26px;
  box-shadow: 0 18px 40px rgba(15,23,42,.12), 0 4px 10px rgba(15,23,42,.08);
  background-image:
    radial-gradient(1200px 300px at 8% 0%, rgba(16,110,233,.06), transparent 55%),
    radial-gradient(800px 220px at 92% -8%, rgba(6,148,162,.05), transparent 55%);
}
</style>
""", unsafe_allow_html=True)


@contextmanager
def card(html_fallback: bool = False):
    """
    Card confiável.
    - Padrão: usa st.container(border=True) (bonito e sem vazar).
    - Se a sombra continuar sem aparecer na sua build, passe html_fallback=True
      para renderizar um <div class="elev-card"> dentro do container.
    """
    try:
        c = st.container(border=True)   # Streamlit >= 1.31
    except TypeError:
        c = st.container()

    if not html_fallback:
        with c:
            yield
    else:
        with c:
            st.markdown('<div class="elev-card">', unsafe_allow_html=True)
            try:
                yield
            finally:
                st.markdown('</div>', unsafe_allow_html=True)